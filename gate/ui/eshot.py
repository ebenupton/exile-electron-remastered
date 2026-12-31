#!/usr/bin/env python3
"""eshot.py IN.ppm OUT.png [LINES]: an elkx screen dump (1024 x 313, red and blue swapped) as the picture the Electron shows:
red and blue put right; the display's 640 dump pixels a line (its first 16 at h 624-639, the rest at h 0-623: the dump's line
starts 16 into the display), lines 0-255 (or LINES); scaled x1 across, x2 down (square pixels at 640 x 512)."""
import sys
from PIL import Image
d = open(sys.argv[1], 'rb').read(); px = d[len(d) - 1024 * 313 * 3:]
im = Image.frombytes('RGB', (1024, 313), px)
r, g, b = im.split(); im = Image.merge('RGB', (b, g, r))
n = int(sys.argv[3]) if len(sys.argv) > 3 else 256
out = Image.new('RGB', (640, n))
out.paste(im.crop((624, 0, 640, n)), (0, 0)); out.paste(im.crop((0, 0, 624, n)), (16, 0))
out.resize((640, 2 * n), Image.NEAREST).save(sys.argv[2])
