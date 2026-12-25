#!/usr/bin/env python3
"""jankpair.py KIND REF NAME...: his going back a second (px across, lines down) by kind of motion, NAME against REF, with the measure's noise: the scenes both have are drawn again at random 2000 times (whole scenes, the
same draw for both), and the difference's middle 95% is given.  The emulator repeats itself exactly: the noise is only which scenes were taken.  '*' = the whole range on one side of 0.  KIND mo (scripted) or jk (recorded)"""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import jank as K, collections
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/'
def per(S):
    r = {}
    for l in sorted(os.listdir(S)):
        d = K.one(f'{S}/{l}') if os.path.isdir(f'{S}/{l}') else None
        if d is None: continue
        a = np.zeros((9, 3)); k, ok = d['k'], d['ok']; a[:8, 2] = [((k == z) & ok).sum() / 50 for z in range(8)]
        for ax in (0, 1):
            N, X, Z = collections.Counter(), collections.Counter(), collections.defaultdict(list); K.back(d['s'], ok, d['gap'], k, ax, N, X, Z); a[:8, ax] = [X[z] for z in range(8)]
        a[8] = a[:8].sum(0); r[l] = a
    return r
kd, ref, N = sys.argv[1], sys.argv[2], sys.argv[3:]; A = per(B + f'{kd}-{ref}'); R = np.random.default_rng(1)
for n in N:
    C = per(B + f'{kd}-{n}'); L = sorted(set(A) & set(C)); x, y = np.array([A[l] for l in L]), np.array([C[l] for l in L]); W = R.multinomial(len(L), np.ones(len(L)) / len(L), 2000); print(f'== {kd}: {ref} -> {n}, {len(L)} scenes')
    f = lambda v, w, z, ax: (w @ v[:, z, ax]) / np.maximum(w @ v[:, z, 2], 1e-9)
    for z in range(9):
        for ax in (0, 1):
            if (z in (0, 1) and ax == 1) or (z in (2, 3) and ax == 0): continue
            o = np.ones((1, len(L))); a, b = f(x, o, z, ax)[0], f(y, o, z, ax)[0]; d = f(y, W, z, ax) - f(x, W, z, ax); lo, hi = np.percentile(d, [2.5, 97.5]); print(f"  {(K.K + ('ALL',))[z]:12s}{('across', 'down')[ax]:7s}{a:6.1f} -> {b:5.1f}  {b - a:+5.1f}  [{lo:+5.1f}, {hi:+5.1f}] {'WORSE *' if lo > 0 else 'better *' if hi < 0 else ''}")
