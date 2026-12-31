#!/usr/bin/env python3
"""wobble.py SET...: the man on the screen in SLOW scrolls (the window under 0.5 columns or 1.5 lines a field over 25 fields, moving within 12 fields both ways): for every loop in which he and the window both moved, how the two fell: together (the same field), he first, or the window first, and by how many fields; and what each kind
adds in reversals.  `cannot`: he moved less than a step of the window's (two pixels or lines), so that no pairing takes the wobble away"""
import sys, os, collections, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import judder as J
for S in sys.argv[1:]:
    print(os.path.basename(S.rstrip('/')))
    for ax, sk, mk, wi, u, lim in (('across', 'sx', 'mx', 0, 2, 1.0), ('down', 'sy', 'my', 1, 1, 1.5)):
        kind = collections.Counter(); rv = collections.Counter(); n = 0; gapc = collections.Counter()
        for l in sorted(os.listdir(S)):
            r = J.load(f'{S}/{l}')
            if r is None: continue
            run, sp, R, Q, fl = J.scan(r)[ax]; slow = run & (sp < lim); n += int(slow.sum()); s, m, w = r[sk], r[mk], r['W'][:, wi] * u; dm, dw = np.diff(m), np.diff(w)
            for i, sz, ln in R:      # a move at i (against i - 1), back at i + ln
                if not slow[i]: continue
                a, b = (dm[i - 1], dw[i - 1]), (dm[i + ln - 1], dw[i + ln - 1]); t = lambda q: 'both' if q[0] and q[1] else 'man' if q[0] else 'window'; k = (t(a), t(b)); net = abs(int(a[0] + b[0]) - int(a[1] + b[1]))
                rv[k + (min(int(sz), 4),)] += 1; gapc[k[0] + '>' + k[1], ln] += 1
        print(f'  {ax}: {n} fields; reversals a second', round(50 * sum(rv.values()) / max(n, 1), 2)); [print('     ', '%5.2f' % (50 * v / n), 'then'.join(f' {x} ' for x in k[:2]), 'size', k[2]) for k, v in rv.most_common(9)]
        print('      fields between, for man > window and window > man:', {k: v for k, v in sorted(gapc.items()) if k[0] in ('man>window', 'window>man') and v > 9})
