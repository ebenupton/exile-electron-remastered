#!/usr/bin/env python3
"""tailmin.py FILE...: bench/tailmodel.py's outputs together: the least time left by kind of tail and the count of dear work (PF_CT)"""
import re, sys, collections
D = collections.defaultdict(lambda: [1e9, 1e9, 0])
for f in sys.argv[1:]:
    for l in open(f):
        m = re.match(r'given +(\d+) step (\w+) +squares (\w+) (own|   ) (quake|     ) (31|few) +ct (\d+) +(\d+) tails: left at the least +([\d.]+), 1% +([\d.]+)', l)
        if m: k = (m[3], m[4].strip(), 'step' if m[2] != 'none' else 'none', m[5].strip()); d = D[k, int(m[7])]; d[0] = min(d[0], float(m[9])); d[1] = min(d[1], float(m[10])); d[2] += int(m[8])
for k in sorted({k for k, _ in D}): print(k, '  '.join(f'{c}: {D[k, c][0]:.1f} ({D[k, c][2]})' for c in range(9) if (k, c) in D))
