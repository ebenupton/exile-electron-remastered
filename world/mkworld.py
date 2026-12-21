#!/usr/bin/env python3
"""mkworld.py: the world scroller's program file and disc image from world/world.6502's parts
(build/world/: loader.bin, main.bin, engx.bin; elkgame's hosted image) and the tile set (world/tiles.*)."""
import ast, json, os, re, sys
B = 'build/world'; here = os.path.dirname(os.path.abspath(__file__))
Y = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{B}/symbols.txt').read()))[0]
T = json.load(open(f'{here}/tiles.json')); blk = open(f'{here}/tiles.bin', 'rb').read()
eng = open(sys.argv[1], 'rb').read(); org = Y['ENGX_START']
assert len(eng) <= org - 0x8000, f'elkgame\'s image ends at &{0x8000 + len(eng):X}, above the scroll bank'
X = bytearray(open(f'{B}/engx.bin', 'rb').read())
MAINB = bytearray(open(f'{B}/main.bin', 'rb').read())
HBF = bytearray(open(f'{B}/hbuf.bin', 'rb').read())      # (the strip's pages: code and tables in their spare bytes)
def put(name, data, room):
    assert len(data) <= room, f'{name}: {len(data)} bytes, room for {room}'
    if Y[name] < 0x8000: o = Y[name] - Y['w_main_org']; MAINB[o:o + len(data)] = data
    elif Y[name] < org: o = Y[name] - 0x9700; HBF[o:o + len(data)] = data
    else: o = Y[name] - org; X[o:o + len(data)] = data
tiles = T['tiles']
assert len(tiles) == 51
put('eng_tb', bytes(b for t in tiles for b in t) + bytes(4), 4 * 56)
# the palette tables: one of 16 bytes for each (palette, mirrored across) the map has
import collections
D = open(f'{here}/../tools/scroll/squares.bin', 'rb').read(); sf = {int(k): v for k, v in T['sprite_flips'].items()}
ptv = open(f'{here}/ptv.bin', 'rb').read(); pvv = open(f'{here}/pvv.bin', 'rb').read()
cnt = collections.Counter()
for o in range(0, len(D), 5):
    spr, pal, flp, xl, yl = D[o:o + 5]
    if spr != 0xFF: cnt[(pal, (sf[spr & 0x7F] ^ flp) & 0x80)] += 1
keys = [k for k, _ in sorted(cnt.items(), key=lambda kv: kv[1])]           # (the commonest last: the camera searches from the end)
assert len(keys) <= 66, len(keys)
pt = bytearray()
for pal, m in keys:
    c = [0, pvv[pal & 15] & 0x55, (pvv[pal & 15] & 0xAA) >> 1, ptv[pal >> 4] & 0x55]      # a pixel value's colour, as the right pixel
    pt += bytes((c[b] << 1 | c[a]) if m else (c[a] << 1 | c[b]) for a in range(4) for b in range(4))
px = lambda b, k: ((b >> (7 - k)) & 1) << 1 | ((b >> (3 - k)) & 1)
# the tiles' columns: each distinct 8-line column of sheet bytes a number; line l of column s at 256 l + s
nb = len(blk) // 32; cols = [bytes(8)]; bs = bytearray(4 * 104)
for n in range(nb):
    for q in range(4):
        c = bytes(blk[n * 32 + 4 * l + q] for l in range(8))
        if c not in cols: cols.append(c)
        bs[104 * q + n] = cols.index(c)
assert len(cols) <= 256, f'{len(cols)} distinct columns: a number is one byte'
ca = bytearray(2048); cb = bytearray(2048)
for sid, c in enumerate(cols):
    for l in range(8): ca[256 * l + sid] = px(c[l], 0) * 4 + px(c[l], 1); cb[256 * l + sid] = px(c[l], 2) * 4 + px(c[l], 3)
