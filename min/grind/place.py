#!/usr/bin/env python3
"""place.py TREE PCPROF [OUT]: diagnose (and with OUT: write) the choice of cold blocks for the build in
TREE/build/min/e (built with the cold list it has), from elkx's whole-game pcprof of that build.  Grouping as
min/pickcold.py's (blocks that branch or fall into each other, or share a conditional, move together)."""
import json, re, sys, struct, os, collections
T = sys.argv[1]; B = T + '/build/min/e'; prof = sys.argv[2]; out = sys.argv[3] if len(sys.argv) > 3 else None
R = T + '/min'
sym = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(B + '/symbols.txt').read())}
X = json.load(open(B + '/xrefs.json')); blocks = X['blocks']
addr = [next((sym[n] for n in b['names'] if n in sym), None) for b in blocks]
mov = [k for k, b in enumerate(blocks) if b['area'] in ('hot', 'lowhot') and addr[k] is not None]
by = sorted(mov, key=lambda k: addr[k]); size = {}
for i, k in enumerate(by):
    if i + 1 < len(by) and blocks[by[i + 1]]['area'] == blocks[k]['area']: e = addr[by[i + 1]]
    else: e = sym['cold_end'] if blocks[k]['area'] == 'lowhot' else sym['gr_v']
    size[k] = e - addr[k]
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
src = open(R + '/exile.6502', 'rb').read().decode('latin-1')
lb = {}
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
def min_side(text):
    """the source as the Electron build assembles it: the oracle's side of each multi-line IF MIN dropped"""
    out, stk = [], []
    for l in text.split('\n'):
        u = l.split(';')[0].strip().upper()
        if re.match(r'IF\b', u) and 'ENDIF' not in u:
            m = re.match(r'IF\s+MIN\s*(=\s*(\d))?\s*$', u); stk.append(('min' if not m.group(1) or m.group(2) == '1' else 'or') if m else 'x')
        elif re.match(r'ELSE\b', u) and stk and 'ENDIF' not in u: stk[-1] = {'min': 'or', 'or': 'min'}.get(stk[-1], 'x')
        elif re.match(r'ENDIF\b', u) and stk: stk.pop()
        elif 'or' not in stk: out.append(l)
    return '\n'.join(out)
# a key's function must be in the bank (function_table_h: seven bits of its high byte): the names the Electron's
# tables hold (since the stubs, p_kf_*, only key_just_rts: the stubs are in its block)
keyfn = set(re.findall(r'^equb LO\((\w+)\)', min_side(src), re.M))
groups = {}
for k in range(len(blocks)): groups.setdefault(find(k), []).append(k)
raw = open(prof, 'rb').read()
def cost(a0, a1):
    t = 0
    for sl in ((4,) if a0 >= 0x8000 else range(16)):
        v = struct.unpack_from(f'<{2 * (a1 - a0)}Q', raw, ((sl << 16) | a0) * 16); t += sum(v[0::2])
    return t / 8
def runs(a): return sum(struct.unpack_from('<Q', raw, ((sl << 16) | a) * 16 + 8)[0] for sl in ((4,) if a >= 0x8000 else range(16)))
loops = runs(sym['main_loop'])
rate = {k: runs(addr[k]) / loops for k in mov}; t = {k: cost(addr[k], addr[k] + size[k]) / loops for k in mov}
pins = set(open(R + '/hot.txt').read().split()) if os.path.exists(R + '/hot.txt') else set()
G = []
for g, ks in groups.items():
    if any(blocks[k]['area'] not in ('hot', 'lowhot') or addr[k] is None for k in ks): continue
    sz = sum(size[k] for k in ks)
    if not sz: continue
    why = None
    if any(n in keyfn or n in ('kb_back', 'cf_jmp', 'pk_down') for k in ks for n in blocks[k]['names']): why = 'key function'
    elif any(n in pins for k in ks for n in blocks[k]['names']): why = 'pinned'
    elif any(not blocks[k]['code'] and size[k] for k in ks): why = 'data'
    G.append(dict(ks=ks, sz=sz, rate=max(rate[k] for k in ks), t=sum(t[k] for k in ks), why=why, cold=all(blocks[k]['area'] == 'lowhot' for k in ks),
                  name=blocks[min(ks)]['names'][0] if blocks[min(ks)]['names'] else '?'))
