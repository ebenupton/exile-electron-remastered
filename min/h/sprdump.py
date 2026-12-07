#!/usr/bin/env python3
"""sprdump.py: the game's object sprites for the harness's picture check, from the reference the sprite bank's own
tests use (tools/sprites/spdata.py: the game's sheet and palette tables) -> build/min/sprites.json: each sprite's
pixel values (0-3) by row, and the palette tables."""
import sys, os, json
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', '..', 'tools', 'sprites'))
import spdata as D
out = {'pix': {}, 'ptv': list(D.ptv), 'pvv': list(D.pvv)}
for s in range(0x7D):
    try: out['pix'][s] = D.pixels(s)
    except Exception as e: pass
json.dump(out, open(os.path.join(here, '..', '..', 'build', 'min', 'sprites.json'), 'w'))
print(len(out['pix']), 'sprites')
