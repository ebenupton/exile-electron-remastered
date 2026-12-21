#!/usr/bin/env python3
"""repick3.py TREE PROFS [OUT] (plan sections 81, 82: build/min/stage/hot/tools/repick3.py; min/grind/repick.py of plan section 78 with PIN, EXTRA, DATA): the game bank versus the cold area (main memory, 1 MHz) chosen again from profiles.

BUILD: a min/build.sh build dir's tree (TREE: TREE/build/min/e/{symbols.txt,xrefs.json,GAME.rom,LOW.bin}, TREE/min/*).
PROFS: comma list of PCPROF[:WEIGHT[:LOOPS]] (elkx pcprof dumps of runs of THIS build; LOOPS = loops the dump covers,
default from process_keys' count); the objective is sum(weight * cycles a loop).
Groups are min/pickcold.py's (blocks joined by branches, fall-through, a conditional spanning them).  Movable: code-only
groups all of whose blocks are hot or lowhot, none a key function (function_table's LO()), kb_back/cf_jmp/pk_down, or
min/hot.txt's.  A group's cost in each place: per instruction, its measured time where it is; in the other place
the time less (cold -> bank) or plus (bank -> cold) its program-stream bus cycles (fetches and dummy reads at the
code's own addresses: a main-memory cycle costs 2 cycles where a bank cycle costs 1), the per-opcode delta
calibrated on the profile itself where both places have enough executions.  0/1 knapsack on the bank's bytes.
env: FREEB (bank bytes to leave, 2), FREEC (cold bytes to leave, 0), SRCLOW=1 (source-tagged lowhot blocks may move too),
     EXCL (comma list of block names that must not move), SHOW (groups to list, 40)
OUT: writes OUT.cold.txt (min/cold.txt's form) and OUT.hot.txt (source-tagged lowhot blocks moved to the bank) and OUT.json."""
import json, re, sys, os, struct, collections
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from op6502 import T, LEN
TR = sys.argv[1]; E = TR + '/build/min/e'
sym = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(E + '/symbols.txt').read())}
X = json.load(open(E + '/xrefs.json')); blocks = X['blocks']
rom = open(E + '/GAME.rom', 'rb').read(); low = open(E + '/LOW.bin', 'rb').read(); LB = sym['low_start']
def byte(a): return rom[a - 0x8000] if a >= 0x8000 else low[a - LB]
addr = [next((sym[n] for n in b['names'] if n in sym), None) for b in blocks]
# block sizes, per area, by the next block of the same area in address order
def ends(area, last):
    ks = sorted((k for k, b in enumerate(blocks) if b['area'] == area and addr[k] is not None), key=lambda k: addr[k]); sz = {}
    for i, k in enumerate(ks): sz[k] = (addr[ks[i + 1]] if i + 1 < len(ks) else last) - addr[k]
    return sz
# the bank's exile-hot ends where min/gfx.6502 starts: its first label
gfx0 = min(sym[n] for n in re.findall(r'^\.(\w+)', open(TR + '/min/gfx.6502').read(), re.M) if n in sym and sym[n] >= 0x8000)
size = ends('hot', gfx0); size.update(ends('lowhot', sym['cold_x_end']))
bad = [(blocks[k]['names'][0], s) for k, s in size.items() if not 0 <= s < 3000]; assert not bad, bad
# (g83) a block whose label the MIN build does not assemble (its text all under ELSE: the grind's round 2 left choose_route_to_target's
# entry so) has no address: an empty block, not one that pins its group where it is
for k, b in enumerate(blocks):
    if addr[k] is None and b['area'] in ('hot', 'lowhot') and not any(n in sym for n in b['names']): addr[k] = 0; size[k] = 0
