#!/usr/bin/env python3
"""stripsplice.py BUILD ELK.MAP: the scroll bank's data into its images (STRIP=1: src/engs.6502).
Bakes the tile set (tools/scroll/tiles.py) and writes the blocks, each tile's blocks and the game's two
palette tables into build/elk-ENGX.bin, and the sprite -> tile tables into the cold bank's image (the
testbed's, src/testbed.6502 tb_sq).  Checks the bank's extension clear of elkgame's image."""
import ast, json, os, re, subprocess, sys
B, emap = sys.argv[1], sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))
subprocess.run([sys.executable, f'{here}/tiles.py', B], check=True)
Y = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{B}/elk-symbols.txt').read()))[0]
T = json.load(open(f'{B}/tiles.json')); blk = open(f'{B}/tiles.bin', 'rb').read()
H = open(f'{B}/elk-EXH.bin', 'rb').read(); L = open(f'{B}/elk-EXL.bin', 'rb').read()
def tab(n, i):
    a = Y[n]
    return H[a - 0x8000 + i] if a >= 0x8000 else L[a - Y['LOW_START'] + i]
org = Y['es_kt']                      # (the extension's first byte: ENGX_ORG)
end = 0
for l in open(emap).read().split('Segment list:')[1].splitlines():
    m = re.match(r'(\w+)\s+([0-9A-F]{6})\s+([0-9A-F]{6})', l)
    if m and int(m.group(2), 16) >= 0x8000: end = max(end, int(m.group(3), 16))
assert end < org, f'elkgame\'s image ends at &{end:X}, above the extension (&{org:X})'
X = bytearray(open(f'{B}/elk-ENGX.bin', 'rb').read())
def put(name, data, room):
    assert len(data) <= room, f'{name}: {len(data)} bytes, room for {room}'
    o = Y[name] - org; X[o:o + len(data)] = data
tiles = T['tiles']
assert len(tiles) == 51, f'{len(tiles)} tiles: src/engs.6502 ES_EMPTY must be that'
put('eng_blk', blk, 104 * 32)
put('eng_tb', bytes(b for t in tiles for b in t) + bytes(4), 4 * 56)
put('es_ptv', bytes(tab('pixel_table', i) for i in range(16)), 16)
put('es_pvv', bytes(tab('palette_value_to_pixel_lookup', i) for i in range(16)), 16)
open(f'{B}/elk-ENGX.bin', 'wb').write(X)
if 'tb_st' in Y:
    C = bytearray(open(f'{B}/elk-EXC.bin', 'rb').read()); ce = Y['COMMON_END']
    st = bytearray(0x71); sf = bytearray(0x71)
    for s, t in T['sprite_tile'].items():
        st[int(s)] = t | (0x80 if int(s) in T['two'] else 0); sf[int(s)] = T['sprite_flips'][s]
    C[Y['tb_st'] - ce:Y['tb_st'] - ce + 0x71] = st; C[Y['tb_sf'] - ce:Y['tb_sf'] - ce + 0x71] = sf
    open(f'{B}/elk-EXC.bin', 'wb').write(C)
print(f'stripsplice: {len(tiles)} tiles, {len(blk) // 32} blocks; elkgame ends &{end:X}, the extension from &{org:X}')
