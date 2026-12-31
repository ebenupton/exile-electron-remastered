#!/usr/bin/env python3
"""partseeds.py NAME...: bench/partseeds.sh's runs: in gate/pfid's two scenes and over the 5,200 loops, for each build the mean over its seeds and (their spread): steps and makings a loop and a field, alive at a loop's start, steps a live particle a loop, dropped requests"""
import sys, os, numpy as np
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/'; sys.path.insert(0, B + '../../../bench'); from flick import bl
for nm, lo, hi in (('thrust, loops 0-400', 3, 400), ('wind, loops 4800-5100', 4800, 5100), ('all 5,200 loops', 3, 5190)):
    print(nm)
    for N in sys.argv[1:]:
        V = []
        for s in range(20):
            d = f'{B}ps-{N}-{s}/1/'
            if not os.path.exists(d + 'ok'): continue
            p, m, g = bl(d + 'pt.bin', 1), bl(d + 'pm.bin', 1), bl(d + 'g.bin', 5)
            if g is None or len(g[0]) < hi: continue
            G = g[0].astype(np.int64); a, b = G[lo], G[hi]; F = (b - a) / 319500; L = hi - lo; st = ((p[0].astype(np.int64) >= a) & (p[0].astype(np.int64) < b)).sum(); mk = ((m[0].astype(np.int64) >= a) & (m[0].astype(np.int64) < b)).sum()
            al = ((g[1][lo:hi, 0].astype(int) + 1) & 255); dr = g[1][:, 1].astype(int) + 256 * g[1][:, 2].astype(int); pend = ((g[1][lo:hi, 3].astype(int) - g[1][lo:hi, 4].astype(int)) & 127) // 16
            V.append((F / L, st / L, st / F, mk / L, mk / F, al.mean(), st / max(1, al.sum()), dr[hi] - dr[lo], pend.mean()))
        V = np.array(V, float)
        if len(V): print(f'  {N:6s} {len(V)} seeds: ' + ' | '.join('%s %.2f (%.2f)' % (n, x, y) for n, x, y in zip(('fields a loop', 'steps a loop', 'steps a field', 'made a loop', 'made a field', 'alive', 'steps a live one a loop', 'dropped', 'waiting'), V.mean(0), V.std(0))))
