#!/usr/bin/env python3
"""hist.py G.TXT...: where &FE03 is written on a short field's last line (1/16 us; the sync is at 768): the share of the fields at each place, and at 768 or later"""
import sys, collections, glob
for f in sys.argv[1:]:
    C = collections.Counter()
    for g in glob.glob(f):
        for l in open(g):
            v = l.split()
            if len(v) == 18 and v[1] == '0' and v[5] == '311': C[int(v[6])] += 1
    n = sum(C.values()); print(f[-34:], n, 'late %.3f%%' % (100 * sum(c for h, c in C.items() if h >= 768) / n), ' '.join('%d:%.2f' % (h, 100 * C[h] / n) for h in sorted(C) if h >= 700))
