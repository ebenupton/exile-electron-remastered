#!/usr/bin/env python3
"""cyc1.py A B [N...]: own worst 1% and 0.1% of the windows in CYCLES (fields.bin counts whole display ends, so a loop of 9.9 is 9 or 10 by its phase), for jittered twins (as jitan.py)"""
import numpy as np, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl, B
J = [''] + ['j' + x for x in (sys.argv[3:] or ('2', '5', '8'))]; U = 39936.0; V = {}; X = {}
for t in sys.argv[1:3]:
    v = []; X[t] = []
    for j in J:
        d = f'{B}w-{t}{j}/'; o = {}
        for l in os.listdir(d):
            if l.isdigit(): g = bl(f'{d}{l}/g.bin', 1)[0]; c = np.diff(g)[3:] / 8 / U; o[l] = c
        X[t].append(o); c = np.concatenate(list(o.values())); c = np.sort(c[c <= 60]); v.append([c[-(len(c) // 100):].mean(), c[-(len(c) // 1000):].mean(), c.mean(), (c >= 10).sum(), (c >= 9.5).sum(), (c >= 9).sum()])
    V[t] = np.array(v); print(f'{t:8s}', '; '.join(f'{n} ' + ' '.join(f'{x:.3f}' for x in V[t][:, i]) for i, n in enumerate(('1%', '0.1%', 'mean', '10+', '9.5+', '9+'))))
a, b = (V[t] for t in sys.argv[1:3]); d = (b.mean(0) / a.mean(0) - 1) * 100; se = np.sqrt((a.var(0, ddof=1) + b.var(0, ddof=1)) / len(a)) / a.mean(0) * 100
print('change % (in fields\' worth of cycles):', ', '.join(f'{n} {x:+.2f} +/- {s:.2f}' for n, x, s in zip(('1%', '0.1%', 'mean', '10+', '9.5+', '9+'), d, se)))
m = [{l: np.mean([o[l][:min(len(q[l]) for q in X[t])] for o in X[t]], 0) for l in X[t][0]} for t in sys.argv[1:3]]; D = []; A = []
for l in m[0]: n = min(len(m[0][l]), len(m[1][l])); A += list((m[0][l][:n] + m[1][l][:n]) / 2); D += list(m[1][l][:n] - m[0][l][:n])
A = np.array(A); D = np.array(D); k = np.argsort(np.where(A > 60, 0, A))[-len(A) // 100:]; print(f'the 1% heaviest by the two builds\' average: {D[k].mean():+.3f} fields (s.e. {D[k].std() / len(k) ** .5:.3f}) = {D[k].mean() / A[k].mean() * 100:+.2f}%')
