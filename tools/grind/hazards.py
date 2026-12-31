#!/usr/bin/env python3
"""hazards.py [GRIND] [COLDLIST...]: layout dependencies between blocks of game/exile.6502: an operand that names
one block's label but whose address (or, for an indexed access, whose reach by the range analysis's index) lies in
another block.  Such blocks must stay next to each other, i.e. in the same area (the bank or cold), with every
block between them.  With cold lists: which dependencies each list splits."""
import json, re, sys, os, bisect, collections
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
G = sys.argv[1] if len(sys.argv) > 1 else ROOT + '/build/stage/grind'
B = G + '/port/build/min/e'
J = json.load(open(G + '/insns.json'))
sym = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(B + '/symbols.txt').read())}
X = json.load(open(B + '/xrefs.json')); blocks = X['blocks']
ent = sorted((sym[b['names'][0]], k) for k, b in enumerate(blocks) if b['names'] and b['names'][0] in sym and b['area'] != 'none')
starts = [e[0] for e in ent]
def blk(a):
    i = bisect.bisect_right(starts, a) - 1
    return ent[i][1] if i >= 0 else None
def rng(v):
    if v is None or v == '?': return None
    m = re.match(r'^\$?([0-9A-Fa-f]+)$', v.split()[0])
    try:
        if v.startswith('{'): xs = [int(x.strip('$'), 16) if x.startswith('$') else int(x) for x in v.strip('{}').split(',')]; return min(xs), max(xs)
        if '..' in v: lo, hi = v.split()[0].split('..'); return int(lo), int(hi)
        if v.startswith('$'): x = int(v[1:].split()[0], 16); return x, x
        if v.startswith('%'): return None
        x = int(v.split()[0]); return x, x
    except ValueError: return None
deps = collections.defaultdict(list)
for r in J['insns']:
    if r['seg'] == 'BOOT' or r['file'] != 'game/exile.6502' or r['mode'] not in ('abs', 'abx', 'aby') or not r.get('opname') or r['mn'] in ('JSR', 'JMP'):
        continue
    o = int(r['bytes'][2:4], 16) | int(r['bytes'][4:6], 16) << 8
    nm = r['opname'].split('+')[0]
    if nm not in sym or blk(sym[nm]) is None: continue
    kb = blk(sym[nm]); lo = hi = o
    if r['mode'] != 'abs':
        ir = rng((r.get('ranges') or {}).get('X' if r['mode'] == 'abx' else 'Y'))
        if ir: lo, hi = o + ir[0], o + ir[1]
        why = f"index {ir[0]}..{ir[1]}" if ir else 'index unknown: base only'
    else: why = ''
    for a, w in ((lo, why), (hi, why)):
        ka = blk(a)
        if ka is not None and ka != kb and abs(ka - kb) < 40:
            deps[(min(ka, kb), max(ka, kb))].append(f"{r['file']}:{r['line']} {r['text'].split(';')[0].strip()} ({w})")
names = lambda k: blocks[k]['names'][0]
print(f"{len(deps)} dependencies")
lists = {os.path.basename(f): set(open(f).read().split()) for f in sys.argv[2:]}
for (a, b), ws in sorted(deps.items()):
    ch = [k for k in range(a, b + 1) if blocks[k]['area'] != 'none' and blocks[k]['names']]
    split = [n for n, s in lists.items() if len({names(k) in s for k in ch if blocks[k]['area'] in ('hot', 'lowhot')}) > 1]
    print(f"{names(a)} .. {names(b)} ({len(ch)} blocks, areas {sorted({blocks[k]['area'] for k in ch})}): {ws[0]}" + (f" (+{len(ws) - 1} more)" if len(ws) > 1 else '') + (f"  SPLIT BY {split}" if split else ''))
json.dump([[names(k) for k in range(a, b + 1) if blocks[k]['names'] and blocks[k]['area'] in ('hot', 'lowhot')] for (a, b) in deps], open(G + '/hazards.json', 'w'))
