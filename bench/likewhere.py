#!/usr/bin/env python3
"""likewhere.py REF NAME: the same game twice (bench/likeset.sh): loop by loop, the least of the man that was shown (bench/inview.py's measure) in each, and the time by what the camera does: loops in which NAME shows less of him than REF; fields a loop with the camera moving, within 14 loops after, and still"""
import sys, os, collections, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import judder as J, inview as V
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/lk-'; A, N = sys.argv[1:3]; T = collections.defaultdict(lambda: [0, 0, 0]); W = []; tot = 0
def least(r, n):
    s = V.share(r['sx'], r['sy']); o = np.ones(n) * 9; 
    for l, v, k in zip(r['lp'], s, r['ok']):
        if k and 0 <= l < n: o[l] = min(o[l], v)
    return o
for l in sorted(os.listdir(B + A), key=int):
    a, b = (np.fromfile(f'{B}{t}/{l}/fields.bin', '<u2').astype(int) for t in (A, N)); ra, rb = J.load(f'{B}{A}/{l}'), J.load(f'{B}{N}/{l}')
    if ra is None or rb is None or len(a) != len(b): continue
    n = min(len(ra['TX']), len(rb['TX']), len(a)); x, y = least(ra, n), least(rb, n); k = (x < 5) & (y < 5); tot += int(k.sum()); w = np.flatnonzero(k & (y < x - .05)); W += [(round(float(x[i] - y[i]), 2), int(l), int(i), int(b[i])) for i in w]
    t = np.stack([ra['TX'], ra['TY']], 1)[:n]; mv = np.r_[np.any(np.diff(t, axis=0) != 0, axis=1), False]; rec = np.convolve(mv, np.ones(14), 'full')[:n] > 0
    for q, m in (('camera moving', mv), ('within 14 loops after', rec & ~mv), ('still', ~rec)):
        z = (a[:n] < 60) & (b[:n] < 60) & m; T[q][0] += int(z.sum()); T[q][1] += int(a[:n][z].sum()); T[q][2] += int(b[:n][z].sum())
print(f'{N} shows less of him than {A} in {len(W)} of {tot} loops ({100 * len(W) / tot:.2f}%), by {np.mean([w[0] for w in W]) if W else 0:.2f}; the scenes', collections.Counter(w[1] for w in W).most_common(8)); print('  the most', sorted(W, reverse=True)[:8])
for q, (n, a, b) in T.items(): print(f'  {q}: {n} loops, fields a loop {a / n:.3f} -> {b / n:.3f} ({100 * (b / a - 1):+.2f}%)')
