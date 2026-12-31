#!/usr/bin/env python3
"""chsee.py NAME: every op of bench/chset.sh's set: its charge (hot/dx.6502 xr_ci and XB_OP) against the time it took by the clock, 64-cycle units, by the kinds of its two images, the worst of each; then at every tail's
end the time the charges say is left against the clock's to the display end (the stub's entry): the least over"""
import sys, os, re, numpy as np, collections; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/ch-' + sys.argv[1]; W = {}; N = collections.Counter(); O = collections.Counter(); X = []; tot = big = 0
def kd(n, f, k): return '-' if not n else ('sheet' if not f & 128 else 'large' if k >= 0x84 else 'pool' if k & 128 else 'hot') + ('^' if f & 64 else '')
L = [x for x in sorted(os.listdir(B)) if os.path.exists(f'{B}/{x}/x.bin')]
for l in L:
    d = {n: bl(f'{B}/{l}/{n}.bin', w) for n, w in (('c', 6 + 160), ('s', 1), ('e', 1), ('x', 3), ('i', 1), ('v', 1))}; T = lambda n: d[n][0].astype(np.int64) if d[n] is not None else np.zeros(0, np.int64)
    c, s, e, x, i, v = (T(n) for n in 'csexiv'); big += len(v)
    for a in range(len(c)):
        q = d['c'][1][a].astype(int); j = np.searchsorted(s, c[a]); k = np.searchsorted(e, c[a])
        if j >= len(s) or k >= len(e): continue
        if len(v) and np.searchsorted(v, c[a]) < np.searchsorted(v, e[k]): continue      # (all of the tail)
        ch = q[0] - int(d['s'][1][j][0]); u = (e[k] - c[a]) / 512; z = q[2]; R = lambda g, r: int(q[6 + 32 * g + r]); kk = kd(R(0, z), R(1, z), R(2, z)) + ' > ' + kd(R(0, z ^ 1), R(1, z ^ 1), R(2, z ^ 1)); irq = np.searchsorted(i, e[k]) - np.searchsorted(i, c[a]); tot += 1; N[kk] += 1; g = u - ch; O[kk] += g > 0
        if g > W.get(kk, (-999,))[0]: W[kk] = (round(g, 1), f'took {u:.1f} for {ch}, {q[0]} left', l, f'cs {R(3, z)}, {R(3, z ^ 1)} columns {R(0, z)}, {R(0, z ^ 1)} lines {R(4, z)}, {R(4, z ^ 1)}' + (' A DISPLAY END IN IT' if irq else ''))
    for a in range(len(x)):
        k = np.searchsorted(i, x[a])
        if k < len(i): r = d['x'][1][a].astype(int); X.append(((i[k] - x[a]) / 512, r[0], ((r[1] - r[2]) & 0x7F) >> 4, l))
print(f'{len(L)} scenes, {tot} ops begun by their charge, {big} with all of a tail'); print('the old image > the new (^ upside down)      ops   over   the least in hand (- : over its charge by)')
for k in sorted(W, key=lambda k: -W[k][0]): print(f'  {k:20s} {N[k]:8d} {O[k]:5d}  {-W[k][0]:7.1f}', *W[k][1:])
A = np.array([(a, b, c) for a, b, c, _ in X], float); np.save(B + '/ends.npy', A); g = A[:, 0] - A[:, 1]; ok = A[:, 1] > 0; o = np.argsort(np.where(ok, g, 1e9))
print(f'{len(A)} tails; with time left by the charges {ok.sum()}: the clock less the charges: least {g[ok].min():.1f}, 0.1% {np.percentile(g[ok], .1):.1f}, median {np.median(g[ok]):.1f}'); print('  the least:', [(X[j][3], round(float(X[j][0]), 1), int(X[j][1])) for j in o[:6]])
for w in (4, 5):
    m = ok & (A[:, 2] >= w); print(f'tails ending with {w} requests or more: {(A[:, 2] >= w).sum()}; of them with charges leaving 48, 70, 90, 110, 130 or more: ' + ', '.join(str(int((m & (A[:, 1] >= t)).sum())) for t in (48, 70, 90, 110, 130)) + f'; the least by the clock where 48 are left {A[m & (A[:, 1] >= 48), 0].min() if (m & (A[:, 1] >= 48)).any() else 0:.1f}')
