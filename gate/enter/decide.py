#!/usr/bin/env python3
"""decide.py: (E102) main/redraw.6502 rd_go's choice, as the code makes it, for every view before (each axis: a square's 256ths, every 16th across (the aim's are multiples of 32,
the original camera's of 16; the window's of 32) and every 8th down) and every motion of -2 squares to +2 on each axis, alone and together: the leading strip (only when the axis's
low byte was 0 before: the square at the strip's edge), rd_gen (exact: every square that entered), or nothing.  Fails if a square enters and is not drawn with its
handlers, or if the strip draws a square that did not enter.  The view: 7 squares across, 4 down; the squares it holds on an axis are lo .. lo + n - 1 + (low byte not 0)"""
import itertools
N = {0: 7, 2: 4}; OFFL = {0: (0x00, 0xF0), 2: (0x00, 0xC0)}; OFFH = {0: (0, 6), 2: (0, 3)}      # (scroll_square_offset_*: back, on; on is the size less one and 256 less the step's least)
def held(p, ax): lo, hi = p & 255, p >> 8; return set(range(hi, hi + N[ax] + (lo != 0)))
def choose(S, ds):      # S: (x, y) now, 16 bits each (hi.lo); ds: (dx, dy) as the code has them (16-bit two's complement)
    dx, dy = ds; mx, my = dx & 0xFFFF, dy & 0xFFFF
    if mx and my: return 'gen'                       # (both axes)
    X = 0 if mx else 2; d = mx if X == 0 else my; s = S[X // 2]
    hi = (d >> 8) & 255; Y = (hi + 1) & 255
    if Y >= 2: return 'gen'                          # (a square or more)
    lo_b = (s & 255) - (d & 255); C = lo_b >= 0      # (CMP: no borrow)
    if (lo_b & 255) != 0:
        return 'gen' if ((Y + C) >> 0) & 1 else 'none'   # (TYA, ADC #0, LSR: crossed)
    if X == 2 and Y == 1: return 'gen'               # (down from 0)
    if X == 2: Y += 4
    t = s + OFFL[X][Y & 1] + (OFFH[X][Y & 1] << 8); return ('strip', X, (t >> 8) & 255)
bad = 0; n = 0; kinds = {}
for X in (0, 2):
    for lo in range(0, 256, 16 if X == 0 else 8):
        for d in list(range(-512, 513, 16 if X == 0 else 8)):
            if d == 0: continue
            for both in (0, 1):
                for od in ((0,) if not both else (-64, 32, 96)):
                    P = [0x4000 + lo, 0x2000 + lo]; P = [P[0], P[1]]; ds = [0, 0]; ds[X // 2] = d
                    if both: ds[1 - X // 2] = od
                    S = [(P[i] + ds[i]) & 0xFFFF for i in (0, 1)]
                    ent = {}
                    for i, ax in ((0, 0), (1, 2)):
                        e = held(S[i], ax) - held(P[i], ax)
                        if e: ent[ax] = e
                    c = choose(S, [x & 0xFFFF for x in ds]); n += 1
                    k = c if isinstance(c, str) else 'strip'; kinds[k] = kinds.get(k, 0) + 1
                    if c == 'none' and ent: bad += 1; print('missed', X, hex(P[X // 2]), d, both, ent)
                    if isinstance(c, tuple):
                        _, ax, sq = c
                        if set(ent) != {ax} or ent[ax] != {sq}: bad += 1; print('the strip wrong', ax, hex(P[ax // 2]), d, ent, sq)
print(f'decide: {n} cases {kinds}; wrong {bad}'); print('DECIDE', 'PASS' if not bad else 'FAIL'); raise SystemExit(bool(bad))
