#!/usr/bin/env python3
"""wobpair.py REF NAME: the man's own wobble on the screen ACROSS in slow scrolls across (0.15 to 0.3 columns a field, bench/even.py's class), on the same loops of the same game (lk-REF, lk-NAME): reversals of his place on the screen (bench/judder.py rev: one way and then the other within two loops) a second of scroll,
their mean size (pixels of 160), the pixels gone back a second, and the root mean square of his moves on the screen less their smooth part.  On REF's stretches, on NAME's, and on both together"""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import judder as J, even as E
A, N = sys.argv[1:3]; B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/lk-'; LO, HI = (float(x) for x in (sys.argv[3:5] or (.15, .3))); P = {A: [], N: []}
def one(r, l0, l1):
    a, b = np.searchsorted(r['lp'], l0), np.searchsorted(r['lp'], l1, 'right')
    if b - a < 30: return None
    s, ok = r['sx'][a:b].astype(float), r['ok'][a:b]; fl = np.r_[r['fl'], 3]; L = np.clip(r['lp'][a:b], 0, len(fl) - 1); gap = np.maximum(2, np.round(fl[np.maximum(L - 1, 0)] + fl[L])); R = J.rev(r['sx'][a:b], ok, gap)
    if ok.mean() < .9 or (np.abs(np.diff(s)) > 12).any(): return None
    d = np.diff(s); return b - a, len(R), sum(q[1] for q in R), float(((s - E.bell(s, 6.)) ** 2).sum())
for l in sorted(os.listdir(B + A)):
    x, y = J.load(B + A + '/' + l), J.load(B + N + '/' + l)
    if x is None or y is None: continue
    for who, r in ((A, x), (N, y)):
        W = np.unwrap(r['W'][:, 0].astype(float), period=2048); T = np.unwrap(r['TX'][np.clip(r['lp'], 0, len(r['TX']) - 1)].astype(float), period=2048) if False else W; j = np.abs(np.diff(W)) > 8; cut = np.r_[0, np.flatnonzero(j) + 1, len(W)]
        for a, b in zip(cut, cut[1:]):
            if b - a < 45: continue
            v = np.diff(E.bell(W[a:b])); s = np.where(np.abs(v) >= LO, np.sign(v), 0); e = np.r_[0, np.flatnonzero(np.diff(s)) + 1, len(s)]
            for p, q in zip(e, e[1:]):
                if s[p] and q - p >= 30 and LO <= abs(v[p:q].mean()) < HI:
                    f = [one(z, r['lp'][a + p], r['lp'][a + q]) for z in (x, y)]
                    if all(f): P[who].append(f)
for k, F in list(P.items()) + [('both', P[A] + P[N])]:
    t = [[sum(f[i][m] for f in F) for m in range(4)] for i in (0, 1)]
    if F: print(f"{k}'s {len(F)} stretches:" if k != 'both' else f'both, {len(F)} stretches:', '; '.join(f'{n}: {n_ / 50:.0f} s, {r / n_ * 50:.2f} reversals a second of {z / max(r, 1):.2f} pixels, {z / n_ * 50:.2f} pixels back a second, wander {(q / n_) ** .5:.2f}' for n, (n_, r, z, q) in zip((A, N), t)))
