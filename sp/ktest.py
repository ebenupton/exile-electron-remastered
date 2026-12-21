#!/usr/bin/env python3
"""ktest.py [N] [OLD_DIR]: the plotter's line loop (sp/plot.6502 q_span) on a bare 6502 (py65), against a model and
against a build before (OLD_DIR: its build/sp/SP.bin and symbols.txt; default build/min/stage/s18/pretree, section
16's unrolled kernel; build/min/stage/s16/pretree is the general loop before it).  N random spans (default 4000) on one machine each, the state of
the loops' patches carried from call to call: hot (the hot loop) and sheet (the sheet loop) images, upright and
up-down, first and last cells cut anywhere, one-line spans, one to nine columns, the cell address anywhere in the
ring (its wrap between cells, page crossings in a cell row's columns), image addresses whose rows cross pages, the
screen with background bytes (top bit set) among the rest.  Every screen byte must be the model's after every span.
  RW=1: the rewind (min/low.6502 lw_iq): every span is run a step at a time; at every step whose PC is in a screen
  read-modify-write window (a hot loop's BMI or STA, qu_ld or qd_ld + 8 or + 10; the sheet loop's q_eor + 3 or q_st) the screen byte that
  is being worked is changed (as an interrupt might), the PC put back as lw_iq would, and the byte the store then
  writes must be the one worked out from the changed screen byte."""
import sys, os, random, re, ast
from py65.devices.mpu6502 import MPU
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
N = int(sys.argv[1]) if len(sys.argv) > 1 else 4000
OLD = sys.argv[2] if len(sys.argv) > 2 else f'{R}/build/min/stage/s18/pretree'
RW = os.environ.get('RW') == '1'
def syms(f): return ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f).read()))[0]
class M:
    def __init__(s, d):
        s.S = syms(f'{d}/build/sp/symbols.txt'); s.mem = bytearray(65536)
        s.mem[0x8000:0xC000] = open(f'{d}/build/sp/SP.bin', 'rb').read(); s.mpu = MPU(memory=s.mem)
    def w(s, n, v, k=1):
        for i in range(k): s.mem[s.S[n] + i] = (v >> (8 * i)) & 255
    def call(s, pc, hook=None):
        STOP = 0x0300; s.mem[STOP] = 0; m = s.mpu; m.sp = 0xFD; s.mem[0x1FF] = (STOP - 1) >> 8; s.mem[0x1FE] = (STOP - 1) & 255
        m.pc = pc; n = 0
        while m.pc != STOP:
            if hook: hook(s)
            m.step(); n += 1
            assert n < 200000, f'no end: {m.pc:04X}'
        return n
def wrap(a): return 0x3000 + (a - 0x3000) % 0x5000
rng = random.Random(int(os.environ.get('SEED', 1)))
new = M(R); old = None if RW else M(OLD)
IMG = 0x9000                                            # (test images here: the bank's data area, both machines)
screen = bytearray(rng.choice([0, 0, rng.randrange(0x80), 0x80 | rng.randrange(0x80)]) for _ in range(0x5000))
for m in [new] + ([old] if old else []): m.mem[0x3000:0x8000] = screen
model = bytearray(screen)
ct = bytes(rng.randrange(0x80) for _ in range(256))
def span(scr, P, changed={}):
    """The model: the span P drawn on scr (the ring, &3000 at 0) by exclusive-or, background bytes left alone; a byte in
    changed is taken as that value when it is worked (an interrupt's change between the read and the store)."""
    for c in range(P['nc']):
        for i in range(P['cnt']):
            L = P['l0'] + i; a = wrap(P['cb0'] + 8 * c + 576 * (L >> 3) + (L & 7)) - 0x3000
            r = P['r0'] - i if P['ud'] else P['r0'] + i
            if P['hot']: v = P['data'][c * P['h'] + r]
            else:                                       # (the sheet, section 34: the pair of stored pixels kk - 1, kk; 2 on a column, across 2 back; four pixels a stored column)
                kk = P['k'] - 2 * c if P['ka'] else P['k'] + 2 * c
                def pix(n): q = P['data'][((n >> 2) - (P['k'] >> 2)) * P['h'] + r + P['pre']]; return ((q >> (7 - (n & 3))) & 1) << 1 | ((q >> (3 - (n & 3))) & 1)
                l = pix(kk - 1); rr = pix(kk); b = (l >> 1) << 6 | (l & 1) << 2 | (rr >> 1) << 5 | (rr & 1) << 1; v = ct[P['q_ct'] | b] if b else 0
            if a in changed: scr[a] = changed[a]
            if v and not (v ^ scr[a]) & 0x80: scr[a] ^= v
