#!/usr/bin/env python3
"""camsim.py SET SHIFT [LIM]: a smoother camera tried on recorded loops (bench/jdset.sh's logs): each loop the window's aim T' moves as the man did, and 1/2^SHIFT of the way to the game's own target T; never more than LIM lines (LIM/4 columns) from T.
For the loops of the long scrolls: the steps of T and of T' a loop, how far T' is from T, and the man's place in the view: its spread"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import judder as J
S, sh = sys.argv[1], int(sys.argv[2]); LIM = float(sys.argv[3]) if len(sys.argv) > 3 else 1e9; A = {0: [], 1: []}
for l in sorted(os.listdir(S)):
    r = J.load(f'{S}/{l}')
    if r is None: continue
    k = np.searchsorted(r['PT'], r['G']) - 1; k = k.clip(0)
    for ax, T, M, u, lim in ((1, r['TY'], r['MY'][k], 1, LIM), (0, r['TX'] * 2, r['MX'][k], 2, LIM / 2)):
        T, M = T.astype(float), M.astype(float); p = T[0]; P = []; mp = M[0]
        for t, m in zip(T, M):
            d = m - mp; mp = m
            if abs(d) > 60 or abs(t - p) > 120: p = t; d = 0      # a jump, a teleport
            p += d; p += (t - p) / 2 ** sh; p = min(max(p, t - lim), t + lim); P.append(p)
        P = np.array(P); q = np.round(P / 2) * 2; dT, dP, dM = np.diff(T), np.diff(q), np.diff(M)
        c = np.convolve(np.abs(dT) * (np.abs(dT) < 40), np.ones(15), 'same') >= (60 if ax else 10); ok = c & (np.abs(dM) < 40) & (np.abs(dT) < 40) & (np.abs(dP) < 40)
        # (only where he was seen: a publish every loop)
        seen = np.concatenate([np.diff(k) > 0]); ok &= np.convolve(seen, np.ones(5), 'same') > 4
        A[ax].append(np.stack([dT, dP, dM, (P - T)[1:], (M - T)[1:], (M - q)[1:]])[:, ok])
for ax, n in ((1, 'down, lines'), (0, 'across, pixels')):
    a = np.concatenate(A[ax], 1); s = lambda x: np.std(np.diff(x)[np.abs(np.diff(x)) < 30]); print(f'{n}: {a.shape[1]} loops; change of step from loop to loop, rms: the target {s(a[0]):.2f}, T\' {s(a[1]):.2f}, the man {s(a[2]):.2f}; T\' from T: mean {np.abs(a[3]).mean():.1f}, 99% {np.percentile(np.abs(a[3]), 99):.0f}, most {np.abs(a[3]).max():.0f}; '
      f'his place in the view 1%..99%: by T {np.percentile(a[4], 1):.0f}..{np.percentile(a[4], 99):.0f}, by T\' {np.percentile(a[5], 1):.0f}..{np.percentile(a[5], 99):.0f}; his move in the view a loop, rms: by T {np.sqrt(((a[2] - a[0]) ** 2).mean()):.2f}, by T\' {np.sqrt(((a[2] - a[1]) ** 2).mean()):.2f}')
