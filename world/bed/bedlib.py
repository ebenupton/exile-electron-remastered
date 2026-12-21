"""bedlib.py -- the sprite test bed's shared pieces (from min/edgetest/etlib.py): the emulator (private elkx-bed), its set-up
with an image set and the driver (mkbed.py's build/min/stage/w1/bed/TAG), the FIELD and PICTURE record reader, the sprite
images, the exact map cache (several regions: bedharvest.py).  BED_TAG picks the build (default fg).  world/bed/README.md."""
import json, os, random, struct, subprocess, threading, numpy as np
ROOT = '/Users/ebenupton/exile/port4'; W1 = f'{ROOT}/build/min/stage/w1/bed'; TAG = os.environ.get('BED_TAG', 'fg'); O = f'{W1}/{TAG}'
SY = json.load(open(f'{O}/syms.json'))
DRAW = SY.get('draw', 'fg')
BG8 = SY.get('bg8', False)   # (port section 50: the background colour 8, every pixel's bit 3 flipped)
G, S, D, ZP = SY['G'], SY['S'], SY['D'], SY['ZP']
PFB, SPB, GMB = 6, 5, 4
MBOX = 0x0300; NOBJ = 16; OBJLEN = 13; RECLEN = 8 + OBJLEN * NOBJ
LEAK = 0x7E07
EV = dict(LOOP=1, PRE=2, POST=3, SPPO=4, PS=5, IMG=6, SPF=7, IRQ=8, RW=9, JUMP=10, SYNCED=11, PQ=12)
EVN = {v: k for k, v in EV.items()}
DT_DELTA = np.dtype([('a', '<u2'), ('v', 'u1'), ('p', 'u1')])
DT_PFW = np.dtype([('t', '<i8'), ('a', '<u2'), ('v', 'u1'), ('o', 'u1'), ('pc', '<u2'), ('pad', '<u2')])
DT_ST = np.dtype([('t', '<i8'), ('a', '<u2'), ('v', 'u1'), ('o', 'u1'), ('pc', '<u2'), ('slot', 'u1'), ('pad', 'u1')])
DT_EV = np.dtype([('t', '<i8'), ('type', 'u1'), ('slot', 'u1'), ('pc', '<u2'), ('a', 'u1'), ('x', 'u1'), ('y', 'u1'), ('s', 'u1'), ('d', 'u1', 40)])
assert DT_PFW.itemsize == 16 and DT_ST.itemsize == 16 and DT_EV.itemsize == 56
QV = ['q_ks', 'q_kp', 'q_ka', 'q_hot', 'q_n', 'q_hc', 'q_ud', 'q_in', 'q_tb', 'q_lb', 'q_cl', 'q_wx', 'q_c0', 'q_odd', 'q_w', 'q_h']
TPF = 400000   # time units a field (elkx-et: fields x 400000 + line x 1024 + h)

class Field:
    __slots__ = ('t', 'field', 'loops', 'vars', 'kpc', 'delta', 'pfw', 'st', 'ev', 'bord_field', 'bord_lit', 'disp_field', 'disp_bad', 'disp_checked', 'bord_first', 'pal_line', 'pal_h', 'exit_line')

class Pic:
    __slots__ = ('field', 'pal_line', 'pal_h', 'exit_line', 'lit', 'win', 'sslate')

