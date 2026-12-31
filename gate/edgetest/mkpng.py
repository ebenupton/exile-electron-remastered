#!/usr/bin/env python3
"""mkpng.py: pictures of a mismatch from the oracle's ring dumps (RUNDIR/dumps/TAG-before.npz: the last 8 fields' rings up to
the field the bytes went wrong; TAG.npz: 4 fields later).  Each panel is the window as displayed at that field (the ring
through the field's own geometry), with 8 byte columns of margin either side and 16 lines above and below (the margins show
the ring's gap cells, as the real display does on the window's lines); the window's edge is drawn grey, the wrong bytes
outlined orange.  MODE 2 pixels are drawn 4 x 2 (the screen's shape), then the whole scaled by SCALE.
  python3 mkpng.py RUNDIR TAG OUT.png [COL0 COL1 LINE0 LINE1]  (the crop, in screen byte columns -8..63 and lines -16..143)"""
import sys, numpy as np
from PIL import Image
PAL = np.array([[0, 0, 0], [255, 0, 0], [0, 255, 0], [255, 255, 0], [0, 0, 255], [255, 0, 255], [0, 255, 255], [255, 255, 255]], np.uint8)

def render(ring, x, y, pa, bad, c0=-8, c1=64, l0=-16, l1=144):
    W = (c1 - c0) * 2 * 4; H = (l1 - l0) * 2
    img = np.zeros((H, W, 3), np.uint8); mark = np.zeros((H, W), bool)
    for L in range(l0, l1):
        Ly = y + L; dr = (Ly >> 3) - (y >> 3)
        for dc in range(c0, c1):
            a = ((pa - 0x3000 + 8 * dc + 576 * dr) % 0x5000) + (Ly & 7)
            if a >= 0x5000: a -= 0x5000
            b = int(ring[a]); shown = 0 <= L < 128
            lp = ((b >> 5) & 1) << 2 | ((b >> 3) & 1) << 1 | ((b >> 1) & 1); rp = ((b >> 4) & 1) << 2 | ((b >> 2) & 1) << 1 | (b & 1)
            Y = (L - l0) * 2; X = (dc - c0) * 8
            col_l, col_r = PAL[lp], PAL[rp]
            if not shown: col_l = col_l // 3; col_r = col_r // 3        # (not displayed: the ring, dimmed)
            img[Y:Y + 2, X:X + 4] = col_l; img[Y:Y + 2, X + 4:X + 8] = col_r
            if 0x3000 + a in bad: mark[Y:Y + 2, X:X + 8] = True
    # outline the wrong bytes
    edge = mark & ~(np.roll(mark, 1, 0) & np.roll(mark, -1, 0) & np.roll(mark, 1, 1) & np.roll(mark, -1, 1))
    img[edge] = [255, 140, 0]
    # the window's edge
    wx0 = (0 - c0) * 8; wx1 = (56 - c0) * 8; wy0 = (0 - l0) * 2; wy1 = (128 - l0) * 2
    for X in (wx0 - 1, wx1):
        if 0 <= X < W: img[max(wy0, 0):wy1, X] = [128, 128, 128]
    for Yy in (wy0 - 1, wy1):
        if 0 <= Yy < H: img[Yy, max(wx0, 0):wx1] = [128, 128, 128]
    return img

def panels(rundir, tag, out, crop=None, scale=2):
    b = np.load(f'{rundir}/dumps/{tag}-before.npz'); a = np.load(f'{rundir}/dumps/{tag}.npz')
    bad = set(int(q) for q in b['addrs']); birth = int(tag.split('-f')[1])
    fa = [int(q) for q in a['fields']]      # (the dump 4 fields on holds the 8 fields to it: the birth, the field before, and 4 after)
    pick = [(a, fa.index(birth - 1), 'before'), (a, fa.index(birth), 'wrong'), (a, len(fa) - 1, 'after')]
    ims = []
    c0, c1, l0, l1 = crop or (-8, 64, -16, 144)
    for d, i, name in pick:
        x, y, pa = (int(q) for q in d['geo'][i]); ims.append(render(d['rings'][i], x, y, pa, bad, c0, c1, l0, l1))
    gap = np.full((ims[0].shape[0], 6, 3), 64, np.uint8)
    im = np.concatenate([ims[0], gap, ims[1], gap, ims[2]], 1)
    Image.fromarray(im).resize((im.shape[1] * scale, im.shape[0] * scale), Image.NEAREST).save(out)
    return [int(d['fields'][i]) for d, i, _ in pick]

if __name__ == '__main__':
    crop = tuple(map(int, sys.argv[4:8])) if len(sys.argv) >= 8 else None
    print(panels(sys.argv[1], sys.argv[2], sys.argv[3], crop))
