#!/usr/bin/env python3
"""retag.py SRC STREAMS_TXT OUT [COLDLIST]: SRC with its `; Area:` tags written afresh from a block list: one sticky tag at each
change of area (hot: the game bank; cold: main memory; low: the original's tables and state, in the game bank in its order; common:
the page-aligned tables at the bank's start; none: not assembled).  STREAMS_TXT is tools/streams.py's list of SRC's blocks (their
lines and areas as they are now).  With COLDLIST (a file of block names) the hot/cold choice is the list's instead: a hot or cold
block is cold if its first name is in the list (the re-pick: tools/hotset.py writes the list)."""
import re, sys
src, st, out = sys.argv[1:4]
cold = set(open(sys.argv[4]).read().split()) if len(sys.argv) > 4 else None
raw = open(src, encoding='latin-1').read().split('\n')
blocks = []
for l in open(st):
    m = re.match(r'\s*(\d+)\s+(\d+)-\s*(\d+)\s+(\w+)\s+(code|data)\s+(falls)?\s*(.*)$', l)
    if not m: continue
    s, e, a, names = int(m.group(2)) - 1, int(m.group(3)), m.group(4), m.group(7).split()
    a = {'lowhot': 'cold'}.get(a, a)
    if cold is not None and a in ('hot', 'cold') and names: a = 'cold' if names[0] in cold else 'hot'
    blocks.append((s, a))
start = {s: a for s, a in blocks}
res, cur = [], None
istag = lambda l: re.match(r'^\s*;+\s*Area:\s*\w+\s*$', l)
pend = None
for i, l in enumerate(raw):
    if i in start and start[i] != cur: pend = start[i]; cur = start[i]
    if istag(l): continue
    if cur == 'none': break         # (the original's loader and intro, which were not assembled: the source ends here)
    if pend and l.strip():          # the tag goes straight before the block's first line that is not blank
        res.append('; Area: ' + pend); pend = None
    res.append(l)
open(out, 'w', encoding='latin-1').write('\n'.join(res))
print(len(blocks), 'blocks;', sum(1 for l in res if istag(l)), 'tags')
