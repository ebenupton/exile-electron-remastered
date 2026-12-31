#!/usr/bin/env python3
"""partone.py SCENE A B...: bench/partone.sh's runs of a scene: steps and makings a field and a loop, the mean over the seeds, its standard error; each build against the first"""
import sys, os, numpy as np
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/part1-'; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
L, NS = sys.argv[1], sys.argv[2:]; V = {}
for n in NS:
    r = []
    for s in sorted(os.listdir(f'{B}{n}-{L}'), key=int):
        p, m, g = (bl(f'{B}{n}-{L}/{s}/{k}.bin', 1) for k in ('pt', 'pm', 'g')); F = (int(g[0][-1]) - int(g[0][0])) / 319500; l = len(g[0]) - 1; r.append((len(p[0]) / F, len(m[0]) / F, len(p[0]) / l, len(m[0]) / l, F, l))
    V[n] = np.array(r)
for k, nm in enumerate(('steps a field', 'made a field', 'steps a loop', 'made a loop', 'fields', 'loops')):
    a = V[NS[0]][:, k]; print(f'{nm:14s}', '   '.join(f'{n} {v[:, k].mean():.3f} +- {v[:, k].std() / len(v) ** .5:.3f}' + ('' if n == NS[0] else f' ({100 * (v[:, k].mean() / a.mean() - 1):+.1f}% +- {100 * np.hypot(v[:, k].std(), a.std()) / len(v) ** .5 / a.mean():.1f})') for n, v in V.items()))
