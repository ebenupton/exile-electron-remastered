#!/usr/bin/env python3
"""weq.py OLDDIR NEWDIR [N]: pf_water, pf_haw, pf_hcw of two builds of the tile bank (build/pf directories) on a bare 6502 (py65):
the same inputs to both; compared: the cycles of each of the three, the palette line's values, the variant's branch, the sixteen
real tails' bytes, the levels handed to the particles, and (reported apart) the working bytes that only the dummy tail sees."""
import re, sys, random
from py65.devices.mpu6502 import MPU
def load(d):
    Y = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(d + '/symbols.txt').read())}
    E = {m.group(1): int(m.group(2), 16) for m in re.finditer(r'^(\w+) = &([0-9A-F]+)', open(d + '/engine.6502').read(), re.M)}
    m = MPU(); m.cycletime = list(m.cycletime); m.cycletime[0xCE] = 6
    for i, b in enumerate(open(d + '/PF.bin', 'rb').read()): m.memory[0x8000 + i] = b
    return m, Y, E
A, B = load(sys.argv[1]), load(sys.argv[2]); N = int(sys.argv[3]) if len(sys.argv) > 3 else 20000
ipc = open(sys.argv[2] + '/../../common/ipc.6502').read(); g = lambda n: int(re.search(rf'^{n}\s*=\s*&(\w+)', ipc, re.M).group(1), 16)
WL_L, WL_SEQ, PQ_WL = g('WL_L'), g('WL_SEQ'), g('PQ_WL'); WL_H = WL_L + 4
def run(M, entry, stops):
    m, Y, E = M; m.pc = entry; m.sp = 0xFD; m.memory[0x1FF] = 0xFF; m.memory[0x1FE] = 0xEF; c0 = m.processorCycles; n = 0
    while m.pc not in stops:
        m.step(); n += 1; assert n < 2000
    return m.processorCycles - c0
def trial(M, t):
    m, Y, E = M; mem = m.memory
    mem[Y['pf_x']] = t['x'] & 255; mem[Y['pf_x'] + 1] = t['x'] >> 8; mem[Y['pf_y']] = t['y'] & 255; mem[Y['pf_y'] + 1] = t['y'] >> 8
    for k in range(4): mem[WL_L + k] = t['lv'][k] & 255; mem[WL_H + k] = t['lv'][k] >> 8
    mem[WL_SEQ] = t['seq']; mem[E['ENG_WY']] = t['wy']; mem[E['ENG_HROW']] = t['hrow']; mem[E['ENG_WX']] = t['wx']; mem[Y['pw_fx']] = t['fx']
    c1 = run(M, Y['pf_water'], {0xFFF0}); c2 = run(M, Y['pf_haw'], {Y['pw_haj']}); c3 = run(M, Y['pf_hcw'], {Y['pw_hcj']})
    T = Y['pf_tails']
    vis = (c1, c2, c3, mem[E['ENG_PAL8V'] + 1], mem[E['ENG_PAL9V'] + 1], mem[E['ENG_VW0BR'] + 1], bytes(mem[T:T + 192]), mem[PQ_WL], mem[PQ_WL + 2],
           mem[Y['pw_c']], mem[Y['pw_c'] + 1], mem[Y['pw_la']], mem[Y['pw_lb']], mem[Y['pw_b4']], mem[Y['pw_l']], mem[Y['pw_ti']])
    wk = (mem[Y['pw_ya']], mem[Y['pw_yb']], mem[Y['pw_ra']], mem[Y['pw_oa']], mem[Y['pw_ob']], bytes(mem[T + 192:T + 204]))
    return vis, wk
rng = random.Random(5); bad = wkd = 0; cyc = set(); cls = {}
def one(t):
    global bad, wkd
    (va, wa), (vb, wb) = trial(A, t), trial(B, t); cyc.add((va[:3], vb[:3])); cls[vb[9]] = cls.get(vb[9], 0) + 1
    if va != vb:
        bad += 1
        if bad < 4: print('DIFFERENT', t, [(i, x, y) for i, (x, y) in enumerate(zip(va, vb)) if x != y][:4])
    elif wa != wb:
        wkd += 1; assert vb[9] in (0, 6) or (vb[9] == 2 and wa[1:2] + wa[4:5] == wb[1:2] + wb[4:5]), (t, va[9], wa, wb)   # (class 1: tail A is the dummy: B's bytes must agree)
n = 0
for nn in range(0, 128):            # the surface on every window line, every block phase and row start, both lead-ins, flash on and off
    for wy in range(16):
        for hrow in (8, 16, 24, 32):
            y = 2 * rng.randrange(4096 - 80); lv = (8 * y + 1 + 8 * nn + rng.randrange(8)) & 0xFFFF
            one(dict(x=rng.randrange(2048), y=y, lv=[lv] * 4, seq=0, wy=wy, hrow=hrow, wx=rng.choice((0, rng.randrange(256))), fx=rng.choice((0, 16)))); n += 1
for k in range(N):                  # anything: every range, the kept level (WL_SEQ odd), levels and windows anywhere, levels near the window
    y = 2 * rng.randrange(4096); near = rng.random() < 0.6
    lv = [((8 * y + rng.randrange(-600, 1700)) & 0xFFFF) if near else rng.randrange(65536) for _ in range(4)]
    one(dict(x=rng.randrange(2048), y=y, lv=lv, seq=rng.randrange(4), wy=rng.randrange(256), hrow=rng.choice((8, 16, 24, 32)), wx=rng.randrange(256), fx=rng.choice((0, 16)))); n += 1
print(f'weq: {n} cases; cycles (pf_water, pf_haw, pf_hcw) old/new: {sorted(cyc)}; classes x 2 seen: {dict(sorted(cls.items()))}')
print(f'weq: {bad} DIFFERENT in what the screen or the particles see; {wkd} differ only in bytes of the dummy tail\'s working (classes 0 and 3, and tail A in class 1)')
