#!/usr/bin/env python3
"""align.py: the pixel-alignment question for pre-expanded sprites, from build/sprite-hot.json.  A screen byte is
two pixels, so a sprite whose left edge is on an odd pixel needs differently packed bytes (and a pixel more a
row).  Compares, for a budget of bytes: each alignment kept as its own copy and ranked on its own; both kept
for every copy chosen; only the even one kept (odd starts take the generic path)."""
import json, collections, statistics
h = json.load(open('build/sprite-hot.json')); st = json.load(open('build/sprite-combos.json')); size = {int(k): v for k, v in st['size'].items()}
by = lambda s, odd: ((size[s][0] + odd + 1) // 2) * size[s][1]
A = collections.Counter()
for s, p, f, n, r, ts in h['combos']: A[(s, p, (f >> 1) & 1, (f >> 2) & 1)] += r
tot = sum(r * by(k[0], k[3]) for k, r in A.items())
print('redraws at an odd pixel start: %.1f%% (of bytes redrawn: %.1f%%)' % (100 * sum(r for k, r in A.items() if k[3]) / sum(A.values()), 100 * sum(r * by(k[0], 1) for k, r in A.items() if k[3]) / tot))
C = collections.defaultdict(lambda: [0, 0])
for k, r in A.items(): C[k[:3]][k[3]] += r
hot = sorted(C.items(), key=lambda kv: -sum(kv[1]))[:64]; sk = [min(e) / max(1, sum(e)) for k, e in hot]
print('top 64 copies: the rarer alignment is %.0f%% of a copy\'s redraws (median; least %.0f%%, most %.0f%%)' % (100 * statistics.median(sk), 100 * min(sk), 100 * max(sk)))
print('  the six hottest (sprite, palette, across: even, odd):', [(hex(k[0]), hex(k[1]), k[2], e) for k, e in hot[:6]])
def curve(items):
    out = []; w = c = 0
    for a, b in sorted(items, key=lambda x: -x[0] / x[1]): w += a; c += b; out.append((c, w))
    return out
at = lambda cv, B: 100 * max([w for c, w in cv if c <= B] or [0]) / tot
sep = curve([(r * by(k[0], k[3]), by(k[0], k[3])) for k, r in A.items()])
both = curve([(sum(e[a] * by(k[0], a) for a in (0, 1)), by(k[0], 0) + by(k[0], 1)) for k, e in C.items()])
even = curve([(e[0] * by(k[0], 0), by(k[0], 0)) for k, e in C.items() if e[0]])
print('bytes    each alignment its own   both for each copy   even only')
for B in (1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 10000): print(f'{B:6d}   {at(sep, B):5.1f}%                   {at(both, B):5.1f}%               {at(even, B):5.1f}%')
