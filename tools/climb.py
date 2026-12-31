#!/usr/bin/env python3
"""climb.py NAME [plan|apply|table] : where each block of the game's source goes, the game bank (2 MHz) or main memory (1 MHz), re-picked from profiles.
NAME: the profiled build (bench/prof.sh NAME, tools/climb_prof.py NAME; its snapshot tree-NAME must be of the source as it stands).
The user's ruling (2026-12-22): "Relax all code placement constraints and hill climb"; "focus on the heavy scenes".

Model.  Game code sees both areas always, so a call between them costs nothing more than the areas do: the only cost of a placement is
the 1 MHz clock on what is fetched from main memory, and blocks tied by a branch or a fall-through must go together (clusters).  So the best
placement is a knapsack over clusters, solved exactly by dynamic programming: no annealing is needed.  A block's worth of being in the
bank is, per window, the sum over its instructions of executions x (its cycles in main memory - its cycles in the bank), both from
the opcode's bus cycles and its slow accesses (measured cycles are used to check the bank side: `table` prints the ratio).
Objective: the worst windows' mean (weight 0.6), the heaviest quarter of all windows by cycles a loop (0.3), the random windows (0.1), a loop each.
Held out: the windows are split by order (even / odd); `plan` picks on the even ones and reports the gain on both halves; `apply` picks on all.
Fixed: `low` and `common` blocks, and blocks that write &FE05 or hold a marked rule (LOCK below)."""
import sys, re, json, os, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); NAME = sys.argv[1]; MODE = sys.argv[2] if len(sys.argv) > 2 else 'plan'
T = f'{R}/build/stage/bench/tree-{NAME}/build/min/e'; X = json.load(open(f'{T}/xrefs.json')); B = X['blocks']; XR = X.get('refs') or X.get('xrefs')
S = {m[1]: int(m[2]) for m in re.finditer(r"'(\w+)':(\d+)L?", open(f'{T}/symbols.txt').read())}
src = open(f'{R}/game/exile.6502', encoding='latin-1').read().split('\n')
MARGIN = int(os.environ.get('MARGIN', 24))       # the SUBSQ=1 build needs 24 bytes more than the product
COLDMARGIN = int(os.environ.get('COLDMARGIN', 8))
LOCK = {'mx_go', 'rd_map', 'move_left', 'move_right', 'move_down'}
# opcode -> (bus cycles, instruction bytes, slow accesses when its operand is main memory / zero page / the stack)
BUS = [7,6,2,8,3,3,5,5,3,2,2,2,4,4,6,6, 2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7, 6,6,2,8,3,3,5,5,4,2,2,2,4,4,6,6, 2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7,
       6,6,2,8,3,3,5,5,3,2,2,2,3,4,6,6, 2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7, 6,6,2,8,3,3,5,5,4,2,2,2,5,4,6,6, 2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7,
       2,6,2,6,3,3,3,3,2,2,2,2,4,4,4,4, 2,6,2,6,4,4,4,4,2,5,2,5,5,5,5,5, 2,6,2,6,3,3,3,3,2,2,2,2,4,4,4,4, 2,5,2,5,4,4,4,4,2,4,2,4,4,4,4,4,
       2,6,2,8,3,3,5,5,2,2,2,2,4,4,6,6, 2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7, 2,6,2,8,3,3,5,5,2,2,2,2,4,4,6,6, 2,5,2,8,4,4,6,6,2,4,2,7,4,4,7,7]
LEN = [1,2,1,2,2,2,2,2,1,2,1,2,3,3,3,3, 2,2,1,2,2,2,2,2,1,3,1,3,3,3,3,3, 3,2,1,2,2,2,2,2,1,2,1,2,3,3,3,3, 2,2,1,2,2,2,2,2,1,3,1,3,3,3,3,3] * 2 + \
      [2,2,2,2,2,2,2,2,1,2,1,2,3,3,3,3, 2,2,1,2,2,2,2,2,1,3,1,3,3,3,3,3, 2,2,2,2,2,2,2,2,1,2,1,2,3,3,3,3, 2,2,1,2,2,2,2,2,1,3,1,3,3,3,3,3] + \
      [2,2,2,2,2,2,2,2,1,2,1,2,3,3,3,3, 2,2,1,2,2,2,2,2,1,3,1,3,3,3,3,3] * 2