json.dump([dict(name=g['name'], names=[blocks[k]['names'][0] for k in g['ks'] if blocks[k]['names']], sz=g['sz'], rate=g['rate'], t=g['t'], why=g['why'], cold=g['cold']) for g in G], open(B + '/groups.json', 'w'))
# ---- the choice.  Every group has a price for being cold, in cycles a loop: code, its time in the bank times
# (COLDK - 1); data, its direct accesses a loop (the profile's executions of the instructions whose operand is in
# it) times DATAK; data whose address is taken (a pointer may read it) stays.  Key functions and pins stay.  The
# cheapest per byte go cold until the bank has FREE bytes free.
COLDK = float(os.environ.get('COLDK', '1.58')); DATAK = float(os.environ.get('DATAK', '1.3')); FREE = int(os.environ.get('FREE', '48'))
ins = json.load(open(os.environ.get('INSNS', os.path.join(os.path.dirname(T.rstrip('/')), 'insns.json'))))['insns']
gof = {}
for gi, g in enumerate(G):
    for k in g['ks']: gof[k] = gi
ent = sorted((addr[k], addr[k] + size[k], k) for k in mov)
import bisect
st_ = [e[0] for e in ent]
def blk_at(a):
    i = bisect.bisect_right(st_, a) - 1
    return ent[i][2] if i >= 0 and ent[i][0] <= a < ent[i][1] else None
for g in G: g['acc'] = 0.0
for r in ins:
    if r['seg'] == 'BOOT' or r['mode'] not in ('abs', 'abx', 'aby') or r['mn'] in ('JSR', 'JMP'): continue
    o = int(r['bytes'][2:4], 16) | int(r['bytes'][4:6], 16) << 8
    k = blk_at(o)
    if k is None and r['mode'] != 'abs':
        k = next((blk_at(o + d) for d in (1, 2, 4, 8, 16, 32, 64, 128, 255) if blk_at(o + d) is not None), None)
    if k is not None and k in gof and not blocks[k]['code']:
        G[gof[k]]['acc'] += runs(int(r['addr'], 16)) / loops * (3 if r['mn'] in ('INC', 'DEC', 'ASL', 'LSR', 'ROL', 'ROR') else 1)
taken = set(re.findall(r'#\s*(?:LO|HI)\(\s*(\w+)', src)) | set(re.findall(r'equw\s+(\w+)', src, re.I))
# layout dependencies (hazards.py): short chains of blocks that must share an area are one unit
hz = os.path.join(os.path.dirname(T.rstrip('/')), 'hazards.json')
byname = {blocks[k]['names'][0]: k for k in mov if blocks[k]['names']}
unit = list(range(len(G)))
def ufind(a):
    while unit[a] != a: unit[a] = unit[unit[a]]; a = unit[a]
    return a
if os.path.exists(hz):
    for chain in json.load(open(hz)):
        ks = [byname[n] for n in chain if n in byname]
        if 2 <= len(ks) <= int(os.environ.get('CHAIN', '3')):
            for k in ks[1:]: unit[ufind(gof[k])] = ufind(gof[ks[0]])
U = collections.defaultdict(list)
for gi in range(len(G)): U[ufind(gi)].append(G[gi])
units = []
for gs in U.values():
    sz = sum(g['sz'] for g in gs); stay = None; price = 0.0
    for g in gs:
        if g['why'] in ('key function', 'pinned'): stay = g['why']
        elif g['why'] == 'data':
            if any(n in taken for k in g['ks'] for n in blocks[k]['names']): stay = 'data, address taken'
            price += g['acc'] * DATAK + (g['t'] / (COLDK if g['cold'] else 1)) * (COLDK - 1)
        else: price += (g['t'] / (COLDK if g['cold'] else 1)) * (COLDK - 1)
    units.append(dict(gs=gs, sz=sz, stay=stay, price=price, rate=max(g['rate'] for g in gs), name=gs[0]['name']))
