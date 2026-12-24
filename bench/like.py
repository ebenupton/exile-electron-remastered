#!/usr/bin/env python3
"""like.py REF NAME...: bench/likeset.sh's sets, loop for loop (the same game): fields a loop, mean, the worst 1% and 0.1%, the most; and the scenes that gained and lost most"""
import sys, os, numpy as np
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/lk-'
def rd(n, l): f = f'{B}{n}/{l}/fields.bin'; return np.fromfile(f, '<u2').astype(int)[3:] if os.path.exists(f) else None
R = sys.argv[1]; L = sorted(os.listdir(B + R), key=int); base = None
for n in sys.argv[1:]:
    a = {l: rd(n, l) for l in L}; r = {l: rd(R, l) for l in L}; ok = [l for l in L if a[l] is not None and r[l] is not None and len(a[l]) == len(r[l])]; x, y = (np.concatenate([q[l] for l in ok]) for q in (a, r)); k = (x <= 60) & (y <= 60); x, y = x[k], y[k]; s = np.sort(x)[::-1]
    f = (x.mean(), s[:len(s) // 100].mean(), s[:len(s) // 1000].mean(), s[0]); r0 = np.sort(y)[::-1]; base = (y.mean(), r0[:len(r0) // 100].mean()); d = sorted((a[l][a[l] <= 60].mean() - r[l][r[l] <= 60].mean(), l) for l in ok)
    print(f'{n:8s} {len(ok)} scenes, {len(x)} loops: mean {f[0]:.3f} ({100 * (f[0] / base[0] - 1):+.2f}%), worst 1% {f[1]:.2f} ({100 * (f[1] / base[1] - 1):+.1f}%), 0.1% {f[2]:.2f}, most {f[3]}; gained most', [(l, round(float(v), 2)) for v, l in d[:3]], 'lost most', [(l, round(float(v), 2)) for v, l in d[-3:]])
