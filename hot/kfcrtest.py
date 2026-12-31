#!/usr/bin/env python3
"""kfcrtest.py: spr/pa.6502's two chains, kf_cc and kf_cr (a kept pixel forgotten when its column or row leaves the window), run on the built bank (hot/bus6502.py): every one of the 32 particles alone at the key asked for, all, and none: only the matching ones'
marks (kp_c + 2) are cleared, nothing else is written.  (gate/paths.py asks for a check of a routine that only the product's runs reach whole: which particle's copy runs is chance; 2026-12-26)"""
import sys, random; sys.argv = ['x']
from rqtest import *
rng = random.Random(1); m = Mem(rng); b = m.b[7]; bad = n = 0; C0 = Y['kp_c'] - 0x8000
for r, off in ((Y['kf_cc'], 3), (Y['kf_cr'], 4)):
    for key in (0, 1, 71, 128, 255):
        for want in [{k} for k in range(32)] + [set(range(32)), set(), {0, 31}, {7, 8}]:
            for i in range(256): b[C0 + i] = rng.randrange(1, 256)
            for k in range(32): b[C0 + off + 8 * k] = key if k in want else (key + rng.randrange(1, 256)) & 255
            was = bytes(b); ram = bytes(m.ram); m.cur = 7; c = C(m); c.x = key; c.y = 0; c.s = 0xF0; m.ram[0x1F1] = 0xEF; m.ram[0x1F2] = 0xBF; c.pc = r; keep = bytes(m.ram); t = 0
            while c.pc != 0xBFF0 and t < 2000: c.step(); t += 1
            ex = bytearray(was)
            for k in want: ex[C0 + 2 + 8 * k] = 0
            n += 1; bad += bytes(b) != bytes(ex) or bytes(m.ram) != keep or t >= 2000
print(f'kfcrtest: {n} runs, {bad} wrong'); sys.exit(bad > 0)