allsz = sum(u['sz'] for u in units); room = 0xBFE0 - sym['game_end'] + sum(g['sz'] for g in G if not g['cold'])
need = allsz - (room - FREE)
units.sort(key=lambda u: (u['stay'] is not None, u['price'] / u['sz']))
cold, got = [], 0
for u in units:
    if got >= need or u['stay']: break
    cold.append(u); got += u['sz']
inb = [u for u in units if u not in cold]
warm = [u for u in cold if u['rate'] >= 0.9 and not any(g['why'] == 'data' for g in u['gs'])]
coldroom = 0x3000 - sym['cold_start']
print(f"cold will hold {got} of {coldroom} bytes ({coldroom - got} free below &3000)" + ("  ** DOES NOT FIT **" if got > coldroom else ''))
print(f"choice: {len(cold)} units cold, {got} bytes (needed {need} for {FREE} free); price {sum(u['price'] for u in cold):.0f} cycles a loop; "
      f"of them entered every loop: {len(warm)} units, {sum(u['sz'] for u in warm)} bytes, {sum(u['price'] for u in warm):.0f} cycles: " + ', '.join(f"{u['name']} {u['sz']}" for u in warm))
print("  data going cold: " + ', '.join(f"{u['name']} {u['sz']}B acc {sum(g['acc'] for g in u['gs']):.1f}" for u in cold if any(g['why'] == 'data' for g in u['gs']) and u['sz'] >= 16))
print("  dearest cold: " + ', '.join(f"{u['name']} {u['sz']}B {u['price'] / u['sz']:.2f}" for u in cold[-6:]) + "; cheapest in the bank: " + ', '.join(f"{u['name']} {u['sz']}B {u['price'] / u['sz']:.2f}" for u in inb[:6] if not u['stay']))
if out:
    names = sorted(blocks[k]['names'][0] for u in cold for g in u['gs'] for k in g['ks'] if blocks[k]['names'])
    open(out, 'w').write('\n'.join(names) + '\n'); print(f"-> {out} ({len(names)} blocks)")
sys.exit(0)
tot = sum(g['sz'] for g in G); bankroom = 0xBFE0 - sym['game_end'] + sum(g['sz'] for g in G if not g['cold'])
print(f"{len(G)} groups, {tot} bytes; the bank has room for {bankroom} of them (now {0xBFE0 - sym['game_end']} free)")
for lab, f in (('movable, entered < 0.25 a loop', lambda g: not g['why'] and g['rate'] < 0.25), ('movable, 0.25 .. 1', lambda g: not g['why'] and 0.25 <= g['rate'] < 0.9),
               ('movable, >= 0.9 a loop', lambda g: not g['why'] and g['rate'] >= 0.9), ('key function', lambda g: g['why'] == 'key function'),
               ('data', lambda g: g['why'] == 'data'), ('pinned', lambda g: g['why'] == 'pinned')):
    gs = [g for g in G if f(g)]
    print(f"  {lab}: {len(gs)} groups, {sum(g['sz'] for g in gs)} bytes ({sum(g['sz'] for g in gs if g['cold'])} now cold), {sum(g['t'] for g in gs):.0f} cycles a loop")
big = sorted([g for g in G if not g['why'] and g['rate'] >= 0.9 and g['cold']], key=lambda g: -g['sz'])[:14]
print('  largest cold groups entered every loop: ' + ', '.join(f"{g['name']} {g['sz']}B/{len(g['ks'])}blk rate {g['rate']:.2f} t {g['t']:.0f}" for g in big))
kf = sorted([g for g in G if g['why'] == 'key function'], key=lambda g: g['t'] / g['sz'])[:12]
print('  key-function groups, coolest: ' + ', '.join(f"{g['name']} {g['sz']}B t {g['t']:.2f}" for g in kf))
dt = sorted([g for g in G if g['why'] == 'data'], key=lambda g: -g['sz'])[:25]
print('  data groups: ' + ', '.join(f"{g['name']} {g['sz']}B{' (cold)' if g['cold'] else ''}" for g in dt))
