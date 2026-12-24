#!/usr/bin/env python3
"""faults.py DIR: gate/glitch/faults.sh's runs against the clean one: for each of the fields that differ, the displacement of the picture, line by line (characters of 8 bytes left, lines down), from the addresses the ULA fetched, on the window's lines"""
import sys, os, numpy as np, collections, re
D = sys.argv[1]; rd = lambda k: np.fromfile(f'{D}/{k}/a.bin', '<u2').reshape(-1, 313, 128).astype(int); A = rd('clean'); LN = range(32, 156)
def disp(a, c):      # one line: the most common displacement over its slots
    k = collections.Counter()
    for s in range(20, 76):
        x, y = a[s], c[s]
        if x == 0xffff or y == 0xffff: k['blank' if x != y else (0, 0)] += 1; continue
        d = (x - y + 0x2800) % 0x5000 - 0x2800; r = round((d >> 3) / 72); l = (x & 7) - (y & 7); k[((d - (x & 7) + (y & 7) - 576 * r) // 8, -8 * r - l)] += 1
    return k.most_common(1)[0][0]
key = lambda s: [int(v) if v.isdigit() else v for v in re.split(r'(\d+)', s)]
for k in sorted((x for x in os.listdir(D) if x != 'clean'), key=key):
    try: B = rd(k)
    except Exception: print(k, 'no run'); continue
    n = min(len(A), len(B)); o = []
    for f in range(n):
        c = collections.Counter(disp(B[f][l], A[f][l]) for l in LN); 
        if set(c) != {(0, 0)}: o.append(f'field {f}: ' + ', '.join(f'{v} lines {"blank" if q == "blank" else "%+d left %+d down" % q}' for q, v in c.most_common(3)))
    print(f'{k:10s}', '; '.join(o[:4]) + (f' ... {len(o)} fields' if len(o) > 4 else '') if o else 'the same picture')