LEN[0x40] = LEN[0x60] = 1; LEN[0x4C] = LEN[0x6C] = 3; LEN[0x20] = 3
def slow(op, b1, b2):
    """accesses to main memory that are not fetches"""
    lo = op & 0x1F
    if op in (0x20,): return 2
    if op == 0x60: return 2
    if op in (0x48, 0x08, 0x68, 0x28): return 1
    if op == 0x4C or lo == 0x10: return 0
    if lo in (0x04, 0x05, 0x06): return 3 if (op & 0x1F) == 6 and op not in (0x86, 0xA6) else 1
    if lo in (0x14, 0x15, 0x16): return 3 if lo == 0x16 and op not in (0x96, 0xB6) else 1
    if lo in (0x01, 0x11): return 3 if lo == 1 else 2
    if lo in (0x0C, 0x0D, 0x0E, 0x19, 0x1C, 0x1D, 0x1E) and b2 < 0x80: return 3 if lo in (0x0E, 0x1E) and op not in (0x8E, 0xAE, 0xBE) else 1
    return 0
z = np.load(f'{R}/build/stage/bench/prof-{NAME}/win.npz'); A = z['addr']; ix = {int(a): k for k, a in enumerate(A)}; EX = z['ex'].astype(np.float64); CY = z['cy'].astype(np.float64); NL = z['loops'].astype(float); KD = z['kinds']
rom = open(f'{T}/GAME.rom', 'rb').read(); low = open(f'{T}/LOW.bin', 'rb').read(); LO = S['low_start']
def mem(a): return rom[a - 0x8000] if a >= 0x8000 else low[a - LO] if LO <= a < LO + len(low) else 0
# ---- the blocks' addresses and sizes: from their first name to the next block of the same area in the image
names = {}
for k, b in enumerate(B):
    a = min((S[n] for n in b['names'] if n in S), default=None)
    names[k] = a
order = {}
for ar, end in (('hot', None), ('lowhot', S['cold_x_end'])):
    q = sorted((names[k], k) for k, b in enumerate(B) if b['area'] == ar and names[k] is not None)
    ends = [a for a, _ in q[1:]] + [end if end else S.get('gfx_start', min(S[n] for n in ('gf_loops', 'gfx_sync') if n in S))]
    for (a, k), e in zip(q, ends): order[k] = (a, e - a)
penw = {}; chk = [0., 0.]
for k, (a, n) in order.items():
    v = np.zeros(len(NL)); p = a
    if B[k]['code']:
        for i in range(ix[a], ix[a] + n):
            e = EX[:, i]
            if not e.any(): continue
            op = mem(int(A[i])); b2 = mem(int(A[i]) + 2) if LEN[op] == 3 else 0xFF; sl = slow(op, 0, b2); bus = BUS[op]
            hot = bus + 1.5 * sl if sl else bus
            v += e * (2.0 * bus - hot)
            if a >= 0x8000: chk[0] += CY[:, i].sum(); chk[1] += (e * hot).sum()
    penw[k] = v / NL
