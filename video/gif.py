#!/usr/bin/env python3
"""gif.py W H N DELAY OUT.gif  |  gif.py --sheet W H N LABELS OUT.png
Reads N raw RGB frames of W x H from stdin (cut.mjs sends them).  A GIF: every frame mapped exactly onto the Electron's eight
colours (no dithering, no blending), DELAY hundredths of a second a frame, looping.  --sheet: a contact sheet, four across,
each picture labelled with its loop (LABELS: comma-separated)."""
import sys
from PIL import Image, ImageDraw

def frames(w, h, n):
    size = w * h * 3
    for _ in range(n):
        b = sys.stdin.buffer.read(size)
        if len(b) < size:
            return
        yield Image.frombytes("RGB", (w, h), b)

COLOURS = [(r * 255, g * 255, b * 255) for r in (0, 1) for g in (0, 1) for b in (0, 1)]
PAL = Image.new("P", (1, 1)); PAL.putpalette([c for rgb in COLOURS for c in rgb] + [0] * (768 - 24))

if sys.argv[1] == "--sheet":
    w, h, n = map(int, sys.argv[2:5]); labels = sys.argv[5].split(","); out = sys.argv[6]
    cols = 4; rows = (n + cols - 1) // cols; pad = 16
    sheet = Image.new("RGB", (cols * w, rows * (h + pad)), (40, 40, 40)); d = ImageDraw.Draw(sheet)
    for i, im in enumerate(frames(w, h, n)):
        x, y = (i % cols) * w, (i // cols) * (h + pad)
        sheet.paste(im, (x, y + pad)); d.text((x + 4, y + 2), "loop " + labels[i], fill=(255, 255, 255))
    sheet.save(out); print(f"gif.py: {out}: {n} pictures", file=sys.stderr)
else:
    w, h, n, delay = map(int, sys.argv[1:5]); out = sys.argv[5]
    ims = [im.quantize(palette=PAL, dither=Image.Dither.NONE) for im in frames(w, h, n)]
    ims[0].save(out, save_all=True, append_images=ims[1:], duration=delay * 10, loop=0, optimize=False, disposal=1)
    print(f"gif.py: {out}: {len(ims)} frames of {w}x{h}", file=sys.stderr)
