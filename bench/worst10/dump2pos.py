#!/usr/bin/env python3
"""dump2pos.py TREE DUMP OUT.pos: a position file (bench/mkpos.py's format: the state block, zero page &00-&DF, six bytes) from an
emulator `mdump` taken at a fetch of main_loop on TREE's build: the same point of the loop as the playthrough's harvested positions."""
import sys, re
T, D, O = sys.argv[1:4]
sym = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(T + '/build/min/e/symbols.txt').read())}
d = open(D, 'rb').read(); ram = d[:0x8000]; g = d[0x8000:0xC000]
a = sym['background_strip_cache_sprite']; assert sym['sprite_and'] + 1 - a == 0x383
pos = bytearray(g[a - 0x8000:a - 0x8000 + 0x383]) + bytearray(ram[:0xE0])
for n in ["scroll_offset_x", "scroll_offset_y", "autofire_timeout", "player_east_of_76", "door_data_pointer_store", "retrieve_object_marker"]:
    ad = sym[n]; pos.append(g[ad - 0x8000] if ad >= 0x8000 else ram[ad])
assert len(pos) == 0x383 + 0xE0 + 6
open(O, 'wb').write(pos)
