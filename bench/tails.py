#!/usr/bin/env python3
"""tails.py SETDIR: each kind of tail (its nominal time, the budget it begins with: hot/sp.6502 XB_*, common/ipc.6502 XB_NT) against the clock, from a BT=1 set: what it really has at its start,
and at its first op after the scroll job.  The display ends come every 312 and 313 lines in turn; the tails with nothing before them are the measure (they begin at one place)."""
import sys, os, numpy as np, collections
exec(open(os.path.dirname(os.path.abspath(__file__)) + '/budget.py').read().split("T = []")[0].replace("D = sys.argv[1]", "D = ''"))
D = sys.argv[1]; F2 = 640000; A = collections.defaultdict(list); Q = collections.defaultdict(list)
for l in (x for x in os.listdir(D) if x.isdigit()):
    ta, tc = bl(f'{D}/{l}/ta.bin', 2), bl(f'{D}/{l}/tc.bin', 3); top = ta[1][:, 0].max(); ph = ta[0] % F2; nt = np.sort(ph[ta[1][:, 0] == top] % 320000)
    if len(nt) < 8: continue
    p0 = np.median(nt)
    for a in range(len(ta[0])):
        d = ((ph[a] % 320000 - p0 + 160000) % 320000 - 160000) / 512; k = int(ta[1][a][0]); A[k].append(top - d); j = np.searchsorted(tc[0], ta[0][a])
        if j < len(tc[0]) and tc[0][j] - ta[0][a] < 160000 and tc[1][j][1] == ta[1][a][1]: Q[k].append((top - d - (tc[0][j] - ta[0][a]) / 512, int(tc[1][j][0])))
print('its nominal time, how many: what the clock gives it at its start (1, 10, 50, 90, 99%) | at its first op, clock less budget (the same)')
for k in sorted(A, key=lambda k: -len(A[k]))[:8]:
    z = np.array(Q[k]); print(f'  {k:4d} x{len(A[k]):6d}:', np.percentile(A[k], [1, 10, 50, 90, 99]).round(0), '|', np.percentile(z[:, 0] - z[:, 1], [1, 10, 50, 90, 99]).round(0) if len(z) else '')
