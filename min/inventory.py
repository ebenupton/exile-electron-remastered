#!/usr/bin/env python3
"""inventory.py BUILD: each block's size from the build's symbols and streams.txt -> BUILD/blocks.json; totals."""
import re, json, sys
B = sys.argv[1]
txt = open(B + '/symbols.txt').read()
sym = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", txt)}
rows = []
for l in open(B + '/streams.txt'):
    m = re.match(r'\s*\d+\s+\d+-\s*\d+\s+(\w+)\s+(code|data)\s+(falls)?\s*(.*)$', l)
    area, kind, names = m.group(1), m.group(2), m.group(4).split()
    if area == 'none' or not names: continue
    n = names[0]; a = sym.get(n + '_C') if area == 'cold' else sym.get(n)
    if a is None: a = sym.get(n)
    if a is None: continue
    rows.append([a, area, kind, n])
allr = sorted(rows); out = []
for i, x in enumerate(allr):
    e = allr[i + 1][0] if i + 1 < len(allr) else x[0]
    if e - x[0] > 0x1000: e = x[0]          # (the last block of a container: unknown)
    out.append((e - x[0], x[1], x[2], x[3], x[0]))
json.dump(out, open(B + '/blocks.json', 'w'))
if __name__ == '__main__':
    tot = {}
    for s, a, k, n, ad in out: tot[a] = tot.get(a, 0) + s
    print(tot, sum(tot.values()))
