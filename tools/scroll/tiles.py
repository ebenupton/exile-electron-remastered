#!/usr/bin/env python3
"""tiles.py BUILD [--check WORLD.bin]: the scroll bank's tile set, baked from the game's sprite sheet and
the map dump (build/squares.bin: harness/tbdump.mjs).

Every non-empty map square becomes a whole 16 x 32 tile: the sprite at its place in the square, colour 0
elsewhere, its start pixel on a byte.  The square's mirrors are left out (the decoder's): a tile is the
picture before they are applied.  A tile is four cell rows, each a block of 8 lines x 4 sheet-format bytes
(two bits a pixel: pixel k of a byte at bits 7 - k and 3 - k); equal blocks are shared, block 0 is all zero.

Out: BUILD/tiles.bin (the blocks, 32 bytes each), BUILD/tiles.json (the index: blocks of each tile; tile of
each sprite, and the sprites with two tiles).  --check renders every square of the map from the tiles, with
the mirrors and the palette as the decoder will, and compares it with the game's own render."""
import ast, collections, json, re, sys

B = sys.argv[1]
Y = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{B}/elk-symbols.txt').read()))[0]
H = open(f'{B}/elk-EXH.bin', 'rb').read(); L = open(f'{B}/elk-EXL.bin', 'rb').read(); C = open(f'{B}/elk-EXC.bin', 'rb').read()
def tab(n, i):
    a = Y[n]
    return H[a - 0x8000 + i] if a >= 0x8000 else L[a - Y['LOW_START'] + i]
ce = Y['COMMON_END']; s0 = Y['sprite_data_C'] - ce; ROWS = (Y['cold_sheet_end'] - Y['sprite_data_C']) // 32
sheet = C[s0:s0 + ROWS * 32]
def pix(x, y):
    b = sheet[y * 32 + (x >> 2)]; k = x & 3
    return ((b >> (7 - k)) & 1) << 1 | ((b >> (3 - k)) & 1)
def sprite(s):
    w, h = tab('sprite_width_lookup', s), tab('sprite_height_lookup', s)
    a, b = tab('sprite_offset_a_lookup', s), tab('sprite_offset_b_lookup', s)
    W, Hh = (w >> 4) + 1, (h >> 3) + 1
    sp = ((a & 7) << 2 | a >> 6) * 4 + ((a >> 4) & 3); lb = ((b >> 3) & 31) + 32 * (b & 3)
    return W, min(Hh, ROWS - lb), sp, lb, ((w & 1) << 7) | ((h & 1) << 6)
import os
D = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'squares.bin'), 'rb').read()   # (the map dump: harness/tbdump.mjs, kept here)

def canon(s, x0, y0, xf, yf):
    """The tile before the mirrors: the sprite unmirrored, where the mirrors will bring it to its place."""
    W, Hh, sp, lb, _ = sprite(s)
    xe = 16 - x0 - W if xf else x0
    ye = 32 - y0 - Hh if yf else y0
    assert 0 <= xe and xe + W <= 16 and 0 <= ye and ye + Hh <= 32, (hex(s), x0, y0)
    t = [[0] * 16 for _ in range(32)]
    for j in range(Hh):
        for q in range(W):
            t[ye + j][xe + q] = pix(sp + q, lb + j)
    return (xe, ye), tuple(map(tuple, t))

def blocks(t):
    return [bytes(sum(((t[j][4 * c + k] >> 1) << (7 - k)) | ((t[j][4 * c + k] & 1) << (3 - k)) for k in range(4))
                  for j in range(8 * r, 8 * r + 8) for c in range(4)) for r in range(4)]

place = collections.defaultdict(dict)   # sprite -> {(xe, ye): tile picture}
for o in range(0, len(D), 5):
    spr, pal, flp, xl, yl = D[o:o + 5]
    if spr == 0xFF: continue
    s = spr & 0x7F; fl = (sprite(s)[4] ^ flp) & 0xC0
    k, t = canon(s, xl >> 4, yl >> 3, bool(fl & 0x80), bool(fl & 0x40))
    place[s][k] = t

