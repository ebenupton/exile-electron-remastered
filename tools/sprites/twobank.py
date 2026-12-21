"""twobank.py: a bare 6502 (py65) with the playfield and sprite banks and a paging register: for unit tests."""
import ast, re
from py65.devices.mpu6502 import MPU
B = '/Users/ebenupton/exile/port4/build'
def syms(f): return ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f).read()))[0]
class Mem:
    def __init__(s, pf, sp): s.lo = [0] * 0x10000; s.bank = [list(pf), list(sp)]; s.cur = 0
    def __getitem__(s, a):
        if isinstance(a, slice): return [s[i] for i in range(a.start, a.stop)]
        return s.bank[s.cur][a - 0x8000] if 0x8000 <= a < 0xC000 else s.lo[a]
    def __setitem__(s, a, v):
        if a == 0xFE05: s.cur = v & 1
        if 0x8000 <= a < 0xC000: s.bank[s.cur][a - 0x8000] = v
        else: s.lo[a] = v
    def __len__(s): return 0x10000
class Machine:
    STOP = 0xFFF0
    def __init__(s):
        s.P = syms(f'{B}/pf/symbols.txt'); s.S = syms(f'{B}/sp/symbols.txt')
        s.E = {m.group(1): int(m.group(2), 16) for m in re.finditer(r'^(\w+) = &([0-9A-F]+)', open(f'{B}/pf/engine.6502').read(), re.M)}
        s.m = Mem(open(f'{B}/pf/PF.bin', 'rb').read(), open(f'{B}/sp/SP.bin', 'rb').read()); s.mpu = MPU(memory=s.m)
        s.mpu.cycletime = list(s.mpu.cycletime); s.mpu.cycletime[0xCE] = 6            # (py65 has DEC abs at 3 cycles)
        for n in ('ENG_BUILD', 'ENG_SETUP_FRAME', 'ENG_BOOT_SYNC'): s.m.bank[0][s.E[n] - 0x8000] = 0x60
    def call(s, bank, addr, a=0, x=0, y=0, limit=50000000):
        mpu = s.mpu; s.m.cur = bank; mpu.a, mpu.x, mpu.y = a, x, y; mpu.p &= 0xFE; mpu.sp = 0xFD; s.m.lo[0x1FF] = (s.STOP - 1) >> 8; s.m.lo[0x1FE] = (s.STOP - 1) & 255
        mpu.pc = addr; c0 = mpu.processorCycles; n = 0
        while mpu.pc != s.STOP:
            mpu.step(); n += 1
            if n > limit: raise SystemExit(f'runaway at {mpu.pc:04X}')
        return mpu.processorCycles - c0
    def pf(s, name, o=0): return s.m.bank[0][s.P[name] - 0x8000 + o]
    def sp(s, name, o=0): return s.m.bank[1][s.S[name] - 0x8000 + o]
    def setpf(s, name, v, o=0): s.m.bank[0][s.P[name] - 0x8000 + o] = v
    def setsp(s, name, v, o=0): s.m.bank[1][s.S[name] - 0x8000 + o] = v
