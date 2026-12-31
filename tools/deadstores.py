#!/usr/bin/env python3
"""deadstores.py BUILD_E SAMPLES dead.txt...: stores whose byte is (nearly) always overwritten before it is read, from the taint emulator's
`dead` output (gate/taint/mktaint.sh) summed over runs, ranked by the store cycles a loop they cost: a list of places to look at, for more
of the dead-scratch class (docs/history/audits/dead-scratch.md).  A dead store proves nothing alone: what led to it may be live."""
import re, sys, collections
B, N = sys.argv[1], int(sys.argv[2])
S = sorted((int(m[2]), m[1]) for m in re.finditer(r"'(\w+)':(\d+)L?", open(B + '/symbols.txt').read()))
import bisect; K = [a for a, _ in S]
rom = open(B + '/GAME.rom', 'rb').read()
W = collections.Counter(); D = collections.Counter()
for f in sys.argv[3:]:
    for l in open(f):
        sl, pc, w, d = l.split(); k = (int(sl), int(pc, 16)); W[k] += int(w); D[k] += int(d)
CY = {0x85: 3, 0x95: 4, 0x81: 6, 0x91: 6, 0x8D: 4, 0x9D: 5, 0x99: 5, 0x86: 3, 0x96: 4, 0x8E: 4, 0x84: 3, 0x94: 4, 0x8C: 4, 0xE6: 5, 0xC6: 5, 0x26: 5, 0x66: 5, 0x46: 5, 0x06: 5}
rows = []
for (sl, pc), w in W.items():
    d = D[(sl, pc)]
    if sl not in (4, -1) or d < 0.98 * w or w < 0.02 * N: continue
    if sl == 4: o = rom[pc - 0x8000:pc - 0x7FFD]; ops = o.hex(' '); c = CY.get(o[0], 5)
    else: ops = 'main'; c = 7
    i = bisect.bisect_right(K, pc) - 1; rows.append((w * c / N, w / N, d / w, pc, ops, f"{S[i][1]}+{pc - S[i][0]}"))
rows.sort(reverse=True); print(f"{len(rows)} stores dead at least 98% of the time; {sum(r[0] for r in rows):.0f} store cycles a loop")
for c, n, q, pc, ops, l in rows[:90]: print(f"{c:7.1f} cyc/loop  {n:6.2f} a loop  {100 * q:5.1f}% dead  &{pc:04X}  {ops:9s} {l}")
