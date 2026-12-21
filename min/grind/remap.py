#!/usr/bin/env python3
"""remap.py OLD_E NEW_E PROF OUT: an elkx pcprof (uint64[16][65536][2]) of the build in OLD_E carried onto the build in NEW_E
(both min/build.sh build dirs of the same game: symbols.txt, GAME.rom, LOW.bin), for a re-pick after code changes (the byte
grind) without a new run.  Anchors: labels both builds have, in the same region (bank &8000-&BFFF, the cold area, low);
between consecutive anchors the two instruction streams are aligned by opcode (difflib); a matched instruction takes the old
one's counts and times in all 16 slots; an unmatched one (the grind's new or changed code) takes the count of the instruction
before it in the new stream (straight-line code) and the old profile's mean time an execution of its opcode in its region.
Prints coverage.  Check the profile is of OLD_E as it is now (min/grind/align.py): a tree rebuilt after its profile was
taken (g82's tree-g, rebuilt after its 1-byte fix) makes the remap silently wrong (plan section 83.2)."""
import sys, re, os, difflib, bisect
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from op6502 import T, LEN
OE, NE, PR, OUT = sys.argv[1:5]
rd = lambda f: {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(f).read())}
class B:
    def __init__(s, E):
        s.sym = rd(E + '/symbols.txt'); s.rom = open(E + '/GAME.rom', 'rb').read(); s.low = open(E + '/LOW.bin', 'rb').read(); s.lb = s.sym['low_start']
        s.regions = [(0x8000, 0xC000), (s.sym['cold_start'], s.sym['cold_x_end']), (s.sym['low_start'], s.sym['low_end'])]
    def byte(s, a):
        if a >= 0x8000: return s.rom[a - 0x8000]
        o = a - s.lb; return s.low[o] if 0 <= o < len(s.low) else 0
    def reg(s, a): return next((i for i, (lo, hi) in enumerate(s.regions) if lo <= a < hi), None)
o, n = B(OE), B(NE)
P = np.fromfile(PR, dtype=np.uint64).reshape(16, 65536, 2); out = np.zeros_like(P)
# opcode mean time an execution, by (opcode, region), from the old profile
opm = {}
for ri, (lo, hi) in enumerate(o.regions):
    for a in range(lo, hi):
        c = int(P[:, a, 1].sum())
        if c and o.byte(a) in T: k = (o.byte(a), ri); v = opm.setdefault(k, [0, 0]); v[0] += int(P[:, a, 0].sum()); v[1] += c
# (g83, plan section 83) labels of the images assembled after the game bank share the bank's addresses (the AUX bank's
# share, min/uiaux.6502, and the loader): never anchors.  NOANCH_ROOT = the new build's port tree (its min/ sources)
def _defs(f, seen):
    if f in seen: return set()
    seen.add(f); r = set()
    try: t = open(os.path.join(os.environ.get('NOANCH_ROOT', ''), f), encoding='latin-1').read()
    except OSError: return r
    r |= set(re.findall(r'^\s*\.(\w+)', t, re.M))
    for g in re.findall(r'^\s*INCLUDE\s+"([^"]+)"', t, re.M): r |= _defs(g, seen)
    return r
NOANCH = set()
if os.environ.get('NOANCH_ROOT'):
    for f in ('min/uiaux.6502', 'min/loader.6502'): NOANCH |= _defs(f, set())
anch = sorted((n.sym[k], k) for k in n.sym if k in o.sym and k not in NOANCH and n.reg(n.sym[k]) is not None and n.reg(n.sym[k]) == o.reg(o.sym[k]))
oa_sorted = {ri: sorted(set(o.sym[k] for _, k in anch if o.reg(o.sym[k]) == ri)) for ri in range(3)}
def decode(b, a, e):
    r = []
    while a < e:
        op = b.byte(a)
        if op not in T: break
        r.append((a, op)); a += LEN[T[op][1]]
    return r
st = dict(matched=0, carried=0, execs_old=0, execs_new=0)
done = set()
for j, (na, k) in enumerate(anch):
    if na in done: continue
    done.add(na); ri = n.reg(na)
    ne = next((x for x, _ in anch[j + 1:] if x > na), n.regions[ri][1]); ne = min(ne, n.regions[ri][1])
    ob = o.sym[k]; lst = oa_sorted[ri]; i = bisect.bisect_right(lst, ob); oe = lst[i] if i < len(lst) else o.regions[ri][1]
    if ne - na > 4096 or oe - ob > 4096: continue   # (data runs, not code)
    if ne - na == oe - ob and all(n.byte(na + q) == o.byte(ob + q) for q in range(ne - na)):   # (an unchanged span: by offset, data and all)
        out[:, na:ne, :] = P[:, ob:oe, :]; st['matched'] += ne - na; continue
    ni = decode(n, na, ne); oi = decode(o, ob, oe)
    sm = difflib.SequenceMatcher(None, [x for _, x in ni], [x for _, x in oi], autojunk=False)
    m = {}
    for blk in sm.get_matching_blocks():
        for t in range(blk.size): m[blk.a + t] = oi[blk.b + t][0]
    prev = None
    for t, (a, op) in enumerate(ni):
        if t in m:
            src = m[t]
            if not out[:, a, :].any(): out[:, a, :] = P[:, src, :]; st['matched'] += 1
            prev = a
        elif prev is not None:
            cnt = out[:, prev, 1].copy()
            if cnt.any():
                mm = opm.get((op, ri)); per = mm[0] / mm[1] if mm else (T[op][2] * 8 * (1 if a >= 0x8000 else 2))
                out[:, a, 1] = cnt; out[:, a, 0] = (cnt.astype(np.float64) * per).astype(np.uint64); st['carried'] += 1
            prev = a
st['execs_old'] = int(P[:, :, 1].sum()); st['execs_new'] = int(out[:, :, 1].sum())
out.tofile(OUT); print(f"remap: {st}; executions kept {100 * st['execs_new'] / max(1, st['execs_old']):.2f}%")
