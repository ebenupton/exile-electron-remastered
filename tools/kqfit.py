#!/usr/bin/env python3
"""kqfit.py SPANLOG: the kernel queue's units as measured (SPAN=1 node harness/elkloop.mjs): are
they deterministic by their parameters, and what constants fit (src/kq.6502's KQC_*)."""
import sys, re, collections
rows = []
for l in open(sys.argv[1]):
    m = re.match(r'@s (\w\w)(\w\w)(\w\w)(\w\w) (\d+) (\d+)( x)? x(\d+)', l)
    if m: rows.append((int(m[1], 16), int(m[2], 16), int(m[3], 16), int(m[4], 16), int(m[5]), int(m[6]) / 2, bool(m[7]), int(m[8])))   # (the probe counts cycles: microseconds here)
ex = collections.Counter(); hd = collections.defaultdict(collections.Counter); ln = collections.defaultdict(collections.Counter); bad = 0
for t0, t1, t2, t3, dec, act, x, n in rows:
    if x: ex[(t0 >> 4, act)] += n; continue
    if act > 3000: continue          # (a flush in game time, interrupted)
    if t0 < 16: hd[t0][act] += n
    else: ln[(t0 & 3, t1, t2, t3)][act] += n
    if dec != act: bad += n
print('exits (unit kind before, microseconds):', dict(ex))
print('headers:', {k: dict(v) for k, v in hd.items()})
multi = {k: dict(v) for k, v in ln.items() if len(v) > 1}
print('line classes:', len(ln), 'with more than one time:', len(multi)); [print('   ', k, v) for k, v in list(multi.items())[:12]]
print('units whose time differs from the declared:', bad)
# fit: plain ending, no cross
one = {k: max(v, key=v.get) for k, v in ln.items()}
def get(idx, m, s1, s2, kind, cross=0): return one.get((idx, m, s1 | s2 << 1 | kind << 2, cross))
L0 = get(0, 0, 0, 0, 0); print('L0 (no single, no column):', L0, ' S1:', [get(0, 0, 1, 0, 0), get(0, 0, 1, 1, 0)], ' S2:', get(0, 0, 0, 1, 0))
for kind in (1, 2, 3, 4):
    for s in ((0, 0), (1, 0), (0, 1), (1, 1)):
        seq = [(m, get(0, m, s[0], s[1], kind)) for m in range(0, 20) if get(0, m, s[0], s[1], kind) is not None]
        if seq: print(f'kind {kind} singles {s}:', seq)
for idx in (1, 2, 3):
    d = collections.Counter()
    for (i, m, f, c), a in one.items():
        if i == idx and (0, m, f, c) in one: d[a - one[(0, m, f, c)]] += 1
    print('ending', idx, 'against plain:', dict(d))
d = collections.Counter()
for (i, m, f, c), a in one.items():
    if c and (i, m, f, 0) in one: d[(c, a - one[(i, m, f, 0)])] += 1
print('crossings (count, extra):', dict(d))
