#!/usr/bin/env python3
"""final.py [BYTES]: the proposed hot set: (sprite, palette, mirrored across) copies to keep pre-expanded, each at
both pixel alignments, ranked by bytes redrawn per byte kept over the recorded game, up to a budget (7,000).
Writes tools/sprites/hotset.json and a section of docs/sprite-combos.md."""
import json, collections, sys, re
B = int(sys.argv[1]) if len(sys.argv) > 1 else 7000
h = json.load(open('build/sprite-hot.json')); st = json.load(open('build/sprite-combos.json')); size = {int(k): v for k, v in st['size'].items()}
by = lambda s, odd: ((size[s][0] + odd + 1) // 2) * size[s][1]
names = {}
for l in open('src/exile.6502').read().split('\n')[700:850]:
    m = re.match(r';;\s+(?:\d:)?&([0-9a-f]{2})\s+&\w\w &\w\w\s+&\w{4}\s+\S+\s+(.*)$', l)
    if m: names[int(m.group(1), 16)] = m.group(2).strip()
C = collections.defaultdict(lambda: [0, 0, set()])
for s, p, f, n, r, ts in h['combos']:
    e = C[(s, p, (f >> 1) & 1)]; e[(f >> 2) & 1] += r; e[2] |= set(ts)
tot = sum(e[a] * by(k[0], a) for k, e in C.items() for a in (0, 1))
cost = lambda k: by(k[0], 0) + by(k[0], 1); worth = lambda k, e: e[0] * by(k[0], 0) + e[1] * by(k[0], 1)
rank = sorted(C.items(), key=lambda kv: -worth(*kv) / cost(kv[0]))
pick = []; b = w = 0
for k, e in rank:
    if b + cost(k) > B: continue
    b += cost(k); w += worth(k, e); pick.append((k, e, b, w))
core = [x for x in pick if x[2] <= 4000]
json.dump({'budget': B, 'bytes': b, 'share': w / tot, 'copies': [{'sprite': k[0], 'palette': k[1], 'across': k[2], 'bytes': cost(k), 'redraws': e[0] + e[1], 'core': x[2] <= 4000} for x in pick for k, e in [x[:2]]]}, open('tools/sprites/hotset.json', 'w'), indent=0)
G = collections.defaultdict(list)
for k, e, bb, ww in pick: G[k[0]].append((k, e, bb))
out = ['', f'## The proposed hot set ({B:,}-byte budget)', '',
       f'{len(pick)} copies, {b:,} bytes, **{100 * w / tot:.1f}% of the bytes redrawn** in the recorded game.  A copy is one sprite in one palette,',
       'one way round across, stored as screen bytes at both pixel alignments.  The first',
       f'{len(core)} copies ({core[-1][2]:,} bytes, {100 * core[-1][3] / tot:.1f}%) are marked core: the set to keep if the bank is short.', '',
       f'{len(G)} sprites, {len({(k[0], k[1]) for k, e, bb, ww in pick})} (sprite, palette) pairs.  Everything else, the coronium\'s random colours and the explosions\' flicker',
       'among it, takes the generic path.', '',
       '| sprite | size | what | palettes kept (m = mirrored across too, M = mirrored only; * = core) | copies | bytes |', '|---|---|---|---|---|---|']
tb = 0
for s in sorted(G, key=lambda s: -sum(worth(k, e) for k, e, bb in G[s])):
    pp = collections.defaultdict(dict)
    for k, e, bb in G[s]: pp[k[1]][k[2]] = bb <= 4000
    what = ', '.join(sorted({names.get(t, f'&{t:02X}') for k, e, bb in G[s] for t in e[2]}))[:60]
    cells = ' '.join(f'&{p:02X}{"m" if len(v) == 2 else "M" if 1 in v else ""}{"*" if any(v.values()) else ""}' for p, v in sorted(pp.items(), key=lambda kv: -sum(C[(s, kv[0], a)][0] + C[(s, kv[0], a)][1] for a in kv[1])))
    by_s = sum(cost(k) for k, e, bb in G[s]); tb += by_s
    out.append(f'| &{s:02X} | {size[s][0]}x{size[s][1]} | {what} | {cells} | {len(G[s])} | {by_s:,} |')
doc = open('docs/sprite-combos.md').read(); i = doc.find('\n## The proposed hot set'); doc = doc[:i] if i >= 0 else doc.rstrip('\n') + '\n'
open('docs/sprite-combos.md', 'w').write(doc + '\n'.join(out) + '\n')
print('\n'.join(out[3:])); assert tb == b
left = sorted(((worth(k, e), k, e) for k, e in C.items() if (k, ) and k not in {x[0] for x in pick}), reverse=True)[:5]
print('hottest left out:', [(f'&{k[0]:02X} &{k[1]:02X} {"m" if k[2] else ""}', f'{100 * w / tot:.2f}%', cost(k)) for w, k, e in left])
