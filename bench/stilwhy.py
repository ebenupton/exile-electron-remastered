#!/usr/bin/env python3
"""stilwhy.py SET: why the window stood still while behind, over bench/stilblog.py's logs: a still field is the field after display end i; what decided it is the tail before (or that there was none: the drawing of the tail before that ran past a display end)"""
import sys, os, numpy as np, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
C = collections.Counter(); E = collections.defaultdict(list)
for l in sorted(os.listdir(sys.argv[1])):
    if l == 'tree': continue
    d = f'{sys.argv[1]}/{l}/'; r = bl(d + 'la.bin', 8); n = bl(d + 'n.bin', 10)
    if r is None or n is None: continue
    T = r[0].astype(np.int64); w = r[1].astype(int); w = w[:, 0::2] + 256 * w[:, 1::2]; dx = (w[:, 2] - w[:, 0] + 1024) % 2048 - 1024; dy = (w[:, 3] - w[:, 1] + 4096) % 8192 - 4096; ok = (abs(dx) < 60) & (abs(dy) < 120); b = ((abs(dx) + abs(dy)) > 0)[:-1] & ok[:-1] & ~np.any(np.diff(w[:, :2], axis=0) != 0, axis=1); t = n[0].astype(np.int64)
    for i in np.nonzero(b)[0]:
        if i < 2: continue
        k = np.searchsorted(t, T[i]) - 1; v = n[1][k].tolist() if k >= 0 else None      # the last tail that looked at an op before this display end
        if v is None: why = 'none'
        elif t[k] < T[i - 1]: why = 'no tail with work before it' if v[0] else 'the tail before ran over (its time left 0: step %x, own %x)' % (v[4], v[6])
        else: why = 'asked %x, wait %x, step %x, due %x, own %x, wanted %x' % (v[1], v[2], v[4], v[5], v[6], v[7])
        C[why] += 1; E[why].append((l, int(i), int(dx[i]), int(dy[i]), v[0] if v else None))
print(sum(C.values()), 'still fields')
for k, c in C.most_common(30): print(f'{c:4d} {k}   e.g. {E[k][:3]}')
