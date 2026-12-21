#!/usr/bin/env python3
"""hotset.py: from build/sprite-hot.json (tools/sprites/hotlog.mjs: the recorded game replayed) propose which
(sprite, palette, mirrored across) to keep pre-expanded.  A copy saves the palette step on every byte drawn of
it, so its worth is the screen bytes drawn with it; its price is the sprite's screen bytes.  Appends to
docs/sprite-combos.md."""
import json, collections
h = json.load(open('build/sprite-hot.json')); st = json.load(open('build/sprite-combos.json'))
static = {(s, p) for s, p, t in st['combos']}; size = {int(k): v for k, v in st['size'].items()}
by = lambda s: ((size[s][0] + 1) // 2) * size[s][1]                # screen bytes: rows padded to a whole byte
c = collections.defaultdict(lambda: [0, 0, set()])                 # (sprite, palette, across) -> loops on screen, redraws, types
for s, p, f, n, r, ts in h['combos']:
    e = c[(s, p, (f >> 1) & 1)]; e[0] += n; e[1] += r; e[2] |= set(ts)
tot = sum(e[1] * by(k[0]) for k, e in c.items()); pairs = {(s, p) for s, p, m in c}
rank = sorted(c.items(), key=lambda kv: -kv[1][1])                 # worth per stored byte = redraws
out = ['', '## What the recorded game plots (dynamic)', '',
       f'`tools/sprites/hotlog.mjs` replays the whole recorded game ({h["loops"]:,} loops, to the end) on the enhanced BBC build and',
       'reads every live object\'s sprite, palette and mirrors from the object stack at each loop.', '',
       f'- On screen: {h["onTot"] / h["loops"]:.2f} objects a loop; {h["reTot"] / h["loops"]:.2f} of them have moved or changed and must be redrawn.',
       f'- **{len(pairs)} (sprite, palette) pairs** are seen, all within the static list ({len(static)}); {len(c)} with the mirror across told apart;',
       f'  {len({s for s, p in pairs})} of the 86 sprites.',
       f'- Screen bytes redrawn over the run: {tot:,} ({tot / h["loops"]:.0f} a loop, each drawn twice: off and on).', '',
       '### Coverage against bytes kept pre-expanded', '',
       'Ranked by redraws (the bytes saved per byte kept).  One pixel alignment; both alignments double the bytes.', '',
       '| copies kept | bytes | share of all bytes redrawn |', '|---|---|---|']
cum = b = 0; marks = [1, 2, 4, 8, 12, 16, 24, 32, 48, 64, 96, 128, 200, len(rank)]; rows = []
for i, (k, e) in enumerate(rank, 1):
    cum += e[1] * by(k[0]); b += by(k[0])
    if i in marks: out.append(f'| {i} | {b:,} | {100 * cum / tot:.1f}% |')
    rows.append((i, k, e, b, cum))
out += ['', '### The hottest', '', '| # | sprite | size | palette | across | types | redraws | bytes | running bytes | running share |', '|---|---|---|---|---|---|---|---|---|---|']
for i, k, e, b, cum in rows[:48]:
    out.append(f'| {i} | &{k[0]:02X} | {size[k[0]][0]}x{size[k[0]][1]} | &{k[1]:02X} | {"yes" if k[2] else "no"} | {" ".join(f"{t:02X}" for t in sorted(e[2]))} | {e[1]:,} | {by(k[0])} | {b:,} | {100 * cum / tot:.1f}% |')
# by sprite regardless of palette: what a generic path must be good at
bs = collections.Counter()
for k, e in c.items(): bs[k[0]] += e[1] * by(k[0])
out += ['', '### By sprite, any palette', '', '| sprite | size | share of bytes redrawn |', '|---|---|---|'] + [f'| &{s:02X} | {size[s][0]}x{size[s][1]} | {100 * v / tot:.1f}% |' for s, v in bs.most_common(14)]
doc = open('docs/sprite-combos.md').read(); i = doc.find('\n## What the recorded game plots'); doc = doc[:i] if i >= 0 else doc.rstrip('\n') + '\n'
open('docs/sprite-combos.md', 'w').write(doc + '\n'.join(out) + '\n')
print('\n'.join(out[6:27])); print('\n'.join(out[29:46])); print('\n'.join(out[-15:]))
