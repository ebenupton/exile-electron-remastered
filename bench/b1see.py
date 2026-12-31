#!/usr/bin/env python3
"""b1see.py NAME LOOP [BEFORE AFTER]: the events of the whole recording (fb1-NAME: bench/flb1.sh) about a loop of b1-NAME's numbering, in fields from its start: LOOP; w the game waits for an op (whose), v it goes on; s an op begun (slot, display ends so far, the tail's units left), e ended; m an op passed over for want of time (units left, slot, its cost, the queue's room)"""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
F = 319500.; n, P = sys.argv[1], int(sys.argv[2]); A, B = (int(x) for x in (sys.argv[3:5] or (2, 1))); d = os.path.dirname(os.path.abspath(__file__)) + f'/../build/stage/bench/fb1-{n}/1/'
a = np.fromfile(d + 'fields.bin', '<u2').astype(int); g = bl(d + 'g.bin', 1)[0].astype(np.int64); w = np.minimum(np.round(np.diff(g) / F), 20); b = np.minimum(a[P - 40:P + 40], 20)
s = min(range(0, len(g) - len(a) + 2), key=lambda s: np.abs(w[P - 40 + s:P + 40 + s] - b).sum()); L = P + s; print(n, 'offset', s, 'mismatch', int(np.abs(w[P - 40 + s:P + 40 + s] - b).sum()), 'fields', a[P - A:P + B + 1].tolist())
ev = [(int(g[q]), 'LOOP', '') for q in range(L - A, L + B + 1)]
for k, wd in (('s', 3), ('e', 2), ('m', 5), ('i', 1), ('w', 1), ('v', 1), ('t', 3), ('k', 1)):
    r = bl(d + k + '.bin', wd)
    if r is None: continue
    T = r[0].astype(np.int64); i, j = np.searchsorted(T, (g[L - A], g[L + B])); ev += [(int(T[q]), k, r[1][q].tolist()) for q in range(i, j)]
for t, k, v in sorted(ev, key=lambda x: (x[0], x[1])): print(f'  {(t - int(g[L])) / F:6.2f} {k} {v}')
