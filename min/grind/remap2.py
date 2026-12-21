#!/usr/bin/env python3
"""remap2.py OLD_E NEW_E PROF OUT: as min/grind/remap.py, but every label both builds have is an anchor wherever it is (bank, cold
area or low), so code the placement moved between the bank and the cold area keeps its counts (remap.py anchors only within a region:
a block moved since the profile's build lost its counts, e.g. handle_nest_dweller's on bbfull).  The segment from a label to the next
label of its own build is aligned by opcode with the same label's segment in the other (difflib); matched instructions take the old
counts and times (a time scaled x2 / x0.5 for a move to / from main memory); unmatched ones the count of the one before them."""
import sys, re, os, difflib, bisect, numpy as np
sys.path.insert(0, '/Users/ebenupton/exile/port4/min/grind'); from op6502 import T, LEN
OE, NE, PR, OUT = sys.argv[1:5]
class B:
    def __init__(s, E):
        s.sym = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(E + '/symbols.txt').read())}
        s.rom = open(E + '/GAME.rom', 'rb').read(); s.low = open(E + '/LOW.bin', 'rb').read(); s.lb = s.sym['low_start']
        s.regions = [(0x8000, s.sym['game_end']), (s.sym['cold_start'], s.sym['cold_x_end']), (s.sym['low_start'], s.sym['low_end'])]
        s.labs = sorted(set(v for v in s.sym.values() if any(a <= v < b for a, b in s.regions)))
    def reg(s, a): return next(((x, y) for x, y in s.regions if x <= a < y), None)
    def byte(s, a): return s.rom[a - 0x8000] if a >= 0x8000 else (s.low[a - s.lb] if 0 <= a - s.lb < len(s.low) else 0)
    def seg(s, a):   # instructions from a to the next label (or the region's end)
        r = s.reg(a); i = bisect.bisect_right(s.labs, a); e = min(s.labs[i] if i < len(s.labs) else r[1], r[1]); out = []
        while a < e:
            op = s.byte(a)
            if op not in T: break
            out.append((a, op)); a += LEN[T[op][1]]
        return out
o, n = B(OE), B(NE)
P = np.fromfile(PR, dtype=np.uint64).reshape(16, 65536, 2); Q = np.zeros_like(P)
def get(a): return P[4, a].copy() if a >= 0x8000 else P[:, a].sum(0)
def put(a, v):
    if a >= 0x8000: Q[4, a] = v
    else: Q[:, a] = 0; Q[0, a] = v
oname = {}
for k, v in o.sym.items(): oname.setdefault(k, v)
done = set(); matched = carried = 0
for k, na in sorted(n.sym.items(), key=lambda kv: kv[1]):
    if na in done or not n.reg(na) or k not in o.sym or not o.reg(o.sym[k]): continue
    oa = o.sym[k]; so, sn = o.seg(oa), n.seg(na); done.add(na)
    sm = difflib.SequenceMatcher(a=[x[1] for x in so], b=[x[1] for x in sn], autojunk=False); mp = {}
    for i, j, m in sm.get_matching_blocks():
        for t in range(m): mp[j + t] = i + t
    prev = None
    for j, (a, op) in enumerate(sn):
        if j in mp:
            v = get(so[mp[j]][0])
            if (so[mp[j]][0] >= 0x8000) != (a >= 0x8000): v = v.copy(); v[0] = int(v[0] * (0.5 if a >= 0x8000 else 2))
            matched += 1
        else:
            v = prev.copy() if prev is not None else np.zeros(2, dtype=np.uint64); v[0] = v[1] * 3 * 8 * (1 if a >= 0x8000 else 2); carried += 1
        put(a, v); prev = v
# the sound tick and anything outside the regions: as it was (same addresses)
for a in range(0x10000):
    if not n.reg(a): Q[:, a] = P[:, a]
Q.tofile(OUT)
e0 = sum(int(get(a)[1]) for a in range(0x10000) if o.reg(a)); e1 = int(sum(Q[4, 0x8000:, 1]) + sum(Q[:, :0x8000, 1].sum(0)[a] for r in n.regions[1:] for a in range(*r)))
print(f'remap2: matched {matched}, carried {carried}; executions kept {100 * e1 / max(1, e0):.2f}%')
