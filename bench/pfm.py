"""pfm.py: the playfield bank of a tree on a bare 6502 with the Electron's stretched accesses (main memory at 1 MHz, the banks at 2): pf_init at any square, the state after"""
import re, ast, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from py65.devices.mpu6502 import MPU
STOP = 0xFFF0
class Mem(list):
    def __setitem__(s, a, v):
        if type(a) is int and a >= 0xFE00 and a < 0xFF00: return     # (the ULA: its status reads as the RTC and display end, always)
        list.__setitem__(s, a, v)
class PF:
    def __init__(s, tree):
        B = tree + '/build/pf'; s.Y = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(f'{B}/symbols.txt').read())}
        s.E = {m.group(1): int(m.group(2), 16) for m in re.finditer(r'^(\w+) = &([0-9A-F]+)', open(f'{B}/engine.6502').read(), re.M)}
        s.bank = open(f'{B}/PF.bin', 'rb').read(); s.aux = open(f'{B}/AUXT.bin', 'rb').read()
        TH = int(re.search(r'TH_MAP\s*=\s*&(\w+)', open(f'{R}/common/ipc.6502').read()).group(1), 16)
        s.base = bytearray(0x10000); s.base[0x8000:0xC000] = s.bank; s.base[0xC000:0xC000 + len(s.aux)] = s.aux; s.base[0xFE00] = 0x0C; s.base[TH + 6] = 0; s.base[TH + 7] = 0xC0
        s.stub = {}
    def mpu(s, fill=None):
        m = MPU(); m.memory = Mem(s.base); m.cycletime = list(m.cycletime); m.cycletime[0xCE] = 6
        for n in ('ENG_BUILD', 'ENG_SETUP_FRAME', 'ENG_FRAME_TOP' if 'pj_sync' in s.Y else 'ENG_BOOT_SYNC'): m.memory[s.E[n]] = 0x60
        if fill: 
            for i in range(0x5000): m.memory[0x3000 + i] = fill[i]
        return m
    def call(s, m, addr, a=0, x=0, y=0, limit=4000000, hook=None):
        M = m.memory; m.a, m.x, m.y = a, x, y; m.sp = 0xFD; M[0x1FF] = (STOP - 1) >> 8; M[0x1FE] = (STOP - 1) & 255; m.pc = addr; c0 = m.processorCycles; n = 0
        while m.pc != STOP:
            if hook: hook(m)
            m.step(); n += 1
            if n > limit: raise SystemExit(f'runaway at {m.pc:04X}')
        return m.processorCycles - c0
# ---- time: each bus access of an instruction, the banks' 1 cycle, main memory's (and the ULA's) 2 on the 1 MHz clock's phase
_M = {}
def _t():
    A = 'nop imp;'
    rows = {
     'imm': 'A9 A2 A0 69 E9 29 09 49 C9 E0 C0', 'imp': 'EA AA A8 8A 98 CA 88 E8 C8 18 38 58 78 D8 F8 B8 BA 9A 0A 4A 2A 6A',
     'zpr': 'A5 A6 A4 65 E5 25 05 45 C5 E4 C4 24', 'zpw': '85 86 84', 'zpm': '06 46 26 66 E6 C6',
     'zxr': 'B5 B4 B6 75 F5 35 15 55 D5', 'zxw': '95 94 96', 'zxm': '16 56 36 76 F6 D6',
     'abr': 'AD AE AC 6D ED 2D 0D 4D CD EC CC 2C', 'abw': '8D 8E 8C', 'abm': '0E 4E 2E 6E EE CE',
     'axr': 'BD BC 7D FD 3D 1D 5D DD', 'ayr': 'B9 BE 79 F9 39 19 59 D9', 'axw': '9D', 'ayw': '99', 'axm': '1E 5E 3E 7E FE DE',
     'iyr': 'B1 71 F1 31 11 51 D1', 'iyw': '91', 'rel': '10 30 50 70 90 B0 D0 F0', 'jmp': '4C', 'jsr': '20', 'rts': '60', 'pha': '48 08', 'pla': '68 28', 'jmi': '6C'}
    for k, v in rows.items():
        for o in v.split(): _M[int(o, 16)] = k
_t()
class Timer:
    def __init__(s): s.t = 0
    def b(s, a):
        if a < 0x8000 or a >= 0xFE00 and a < 0xFF00: s.t += (s.t & 1) + 2
        else: s.t += 1
    def step(s, m):
        M = m.memory; pc = m.pc; o = M[pc]; k = _M[o]; b = s.b; b(pc)
        if k in ('imp',): b(pc + 1)
        elif k == 'imm': b(pc + 1)
        elif k[0] == 'z': b(pc + 1); b(0); [b(0) for _ in range({'r': 0, 'w': 0, 'm': 2}[k[2]] + (k[1] == 'x'))]
        elif k[:2] == 'ab': b(pc + 1); b(pc + 2); a = M[pc + 1] | M[pc + 2] << 8; [b(a) for _ in range(3 if k[2] == 'm' else 1)]
        elif k[0] == 'a':
            b(pc + 1); b(pc + 2); a = M[pc + 1] | M[pc + 2] << 8; e = a + (m.x if k[1] == 'x' else m.y); w = (a & 0xFF00) | (e & 255)
            if k[2] != 'r' or w != e: b(w)
            [b(e) for _ in range(3 if k[2] == 'm' else 1)]
        elif k[:2] == 'iy':
            z = M[pc + 1]; b(pc + 1); b(0); b(0); a = M[z] | M[(z + 1) & 255] << 8; e = a + m.y; w = (a & 0xFF00) | (e & 255)
            if k[2] == 'w' or w != e: b(w)
            b(e)
        elif k == 'rel':
            b(pc + 1); f = m.p; t = {0x10: not f & 128, 0x30: f & 128, 0x50: not f & 64, 0x70: f & 64, 0x90: not f & 1, 0xB0: f & 1, 0xD0: not f & 2, 0xF0: f & 2}[o]
            if t:
                b(pc + 2); d = M[pc + 1]; d -= (d & 128) * 2
                if (pc + 2 + d) >> 8 != (pc + 2) >> 8: b(pc + 2)
        elif k == 'jmp': b(pc + 1); b(pc + 2)
        elif k == 'jmi': b(pc + 1); b(pc + 2); a = M[pc + 1] | M[pc + 2] << 8; b(a); b(a + 1)
        elif k == 'jsr': b(pc + 1); b(0x100); b(0x100); b(0x100); b(pc + 2)
        elif k == 'rts': b(pc + 1); b(0x100); b(0x100); b(0x100); b(pc)
        elif k == 'pha': b(pc + 1); b(0x100)
        elif k == 'pla': b(pc + 1); b(0x100); b(0x100)
        m.step()
def timed(P, m, marks, a=6, x=0, y=0, prof=None, start=None):
    """run pf_init with the time: [(mark, time)] at each first reach of the marks' addresses; prof: a dict by pc"""
    M = m.memory; m.a, m.x, m.y = a, x, y; m.sp = 0xFD; M[0x1FF] = (STOP - 1) >> 8; M[0x1FE] = (STOP - 1) & 255; m.pc = start or P.Y['pf_init']; T = Timer(); out = {}
    inv = {v: k for k, v in marks.items()}
    while m.pc != STOP:
        pc = m.pc
        if pc in inv and inv[pc] not in out: out[inv[pc]] = T.t
        t = T.t; T.step(m)
        if prof is not None: prof[pc] = prof.get(pc, 0) + T.t - t
    out['end'] = T.t; return out
