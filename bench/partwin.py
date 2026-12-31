#!/usr/bin/env python3
"""partwin.py A,A.. B,B..: bench/partset.sh's sets, several seeds a build: scene by scene, B's mean against A's: steps and makings a field and a loop, and which scenes differ by more than the seeds do (twice the two spreads together)"""
import sys, os, numpy as np
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/part-'; sys.path.insert(0, B + '../../../../bench'); from flick import bl
def f(n, l):
    p, m, g = (bl(f'{B}{n}/{l}/{k}.bin', 1) for k in ('pt', 'pm', 'g'))
    if p is None or m is None or g is None or len(g[0]) < 5: return None
    F = (int(g[0][-1]) - int(g[0][0])) / 319500; L = len(g[0]) - 1; return len(p[0]) / F, len(m[0]) / F, len(p[0]) / L, len(m[0]) / L
S = [a.split(',') for a in sys.argv[1:3]]; R = {}
for l in sorted(os.listdir(B + S[1][0])):
    v = [[f(n, l) for n in s] for s in S]
    if all(all(x) for x in v): R[l] = [np.array(x) for x in v]
print(len(R), 'scenes; seeds', len(S[0]), 'and', len(S[1]))
for k, nm, least in ((0, 'steps a field', .3), (1, 'made a field', .1), (2, 'steps a loop', 1), (3, 'made a loop', .3)):
    d = []
    for l, (a, b) in R.items():
        x, y = a[:, k].mean(), b[:, k].mean(); sp = 2 * (a[:, k].std() + b[:, k].std())
        if x >= least: d.append((100 * (y / x - 1), l, x, y, y - x < -sp - 1e-9))
    d.sort(); t = [sum(q[z] for q in d) for z in (2, 3)]
    print(f"{nm:14s} {len(d)} scenes: all together {100 * (t[1] / t[0] - 1):+.1f}%; lower by more than the seeds differ: {sum(q[4] for q in d)}, of them by over 2%: {sum(q[4] and q[0] < -2 for q in d)}; the least", [(f'{q[0]:+.1f}%', q[1], round(q[2], 2), round(q[3], 2)) for q in d[:6]])
