#!/usr/bin/env python3
"""waits.py NAME...: on the 108 windows: how long the game waited for ops (sd_wt: w to v), by whose; what the waited-for op's cost was and what the tails it was passed over in had (m: xr_hd)"""
import sys, os, numpy as np, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import flick; from flick import bl, B
U = 39936
for t in sys.argv[1:]:
    W = collections.Counter(); N = collections.Counter(); tot = 0; P = collections.Counter(); L = []
    for l in os.listdir(f'{B}w-{t}'):
        if not l.isdigit(): continue
        d = f'{B}w-{t}/{l}/'; w, v, m = bl(d + 'w.bin', 1), bl(d + 'v.bin', 1), bl(d + 'm.bin', 5); k = min(len(w[0]), len(v[0])); a, b = w[0][:k].astype(np.int64), v[0][:k].astype(np.int64); g = bl(d + 'g.bin', 1)[0].astype(np.int64); tot += len(g); mt = m[0].astype(np.int64)
        for s, x, y in zip(w[1][:k, 0], a, b):
            q = 'man' if s == 0 else 'others'; W[q] += (y - x) / 8 / U; N[q] += 1; i, j = np.searchsorted(mt, [x, y])
            for z in range(i, j): P[int(m[1][z, 0])] += 1
            if (y - x) / 8 / U > 2.5: L.append((round((y - x) / 8 / U, 1), l, int(np.searchsorted(g, x)), int(s), [int(m[1][z, 0]) for z in range(i, j)]))
    print(t, 'loops', tot, {k: (N[k], '%.4f fields a loop' % (W[k] / tot), 'mean %.2f' % (W[k] / N[k])) for k in W}); print('  time left when passed over: ', P.most_common(12)); L.sort(reverse=True); print('  longest:', len(L), L[:14])