def read_fields(f):
    """FIELD records (Field) and PICTURE records (Pic: the displayed window, 128 x 56 bytes, physical colours left << 4 | right)
    from the binary stream f (elkx-bed's etout), in order"""
    while True:
        h = f.read(8)
        if len(h) < 8: return
        magic, ln = struct.unpack('<II', h); assert magic in (0x31465445, 0x32465445, 0x31504442), hex(magic)
        b = f.read(ln)
        if len(b) < ln: return
        if magic == 0x31504442:
            p = Pic(); p.field, p.pal_line, p.pal_h, p.exit_line, p.lit = struct.unpack_from('<5i', b, 0)
            p.win = np.frombuffer(b, np.uint8, 56 * 128, 20).reshape(128, 56)
            p.sslate = struct.unpack_from('<i', b, 20 + 56 * 128)[0] if ln >= 24 + 56 * 128 else 0   # (section 57: the screen start written after the ULA took it)
            yield p; continue
        r = Field(); r.t, r.field, r.loops = struct.unpack_from('<qii', b, 0); o = 16
        r.vars = b[o:o + 64]; o += 64; r.kpc = b[o:o + 256]; o += 256
        nd, npf, nst, nev = struct.unpack_from('<4I', b, o); o += 16
        r.bord_field, r.bord_lit, r.disp_field, r.disp_bad, r.disp_checked, r.bord_first = struct.unpack_from('<6i', b, o); o += 24
        if magic == 0x32465445: r.pal_line, r.pal_h, r.exit_line = struct.unpack_from('<3i', b, o); o += 12
        else: r.pal_line = r.pal_h = r.exit_line = None
        r.delta = np.frombuffer(b, DT_DELTA, nd, o); o += 4 * nd
        r.pfw = np.frombuffer(b, DT_PFW, npf, o); o += 16 * npf
        r.st = np.frombuffer(b, DT_ST, nst, o); o += 16 * nst
        r.ev = np.frombuffer(b, DT_EV, nev, o); o += 56 * nev
        yield r

def fvars(r):
    v = r.vars
    return dict(w_x=v[0] | v[1] << 8, w_y=v[2] | v[3] << 8, w_pa=v[4] | v[5] << 8, cl_x=v[6], cl_w=v[7], mv_code=v[8], fl_seq=v[9],
                sp_gen=v[10], sp_vx=v[11], sp_vxl=v[12], sp_vy=v[13], sp_vyl=v[14], sp_vf=v[15], tg=(v[16] | v[17] << 8, v[18] | v[19] << 8),
                arr=v[20], pf_x=v[21] | v[22] << 8, pf_y=v[23] | v[24] << 8, pa0=v[25] | v[26] << 8, kp_n=v[27], cur_bank=v[28],
                pq_head=v[29], pq_tail=v[30], pq_drop=v[31] | v[32] << 8, dr_loop=v[33] | v[34] << 8, bd_done=bytes(v[36:52]), bd_cur=v[52], pf_hold=v[53])