# ---- clusters: a branch or a fall-through ties two blocks
par = list(range(len(B)))
def f(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for k, b in enumerate(B):
    if b['falls'] and k + 1 < len(B): par[f(k)] = f(k + 1)
for r in XR:
    if r['kind'] == 'branch' and r['fblk'] != r['tblk']: par[f(r['fblk'])] = f(r['tblk'])
C = {}
for k in range(len(B)):
    if B[k]['area'] != 'none': C.setdefault(f(k), []).append(k)
cl = []
for q in C.values():
    ar = {B[k]['area'] for k in q}
    if ar & {'low', 'common'}: continue
    m = [k for k in q if k in order]
    if not m or ar - {'hot', 'lowhot'}: continue
    text = '\n'.join('\n'.join(src[B[k]['start'] - 1:B[k]['end']]) for k in m)
    lock = 'FE05' in text.upper() or any(n in LOCK for k in m for n in B[k]['names']) or not all(B[k]['code'] for k in m)
    cl.append(dict(blocks=m, bytes=sum(order[k][1] for k in m), pen=sum(penw[k] for k in m), hot='hot' in ar, lock=lock, name=B[m[0]]['names'][0], mixed=len(ar) > 1))
cyc = CY.sum(1) / NL; half = np.arange(len(NL)) % 2 == 0
def obj(v, sel):
    w = sel & (KD == 'worst'); r = sel & (KD == 'rand'); h = sel & (cyc >= np.quantile(cyc[sel], .75))
    return .6 * v[w].mean() + .3 * v[h].mean() + .1 * v[r].mean()
free = [c for c in cl if not c['lock'] and not c['mixed']]
HF = S.get('TH_SPDRAW', 0xBFDB) - S['game_end'] - MARGIN; import subprocess
CF = 0x2800 - S['snd_end'] if 'snd_end' in S else int(re.search(r'cold free\s*(\d+)', open(f'{T}/compile.txt', errors='replace').read()).group(1)); CF -= COLDMARGIN
cap = HF + sum(c['bytes'] for c in free if c['hot']); lowneed = sum(c['bytes'] for c in free) - (CF + sum(c['bytes'] for c in free if not c['hot']))
def solve(sel):
    """max value within cap bytes in the bank, and at least lowneed bytes there (what main memory cannot hold)"""
    val = [obj(c['pen'], sel) for c in free]; best = np.full(cap + 1, -1.); best[0] = 0; keep = np.zeros((len(free), cap + 1), bool)
    for i, c in enumerate(free):
        n = c['bytes']
        if n > cap: continue
        t = np.full(cap + 1, -1.); t[n:] = np.where(best[:cap + 1 - n] >= 0, best[:cap + 1 - n] + val[i], -1.); keep[i] = t > best; best = np.maximum(best, t)
    j = lowneed + int(np.argmax(best[max(lowneed, 0):])) if lowneed > 0 else int(np.argmax(best)); s = set()
    for i in range(len(free) - 1, -1, -1):
        if keep[i][j]: s.add(i); j -= free[i]['bytes']
    return s
def gain(s, sel): return sum(obj(free[i]['pen'], sel) for i in s) - sum(obj(c['pen'], sel) for c in free if c['hot'])
al = np.ones(len(NL), bool)
if __name__ == '__main__':
    print(f"{len(cl)} clusters, {len(free)} free to move; bank room {HF} (after {MARGIN}), main memory room {CF}; the model's bank cycles against measured: {chk[1] / chk[0]:.3f}")
    print(f"cost of what is in main memory now (objective, cycles a loop): {sum(obj(c['pen'], al) for c in free if not c['hot']):.0f}")
    if MODE == 'plan':
        s = solve(half); print(f"picked on the even windows: gain there {gain(s, half):.1f} cycles a loop; HELD OUT (odd windows) {gain(s, ~half):.1f}")
    s = solve(al); I = [i for i in s if not free[i]['hot']]; O = [i for i, c in enumerate(free) if c['hot'] and i not in s]
    print(f"picked on all: gain {gain(s, al):.1f} cycles a loop; in {len(I)} clusters {sum(free[i]['bytes'] for i in I)} bytes, out {len(O)} clusters {sum(free[i]['bytes'] for i in O)} bytes")
    for t, L in (('in ', I), ('out', O)):
        for i in sorted(L, key=lambda i: -obj(free[i]['pen'], al)): c = free[i]; print(f"  {t} {c['bytes']:4d} B {obj(c['pen'], al):6.1f}  worst {c['pen'][KD == 'worst'].mean():6.1f} rand {c['pen'][KD == 'rand'].mean():6.1f}  {' '.join(B[k]['names'][0] for k in c['blocks'])[:110]}")
    json.dump(dict(into=[B[k]['names'][0] for i in I for k in free[i]['blocks']], out=[B[k]['names'][0] for i in O for k in free[i]['blocks']]), open(f'{R}/build/stage/climb-{NAME}.json', 'w'))