blk = [bytes(32)]; tiles = []; st = {}; two = {}
def add(t):
    ids = []
    for b in blocks(t):
        if b not in blk: blk.append(b)
        ids.append(blk.index(b))
    tiles.append(ids); return len(tiles) - 1
for s in sorted(place):
    ks = sorted(place[s], key=lambda k: (k[1], k[0]))
    if len(ks) == 1:
        st[s] = add(place[s][ks[0]])
    else:
        # two tiles, told apart by one bit: (yl bit 7) EOR (the up-and-down mirror): 0 -> the first, 1 -> the second
        assert len(ks) == 2 and ks[0][0] == ks[1][0] and ks[0][1] == 0 and ks[1][1] == 16, (hex(s), ks)
        st[s] = add(place[s][ks[0]]); add(place[s][ks[1]]); two[s] = 1
def tile_of(spr, flp, xl, yl):
    s = spr & 0x7F; fl = (sprite(s)[4] ^ flp) & 0xC0
    return st[s] + (two.get(s, 0) & ((yl >> 7) ^ (fl >> 6) & 1)), fl
for o in range(0, len(D), 5):            # the rule holds for every square
    spr, pal, flp, xl, yl = D[o:o + 5]
    if spr == 0xFF: continue
    s = spr & 0x7F; t, fl = tile_of(spr, flp, xl, yl)
    k, pic = canon(s, xl >> 4, yl >> 3, bool(fl & 0x80), bool(fl & 0x40))
    assert blocks(pic) == [blk[i] for i in tiles[t]], (hex(s), xl, yl, hex(flp))

open(f'{B}/tiles.bin', 'wb').write(b''.join(blk))
json.dump({'blocks': len(blk), 'tiles': tiles, 'sprite_tile': {str(s): t for s, t in st.items()}, 'two': sorted(two),
           'sprite_flips': {str(s): sprite(s)[4] for s in st}}, open(f'{B}/tiles.json', 'w'))
print(f'tiles: {len(tiles)} tiles, {len(blk)} blocks ({len(blk) * 32} bytes), {len(st)} sprites, two-tile sprites {[hex(s) for s in two]}')

if '--check' in sys.argv:
    W = open(sys.argv[sys.argv.index('--check') + 1], 'rb').read(); MW = 4096
    LP = [0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3, 4, 5, 6, 7]         # logical colour -> physical (8 + c shows as c)
    ptv = [tab('pixel_table', i) for i in range(16)]; pvv = [tab('palette_value_to_pixel_lookup', i) for i in range(16)]
    def logical(c):                       # a right-pixel byte (bits 6, 4, 2, 0) -> its colour number
        return ((c >> 3) & 8) | ((c >> 2) & 4) | ((c >> 1) & 2) | (c & 1)
    bad = n = water = 0
    for sy in range(256):
        for sx in range(256):
            o = (sy * 256 + sx) * 5; spr, pal, flp, xl, yl = D[o:o + 5]
            if spr == 0xFF:
                pic = None
            else:
                t, fl = tile_of(spr, flp, xl, yl)
                c3 = ptv[pal >> 4] & 0x55; v = pvv[pal & 15]; col = [0, v & 0x55, (v & 0xAA) >> 1, c3]
                bl = [blk[i] for i in tiles[t]]
            for j in range(32):
                for px in range(16):
                    if pic is None and spr == 0xFF: want_v = 0
                    else:
                        jj = 31 - j if fl & 0x40 else j; pp = 15 - px if fl & 0x80 else px
                        b = bl[jj >> 3][(jj & 7) * 4 + (pp >> 2)]; k = pp & 3
                        want_v = LP[logical(col[((b >> (7 - k)) & 1) << 1 | ((b >> (3 - k)) & 1)])]
                    n += 1
                    got = W[(sy * 32 + j) * MW + sx * 16 + px]
                    if got != want_v:
                        if want_v == 0 and got == 4: water += 1      # (colour 0 under water: the palette's, not a pixel's)
                        else: bad += 1
    print(f'check: {n} pixels of the map from the tiles, {bad} differ from the game\'s render ({water} are colour 0 shown as water)')
    sys.exit(1 if bad else 0)