class Emu:
    """the private emulator, set up as the disc's loader does, with the driver in place of the game's main loop"""
    # (as min/edgetest/etlib.py's, with the bed's images and two more settings: BD_DONE / BD_CUR, PIC)
    def __init__(self, tag, scen_iter, nfields, stlog=True, snapline=158, pokes=(), precmds=(), pic=True):
        self.tag = tag; self.dir = f'{W1}/tmp'; os.makedirs(self.dir, exist_ok=True)
        self.sf = f'{self.dir}/scen-{tag}.fifo'; self.of = f'{self.dir}/out-{tag}.fifo'
        for p in (self.sf, self.of):
            if os.path.exists(p): os.unlink(p)
            os.mkfifo(p)
        self.p = subprocess.Popen([os.environ.get('ELKXBED', f'{W1}/elkx-bed'), '/Users/ebenupton/elkgame/roms'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.recs = {}; self.scen_iter = scen_iter; self.stop = False
        c = self.cmd
        c('boot 2.5')
        c(f'rom {PFB} 0 {O}/PF.bin'); c(f'rom {SPB} 0 {O}/SP.bin'); c(f'rom {GMB} 0 {O}/GAME-bed.rom')
        aux = os.path.exists(f'{O}/AUX.bin')   # (wa: an image set with the fourth bank, the playfield's map lookup, in 7)
        if aux: c(f'rom 7 0 {O}/AUX.bin')
        bf = f'{self.dir}/banks-{tag}.bin'; open(bf, 'wb').write(bytes([PFB, SPB, GMB] + ([7] if aux else [])))
        c(f'ram 1d00 {O}/LOWIMG-bed'); c(f'ram {G["ld_start"]:x} {O}/LOADER.bin'); c(f'ram {G["ld_bank"]:x} {bf}')   # (the driver is in LOWIMG-bed, in the memo's tables: mkbed.py)
        cfg = dict(DR_TOP=D['dr_top'], DR_PRE=D['dr_pre'], DR_POST=D['dr_post'], DR_SYNCED=D['dr_synced'], DR_LOOP=D['dr_loop'], MBOX=MBOX, MBLEN=RECLEN,
                   SP_PO=S.get('sp_po', 0xFFFF), PLOT_SPRITE=S.get('plot_sprite', 0xFFFF), Q_ALL=S.get('q_all', 0xFFFF), SP_FIELD=S.get('sp_field', 0xFFFF), LW_IRQ=G['lw_irq'], LW_BK=G['lw_bk'],
                   PF_START=G['pf_start'], PQ_PUSH=G['pq_push'], W_X=S.get('w_x', 0xBFF0), CL_X=S.get('cl_x', 0xBFF0), MV_CODE=S.get('mv_code', 0xBFF0), FL_SEQ=S.get('fl_seq', 0xBFF0), KP_C=S.get('kp_c', 0xBF00),
                   KP_N=S.get('kp_n', 0xBFF0), KPSLOT=7 if S.get('pa_lo', 0xBFF0) != 0xBFF0 else SPB, P_VL=S.get('P_VL', 0xBFF0), PF_X=SY['PF_X'], ENG_PA0=SY['ENG_PA0'], **({'PF_HOLD': SY['PF_HOLD']} if 'PF_HOLD' in SY else {}), SNAPLINE=snapline, STFROM=0 if stlog else 0x7fffffff, STTO=0x7fffffff, BD_DONE=D['bd_done'], BD_CUR=D['bd_cur'], PIC=1 if pic else 0)
        for (pf_, pa_, px_) in pokes: c(f'et POKE={pf_:x}_{pa_:x}_{px_:x}')
        c('et ' + ' '.join(f'{k}={v:x}' for k, v in cfg.items()) + ' ' + ' '.join(f'QV={S[n]:x}' for n in QV if n in S))
        self.wt = threading.Thread(target=self._writer, daemon=True); self.wt.start()
        self.p.stdin.write(f'etscen {self.sf}\n')
        self.p.stdin.write(f'etout {self.of}\n')
        self.out = open(self.of, 'rb', buffering=1 << 20)
        assert self.reply().startswith('@ok'); assert self.reply().startswith('@ok')
        c('et ON=1')
        for q in precmds: c(q)
        c(f'type CALL&{G["ld_go"]:X}\\n')
        self.p.stdin.write(f'etrun {nfields}\n'); self.p.stdin.write('etclose\n'); self.p.stdin.flush()
    def reply(self):
        while True:
            l = self.p.stdout.readline()
            if not l: raise RuntimeError('elkx-et ended')
            if l.startswith('@'): return l.strip()
    def cmd(self, l):
        self.p.stdin.write(l + '\n'); self.p.stdin.flush(); r = self.reply()
        if r.startswith('@err'): raise RuntimeError(f'{l}: {r}')
        return r
    def _writer(self):
        with open(self.sf, 'wb', buffering=0) as f:
            for k, rec in enumerate(self.scen_iter):
                self.recs[k] = rec
                try: f.write(rec.pack())
                except BrokenPipeError: return
                if self.stop: return
    def fields(self):
        yield from read_fields(self.out)
    def finish(self):
        r1 = self.reply(); r2 = self.reply(); self.stop = True
        try: self.p.kill()
        except Exception: pass
        for p in (self.sf, self.of):
            try: os.unlink(p)
            except Exception: pass
        return r1

# ---- the sprites: their images as the screen's bytes (min/h/elkrun.mjs's model, which matched the plotter over whole runs)
SPRJ = json.load(open(f'{ROOT}/build/min/sprites.json'))
_g = open(f'{O}/GAME-bed.rom', 'rb').read()
IW = _g[G['sprite_width_lookup'] - 0x8000:][:0x7D]; IH = _g[G['sprite_height_lookup'] - 0x8000:][:0x7D]
_imcache = {}
def image(s, pal, across, odd):
    k = (s, pal, across, odd)
    if k in _imcache: return _imcache[k]
    px = SPRJ['pix'].get(str(s))
    if not px: _imcache[k] = None; return None
    v = SPRJ['pvv'][pal & 15] & 0x3f; c = [0, v & 0x55, (v & 0xaa) >> 1, SPRJ['ptv'][(pal >> 4) & 15] & 0x55]
    Wd = len(px[0]); wb = (Wd + odd + 1) >> 1; rows = []
    for row in px:
        r = list(reversed(row)) if across else list(row); ln = [0] * odd + r + [0, 0]
        rows.append([(c[ln[2 * q]] << 1) | c[ln[2 * q + 1]] for q in range(wb)])
    a = np.array(rows, dtype=np.uint8); _imcache[k] = a; return a

def obj_bytes(s, pal, x, xl, y, yl, flip):
    """(array h x nc of bytes, first byte column (mod 2048), first line (mod 8192)) or None"""
    f = (flip & 0xC0) ^ ((IW[s] & 1) << 7) ^ ((IH[s] & 1) << 6)
    W = (IW[s] >> 4) + 1; H = (IH[s] >> 3) + 1
    px = (x << 8 | xl) >> 4; py = (y << 8 | yl) >> 3
    odd = px & 1; im = image(s, pal, (f >> 7) & 1, odd)
    if im is None: return None
    nc = ((px & 1) + W + 1) >> 1
    a = im[:H, :nc]
    if f & 0x40: a = a[::-1]
    return a, ((px - odd) >> 1) & 2047, py & 8191

# ---- the map: exact bytes where the harvest has seen them (MAPC: build/min/edgetest/mapcache.npz), else world.bin's colours
WORLD = np.frombuffer(open('/Users/ebenupton/exile/map/world.bin', 'rb').read(), dtype=np.uint8).reshape(8192, 4096)
def phys2(b):
    b = np.asarray(b, dtype=np.uint8)
    l = ((b >> 5) & 1) << 2 | ((b >> 3) & 1) << 1 | ((b >> 1) & 1)
    r = ((b >> 4) & 1) << 2 | ((b >> 2) & 1) << 1 | (b & 1)
    return l, r
class MapCache:
    """the exact map bytes the harvest has seen (bedharvest.py: build/min/stage/w1/bed/mapcache.npz, one array a region)"""
    def __init__(self, path=f'{W1}/mapcache.npz'):
        self.regs = []
        if os.path.exists(path):
            z = np.load(path)
            for k in range(int(z['n'])): self.regs.append((int(z[f'c0_{k}']), int(z[f'l0_{k}']), z[f'b_{k}'], z[f'ok_{k}']))
    def get(self, cols, lines):
        """exact map bytes (and a mask of where they are known) for arrays of world byte columns and lines"""
        cols = np.asarray(cols); lines = np.asarray(lines)
        out = np.zeros(cols.shape, np.uint8); known = np.zeros(cols.shape, bool)
        for c0, l0, b, ok in self.regs:
            dc = (cols - c0) % 2048; dl = (lines - l0) % 8192
            inb = (dc < b.shape[0]) & (dl < b.shape[1]) & ~known
            if not inb.any(): continue
            dc2 = np.where(inb, dc, 0); dl2 = np.where(inb, dl, 0); k = inb & ok[dc2, dl2]
            out[k] = b[dc2, dl2][k]; known |= k
        return out, known

def world_cols(cols, lines):
    """world.bin's two pixel colours for byte columns / lines"""
    x = (2 * cols) % 4096; y = lines % 8192
    return WORLD[y, x], WORLD[y, x + 1]

# ---- the scenario record
class Rec:
    __slots__ = ('cam', 'kbreq', 'dly', 'objs')
    def pack(self):
        col, line = self.cam
        b = bytearray(RECLEN)
        b[0] = (col & 7) << 5; b[1] = (col >> 3) & 255; b[2] = (line & 31) << 3; b[3] = (line >> 5) & 255
        b[4] = len(self.objs); b[5] = self.kbreq; b[6] = self.dly & 255; b[7] = self.dly >> 8
        for k, o in enumerate(self.objs):
            q = 8 + OBJLEN * k
            b[q:q + OBJLEN] = bytes([o['ctl'], o['xl'], o['x'], o['yl'], o['y'], o['s'], o['p'], o['dly'] & 255, o['dly'] >> 8, o.get('pk', 0), o.get('pn', 0), o.get('pa', 0), o.get('seq', 0)])
        return bytes(b)
