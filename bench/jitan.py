#!/usr/bin/env python3
"""jitan.py A B [N...]: the windows' own worst 1%, 0.1% and mean over jittered twins (w-A, w-Aj2, ...; build/stage/steps/jit.sh): how far they move when nothing real has
changed, and the difference of A and B over all the twins"""
import os, sys, numpy as np
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/build/stage/bench/w-'; J = [''] + ['j' + x for x in (sys.argv[3:] or ('2', '5', '8'))]; V = {}
for t in sys.argv[1:3]:
    V[t] = []
    for j in J:
        f = np.concatenate([np.fromfile(f'{B}{t}{j}/{l}/fields.bin', '<u2').astype(float)[3:] for l in os.listdir(B + t + j) if l.isdigit()]); f = np.sort(f[f <= 60]); V[t].append((f[-(len(f) // 100):].mean(), f[-(len(f) // 1000):].mean(), f.mean(), sum(f >= 10)))
    V[t] = np.array(V[t]); print(f'{t:8s}', '; '.join(f'{n} ' + ' '.join(f'{x:.3f}' for x in V[t][:, i]) + f' (mean {V[t][:, i].mean():.3f}, spread {np.ptp(V[t][:, i]) / V[t][:, i].mean() * 100:.2f}%)' for i, n in enumerate(('1%', '0.1%', 'mean', 'loops of 10+'))))
a, b = (V[t] for t in sys.argv[1:3]); d = (b.mean(0) / a.mean(0) - 1) * 100; se = np.sqrt((a.var(0, ddof=1) + b.var(0, ddof=1)) / len(a)) / a.mean(0) * 100; print('change %:', ', '.join(f'{n} {x:+.2f} +/- {s:.2f}' for n, x, s in zip(('1%', '0.1%', 'mean', 'loops of 10+'), d, se)))
