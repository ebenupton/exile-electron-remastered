#!/usr/bin/env python3
"""poolan.py NAME...: the pool's asks, finds and fills by scene (build/stage/bench/fc-NAME, build/stage/steps/fc.sh), and the fills' share of the heavy loops"""
import numpy as np, collections, os, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))   # the repository
B = ROOT + '/build/stage/bench/fc-'
def bl(f, n):
    r = np.fromfile(f, np.uint8); rs = 20 + n; r = r[:len(r) // rs * rs].reshape(-1, rs); G = r[:, 4:12].copy().view('<u8')[:, 0].astype(np.int64); k = np.ones(len(G), bool); k[1:] = G[1:] != G[:-1]; return G[k], r[k][:, 20:]
for t in sys.argv[1:]:
    for l in sorted(os.listdir(B + t), key=int):
        d = f'{B}{t}/{l}'; a, f, h, g = bl(d + '/a.bin', 4), bl(d + '/f.bin', 4), bl(d + '/h.bin', 1), bl(d + '/g.bin', 1); fl = np.fromfile(d + '/fields.bin', '<u2').astype(int)
        lp = np.searchsorted(g[0], f[0]) - 1; hv = [i for i in range(len(fl)) if 10 <= fl[i] <= 60]
        print(f"{t:8s} {l:6s} asked {len(a[0]):4d} filled {len(f[0]):4d} none {len(a[0]) - len(h[0]):3d} | loops {len(fl)}, of 10+ fields {len(hv)}, fills in them {sum(int(x) in hv for x in lp)} | filled most:", ' '.join(f'{k}:{v}' for k, v in collections.Counter('%02X/%02X%s%s' % (x[0], x[1], 'm' if x[2] else '', 'o' if x[3] else '') for x in f[1]).most_common(8)))