nrw = 0; ncase = {'hot': 0, 'sheet': 0, 'ud': 0, 'one-line': 0, 'cut-top': 0, 'cut-bottom': 0, 'one-cell-row': 0, 'ring-end': 0, 'page': 0, 'img-page': 0}
for case in range(N):
    hot = rng.random() < 0.75; ud = rng.random() < 0.4; nc = rng.randint(1, 9); h = rng.randint(1, 24)
    cnt = rng.choice([1, rng.randint(1, h)]) if rng.random() < 0.9 else rng.randint(1, 40)
    if cnt > h: h = cnt
    l0 = rng.randint(0, 222 - cnt)                      # (a line from 48 above the window's first cell row; 25 rows below)
    r0 = rng.randint(cnt - 1, h - 1) if ud else rng.randint(0, h - cnt)
    cb0 = 0x3000 + 8 * rng.randrange(0x5000 // 8)        # (the column's byte in r576's first row: q_cb)
    if rng.random() < 0.3: cb0 = wrap(0x8000 - 8 * rng.randint(1, 12) - 576 * (l0 >> 3))   # (the ring's end among the columns)
    ka = rng.randint(0, 1); k = rng.randint(2 * nc - 1, 2 * nc + 30) if ka else rng.randint(1, 31); q_ct = rng.choice([0x00, 0x01, 0x08, 0x09, 0x10, 0x11, 0x18, 0x19, 0x80, 0x81, 0x88, 0x89, 0x90, 0x91, 0x98, 0x99])
    pre = ((nc + 1) // 2 + 2) * h if not hot else 0     # (the sheet's stored columns before the first: across, and the two-read pair's)
    cp0 = IMG + rng.randint(0, 0x2F0); cp = cp0 + pre
    data = bytes(rng.choice([0, 0, 0, rng.randrange(1, 0x80 if hot else 0x100)]) for _ in range(pre + (nc + 2) * h + 8))
    P = dict(hot=hot, ud=ud, nc=nc, h=h, cnt=cnt, l0=l0, r0=r0, cb0=cb0, ka=ka, k=k, q_ct=q_ct, data=data, pre=pre)
    for m in [new] + ([old] if old else []):
        m.mem[cp0:cp0 + len(data)] = data
        for n, v, kk in (('q_l0', l0, 1), ('q_cnt', cnt, 1), ('q_r', r0, 1), ('q_nc', nc, 1), ('q_cb', cb0 + 6 * 576, 2),
                         ('q_cp', cp, 2), ('q_ud', 0x40 if ud else 0, 1), ('q_h', h, 1), ('q_hot', 1 if hot else 0, 1), ('q_k', k, 1), ('q_ka', ka, 1)):
            m.w(n, v, kk)
        if 'qs_kd' in m.S: m.mem[m.S['qs_kd'] + 1] = 0xFE if ka else 2   # (section 34: q_cold's patch)
        m.mem[m.S['q_dir']] = 0xE8 if ud else 0xCA
        if 'qh_dir' in m.S: m.mem[m.S['qh_dir']] = 0xE8 if ud else 0xCA
        for nm in ('qu_h', 'qd_h'):
            if nm in m.S: m.mem[m.S[nm] + 1] = h  # (section 26: q_locate patches the hot loops' image step, not q_span)
        m.mem[m.S['q_ct'] + 1] = q_ct; m.mem[m.S['sp_ct']:m.S['sp_ct'] + 256] = ct
    if old and 'q_hd' in old.S:                         # (the general loop's own patches: q_locate's)
        S = old.S
        if hot: old.mem[S['q_bp'] + 1] = (S['q_hd'] - (S['q_bp'] + 2)) & 255; old.mem[S['qs_js'] + 1] = S['qs_hs'] & 255; old.mem[S['qs_js'] + 2] = S['qs_hs'] >> 8
        else: old.mem[S['q_bp'] + 1] = (S['q_cd'] - (S['q_bp'] + 2)) & 255; old.mem[S['qs_js'] + 1] = S['qs_cs'] & 255; old.mem[S['qs_js'] + 2] = S['qs_cs'] >> 8
    changed = {}
    def mark(s):                                        # RW: at a window, change the screen byte, put the PC back as lw_iq would
        global nrw
        m = s.mpu; S = s.S; pc = m.pc; back = None
        if pc in (S['q_eor'] + 3, S['q_st']): back = S['q_cd']
        elif 'qh_ld' in S and pc in (S['qh_ld'] + 8, S['qh_ld'] + 10): back = S['qh_ld']
        elif 'qu_ld' in S and pc in (S['qu_ld'] + 8, S['qu_ld'] + 10): back = S['qu_ld']
        elif 'qd_ld' in S and pc in (S['qd_ld'] + 8, S['qd_ld'] + 10): back = S['qd_ld']
        else:
            for nb in ('qu_a', 'qu_b', 'qd_a', 'qd_b'):
                if nb in S and pc in (S[nb] + 8, S[nb] + 10): back = S[nb]
        if back is None or rng.random() < 0.4: return
        a = (s.mem[pc - 2] | s.mem[pc - 1] << 8) if s.mem[pc] == 0x30 else (s.mem[pc + 1] | s.mem[pc + 2] << 8)
        a = (a + m.y) & 0xFFFF; assert 0x3000 <= a < 0x8000, f'{a:04X}'
        nv = rng.choice([0, rng.randrange(0x80), 0x80 | rng.randrange(0x80)])
        s.mem[a] = nv; changed[a - 0x3000] = nv; m.pc = back; nrw += 1
    try:
        if RW: new.call(new.S['q_span'], mark)
        else:
            new.call(new.S['q_span'])
            if hot or 'qs_kd' in old.S: old.call(old.S['q_span'])
            else: sc = bytearray(old.mem[0x3000:0x8000]); span(sc, P); old.mem[0x3000:0x8000] = sc   # (a build before section 34: its sheet was another format: the model's bytes)
    except AssertionError as e:
        print(f'case {case}: {e}: ' + ' '.join(f'{k} {v:X}' if isinstance(v, int) else f'{k} {v}' for k, v in P.items() if k != 'data')); sys.exit(1)
    span(model, P, changed)
    ncase['hot' if hot else 'sheet'] += 1; ncase['ud'] += ud; ncase['one-line'] += cnt == 1; ncase['cut-top'] += (l0 & 7) != 0; ncase['cut-bottom'] += ((l0 + cnt) & 7) != 0
    ncase['one-cell-row'] += (l0 >> 3) == ((l0 + cnt - 1) >> 3)
    ncase['ring-end'] += any(wrap(cb0 + 8 * c + 576 * (L >> 3)) < wrap(cb0 + 576 * (L >> 3)) for c in range(nc) for L in (l0, l0 + cnt - 1))
    ncase['page'] += any((wrap(cb0 + 8 * c + 576 * (l0 >> 3)) >> 8) != (wrap(cb0 + 576 * (l0 >> 3)) >> 8) for c in range(nc))
    ncase['img-page'] += hot and (cp >> 8) != ((cp + nc * h) >> 8)
    bad = [a for a in range(0x5000) if new.mem[0x3000 + a] != model[a]]
    badold = [] if RW else [a for a in range(0x5000) if old.mem[0x3000 + a] != model[a]]
    if bad or badold:
        print(f'case {case}: hot {hot} ud {ud} nc {nc} h {h} cnt {cnt} l0 {l0} r0 {r0} cb0 {cb0:04X} cp {cp:04X} ka {ka} k {k}: new wrong at {len(bad)} {[hex(0x3000 + a) for a in bad[:6]]}; old wrong at {len(badold)} {[hex(0x3000 + a) for a in badold[:6]]}')
        sys.exit(1)
if RW: print(f'ktest RW: {N} spans, {nrw} interrupted read-modify-writes forced and rewound; every screen byte the model\'s (worked from the changed byte) after every span: {ncase}')
else: print(f'ktest: {N} spans, every screen byte the model\'s and the old loop\'s after every one: {ncase}')