par = list(range(len(blocks)))
def find(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
for r in X['refs']:
    if r['kind'] == 'branch' and r['fblk'] != r['tblk']: par[find(r['fblk'])] = find(r['tblk'])
for k in range(len(blocks) - 1):
    if blocks[k]['falls'] and blocks[k]['area'] != 'none':
        j = k + 1
        while j < len(blocks) and blocks[j]['area'] == 'none': j += 1
        if j < len(blocks): par[find(k)] = find(j)
src = open(TR + '/min/exile.6502', 'rb').read().decode('latin-1'); lb = {}
for k, b in enumerate(blocks):
    for i in range(b['start'], b['end'] + 1): lb[i] = k
st = []
for i, l in enumerate(src.split('\n'), 1):
    u = l.split(';')[0].strip().upper()
    if re.match(r'IF\b', u) and 'ENDIF' not in u: st.append(i)
    elif re.match(r'ENDIF\b', u) and st:
        i0 = st.pop()
        if i0 in lb and i in lb:
            for k in range(lb[i0], lb[i] + 1):
                if blocks[k]['area'] != 'none': par[find(k)] = find(lb[i0])
groups = collections.defaultdict(list)
for k in range(len(blocks)): groups[find(k)].append(k)
coldtxt = set(open(TR + '/min/cold.txt').read().split())
keyfn = set(re.findall(r'^equb LO\((\w+)\)', src, re.M)) | {'kb_back', 'cf_jmp', 'pk_down'} | set(open(TR + '/min/hot.txt').read().split()) \
    | set(x for x in os.environ.get('EXCL', '').split(',') if x)
SRCLOW = os.environ.get('SRCLOW') == '1'
# the source's own tags (no cold list): blocks tagged lowhot there stay cold whatever min/cold.txt says
import subprocess, tempfile
_td = tempfile.mkdtemp()
subprocess.run(f"cd {TR} && SRAM=0 KERN=0 OVERFLOW=/nonexistent AREAMAP=cold=hot,kern=hot,kernlo=hot,hot0=hot,lowcold=hot python3 min/streams.py min/exile.6502 {_td} min/low.6502 min/gfx.6502 min/defs.6502 min/part.6502 min/memo.6502 pf/ipc.6502 min/uilow.6502 min/uilow2.6502 min/snd.6502 min/redraw.6502 > {_td}/log 2>&1", shell=True)
_nat = json.load(open(_td + '/xrefs.json'))['blocks']; assert len(_nat) == len(blocks)
def srclow(k): return blocks[k]['area'] == 'lowhot' and _nat[k]['area'] == 'lowhot'
# ---- profiles
PR = []
for spec in sys.argv[2].split(','):
    q = spec.split(':'); a = np.fromfile(q[0], dtype=np.uint64).reshape(16, 65536, 2)
    w = float(q[1]) if len(q) > 1 else 1.0
    loops = float(q[2]) if len(q) > 2 else float(a[4, sym['process_keys'], 1])
    PR.append((q[0], a, w, loops))
def prog_cycles(op, taken_frac=None):
    """program-stream bus cycles (fetch/dummy at the code's addresses) of an instruction"""
    mn, mode, base = T[op]
    if mode == 'rel': return None
    if mn == 'JSR': return 3
    if mn in ('RTS', 'RTI'): return 2
    if mn in ('PHA', 'PHP', 'PLA', 'PLP'): return 2
    if mn == 'JMP': return 3
    return {'imp': 2, 'acc': 2, 'imm': 2, 'zp': 2, 'zpx': 2, 'zpy': 2, 'abs': 3, 'abx': 3, 'aby': 3, 'izx': 2, 'izy': 2, 'ind': 3}[mode]
# instruction lists of movable blocks (decoded linearly from the block's start: blocks are code only)
def insns(k):
    a = addr[k]; e = a + size[k]; out = []
    while a < e:
        op = byte(a)
        if op not in T: break
        out.append((a, op)); a += LEN[T[op][1]]
    return out
# calibration: mean time an execution, by opcode, in the cold area and in the bank (game code: slot 4, below the sound tick)
cold_lo, cold_hi = sym['cold_start'], sym['cold_x_end']; bank_lo, bank_hi = 0x8000, gfx0
cal = collections.defaultdict(lambda: [0.0, 0, 0.0, 0])
_, A0, _, _ = PR[0]
for a in range(cold_lo, cold_hi):
    n = int(A0[:, a, 1].sum())
    if n and byte(a) in T: c = cal[byte(a)]; c[0] += A0[:, a, 0].sum() / 8.0; c[1] += n
for a in range(bank_lo, bank_hi):
    n = int(A0[4, a, 1])
    if n and byte(a) in T: c = cal[byte(a)]; c[2] += A0[4, a, 0] / 8.0; c[3] += n
DELTA = {}
for op, (tc, nc, tb, nb) in cal.items():
    if T[op][1] == 'rel': continue
    if nc > 2000 and nb > 2000: DELTA[op] = tc / nc - tb / nb
def delta(op): return DELTA.get(op, prog_cycles(op) + 0.25)
if os.environ.get('CAL'):
    for op in sorted(cal, key=lambda o: -(cal[o][1] + cal[o][3])):
        tc, nc, tb, nb = cal[op]; mn, mode, base = T[op]
        if mode == 'rel': continue
        print(f"{mn} {mode:4s} base {base}  cold {tc / max(nc, 1):5.2f} ({nc})  bank {tb / max(nb, 1):5.2f} ({nb})  delta {DELTA.get(op, float('nan')):5.2f} model {prog_cycles(op)}")
# group costs: (cost in bank, cost in cold) a loop, weighted over the profiles
def gcost(ks):
    cb = cc = 0.0; per = []
    for (nm, a, w, loops) in PR:
        b = c = 0.0
        for k in ks:
            here = blocks[k]['area']
            for (pc, op) in insns(k):
                n = float(a[:, pc, 1].sum()) if pc < 0x8000 else float(a[4, pc, 1])
                if not n: continue
                t = (float(a[:, pc, 0].sum()) if pc < 0x8000 else float(a[4, pc, 0])) / 8.0
                if T[op][1] == 'rel':
                    if here == 'hot': tb, tc = t, 2 * t + 0.5 * n
                    else: tb, tc = (t - 0.5 * n) / 2, t
                else:
                    d = delta(op) * n
                    if here == 'hot': tb, tc = t, t + d
                    else: tb, tc = t - d, t
                b += tb; c += tc
        per.append((b / loops, c / loops)); cb += w * b / loops; cc += w * c / loops
    return cb, cc, per
G = []
PIN = set(open(os.environ['PIN']).read().split()) if os.environ.get('PIN') else set()
SKIP = []
def skip(ks, why):
    if any(n in PIN for k in ks for n in blocks[k]['names'][:1]): SKIP.append(([blocks[k]['names'][0] for k in ks], [blocks[k]['area'] for k in ks], why))
for g, ks in groups.items():
    if any(blocks[k]['area'] not in ('hot', 'lowhot') or addr[k] is None or k not in size for k in ks): skip(ks, 'area'); continue
    if any(not blocks[k]['code'] for k in ks if size[k]): skip(ks, 'data'); continue
    if any(n in keyfn for k in ks for n in blocks[k]['names']): skip(ks, 'keyfn'); continue
    if not SRCLOW and any(srclow(k) for k in ks): skip(ks, 'srclow'); continue
    sz = sum(size[k] for k in ks)
    if not sz: continue
    areas = {blocks[k]['area'] for k in ks}
    if len(areas) > 1: skip(ks, 'mixed'); continue
    cb, cc, per = gcost(ks)
    G.append(dict(ks=ks, sz=sz, hot=('hot' in areas), cb=cb, cc=cc, per=per, names=[blocks[k]['names'][0] for k in ks], src=any(srclow(k) for k in ks),
                  pin=any(blocks[k]['names'][0] in PIN for k in ks), bsz={blocks[k]['names'][0]: size[k] for k in ks}, bcost={blocks[k]['names'][0]: gcost([k])[:2] for k in ks}))
if PIN:
    print(f"pinned groups {sum(g['pin'] for g in G)}: {sum(g['sz'] for g in G if g['pin'])} bytes, of which cold now {sum(g['sz'] for g in G if g['pin'] and not g['hot'])} bytes, penalty now {sum(g['cc'] - g['cb'] for g in G if g['pin'] and not g['hot']):.1f} cyc/loop")
    for nm_, ar, why in SKIP: print(f"  pinned block in an unmovable group ({why}): {nm_[:6]} {ar[:6]}")
if os.environ.get('DUMP'): json.dump([{k: v for k, v in g.items() if k != 'ks'} for g in G], open(os.environ['DUMP'], 'w'))
# DATA (hot: lever 1): a file of data blocks of the bank that may go to the cold area, 'name size cost' (cost: cycles a loop
# of 1 MHz penalty if they do, on the objective's profile); each a movable item of its own
if os.environ.get('DATA'):
    nk = {n: k for k, b in enumerate(blocks) for n in b['names'][:1]}
    for l in open(os.environ['DATA']):
        f = l.split()
        if not f or f[0].startswith('#'): continue
        ks_ = [nk[q] for q in f[0].split('+')]; k = ks_[0]; sz = int(f[1]); cs = [float(x) for x in f[2:]]   # (a+b+c: blocks that move together, in order)
        cs = cs + [cs[-1]] * (len(PR) - len(cs)) if len(cs) < len(PR) else cs[:len(PR)]   # (a cost a profile, in PROFS' order)
        c = sum(w * cj for (nm_, a_, w, l_), cj in zip(PR, cs))
        # (g84) a DATA run already in the cold area (min/cold.txt names its first block) is cold now: before, every DATA run was
        # taken to be in the bank, which overstated the bank's room by the runs already moved (2,638 bytes since section 82)
        G.append(dict(ks=ks_, sz=sz, hot=blocks[k]['names'][0] not in coldtxt, cb=0.0, cc=c, per=[(0.0, cj) for cj in cs], names=[blocks[q]['names'][0] for q in ks_], src=False, pin=False, data=True, bsz={f[0]: sz}, bcost={f[0]: (0.0, c)}))
FREEB = int(os.environ.get('FREEB', '2')); FREEC = int(os.environ.get('FREEC', '0'))
bank_free = 0xBFDB - sym['game_end']
cold_free = int(re.search(r'cold free\s*(-?\d+)', open(E + '/compile.txt').read()).group(1))
hot_now = sum(g['sz'] for g in G if g['hot']); tot = sum(g['sz'] for g in G)
cap = hot_now + bank_free - FREEB
lowcap = hot_now - (cold_free - FREEC)   # (the bank must keep at least this much: the cold area's room)
# knapsack: maximise the saving (cc - cb) of the groups in the bank within cap bytes
val = [g['cc'] - g['cb'] for g in G]
# pins: every pinned group in the bank; the bank's room for the rest is what is left (EXTRA: bank bytes a grind would free)
EXTRA = int(os.environ.get('EXTRA', '0'))
pin_sz = sum(g['sz'] for g in G if g['pin']); cap += EXTRA - pin_sz; lowcap -= pin_sz
if PIN: print(f"pinned {pin_sz} bytes; room left for the rest of the movable code {cap} bytes (EXTRA {EXTRA}); the cold area's room forces at least {lowcap}")
if cap < 0: print(f"SHORTFALL: the pinned groups alone exceed the bank's room for movable code by {-cap} bytes"); sys.exit(0)
G_all = G; G = [g for g in G if not g['pin']]; val = [g['cc'] - g['cb'] for g in G]
dp = np.full(cap + 1, -1e18); dp[0] = 0.0; keep = np.zeros((len(G), cap + 1), dtype=bool)   # (exact sums: the cold area's room is a lower bound)
for i, g in enumerate(G):
    s = g['sz']
    if s > cap: continue
    cand = np.full(cap + 1, -1e18); cand[s:] = dp[:cap + 1 - s] + val[i]
    take = cand > dp; keep[i] = take; dp = np.where(take, cand, dp)
lo = max(0, lowcap); assert lo <= cap, ('no room', lo, cap); c = lo + int(np.argmax(dp[lo:])); H = set()
for i in range(len(G) - 1, -1, -1):
    if keep[i][c]: H.add(i); c -= G[i]['sz']
PG = [g for g in G_all if g['pin']]
hot_new = sum(G[i]['sz'] for i in H) + pin_sz; hot_now_np = sum(g['sz'] for g in G if g['hot'])
pin_now = sum(g['cb'] if g['hot'] else g['cc'] for g in PG); pin_new = sum(g['cb'] for g in PG)
print(f"pinned groups: {pin_now:.0f} -> {pin_new:.0f} cycles a loop ({pin_new - pin_now:+.0f}); cold now {sum(g['sz'] for g in PG if not g['hot'])} bytes")
_ch = {id(G[i]) for i in H}; G = G_all; H = {i for i, g in enumerate(G) if g['pin'] or id(g) in _ch}; hot_now = sum(g['sz'] for g in G if g['hot'])
now = sum(g['cb'] if g['hot'] else g['cc'] for g in G); new = sum(G[i]['cb'] if i in H else G[i]['cc'] for i in range(len(G)))
print(f"movable groups {len(G)} ({tot} bytes; {hot_now} in the bank now); bank free {bank_free}, cold free {cold_free}; cap {cap}")
print(f"objective (weighted cycles a loop in movable code): now {now:.0f} -> {new:.0f} ({new - now:+.0f}); bank bytes {hot_now} -> {hot_new} ({hot_new - hot_now:+d}); cold change {hot_now - hot_new:+d}")
for j, (nm, a, w, loops) in enumerate(PR):
    n0 = sum(g['per'][j][0] if g['hot'] else g['per'][j][1] for g in G); n1 = sum(G[i]['per'][j][0] if i in H else G[i]['per'][j][1] for i in range(len(G)))
    print(f"  {os.path.basename(nm)} (w {w}, {loops:.0f} loops): {n0:.0f} -> {n1:.0f} cycles a loop ({n1 - n0:+.0f})")
SHOW = int(os.environ.get('SHOW', '40'))
ins = sorted((i for i in H if not G[i]['hot']), key=lambda i: -(G[i]['cc'] - G[i]['cb']))
outs = sorted((i for i in range(len(G)) if G[i]['hot'] and i not in H), key=lambda i: -(G[i]['cc'] - G[i]['cb']))
print(f"into the bank: {len(ins)} groups, {sum(G[i]['sz'] for i in ins)} bytes, saving {sum(G[i]['cc'] - G[i]['cb'] for i in ins):.0f}")
for i in ins[:SHOW]: g = G[i]; print(f"   + {g['names'][0]:44s} {g['sz']:4d} B  {g['cc'] - g['cb']:7.1f} cyc/loop  ({len(g['ks'])} blocks){' SRC' if g['src'] else ''}  per-prof " + ' '.join(f"{p[1] - p[0]:.1f}" for p in g['per']))
print(f"out to the cold area: {len(outs)} groups, {sum(G[i]['sz'] for i in outs)} bytes, cost {sum(G[i]['cc'] - G[i]['cb'] for i in outs):.0f}")
for i in outs[:SHOW]: g = G[i]; print(f"   - {g['names'][0]:44s} {g['sz']:4d} B  {g['cc'] - g['cb']:7.1f} cyc/loop  ({len(g['ks'])} blocks)  per-prof " + ' '.join(f"{p[1] - p[0]:.1f}" for p in g['per']))
left = sorted((i for i in range(len(G)) if not G[i]['hot'] and i not in H), key=lambda i: -(G[i]['cc'] - G[i]['cb']) / G[i]['sz'])[:12]
print("warmest left cold: " + ', '.join(f"{G[i]['names'][0]} {G[i]['sz']}B {G[i]['cc'] - G[i]['cb']:.1f}" for i in left))
if len(sys.argv) > 3:
    O = sys.argv[3]
    cold_names = set(coldtxt)
    for i in range(len(G)):
        g = G[i]; names = [blocks[k]['names'][0] for k in g['ks']]
        if i in H: cold_names -= set(names)
        elif not g['src']: cold_names |= set(names)
    # (g84) every block of the source's lowhot tag that the pick keeps in the bank, not only those it moves there now: before, a
    # block min/banked.txt had already put in the bank (its area hot, so not 'src') was left out of the new list and went cold unseen
    hotsrc = sorted(blocks[k]['names'][0] for i in H for k in G[i]['ks'] if _nat[k]['area'] == 'lowhot')
    # keep min/cold.txt's order for names already there, new names appended sorted
    old = open(TR + '/min/cold.txt').read().split(); out = [n for n in old if n in cold_names] + sorted(cold_names - set(old))
    open(O + '.cold.txt', 'w').write('\n'.join(out) + '\n'); open(O + '.hot.txt', 'w').write('\n'.join(hotsrc) + ('\n' if hotsrc else ''))
    json.dump(dict(ins=[G[i]['names'] for i in ins], outs=[G[i]['names'] for i in outs]), open(O + '.json', 'w'))
    print(f"-> {O}.cold.txt ({len(out)} names), {O}.hot.txt ({len(hotsrc)})")
