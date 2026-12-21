#!/usr/bin/env python3
"""align.py E PROF (plan section 83): check a profile belongs to the build E before remap.py or repick3.py use it.
 share of a pcprof's bank/cold executions that fall on instruction starts of E's code (decoded from each label)."""
import sys, re, numpy as np
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from op6502 import T, LEN
E, PR = sys.argv[1:3]
sym = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(E + '/symbols.txt').read())}
rom = open(E + '/GAME.rom', 'rb').read(); low = open(E + '/LOW.bin', 'rb').read(); LB = sym['low_start']
def byte(a): return rom[a - 0x8000] if a >= 0x8000 else (low[a - LB] if 0 <= a - LB < len(low) else 0)
P = np.fromfile(PR, dtype=np.uint64).reshape(16, 65536, 2); C = P[:, :, 1].sum(0); C[0x8000:] = P[int(__import__('os').environ.get('SLOT', '4')), 0x8000:, 1]   # (the bank: the game bank's slot only)
ok = bad = 0
for lo, hi in ((0x8000, sym['game_end'] if 'game_end' in sym else 0xC000), (sym['cold_start'], sym['cold_x_end'])):
    starts = set()
    L = sorted(set(v for v in sym.values() if lo <= v < hi)) + [hi]
    for i, a0 in enumerate(L[:-1]):
        a = a0
        while a < L[i + 1]:
            op = byte(a)
            if op not in T: break
            starts.add(a); a += LEN[T[op][1]]
    for a in np.nonzero(C[lo:hi])[0] + lo:
        if a in starts: ok += int(C[a])
        else: bad += int(C[a])
print(f"align {PR} on {E}: {100 * ok / max(1, ok + bad):.2f}% of executions on instruction starts")
