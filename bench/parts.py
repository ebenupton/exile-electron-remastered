#!/usr/bin/env python3
"""parts.py SETA SETB: the particles over the windows (bench/partblog.py's logs): steps and makings a loop, by window, B against A"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
R = []
for l in sorted(os.listdir(sys.argv[1]), key=lambda x: x.zfill(9)):
    v = []
    for S in sys.argv[1:3]:
        d = f'{S}/{l}/'; x = [bl(d + n + '.bin', 1) for n in ('pt', 'pm', 'g')]
        if any(q is None for q in x) or len(x[2][0]) < 5: break
        v += [len(x[0][0]), len(x[1][0]), len(x[2][0])]
    if len(v) == 6: R.append((l, *v))
A = np.array([r[1:] for r in R], float); t = A.sum(0); print(f'steps a loop {t[0] / t[2]:.3f} -> {t[3] / t[5]:.3f}; made a loop {t[1] / t[2]:.3f} -> {t[4] / t[5]:.3f}; {len(R)} windows')
D = sorted((100 * ((r[4] / r[6]) / (r[1] / r[3]) - 1), r[0], round(r[1] / r[3], 2), round(r[4] / r[6], 2)) for r in R if r[1] > 200); print('fewest against A (%, window, steps a loop A, B):', [(round(a, 1), b, c, d) for a, b, c, d in D[:14]]); print('windows with fewer by 2% or more:', sum(d[0] < -2 for d in D), 'of', len(D))
