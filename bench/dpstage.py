#!/usr/bin/env python3
"""dpstage.py DIR...: bench/dpcost.py's logs: the stages in 2 MHz cycles, redraws and true drawings"""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
R = []; TR = []; W = [0, 0, 0.]; miss = []
for d in sys.argv[1:]:
    L = {n: bl(f'{d}/{n}.bin', b) for n, b in (('sh', 1), ('a', 1), ('b', 1), ('c', 3), ('d', 1), ('e', 1), ('f', 1), ('x', 1), ('q', 1))}
    t = {n: v[0].astype(np.int64) / 8 for n, v in L.items()}; nx = lambda n, x: (lambda i: t[n][i] if i < len(t[n]) else np.nan)(np.searchsorted(t[n], x, 'left')); pv = lambda n, x: (lambda i: t[n][i] if i >= 0 else np.nan)(np.searchsorted(t[n], x, 'right') - 1)
    for i, x in enumerate(t['c']):
        k, f, b = L['c'][1][i]
        if k: continue
        o = nx('d', x); p = nx('e', x); z = nx('f', x); y = nx('q', x); a = pv('a', x); g = pv('b', x); s = nx('sh', x) - x
        if f: R.append((g - a, x - g, o - x, p - o, z - p, y - z, f and L['c'][1][i][2] * 64))
        else: TR.append((o - x, p - o, z - p))
    qa = t['a']; qb = t['b']
n = ('decide', 'record, bound, way to it', 'off', 'on', 'bookkeeping', 'after (look again)', 'bound'); A = np.array(R); T = np.array(TR)
print(len(R), 'redraws, cycles (mean, median, most):'); [print(f'  {n[i]:26s}{np.nanmean(A[:, i]):8.0f}{np.nanmedian(A[:, i]):8.0f}{np.nanmax(A[:, i]):8.0f}') for i in range(7)]; print('  whole', round(np.nanmean(A[:, :6].sum(1)))); print(len(TR), 'true drawings: off', round(np.nanmean(T[:, 0])), 'on', round(np.nanmean(T[:, 1])), 'bookkeeping', round(np.nanmean(T[:, 2])))
