#!/usr/bin/env python3
"""audio.py REF NAME: bench/audio.sh's logs: is what is heard the same?  Between one writing of the divider (snd_w1: once a frame, at a fixed place) and the next exactly one tick must have ended, wherever it ran (the tail or the slots' units): none missed, doubled or put off; how long before the write; the place of every write; and, for as long as
the two builds' loops fall in the same fields, the same value written in the same field at the same place"""
import sys, os, collections, numpy as np
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/au-'; L_ = 1024.
def rd(d):
    K = collections.defaultdict(list); A = []; par = {}
    for x in open(d + '/a.txt'):
        x = x.split()
        if x[0] == 'K' and len(x) == 5: K[int(x[1])].append((int(x[2]), int(x[3]), int(x[4])))
        elif x[0] == 'A' and len(x) == 6: A.append((int(x[1]), int(x[3]), int(x[4]), int(x[5]))); par[int(x[1])] = int(x[2])
    return K, A
def T(e): return e[0] * 312.5 + e[1] + e[2] / L_      # (in lines; a field 312 or 313)
bad = 0
for n in sys.argv[1:]:
    C = collections.Counter(); M = []; P1 = collections.Counter(); P2 = []; tail = slot = fr = 0; long_ = collections.Counter(); odd = []; LT = []
    for l in sorted(os.listdir(B + n), key=lambda x: x.zfill(6)):
        d = f'{B}{n}/{l}'
        if not os.path.exists(d + '/ok'): continue
        K, A = rd(d); w = np.array([T(e) for e in K[5]]); e = sorted([(T(x), 't') for x in K[2]] + [(T(x), 's') for x in K[4]]); t = np.array([x[0] for x in e]); g = np.array([T(x) for x in K[8]]); w = w[w > t[0]]
        for a, b in zip(w, w[1:]):
            m = (t > a) & (t < b); k = int(m.sum()); dt = round((b - a) / 312.5); C[k, dt] += 1; fr += 1; i = np.searchsorted(g, b); ln = (g[min(i, len(g) - 1)] - g[i - 1]) / 312.5 if 0 < i < len(g) else 0; long_[('8 fields or more' if ln >= 7.5 else 'shorter'), k] += 1
            if k: M.append(b - t[m].max())
            if k != 1: odd.append((l, round(a / 312.5, 2), k, dt, round(ln, 1)))
        z = np.array([T(x) for x in K[10]]); z = z[np.r_[True, np.diff(z) > 60]] if len(z) else z; u = np.sort(np.r_[[T(x) for x in K[1]], z]); w_ = np.array([T(x) for x in K[5]])      # a sound the game starts: the first tick begun after it, and the write that tick's result has
        for q in (T(x) for x in K[9]):
            i = np.searchsorted(u, q); j = np.searchsorted(w_, u[i]) if i < len(u) else len(w_)
            if j < len(w_): LT.append(w_[j] - q)
        tail += len(K[2]); slot += len(K[4])
        for f, v, h, x in A: (P1.update([v]) if v >= 300 or v < 30 else P2.append(v + h / L_))
    M = np.array(M); print(f'== {n}: {fr} frames; ticks in the tail {tail}, in the slots {slot}'); print('   ticks ended between two writes: ' + ', '.join(f'{k} (frames apart {d}): {v}' for (k, d), v in sorted(C.items()))); print('   by the length of the loop: ' + ', '.join(f'{a}, {k}: {v}' for (a, k), v in sorted(long_.items())))
    print(f'   the tick ends before its write by: least {M.min():.1f} lines, 1% {np.percentile(M, 1):.1f}, median {np.median(M):.1f}'); print('   the first divider of a frame written on lines ' + ', '.join(f'{v}: {k}' for v, k in sorted(P1.items())) + (f'; the second (noise) on lines {min(P2):.1f} to {max(P2):.1f}, median {np.median(P2):.1f}, {len(P2)}' if P2 else '')); LT = np.array(LT); print(f'   a sound started by the game, {len(LT)}: written after {LT.mean() / 312.5:.3f} fields on average, median {np.median(LT) / 312.5:.3f}, 99% {np.percentile(LT, 99) / 312.5:.2f}, most {LT.max() / 312.5:.2f}; after more than a field: {100 * (LT > 312.5).mean():.1f}%') if len(LT) else None; print('   not one:', odd[:6]) if odd else None; bad += len(odd)
r, n = sys.argv[1:3]; same = dif = fld = 0; H = []; first = []
for l in sorted(set(os.listdir(B + r)) & set(os.listdir(B + n))):
    if not (os.path.exists(f'{B}{r}/{l}/ok') and os.path.exists(f'{B}{n}/{l}/ok')): continue
    (K, A), (Q, D) = rd(f'{B}{r}/{l}'), rd(f'{B}{n}/{l}'); a, b = [x[0] for x in K[8]], [x[0] for x in Q[8]]; k = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b))); end = a[k - 1] if k else 0; x, y = [z for z in A if z[0] < end], [z for z in D if z[0] < end]; fld += end - (a[0] if a else 0)
    X, Y = [collections.defaultdict(list) for _ in 'ab']; [X[z[0]].append(z[1:]) for z in x]; [Y[z[0]].append(z[1:]) for z in y]
    for f in sorted(set(X) | set(Y)):
        p, q = X.get(f, []), Y.get(f, [])
        if [z[2] for z in p] == [z[2] for z in q]: same += len(p); H += [(v[0] - u[0]) * 1024 + v[1] - u[1] for u, v in zip(p, q)]
        else: dif += 1; first.append((l, f, p, q))
H = np.array(H); print(f'== {r} against {n}, while their loops fall in the same fields: {fld} fields, {same} writes of the same value in the same field; fields that differ {dif}', first[:5]); print(f'   moved within the field, us: ' + (f'none in {100 * (H == 0).mean():.1f}%; least {H.min() / 16:.1f}, most {H.max() / 16:.1f}; of those moved the median {np.median(np.abs(H[H != 0])) / 16 if (H != 0).any() else 0:.1f}' if len(H) else '-'))
