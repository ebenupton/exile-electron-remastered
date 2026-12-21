#!/usr/bin/env python3
"""pickcold.py BUILD [PCPROF] [SLOT]: chooses the blocks of the `cold` area (main RAM below &3000: rarely run code, rarely read data) so that
the game bank fits: writes min/cold.txt (block names, read by min/streams.py through OVERFLOW).

BUILD is a build made with NOGUARD=1 and the current min/cold.txt (its xrefs.json, streams.txt, symbols.txt).
Blocks that branch to each other or fall through into each other move together (a group).  Groups holding a key's
function (function_table: pk_down forces their addresses into the bank) or anything not in the hot stream stay.
With PCPROF (elkx's pcprof dump of a run of this same build: min/h/elkrun.mjs PCPROF=file) no group entered as often
as once in four loops (RATE) is taken, and of the rest those with the least time a byte go first; without, the blocks
the original port tagged cold, then from the end of the source.  Tables stay in the bank unless the earlier port's
tags say they are rarely read.  min/hot.txt names blocks that must stay in the bank (each with its reason there).
Hazard: a block moved alone parts it from its neighbours: code that reads a table through a label in the block
before it (LDY L19A6,X for funny_table_19a7) breaks.  The state compare over the whole trace is the check."""
import json, re, sys, struct, os
B = sys.argv[1]; prof = sys.argv[2] if len(sys.argv) > 2 else None; slot = int(sys.argv[3]) if len(sys.argv) > 3 else 4
R = os.path.dirname(os.path.abspath(__file__))
sym = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(B + '/symbols.txt').read())}
X = json.load(open(B + '/xrefs.json')); blocks = X['blocks']
# each block's address and size: by its first label that the build has
addr = []
for b in blocks:
    a = next((sym[n] for n in b['names'] if n in sym), None); addr.append(a)
mov = [k for k, b in enumerate(blocks) if b['area'] in ('hot', 'lowhot') and addr[k] is not None]
by = sorted(mov, key=lambda k: addr[k]); size = {}
for i, k in enumerate(by):
    if i + 1 < len(by) and blocks[by[i + 1]]['area'] == blocks[k]['area']: e = addr[by[i + 1]]
    else: e = sym['cold_end'] if blocks[k]['area'] == 'lowhot' else sym['gr_v']
    size[k] = e - addr[k]
assert all(0 <= s < 3000 for s in size.values()), [(blocks[k]['names'][:1], s) for k, s in size.items() if not 0 <= s < 3000]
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
src = open(R + '/exile.6502', encoding='latin-1').read()
# a conditional that spans blocks keeps them together (its IF and ENDIF must be in one stream)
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
keyfn = set(re.findall(r'^equb LO\((\w+)\)', src, re.M))
groups = {}
for k in range(len(blocks)): groups.setdefault(find(k), []).append(k)
# time by block (2 MHz cycles x 8, as elkx counts) from the profile: the bank's addresses and cold's
t = {}
if prof:
    raw = open(prof, 'rb').read()
    def cost(a0, a1, sl):
        o = ((sl << 16) | a0) * 16; n = a1 - a0
        v = struct.unpack_from(f'<{2 * n}Q', raw, o); return sum(v[0::2])
    def runs(a, sl): return struct.unpack_from('<Q', raw, ((sl << 16) | a) * 16 + 8)[0]
    loops = max(1, runs(sym['main_loop'], slot) if sym['main_loop'] >= 0x8000 else sum(runs(sym['main_loop'], q) for q in range(16)))
    rate = {k: (runs(addr[k], slot) if addr[k] >= 0x8000 else sum(runs(addr[k], q) for q in range(16))) / loops for k in mov}   # entries a loop (by the block's first address)
    for k in mov:
        t[k] = cost(addr[k], addr[k] + size[k], slot) if addr[k] >= 0x8000 else sum(cost(addr[k], addr[k] + size[k], s) for s in range(16))
cold = set()
if os.path.exists(R + '/../build/min/o/streams.txt'):
    for l in open(R + '/../build/min/o/streams.txt'):
        m = re.match(r'\s*\d+\s+\d+-\s*\d+\s+(\w+)\s+(code|data)\s+(falls)?\s*(.*)$', l)
        if m and m.group(1) in ('cold', 'lowhot'): cold.update(m.group(4).split())
SKIP = set(open(os.environ['SKIP']).read().split()) if os.environ.get('SKIP') else set(open(R + '/hot.txt').read().split()) if os.path.exists(R + '/hot.txt') else set()   # (blocks that must stay in the bank: min/hot.txt)
inbank = sum(size[k] for k in mov if blocks[k]['area'] == 'hot'); total_over = sym['game_end'] - 0xBFE0
cur_low = sum(size[k] for k in mov if blocks[k]['area'] == 'lowhot')
need = total_over + cur_low + int(os.environ.get('MARGIN', '48'))     # bytes that must be cold in all
RATE = float(os.environ.get('RATE', '0.25'))
while True:
    cand = []
    for g, ks in groups.items():
        if any(blocks[k]['area'] not in ('hot', 'lowhot') or addr[k] is None for k in ks): continue      # (low, common: the bank's)
        if any(n in keyfn or n in ('kb_back', 'cf_jmp', 'pk_down') for k in ks for n in blocks[k]['names']): continue
        # data has no time in the profile: a table stays in the bank unless the earlier port's tags say it is rarely
        # read (cold, lowhot) or it is the particles' (which do not run)
        if any(not blocks[k]['code'] and size[k] and not any(n in cold or n in ('particle_stack', 'zero_memory_and_loop_endlessly') for n in blocks[k]['names']) for k in ks): continue
        if any(n in SKIP for k in ks for n in blocks[k]['names']): continue
        sz = sum(size[k] for k in ks)
        if sz == 0: continue
        if prof:
            if max(rate[k] for k in ks) >= RATE: continue     # (entered this often: the bank's, while there is room)
            key = (sum(t[k] for k in ks) / sz, -sz)
        else: key = (0 if all(any(n in cold for n in blocks[k]['names']) for k in ks) else 1, -max(ks))
        cand.append((key, sz, ks))
    if not prof or sum(c[1] for c in cand) >= need or RATE > 1e6: break
    RATE *= 2                   # (not enough rarely entered code to make room: the limit is raised until there is)
cand.sort()
chosen = []; got = 0
for key, sz, ks in cand:
    if got >= need: break
    chosen.append(ks); got += sz
json.dump([[blocks[k]['names'][0] for k in ks if blocks[k]['names']] for ks in chosen], open(B + '/cold.groups.json', 'w'))
names = sorted(n for ks in chosen for k in ks for n in blocks[k]['names'][:1])
open(R + '/cold.txt', 'w').write('\n'.join(names) + '\n')
tt = sum(t.values()) or 1
print(f'cold: {len(names)} blocks, {got} bytes (needed {need})' + (f'; no block entered more than {RATE:g} times a loop' if prof else '') + (f'; {100 * sum(t[k] for ks in chosen for k in ks) / tt:.1f}% of the profiled game time' if prof else ''))
