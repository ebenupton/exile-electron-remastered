#!/usr/bin/env python3
"""refill.py BUILD PCPROF [OUT]: the bank's free bytes refilled with the warmest cold code (min/grind/README.md:
"bytes a round frees in the bank should be refilled with the warmest cold blocks").  BUILD is a build of
min/build.sh (its symbols.txt, xrefs.json), PCPROF elkx's per-address profile of a run of that build
(PCPROF=file node min/h/elkrun.mjs).  Cold blocks are grouped as min/pickcold.py groups them (blocks that branch or
fall into each other, or share a conditional, move together); a group of code only is priced by its time in main
memory (2 MHz cycles a loop); the dearest a byte come back until the bank has FREE bytes left (default 48).
Data stays where it is.  With OUT: the new cold list (min/cold.txt's names less those that come back)."""
import json, re, sys, struct, os
B = sys.argv[1]; prof = sys.argv[2]; out = sys.argv[3] if len(sys.argv) > 3 else None
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); FREE = int(os.environ.get('FREE', '48'))
sym = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(B + '/symbols.txt').read())}
X = json.load(open(B + '/xrefs.json')); blocks = X['blocks']
addr = [next((sym[n] for n in b['names'] if n in sym), None) for b in blocks]
cold = sorted((k for k, b in enumerate(blocks) if b['area'] == 'lowhot' and addr[k] is not None), key=lambda k: addr[k]); size = {}
for i, k in enumerate(cold): size[k] = (addr[cold[i + 1]] if i + 1 < len(cold) else sym['cold_x_end']) - addr[k]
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
src = open(R + '/exile.6502', 'rb').read().decode('latin-1'); lb = {}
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
raw = open(prof, 'rb').read()
def cost(a0, a1): return sum(sum(struct.unpack_from(f'<{2 * (a1 - a0)}Q', raw, ((sl << 16) | a0) * 16)[0::2]) for sl in range(16)) / 8
def runs(a, sl=None): return sum(struct.unpack_from('<Q', raw, ((s << 16) | a) * 16 + 8)[0] for s in ((sl,) if sl is not None else range(16)))
loops = runs(sym['process_keys'], 4)
groups = {}
for k in range(len(blocks)): groups.setdefault(find(k), []).append(k)
G = []
for ks in groups.values():
    if any(blocks[k]['area'] != 'lowhot' or addr[k] is None for k in ks): continue
    sz = sum(size[k] for k in ks)
    if not sz or not all(blocks[k]['code'] for k in ks): continue
    t = sum(cost(addr[k], addr[k] + size[k]) for k in ks) / loops
    G.append((t / sz, t, sz, max(runs(addr[k]) for k in ks) / loops, [blocks[k]['names'][0] for k in ks if blocks[k]['names']]))
G.sort(reverse=True)
room = 0xBFDB - sym['game_end'] - FREE; back = []; got = 0
for g in G:
    if g[1] <= 0: break
    if got + g[2] <= room: back.append(g); got += g[2]
allcold = sum(cost(addr[k], addr[k] + size[k]) for k in cold) / loops
print(f"{loops} loops; cold code and data: {sum(size.values())} bytes, {allcold:.0f} cycles a loop in it; the bank has {0xBFDB - sym['game_end']} bytes free")
print(f"coming back: {len(back)} groups, {got} bytes, {sum(g[1] for g in back):.0f} cycles a loop of main-memory time:")
for r, t, sz, rate, names in back: print(f"  {names[0]:40s} {sz:4d} bytes  {t:7.1f} cycles a loop  entered {rate:5.2f} a loop" + (f"  (+ {len(names) - 1} blocks)" if len(names) > 1 else ''))
rest = [g for g in G if g not in back and g[1] > 0][:8]
print("the warmest left cold: " + ', '.join(f"{g[4][0]} {g[2]}B {g[1]:.1f}" for g in rest))
if out:
    gone = {n for g in back for n in g[4]}; names = [n for n in open(R + '/cold.txt').read().split() if n not in gone]
    open(out, 'w').write('\n'.join(names) + '\n'); print(f"-> {out}: {len(names)} blocks cold")
