#!/usr/bin/env python3
"""worst.py A B [C...] [-n 16]: the windows' worst loops (own worst 0.1%, as the tables count it: fields, loops of 60 or fewer, the first three left out), of A and of the last build named, and the SAME loops in
every build: fields (each jittered twin) and cycles (mean of the twins, in fields of 40,000).  A loop whose cycles are the same and whose fields are not has only crossed a display end."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl, B
a = sys.argv[1:]; N = 16
if '-n' in a: i = a.index('-n'); N = int(a[i + 1]); del a[i:i + 2]
def load(n):
    o = {}
    for l in os.listdir(B + 'w-' + n):
        if not l.isdigit(): continue
        d = f'{B}w-{n}/{l}'; g = bl(d + '/g.bin', 1)[0]; f = np.fromfile(d + '/fields.bin', '<u2').astype(int); c = np.diff(g) / 320000
        k = min(len(c), len(f) - 4); s = min(range(-3, 4), key=lambda s: np.abs(np.clip(c[4:k - 4], 0, 20) - np.clip(f[4 + s:k - 4 + s], 0, 20)).sum())      # (the two logs' loops against each other)
        for i in range(3, len(f)):
            if f[i] <= 60: o[(int(l), i)] = (f[i], c[i - s] if 0 <= i - s < len(c) else np.nan)
    return o
D = {n: [load(n + j) for j in ('', 'j2', 'j5', 'j8') if os.path.isdir(B + 'w-' + n + j)] for n in a}
F = lambda n, k: [t[k][0] for t in D[n] if k in t]; C = lambda n, k: np.nanmean([t[k][1] for t in D[n] if k in t]) if F(n, k) else np.nan
W = lambda n: sorted(D[n][0], key=lambda k: (-D[n][0][k][0], k))[:N]
for n in (a[0], a[-1]):
    print(f"\\nthe {N} worst of {n}: scene:loop | " + ' | '.join(f'{x:>16s}' for x in a))
    for k in W(n): print(f'  {k[0]:6d}:{k[1]:<4d}      | ' + ' | '.join(f"{','.join(map(str, F(x, k))):>10s} {C(x, k):5.2f}" for x in a))
    print('  mean               | ' + ' | '.join(f"{np.mean([np.mean(F(x, k)) for k in W(n) if F(x, k)]):10.2f} {np.nanmean([C(x, k) for k in W(n)]):5.2f}" for x in a))
print('\\nown worst 0.1%, each twin, fields; and by cycles (the same loops, those of 60 fields or fewer and within 1.6 of their field count):')
for n in a:
    v = [np.mean(sorted((x[0] for x in t.values()), reverse=True)[:N]) for t in D[n]]; w = [np.mean(sorted((x[1] for x in t.values() if abs(x[1] - x[0]) < 1.6), reverse=True)[:N]) for t in D[n]]
    print(f"  {n:8s} fields {' '.join(f'{x:.3f}' for x in v)} (mean {np.mean(v):.3f}) | cycles {' '.join(f'{x:.3f}' for x in w)} (mean {np.mean(w):.3f})")
