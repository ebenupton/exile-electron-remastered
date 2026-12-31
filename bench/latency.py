#!/usr/bin/env python3
"""latency.py NAME...: keys to picture, for the man (windows, w-NAME's logs): from the loop's start (gfx_sync, a little before the keys are read) to the display that first shows his op, and the
mean age of a key press when it is read (half the loop before), in fields; by the loop's length without the minimum (light: under two fields).  bench/mkblog.py's g, s, e, t logs."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl, B
U = 39936 * 8.0
for t in sys.argv[1:]:
    R = []; d = B + 'w-' + t
    for l in os.listdir(d):
        if not l.isdigit(): continue
        g = bl(f'{d}/{l}/g.bin', 1)[0]; s, e = bl(f'{d}/{l}/s.bin', 3), bl(f'{d}/{l}/e.bin', 2); p = bl(f'{d}/{l}/p.bin', 17); m = min(len(s[0]), len(e[0])); k = s[1][:m, 0] == 0; E = e[0][:m][k]
        P = p[0][p[1][:, 0] == 0]                                     # his publishes
        for a in P:
            i = np.searchsorted(g, a) - 1; j = np.searchsorted(E, a)
            if i < 3 or i + 1 >= len(g) or j >= len(E): continue
            R.append(((g[i + 1] - g[i]) / U, (g[i] - g[i - 1]) / U, (E[j] - g[i]) / U))
    R = np.array(R); R = R[(R[:, 0] < 60) & (R[:, 1] < 60)]
    for nm, k in (('loops under 2.2 fields', R[:, 1] < 2.2), ('all loops', R[:, 1] < 60)): print(f"{t:8s} {nm:24s} {k.sum():6d} of the man's updates: loop {R[k, 1].mean():.2f} fields; key press to read {R[k, 1].mean() / 2:.2f}, read to drawn {R[k, 2].mean():.2f}, to the next display + 0.5: {R[k, 1].mean() / 2 + R[k, 2].mean() + .5:.2f} fields = {20 * (R[k, 1].mean() / 2 + R[k, 2].mean() + .5):.0f} ms")
