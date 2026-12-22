#!/usr/bin/env python3
"""hotuse.py PREFIX: the recorded game's use of each image, for hot/mksp.py's choice of the hot set.
PREFIX.log is the plotter's own log of a run (PLOG=PREFIX node gate/h/elkrun.mjs: one line an image plotted or
unplotted: sprite, palette, across, hot, byte columns, rows, up-down ...).  -> hot/hotuse.json: for each sprite,
palette and way round across: the images and the bytes of rectangle (columns x rows, as clipped) plotted; and
the totals by kind."""
import sys, json, os, collections
here = os.path.dirname(os.path.abspath(__file__)); p = sys.argv[1]
u = collections.Counter(); n = collections.Counter(); kind = collections.Counter(); N = 0; hi = collections.Counter()
for l in open(p + '.log'):
    f = [int(x, 16) for x in l.split()]
    if len(f) < 7: continue
    s, pal, ac, hot, nc, rows, ud = f[:7]; b = nc * rows; N += 1
    u[(s, pal, ac)] += b; n[(s, pal, ac)] += 1; kind[('hot' if hot else 'cold', 'up-down' if ud else 'upright')] += b
    if pal >= 0x80: hi[(s, pal)] += 1
tot = sum(u.values())
json.dump({'log': p, 'images': N, 'bytes': tot, 'use': [{'sprite': s, 'palette': pal, 'across': ac, 'bytes': b, 'images': n[(s, pal, ac)]} for (s, pal, ac), b in sorted(u.items(), key=lambda q: -q[1])]}, open(f'{here}/hotuse.json', 'w'), indent=0)
print(f'{N} images, {tot} bytes of rectangle ({tot / max(N, 1):.1f} an image); {len(u)} kinds of image; by kind: ' + ', '.join(f'{k[0]} {k[1]} {100 * v / tot:.1f}%' for k, v in sorted(kind.items())))
if hi: print('palettes whose first colour is 8 or more (a top bit in the image\'s bytes):', dict(hi))
