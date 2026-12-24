#!/usr/bin/env python3
"""why.py SETDIR...: every op with a display in it: where, whose, the time it was begun with, how long it took, and what went before it in the loop"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
for S in sys.argv[1:]:
    for l in sorted(os.listdir(S)):
        d = f'{S}/{l}/'; s, e = bl(d + 's.bin', 3), bl(d + 'e.bin', 2)
        if s is None or e is None: continue
        m = min(len(s[0]), len(e[0])); n = (e[1][:m, 1].astype(int) - s[1][:m, 1]) & 255; g = bl(d + 'g.bin', 1)[0]
        for i in np.nonzero(n)[0]:
            t0 = int(s[0][i]); ev = []
            for k, w in (('s', 3), ('e', 2), ('m', 5), ('d', 1), ('x', 1), ('w', 1), ('v', 1), ('g', 1), ('i', 1)):
                r = bl(f'{d}{k}.bin', w)
                if r is None: continue
                a = r[0].astype(np.int64); p, q = np.searchsorted(a, [t0 - 700000, t0 + 400000]); ev += [(int(a[z]) - t0, k, r[1][z].tolist()) for z in range(p, q)]
            print(f'{os.path.basename(S)}/{l} loop {np.searchsorted(g, t0)} slot {s[1][i, 0]}: begun with {s[1][i, 2]} left after its charge, took {(int(e[0][i]) - t0) / 512:.0f} units, {n[i]} display(s)\n   ' + ' '.join('%d%s%s' % (t // 512, k, v) for t, k, v in sorted(ev, key=lambda z: (z[0], z[1]))))
