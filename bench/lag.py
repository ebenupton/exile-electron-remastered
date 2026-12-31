#!/usr/bin/env python3
"""lag.py SETDIR...: the scroll: how far the window is behind its target at each display end (byte columns, lines), and how often it stands still while behind (bench/lagset.sh)"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
for S in sys.argv[1:]:
    X = []; Y = []; st = []; run = []; F = 0; mv = 0; T = []
    for l in sorted(os.listdir(S)):
        r = bl(f'{S}/{l}/la.bin', 8)
        if r is None or len(r[0]) < 3: continue
        v = r[1].astype(int); w = v[:, 0::2] + 256 * v[:, 1::2]; dx = (w[:, 2] - w[:, 0] + 1024) % 2048 - 1024; dy = (w[:, 3] - w[:, 1] + 4096) % 8192 - 4096; ok = (abs(dx) < 60) & (abs(dy) < 120)
        m = np.any(np.diff(w[:, :2], axis=0) != 0, axis=1); b = ((dx != 0) | (dy != 0))[:-1] & ok[:-1]; still = b & ~m; X += list(abs(dx[ok])); Y += list(abs(dy[ok])); st.append(still.sum()); mv += m.sum(); F += len(w); T.append((l, int(still.sum())))
        k = 0
        for s in still: k = k + 1 if s else 0; run.append(k)
    X, Y = np.array(X), np.array(Y); run = np.array(run); p = lambda a: ' '.join('%d:%.2f%%' % (k, 100 * (a >= k).mean()) for k in (1, 2, 4, 6, 8, 12, 16))
    print(f'{os.path.basename(S)}: {F} fields, {mv} with a move; columns behind: mean {X.mean():.3f}, most {X.max()}, at least {p(X)}\n   lines behind: mean {Y.mean():.3f}, most {Y.max()}, at least {p(Y)}\n   still while behind: {sum(st)} fields ({100 * sum(st) / F:.3f}%), longest {run.max()}, runs of 2 or more {int((run == 2).sum())}, of 3 {int((run == 3).sum())}')
