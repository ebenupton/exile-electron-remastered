#!/usr/bin/env python3
"""evenpair.py REF NAME: bench/even.py's figures on the SAME loops of the same game (bench/likeset.sh's sets lk-REF, lk-NAME): each build's own stretches of long scroll, taken by loop numbers in both; every figure is a mean over the fields.  even.py compares each build's own stretches, which are other places and other lengths.
A figure is worse if it is by over 3% on both halves (REF's stretches, NAME's).  "EVENPAIR PASS" """
import sys, os, collections, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl; import even as E
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/lk-'; A, N = sys.argv[1:3]
def rd(n, l):
    d = f'{B}{n}/{l}'; r, g = bl(d + '/sh.bin', 8), bl(d + '/g.bin', 4)
    if r is None or g is None or len(r[0]) < 40: return None
    w = r[1].astype(int); w = w[:, 0::2] + 256 * w[:, 1::2]; t = r[0].astype(np.int64); return [np.unwrap(w[:, c].astype(float), period=(2048, 8192)[c & 1]) for c in range(4)], np.searchsorted(g[0].astype(np.int64), t), t, len(g[0])
def runs(W, T, lo):
    j = np.abs(np.diff(W)) > 8; cut = np.r_[0, np.flatnonzero(j) + 1, len(W)]
    for a, b in zip(cut, cut[1:]):
        if b - a < 45: continue
        v = np.diff(E.bell(T[a:b])); s = np.where(np.abs(v) >= lo, np.sign(v), 0); e = np.r_[0, np.flatnonzero(np.diff(s)) + 1, len(s)]
        for p, q in zip(e, e[1:]):
            if s[p] and q - p >= 30: yield a + p, a + q, abs(v[p:q].mean())
P = collections.defaultdict(lambda: [[], []])
for l in sorted(os.listdir(B + A)):
    x, y = rd(A, l), rd(N, l)
    if x is None or y is None or x[3] != y[3]: continue
    for ax, i, st, lo in (('down', 1, 2, .75), ('across', 0, 1, .15)):
        for who, s, o in ((A, x, y), (N, y, x)):
            for p, q, v in runs(s[0][i], s[0][i + 2], lo):
                l0, l1 = s[1][p], s[1][q]; f = []
                for z in (x, y):
                    a, b = np.searchsorted(z[1], l0), np.searchsorted(z[1], l1, 'right'); W, T = z[0][i][a:b], z[0][i + 2][a:b]
                    if len(W) < 30 or (np.abs(np.diff(W)) > 8).any(): f = None; break
                    sg = 1 if W[-1] >= W[0] else -1; f.append(E.fig(ax, st, W * sg, T * sg, np.diff(E.bell(T)) * sg))
                if f:
                    c = next((c for c in E.CL[ax] if c[0] <= v < c[1]), None)
                    if c: P[ax, c, who][0].append(f[0]); P[ax, c, who][1].append(f[1])
g = lambda F: (sum(f['n'] for f in F), (sum(f['sq'] for f in F) / sum(f['n'] for f in F)) ** .5, (sum(f['s5'] for f in F) / sum(f['n'] for f in F)) ** .5, sum(f['stop'] * f['n'] for f in F) / sum(f['n'] for f in F), sum(f['burst'] * f['n'] for f in F) / sum(f['n'] for f in F), np.mean([abs(f['v']) for f in F])); W = collections.defaultdict(list)
for k in sorted(P):
    a, b = map(g, P[k])
    print(f"{k[0]:6s} {k[1][0]}-{k[1][1]}, {k[2]}'s {len(P[k][0])} stretches: " + '; '.join(f'{m} {x:.2f} -> {y:.2f}' for m, x, y in zip(('fields', 'dev', 'dev5', 'stop', 'burst', 'speed'), a, b)))
    if a[0] > 300:
        for m, x, y in list(zip(('fields', 'dev', 'dev5', 'stop', 'burst'), a, b))[1:]: W[k[0], k[1], m].append(y > 1.03 * x)
bad = [k for k, v in W.items() if len(v) == 2 and all(v)]; print('EVENPAIR PASS' if not bad else 'EVENPAIR FAIL: ' + '; '.join(f'{a} {c[0]}-{c[1]} {m}' for a, c, m in bad)); sys.exit(bool(bad))
