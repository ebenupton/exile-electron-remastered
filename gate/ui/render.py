#!/usr/bin/env python3
"""render.py MEM.bin OUT.png [MODE] [PAL]: the Electron's picture of an OS screen mode drawn from main memory (MEM.bin: &0000-&7FFF),
as the ULA shows it: the mode (default: the OS's, &0355) and its screen start (the OS's &0350-&0351, wrapping at the mode's base),
256 lines (MODE 6: 25 rows of 8 lines and 2 blank), each line drawn twice: 640 x 512.  PAL: physical colours of the logical
ones, comma-separated (default MODE 2: 0-7 then 0-7 again; MODE 5: 0,1,3,7 -- the OS's; MODE 6: 0,7)."""
import sys
from PIL import Image
m = open(sys.argv[1], 'rb').read()
mode = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3] != '-' else m[0x355]
start = m[0x350] | m[0x351] << 8
base = {2: 0x3000, 5: 0x5800, 6: 0x6000}[mode]
if not (base <= start < 0x8000): start = base
dflt = {2: list(range(8)) * 2, 5: [0, 1, 3, 7], 6: [0, 7]}[mode]
pal = [int(v) for v in sys.argv[4].split(',')] if len(sys.argv) > 4 else dflt
RGB = [(0, 0, 0), (255, 0, 0), (0, 255, 0), (255, 255, 0), (0, 0, 255), (255, 0, 255), (0, 255, 255), (255, 255, 255)]
im = Image.new('RGB', (640, 256)); px = im.load()
def byte(a): return m[a if a < 0x8000 else a - 0x8000 + base]
rowbytes = 640 if mode == 2 else 320
for y in range(256):
    if mode == 6:
        r, l = divmod(y, 10)
        if l >= 8 or r >= 25: continue
    else: r, l = divmod(y, 8)
    for c in range(rowbytes // 8):
        b = byte(start + r * rowbytes + c * 8 + l)
        if mode == 2:
            for k in range(2):
                v = b << k; col = ((v >> 7) & 1) << 3 | ((v >> 5) & 1) << 2 | ((v >> 3) & 1) << 1 | ((v >> 1) & 1)
                for q in range(4): px[c * 8 + k * 4 + q, y] = RGB[pal[col]]
        elif mode == 5:
            for k in range(4):
                v = b << k; col = ((v >> 7) & 1) << 1 | ((v >> 3) & 1)
                for q in range(4): px[c * 16 + k * 4 + q, y] = RGB[pal[col]]
        else:
            for k in range(8):
                col = (b >> (7 - k)) & 1
                for q in range(2): px[c * 16 + k * 2 + q, y] = RGB[pal[col]]
im.resize((640, 512), Image.NEAREST).save(sys.argv[2])
