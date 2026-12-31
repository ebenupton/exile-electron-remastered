#!/usr/bin/env python3
"""pdqueue.py NAME [N...]: from bench/pdrops.sh's logs: how full the ring of eight is when a request comes, how fast it is emptied while it has something, and what a ring of N places would refuse if it were emptied at the times this build's was (each request served when the slots reach it: the service time of its own kind and count, from the runs)"""
import sys, os, collections, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl; import pdrops as P
F = 319500; n = sys.argv[1]; NN = [int(x) for x in sys.argv[2:]] or [8, 10, 12, 16, 24, 1000]; occ = collections.Counter(); ref = collections.Counter(); sv = collections.defaultdict(list); S = []
for l in sorted(os.listdir(P.B + n)):
    d = f'{P.B}{n}/{l}'; r = bl(d + '/r.bin', 10) if os.path.exists(d + '/r.bin') else None
    if r is None or not len(r[0]): continue
    t = r[0].astype(np.int64); a = r[1].astype(int); q = P.scene(d)[0]; o = ((a[:, 8] - a[:, 9]) & 127) // 16; on = q[:, 1] == 1; full = q[:, 2] == 1
    for x, y in zip(o[on], full[on]): occ[x] += 1; ref[x] += y
    S.append((l, t, a[:, 0], a[:, 1], on, full, a[:, 9] // 16, q[:, 3]))
    # service: while the ring stays not empty between two requests, places emptied over the time
    dt = np.diff(t) / F; em = (np.diff(a[:, 9] // 16)) & 7; busy = (o[1:] > 0) & (o[:-1] > 0) & (dt < 3)
    sv['t'].append(dt[busy].sum()); sv['n'].append(em[busy].sum())
print(n, 'places taken when a request on the screen comes:', {k: f'{v} ({ref[k]} refused)' for k, v in sorted(occ.items())}); mu = sum(sv['n']) / sum(sv['t']); print(f'emptied while not empty: {mu:.2f} requests a field')
per = collections.Counter(); bl_ = 0
for l, t, k, c, on, full, tl, lp in S:
    for q in set(lp[full & on]): per[int((on & (lp == q)).sum())] += int((full & on & (lp == q)).sum())
print('refused, by how many the same loop asked for on the screen:', dict(sorted(per.items())))
def sim(N, spare=1.):            # the emptying as it happened: between two requests what this build emptied; where the ring went empty, the scene's rate for the whole interval at the least (spare: the share of it believed)
    tot = 0
    for l, t, k, c, on, full, tl, lp in S:
        r = bl(f'{P.B}{n}/{l}/r.bin', 10)[1].astype(int); o = ((r[:, 8] - r[:, 9]) & 127) // 16; dt = np.diff(t) / F; e = np.diff(tl) & 7; e = np.where(dt > 7, np.maximum(e, 8), e); left = (o[:-1] + (on[:-1] & ~full[:-1])) - e; b = (left > 0) & (dt < 5); m = max(e[b].sum() / dt[b].sum(), .5) if dt[b].sum() > 3 else 1.5; lv = 0.; cap = np.where(b, e, np.maximum(e, spare * m * dt))
        for j in range(len(t)):
            if j: lv = max(0., lv - cap[j - 1])
            if on[j]:
                if lv > N - 2 + 1e-9: tot += 1
                else: lv += 1
    return tot
real = sum(int((f & o).sum()) for _, _, _, _, o, f, _, _ in S); print(f'the runs: {real} refused; the model with eight places: ' + ', '.join(f'{sim(8, z)} (spare {z})' for z in (.5, 1., 1.5)))
for N in NN[1:]: print(f'  a ring of {N}: {sim(N)} refused')
