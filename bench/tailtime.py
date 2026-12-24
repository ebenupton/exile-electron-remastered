#!/usr/bin/env python3
"""tailtime.py SETDIR...: the real time a tail has (its start, sp_exec, to the next display end) against what the constants give it (xb: hot/dx.6502 XB_*), in 64-cycle units; from bench/tailblog.py's logs"""
import sys, os, numpy as np, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
A = collections.defaultdict(list); F = []; G = []
for S in sys.argv[1:]:
    for l in os.listdir(S):
        d = f'{S}/{l}/'
        if not os.path.exists(d + 'ta.bin'): continue
        a, i, s, e = (bl(d + n + '.bin', k) for n, k in (('ta', 1), ('ti', 1), ('ts', 2), ('te', 1))); ta, ti, ts, te = (x[0].astype(np.int64) for x in (a, i, s, e))
        if not (len(ti) and len(ts) and len(te) and len(ta)): continue
        k = np.searchsorted(ti, ta, 'right'); ok = k < len(ti); r = (ti[np.minimum(k, len(ti) - 1)] - ta) / 512
        for v, x, t in zip(a[1][ok, 0], r[ok], ta[ok]): A[int(v)].append((x, l, int(t)))
        k = np.searchsorted(ts, ta, 'right'); m = (k < len(ts)); q = np.minimum(k, len(ts) - 1); n = np.append(ta[1:], 1 << 62); m &= ts[q] < n; F += list((ts[q][m] - ta[m]) / 512)      # the first op's start
        k = np.searchsorted(ts, te, 'right'); m = (k < len(ts)); q = np.minimum(k, len(ts) - 1); nx = ti[np.minimum(np.searchsorted(ti, te, 'right'), len(ti) - 1)]; m &= ts[q] < nx; g = (ts[q][m] - te[m]) / 512; G += list(g[g < 30])
for v in sorted(A): x = np.array([y[0] for y in A[v]]); print(f'xb {v:3d}: {len(x):7d} tails; real time least {x.min():6.1f}, 0.1% {np.percentile(x, .1):6.1f}, median {np.median(x):6.1f}   (least at {min(A[v])[1]})')
for n, x in (('the tail\'s start to its first op', F), ('an op\'s end to the next op\'s start', G)): x = np.array(x); print(f'{n}: median {np.median(x):.1f}, 99% {np.percentile(x, 99):.1f}, 99.9% {np.percentile(x, 99.9):.1f}, most {x.max():.1f}')
