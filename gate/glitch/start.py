#!/usr/bin/env python3
"""start.py SET SHOWN...: gate/glitch/start.sh's verdict.  Every pair of writes that changes the start: how far the nearest taking of it is before and after the pair (us), for the latest and the earliest place a ULA may take it; a pair with a taking between its two writes, or nearer than 10 us, is a fault if the field it shows in is lit.  The frame's own writes
(lines 300 on, &FE02 first) and the rest (a jump, a start, the MOS's mode changes) apart.  SHOWN: sets made by a ULA that takes it early: fields shown from another start than written"""
import sys, os, collections; from margin import rows
L = (768, 832, 1023); G = 160      # (ticks of 1/16 us: 10 us)
S = sys.argv[1]; bad = 0; fr = {0: [1e9, 1e9, 0], 1: [1e9, 1e9, 0]}; ot = collections.Counter(); notes = []
for l in sorted(os.listdir(S)):
    f = f'{S}/{l}/w.txt'
    if not os.path.exists(f): continue
    W = [tuple(map(int, x.split()[1:])) for x in open(f) if x[0] == 'W']; lit = {int(x.split()[1]): int(x.split()[3]) for x in open(f) if x[0] == 'F'}; pre = {2: None, 3: None}; i = 0
    while i < len(W):
        a = W[i]; b = W[i + 1] if i + 1 < len(W) and W[i + 1][4] != a[4] and W[i + 1][0] - a[0] <= 1 else None; i += 2 if b else 1; q = [a] + ([b] if b else []); ch = any(pre[x[4]] is not None and pre[x[4]] != x[5] for x in q)
        for x in q: pre[x[4]] = x[5]
        if not ch: continue
        t = [x[2] * 1024 + x[3] + (0 if x[0] == a[0] else (312 + a[1]) * 1024) for x in q]; e = (311 + a[1]) * 1024; ends = [e + h for h in L]; prev = [h - 1024 for h in L]      # this field's end; the one before
        torn = len(q) == 2 and any(t[0] < z <= t[1] for z in ends); after = min(z - max(t) for z in ends) if not torn else -1; since = min(t) - max(prev); frame = a[2] >= 300 and a[4] == 2      # (2026-12-25: the game writes &FE02 first, every time; the MOS, in a mode change, &FE03: two of those a session on the way into the Supervisor, at any line: fin30's fell on 311)
        near = torn or abs(after) < G or min(abs(z - y) for z in ends + prev for y in t) < G
        if frame: m = fr[a[1]]; m[0] = min(m[0], after); m[1] = min(m[1], since); m[2] += 1; k = near
        else: seen = max((lit.get(a[0] + d, 0) for d in (0, 1)), default=0); ot['pairs'] += 1; ot['in a dark field'] += seen == 0; k = near and seen > 0; ot['near a taking, lit'] += k
        if k: bad += frame or l != 'disc'; notes.append((l, a[0], a[2:], b and b[2:], 'torn' if torn else 'near', 'frame' if frame else 'other'))
for p in (0, 1): m = fr[p]; print(f'the frame, {312 + p}-line fields: {m[2]} changes of the start; before the earliest taking (the last line\'s sync) at the least {m[0] / 16:.1f} us; after the latest one before, {m[1] / 16:.0f} us')
print('jumps, starts, mode changes:', dict(ot))
for n in notes[:8]: print('  ', *n)
for d in sys.argv[2:]:
    n = o = 0
    for l, r in rows(d):
        for p, q in zip(r, r[1:]):
            if p[4] < 0 or p[7] < 0 or q[15] == 0xffff: continue
            n += 1; o += q[15] != ((p[7] & 63) << 9 | (p[4] & 0xE0) << 1)
    bad += o + (n < 20000); print(os.path.basename(d), f'{n} fields, {o} shown from another start than written')
print('START', 'PASS' if not bad and all(m[2] > 100 for m in fr.values()) else f'FAIL ({bad})'); sys.exit(bad > 0)
