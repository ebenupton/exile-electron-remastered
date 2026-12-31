#!/usr/bin/env python3
"""sameci.py REF NAME...: bench/same.py's comparison (the product builds' B2 and window sets, loop for loop while both play the same game) with a 95% interval: whole scenes drawn again, 2,000 times"""
import sys, os, numpy as np
A = sys.argv; sys.argv = ['same', '']; src = open(os.path.dirname(os.path.abspath(__file__)) + '/same.py').read(); __file__ = os.path.abspath(__file__).replace('sameci', 'same')
exec(src.split("for n in sys.argv[2:]")[0].replace("if __name__ != '__main__': sys.argv = ['same', '']", '')); R = A[1]; rng = np.random.default_rng(5)
w1 = lambda v: np.sort(v)[::-1][:max(1, len(v) // 100)].mean()
for n in A[2:]:
    for k, nm in (('b2-%s-log', 'B2'), ('w-%s', 'windows')):
        a, b = k % R, k % n; P = []
        if not (os.path.isdir(B + a) and os.path.isdir(B + b)): print(n, nm, 'no set'); continue
        for l in sorted((x for x in os.listdir(B + a) if x.isdigit()), key=int):
            try: (f, p), (g, q) = rd(a, l), rd(b, l)
            except Exception: continue
            m = min(len(f), len(g)); d = np.flatnonzero((p[:m] != q[:m]).any(1)); m = int(d[0]) if len(d) else m
            if m < 6: continue
            x, y = f[3:m], g[3:m]; c = (x <= 60) & (y <= 60); c[1:] &= c[:-1]; P.append((x[c], y[c]))
        lq = lambda v: np.sort(v)[:max(1, len(v) // 4)].mean(); X_ = np.concatenate([p[0] for p in P]); Y_ = np.concatenate([p[1] for p in P]); li = f'; the lightest quarter, each build\'s own {100 * (lq(Y_) / lq(X_) - 1):+.2f}% ({lq(X_):.3f} -> {lq(Y_):.3f} fields)'      # (the user's yardstick of 24 Dec: the fastest loops at most 5% slower than fin13's)
        def cost(I): x = np.concatenate([P[i][0] for i in I]); y = np.concatenate([P[i][1] for i in I]); return 100 * (y.mean() / x.mean() - 1), 100 * (w1(y) / w1(x) - 1)
        c = cost(range(len(P))); z = np.array([cost(rng.integers(0, len(P), len(P))) for _ in range(2000)]); q = np.percentile(z, [2.5, 97.5], axis=0)
        print(f'{n:9s} against {R}, {nm:7s} {len(P)} scenes, {sum(len(p[0]) for p in P)} loops: mean {c[0]:+.2f}% [{q[0][0]:+.2f}, {q[1][0]:+.2f}], worst 1% {c[1]:+.2f}% [{q[0][1]:+.2f}, {q[1][1]:+.2f}]' + (li if 'light' in os.environ else ''))