put('es_ca', bytes(ca), 2048); put('es_cb', bytes(cb), 2048); put('eng_bs', bytes(bs), 416)
put('es_pt', bytes(pt), 66 * 16)
put('w_kp', bytes(k[0] for k in keys).ljust(66, b'\xff'), 66)
put('w_km', bytes(k[1] for k in keys).ljust(66, b'\x01'), 66)
bank = (eng + bytes(org - 0x8000 - len(eng)) + bytes(X)).ljust(0x4000, b'\0')
open(f'{B}/bank.bin', 'wb').write(bank)
pg = lambda d: d + bytes(-len(d) % 256)
hb = Y['ES_V0'] - 160 if 'ES_V0' in Y else 0x9700           # (elkgame's column buffer pages: not in the file)
HB = 0x9700
hbuf = HBF; hbuf[:len(eng) - (HB - 0x8000)] = [x | y for x, y in zip(hbuf, eng[HB - 0x8000:])]   # (the strip's pages: elkgame's own bytes, the row mode's code in their spare ones)
frag = b''.join(bytes(hbuf[256 * k + 168:256 * k + 256]) for k in range(2, 8))   # (the strip pages' spare bytes: w_start puts them in the bank)
segs = [(Y['w_main_org'], pg(bytes(MAINB))), (Y['w_start'], pg(open(f'{B}/init.bin', 'rb').read() + frag)), (0x2400, pg(open(f'{B}/main2.bin', 'rb').read())), (0x8000, pg(eng[:0x1600])), (org, pg(bytes(X)))]
assert len(eng) <= HB - 0x8000 + 0x800 and not any(eng[0x1600:0x1700])
LOAD = Y['w_load']; ld = bytearray(open(f'{B}/loader.bin', 'rb').read()); assert len(ld) == 256
HOLES = [(0x5F00, 0x6000), (0x6600, 0x6900)]   # not used: BASIC's stack (below &6000) and the MODE 6 text lines a typed CALL
                                               # and its newline write to (seen: &5FFC-&5FFF, &6648-&668F, a byte in &67xx)
prog = bytearray(ld); tab = []
for dst, data in segs:
    while data:
        at = LOAD + len(prog)
        hole = next((h for h in HOLES if h[0] <= at < h[1]), None)
        if hole: prog += bytes(hole[1] - at); continue
        nxt = min([h[0] for h in HOLES if h[0] > at] + [0x10000])
        n = min(len(data), nxt - at)
        tab += [at >> 8, dst >> 8, n >> 8]; prog += data[:n]; data = data[n:]; dst += n
tab.append(0); assert len(tab) <= 31, tab
o = Y['wl_tab'] - LOAD; prog[o:o + len(tab)] = bytes(tab)
prog = bytes(prog); assert LOAD + len(prog) <= 0x8000
open(f'{B}/WORLD', 'wb').write(prog)
def ssd(data, title='EXILE WORLD', NAME='WORLD'):
    boot = b'*RUN ' + NAME.encode() + b'\r'
    files = [('!BOOT', boot, 0, 0), (NAME, data, LOAD, LOAD)]
    sectors = 800; img = bytearray(sectors * 256); sec = 2; placed = []
    for name, body, load, exe in files:
        img[sec * 256: sec * 256 + len(body)] = body; placed.append((name, body, load, exe, sec)); sec += (len(body) + 255) // 256
    t = title.ljust(12)[:12].encode(); img[0:8] = t[:8]; img[256:260] = t[8:12]
    img[256 + 5] = len(placed) * 8; img[256 + 6] = (3 << 4) | ((sectors >> 8) & 3); img[256 + 7] = sectors & 255
    for i, (name, body, load, exe, start) in enumerate(sorted(placed, key=lambda p: -p[4])):
        e = 8 + 8 * i; img[e:e + 7] = name.ljust(7).encode(); img[e + 7] = ord('$'); ln = len(body)
        img[256 + e:256 + e + 6] = bytes([load & 255, load >> 8 & 255, exe & 255, exe >> 8 & 255, ln & 255, ln >> 8 & 255])
        img[256 + e + 6] = ((start >> 8) & 3) | (3 << 2) | (((ln >> 16) & 3) << 4) | (3 << 6); img[256 + e + 7] = start & 255
    return bytes(img)
open(f'{B}/world.ssd', 'wb').write(ssd(prog))
print(f'mkworld: program {len(prog)} bytes at &{LOAD:X}-&{LOAD + len(prog):X}; {B}/world.ssd')
