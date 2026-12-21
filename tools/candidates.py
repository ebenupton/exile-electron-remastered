#!/usr/bin/env python3
"""candidates.py [N] -- the busiest stubs out of the cold bank (from build/prof.bin), with what each
target refers to outside low and common: a target that refers to nothing banked, and does not fall
into or out of a neighbour, can go to the common area and lose its stub."""
import json, re, struct, ast, collections, sys
d = json.load(open('build/xrefs.json')); B = d['blocks']
blk = {}
for k, b in enumerate(B):
    for n in b['names']:
        blk.setdefault(n, k)
out = collections.defaultdict(set)
for r in d['refs']:
    if r['kind'] != 'const':
        out[r['fblk']].add((r['to'], r['name']))
stubs = [l[3:] for l in re.findall(r'^\.(xh_\S+)', open('build/exile-stubs.6502').read(), re.M)]
prof = struct.unpack('<%dI' % (8 * 65536), open('build/prof.bin', 'rb').read())
S = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open('build/symbols.txt').read()))[0]
rows = []
for nm in stubs:
    if nm not in blk:
        continue
    n = sum(prof[(b << 16) | S['xh_' + nm]] for b in range(8))
    k = blk[nm]
    deps = sorted({x for a, x in out[k] if a not in ('low', 'common') and blk.get(x) != k})
    rows.append((n, nm, B[k]['names'][0], deps, (k > 0 and B[k - 1]['falls']), B[k]['falls']))
rows.sort(key=lambda r: -r[0])
for n, nm, head, deps, fin, fout in rows[:int(sys.argv[1]) if len(sys.argv) > 1 else 30]:
    leaf = not deps and not fin and not fout
    print(f'{n:8d} {"LEAF" if leaf else "    "} {nm} (block {head}){" falls-in" if fin else ""}{" falls-out" if fout else ""} {" ".join(deps[:5])}')
