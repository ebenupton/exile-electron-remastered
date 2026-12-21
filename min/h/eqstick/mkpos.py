#!/usr/bin/env python3
"""mkpos.py BUILD_E POSFILE OUT: OUT = BUILD_E's images (linked) with GAME.rom and LOWIMG carrying the position (harvest.mjs's .pos:
the state block, zero page, the six PX bytes), as the loader's restore (ld_run, kind 1) would leave them: the game starts there."""
import sys, os, re
B, PF, O = sys.argv[1:4]; B = os.path.abspath(B)
sym = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(B + '/symbols.txt').read())}
pos = open(PF, 'rb').read(); assert len(pos) == 0x383 + 0xE0 + 6
os.makedirs(O, exist_ok=True)
for f in os.listdir(B):
    if f in ('GAME.rom', 'LOWIMG'): continue
    d = os.path.join(O, f)
    if os.path.lexists(d): os.remove(d)
    os.symlink(os.path.join(B, f), d)
g = bytearray(open(B + '/GAME.rom', 'rb').read()); lw = bytearray(open(B + '/LOWIMG', 'rb').read())
a = sym['background_strip_cache_sprite']; assert sym['sprite_and'] + 1 - a == 0x383
g[a - 0x8000:a - 0x8000 + 0x383] = pos[:0x383]
zo = sym['cold_end'] - sym['low_start']; lw[zo:zo + 0xE0] = pos[0x383:0x383 + 0xE0]
for k, n in enumerate(["scroll_offset_x", "scroll_offset_y", "autofire_timeout", "player_east_of_76", "door_data_pointer_store", "retrieve_object_marker"]):
    v = pos[0x463 + k]; ad = sym[n]
    if ad >= 0x8000: g[ad - 0x8000] = v
    else: lw[ad - sym['low_start']] = v
for f, b in (('GAME.rom', g), ('LOWIMG', lw)):
    p = os.path.join(O, f)
    if os.path.lexists(p): os.remove(p)
    open(p, 'wb').write(b)
