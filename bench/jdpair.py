#!/usr/bin/env python3
"""jdpair.py SET...: loop by loop: a loop whose camera target moved by so much (columns; lines): how many fields after the window's first step that goes with it, and after its last, the man's new place was shown (0: with it; - before).  A
move of one step can be shown whole with him; one of more cannot: his place changes at once"""
import sys, os, numpy as np, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import judder as J
for S in sys.argv[1:]:
    A = {0: collections.defaultdict(collections.Counter), 1: collections.defaultdict(collections.Counter)}
    for l in sorted(os.listdir(S)):
        r = J.load(f'{S}/{l}')
        if r is None: continue
        W, pub, PT, G = r['W'], r['pub'], r['PT'], r['G']; tg = np.stack([r['TX'], r['TY']], 1)
        for k in range(1, len(PT) - 1):
            q = np.searchsorted(G, PT[k]);      # the target of this publish: read at the next loop's top; the last loop's at this one's
            if q < 1 or q >= len(G): continue
            d = tg[q] - tg[q - 1]; sf = np.flatnonzero(pub == k)
            if not len(sf) or np.abs(d[0]) > 6 or np.abs(d[1]) > 16: continue
            for ax in (0, 1):
                if not d[ax]: continue
                a, b, s = tg[q - 1][ax], tg[q][ax], np.sign(d[ax]); lo = max(0, sf[0] - 12); hi = min(len(W), sf[0] + 12); w = (W[lo:hi, ax] - a) * s
                f = np.flatnonzero(w > 0); e = np.flatnonzero(w >= abs(d[ax]))
                f = f[f > 0]
                if not len(f) or not len(e): continue
                A[ax][abs(int(d[ax]))][(int(np.clip(sf[0] - lo - f[0], -5, 5)), int(np.clip(sf[0] - lo - e[0], -5, 5)))] += 1
    print(os.path.basename(S))
    for ax, n in ((0, 'columns'), (1, 'lines')):
        for m in sorted(A[ax]):
            c = A[ax][m]; t = sum(c.values()); fi, la = collections.Counter(), collections.Counter()
            for (x, y), v in c.items(): fi[x] += v; la[y] += v
            print(f'  {m:2d} {n} a loop: {t:5d} loops; after the first step', ' '.join(f'{x:+d}:{100 * v / t:.0f}%' for x, v in sorted(fi.items())), '| after the last', ' '.join(f'{x:+d}:{100 * v / t:.0f}%' for x, v in sorted(la.items())))
