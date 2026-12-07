#!/usr/bin/env python3
"""simx.py OLDDIR [FIELDS] [SEED]: (section 50) the playfield bank with the background colour 8 (BG8, build/pf) against the same bank
built with BG8=0 (OLDDIR: its PF.bin, symbols.txt, engine.6502, AUXT.bin), both on a bare 6502 (py65) as pf/sim.py runs one, with the
same requests field by field and the engine's strip stood in for by sim.py's model.  After every field the two rings must be one
picture: every byte of the new ring is the old one's, or the old one's with bit 3 of both pixels flipped (EOR &C0); every byte of the
window's cells and of each column's twenty rows is the old one's EOR &C0; every gap cell of the window's rows is zero in both; and
the two banks' variables (pf_x .. the grid) the same.  So the swap is a true exchange of colours 0 and 8 in what the bank draws.
Env: KMASK, X0, Y0 as sim.py."""
import re, ast, os, random, sys
from py65.devices.mpu6502 import MPU
here = os.path.dirname(os.path.abspath(__file__)); NEW = os.path.join(here, '..', 'build', 'pf'); OLD = sys.argv[1]
N = int(sys.argv[2]) if len(sys.argv) > 2 else 2000; rng = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1)
KMASK = int(os.environ.get('KMASK', '15'))
TH = int(re.search(r'TH_MAP\s*=\s*&(\w+)', open(f'{here}/ipc.6502').read()).group(1), 16)
class Bank:
    def __init__(s, d):
        s.Y = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{d}/symbols.txt').read()))[0]
        s.E = {m.group(1): int(m.group(2), 16) for m in re.finditer(r'^(\w+) = &([0-9A-F]+)', open(f'{d}/engine.6502').read(), re.M)}
        s.mpu = MPU(); s.mem = s.mpu.memory; s.mpu.cycletime = list(s.mpu.cycletime); s.mpu.cycletime[0xCE] = 6
        for i, b in enumerate(open(f'{d}/PF.bin', 'rb').read()): s.mem[0x8000 + i] = b
        for i, b in enumerate(open(f'{d}/AUXT.bin', 'rb').read()): s.mem[0xC000 + i] = b
        s.mem[TH + 6] = 0x00; s.mem[TH + 7] = 0xC0
        for n in ('ENG_BUILD', 'ENG_SETUP_FRAME', 'ENG_BOOT_SYNC'): s.mem[s.E[n]] = 0x60
    def call(s, addr, a=0, x=0, y=0, limit=40000000):
        STOP = 0xFFF0; m = s.mpu; m.a, m.x, m.y = a, x, y; m.sp = 0xFD; s.mem[0x1FF] = (STOP - 1) >> 8; s.mem[0x1FE] = (STOP - 1) & 255; m.pc = addr; n = 0
        while m.pc != STOP:
            m.step(); n += 1
            if n > limit: raise SystemExit(f'runaway at {m.pc:04X}')
    def w16(s, a): return s.mem[a] | s.mem[a + 1] << 8
    def strip(s):   # (sim.py's model of the engine's strip)
        E, mem = s.E, s.mem; cin, cout, y, wy = s.w16(E['ENG_CIN0']), s.w16(E['ENG_COUT0']), mem[E['ENG_HROW']], mem[E['ENG_WY']]
        P = (wy >> 3) & 1; k = (wy + 1) & 7; off = lambda P, k: (9 + k) if (P == 1 and k < 6) else (1 + k); HB = E['ENG_HBUF0']
        a = mem[HB + off(P, k - 1) + y]; row = 0
        for w in range(1, 129):
            mem[0x3000 + (cin - 0x3000 + 576 * row) % 0x5000 + k] = a; mem[0x3000 + (cout - 0x3000 + 576 * row) % 0x5000 + k] = 0
            if (P, k) in ((0, 0), (1, 6)): y += 8
            a = mem[HB + off(P, k) + y]; k += 1
            if k == 8: k = 0; P ^= 1; row += 1
    def state(s): return s.w16(s.Y['pf_x']), s.w16(s.Y['pf_y']), s.w16(s.E['ENG_PA0'])
