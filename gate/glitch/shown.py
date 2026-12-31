#!/usr/bin/env python3
"""shown.py SETDIR...: elkx-g's logs: every field shown from another start than the one written for it, by displacement (characters of 8 bytes left, lines down)"""
import sys, collections; from margin import rows, shift
for d in sys.argv[1:]:
    C = collections.Counter(); w = []; n = 0
    for l, r in rows(d):
        n += len(r)
        for i in range(1, len(r)):
            p, q = r[i - 1], r[i]
            if p[4] < 0 or p[7] < 0 or q[15] == 0xffff: continue
            s = (p[7] & 63) << 9 | (p[4] & 0xE0) << 1
            if q[15] != s: k = tuple(map(int, shift(int(q[15]), int(s)))); C[k] += 1; w.append((l, int(q[0])))
    print(d.split('/')[-1], n, 'fields,', sum(C.values()), 'shown displaced (%.2f a minute):' % (3000 * sum(C.values()) / n), {f'{a} left {b} down': c for (a, b), c in C.most_common()}, w[:8])
