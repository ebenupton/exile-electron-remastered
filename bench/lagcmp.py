#!/usr/bin/env python3
"""lagcmp.py SETA SETB [N]: the scroll's lag by scene (bench/lagset.sh, lagsome.sh): the scenes whose summed lines (and columns) behind grew most; the totals over the scenes both have"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
def f(S, l):
    r = bl(f'{S}/{l}/la.bin', 8)
    if r is None or len(r[0]) < 3: return None
    w = r[1].astype(int); w = w[:, 0::2] + 256 * w[:, 1::2]; dx = abs((w[:, 2] - w[:, 0] + 1024) % 2048 - 1024); dy = abs((w[:, 3] - w[:, 1] + 4096) % 8192 - 4096); ok = (dx < 60) & (dy < 120); m = np.any(np.diff(w[:, :2], axis=0) != 0, axis=1)
    b = (((dx + dy) > 0)[:-1] & ok[:-1] & ~m); return int(dy[ok].sum()), int(dx[ok].sum()), int(ok.sum()), int(b.sum()), int(dy[ok].max(initial=0)), int((dy[ok] >= 16).sum())
A, B = sys.argv[1:3]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 14; R = []
for l in sorted(set(os.listdir(A)) & set(os.listdir(B))):
    a, b = f(A, l), f(B, l)
    if a and b: R.append((b[0] - a[0], l, a, b))
t = [np.array([r[k] for r in R]).sum(0) for k in (2, 3)]
for n, x in ((A, t[0]), (B, t[1])): print(f'{os.path.basename(n):14s} {len(R)} scenes, {x[2]} fields: lines behind {x[0] / x[2]:.3f} a field, columns {x[1] / x[2]:.3f}, still while behind {x[3]}, 16 lines or more {100 * x[5] / x[2]:.2f}%')
R.sort(reverse=True)
for d, l, a, b in R[:N]: print(f'  {l:12s} lines summed {a[0]:6d} -> {b[0]:6d} over {a[2]:5d} -> {b[2]:5d} fields; most {a[4]:3d} -> {b[4]:3d}; still {a[3]} -> {b[3]}')