A, B = Bank(OLD), Bank(NEW)
assert 'pf_bg8' in B.Y and 'pf_bg8' not in A.Y, 'build/pf is to be BG8=1, OLDDIR BG8=0'
X0 = int(os.environ.get('X0', '150')); Y0 = int(os.environ.get('Y0', '78'))
for b in (A, B): b.call(b.Y['pf_init'], 6, X0, Y0)
VARS = ['pf_x', 'pf_y', 'pf_vx', 'pf_vw', 'pf_vy', 'pf_vh', 'pf_job', 'pf_done', 'pf_fm']
def check(f):
    x, y, pa0 = B.state(); bad = []
    if A.state() != B.state(): bad.append(f'window {A.state()} / {B.state()}')
    for v in VARS:
        if A.mem[A.Y[v]] != B.mem[B.Y[v]]: bad.append(f'{v} {A.mem[A.Y[v]]} / {B.mem[B.Y[v]]}')
    ra, rb = A.mem[0x3000:0x8000], B.mem[0x3000:0x8000]
    odd = [i for i in range(0x5000) if (ra[i] ^ rb[i]) not in (0, 0xC0)]
    if odd: bad.append(f'{len(odd)} ring bytes neither the same nor EOR &C0 (first &{0x3000 + odd[0]:04X}: {ra[odd[0]]:02X} / {rb[odd[0]]:02X})')
    top = y >> 3; H = y >> 4; k = (y & 15) >> 1; nw = ng = 0
    at = lambda dc, dr: ((pa0 - 0x3000) + 8 * dc + 576 * dr) % 0x5000
    for dc in range(56):
        c = x + dc; rb0 = 2 * H if ((c >> 3) & 7) < k else 2 * H - 2
        for r in range(rb0, rb0 + 20):
            a = at(dc, r - top)
            for l in range(8):
                if rb[a + l] != ra[a + l] ^ 0xC0: nw += 1
    for r in range(top - 1, ((y + 127) >> 3) + 1):
        for g in range(16):
            a = at(56 + g, r - top)
            for l in range(8):
                if ra[a + l] or rb[a + l]: ng += 1
    if nw: bad.append(f'{nw} bytes of the window\'s columns not the old EOR &C0')
    if ng: bad.append(f'{ng} gap bytes not zero')
    if bad: print(f'field {f}: x {x} y {y}: ' + '; '.join(bad))
    return not bad, sum(1 for i in range(0x5000) if ra[i] ^ rb[i]), sum(1 for i in range(0x5000) if ra[i] == rb[i] == 0)
ok, nx, nz = check(-1); wrong = 0 if ok else 1; moves = {}
hold = 0; req = 0; dist = 1
for f in range(N):
    if hold == 0: req = rng.choice([0, 1, 2, 4, 8, 5, 6, 9, 10, 1, 2, 4, 8]) & KMASK; hold = rng.choice([1, 3, 8, 20, 40, 90]); dist = rng.choice([1, 2, 2, 3, 32])
    hold -= 1
    x0, y0, _ = B.state(); tx = (x0 + (1 if req & 2 else -1 if req & 1 else 0)) % 2048; ty = (y0 + (2 * dist if req & 8 else -2 * dist if req & 4 else 0)) % 8192
    if (req & 3) == 3: tx = x0
    if (req & 12) == 12: ty = y0
    for b in (A, B):
        b.mem[b.Y['pf_tgx']] = tx & 255; b.mem[b.Y['pf_tgx'] + 1] = tx >> 8; b.mem[b.Y['pf_tgy']] = ty & 255; b.mem[b.Y['pf_tgy'] + 1] = ty >> 8
    job = B.mem[B.Y['pf_job']]; moves[job] = moves.get(job, 0) + 1
    for b in (A, B): b.call(b.Y['pf_slot']); b.strip(); b.call(b.Y['pf_tail'])
    ok, nx, nz = check(f)
    if not ok:
        wrong += 1
        if wrong >= 3: break
print(f'simx: {f + 1} fields, {wrong} wrong (moves {moves}); at the end {nx} ring bytes differ, every one by EOR &C0, {nz} zero in both')
sys.exit(1 if wrong else 0)
