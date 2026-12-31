"""spdata.py: the game's object sprites as the sprite bank draws them: screen bytes (two pixels a byte) for a
sprite in a palette, mirrored across or not, at an even or odd pixel start.  Shared by hot/mksp.py and the tests."""
import os
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
# The original game's object sprites, from the original assembled from its own source (hot/sprites/mkorig.py ->
# build/orig): its sheet (32 bytes a row, two bit planes, 81 rows) and its four tables (width, height and two offsets).
import ast, re
_Y = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{R}/build/orig/symbols.txt').read()))[0]
_M = open(f'{R}/build/orig/B.MAIN', 'rb').read(); _B = _Y['main_begin']
def tab(n, i):
    return _M[_Y[n] - _B + i]
ROWS = 81; sheet = _M[_Y['sprite_data'] - _B:_Y['sprite_data'] - _B + ROWS * 32]
ptv = open(f'{R}/tile/data/ptv.bin', 'rb').read(); pvv = open(f'{R}/tile/data/pvv.bin', 'rb').read()
def geom(s):
    w, h = tab('sprite_width_lookup', s), tab('sprite_height_lookup', s); a, b = tab('sprite_offset_a_lookup', s), tab('sprite_offset_b_lookup', s)
    W, Hh = (w >> 4) + 1, (h >> 3) + 1; sp = ((a & 7) << 2 | a >> 6) * 4 + ((a >> 4) & 3); lb = ((b >> 3) & 31) + 32 * (b & 3)
    return W, min(Hh, ROWS - lb), sp, lb
def pixels(s):
    """The sprite's pixel values (0-3), rows of W."""
    W, Hh, sp, lb = geom(s)
    def pix(x, y):
        b = sheet[y * 32 + (x >> 2)]; k = x & 3; return ((b >> (7 - k)) & 1) << 1 | ((b >> (3 - k)) & 1)
    return [[pix(sp + q, lb + j) for q in range(W)] for j in range(Hh)]
def colours(pal):
    """Pixel value -> colour as a right pixel (objects: the pair's top two bits masked off)."""
    v = pvv[pal & 15] & 0x3F; return [0, v & 0x55, (v & 0xAA) >> 1, ptv[(pal >> 4) & 15] & 0x55]
def image(s, pal, across=0, odd=0):
    """(bytes a row, rows, data): the sprite's screen bytes, row by row."""
    px = pixels(s); c = colours(pal); W = len(px[0]); wb = (W + odd + 1) // 2; out = bytearray()
    for row in px:
        r = row[::-1] if across else row; line = [0] * odd + r + [0] * (2 * wb - W - odd)
        out += bytes((c[line[2 * k]] << 1) | c[line[2 * k + 1]] for k in range(wb))
    return wb, len(px), bytes(out)
def sheetrows(s):
    """The sprite as the bank's generic path keeps it: rows of ceil(W / 4) bytes, four pixels a byte (pixel k at
    bits 7 - k and 3 - k), from its own pixel 0."""
    px = pixels(s); W = len(px[0]); nb = (W + 3) // 4; out = bytearray()
    for row in px:
        r = row + [0] * (4 * nb - W)
        out += bytes(sum(((r[4 * q + k] >> 1) << (7 - k)) | ((r[4 * q + k] & 1) << (3 - k)) for k in range(4)) for q in range(nb))
    return nb, bytes(out)
