#!/usr/bin/env python3
"""late2.py [w|b2|b4] NAME...: every update drawn two loops or more after its publish (gate late's fault): where, whose, and the events round it"""
import sys, os, numpy as np
K = sys.argv.pop(1) if sys.argv[1] in ('w', 'b2', 'b4') else 'w'; NM = sys.argv[1:]; sys.argv = ['o4an.py']; os.environ['KIND'] = K; os.environ['LATE'] = '1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from o4an import bl, bnd, sd, wins
for N in NM:
    nall = 0
    for kd in ('rand', 'worst'):
        for L, _ in wins(kd):
            d = f'{sd(N)}/{L}'; p, s, e, g, x = (bl(d, k) for k in 'psegx')
            if p is None or g is None or x is None: continue
            gg = bnd(d, g[1], x[1]); m = min(len(s[0]), len(e[0])); ps = p[3][:, 0] & 15; sk = s[3][:m, 0]
            for k in range(16):
                P = np.nonzero(ps == k)[0]; O = np.nonzero(sk == k)[0]
                if not len(P) or not len(O): continue
                nx = np.searchsorted(s[1][O], p[1][P], 'right'); nxp = np.append(p[1][P][1:], np.iinfo(np.int64).max)
                for a, j, q in zip(P, nx, nxp):
                    if j >= len(O) or s[1][O[j]] >= q: continue
                    o = O[j]; ll = np.searchsorted(gg, e[1][o]) - np.searchsorted(gg, p[1][a]); nall += 1
                    if ll < 2: continue
                    t0 = p[1][a]; ev = []
                    for c in 'psegixdwv':
                        r = bl(d, c)
                        if r is None: continue
                        i0, i1 = np.searchsorted(r[1], [t0 - 1500000, e[1][o] + 200000]); ev += [(int(r[1][z] - t0) // 512, c, r[3][z].tolist()[:3]) for z in range(i0, i1)]
                    print(f'{K}-{N}/{L} loop {np.searchsorted(g[1], t0)} slot {k}: {ll} loops, {e[0][o] - p[0][a]} fields after its publish\n   ' + ' '.join('%d%s%s' % (t, c, str(v).replace(' ', '')) for t, c, v in sorted(ev))[:1500])
    print(f'{K}-{N}: {nall} updates')
