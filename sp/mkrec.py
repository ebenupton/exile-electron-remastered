#!/usr/bin/env python3
"""mkrec.py COL LINE [SPRITE PALETTE]: hand-made records for one hot image (default the player) at a place in the
initial window (step 2's test: before sp_draw exists) -> build/sp/rec.json: the nine arrays' bytes."""
import ast, json, os, re, sys
here = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(here, '..'); B = f'{R}/build/sp'
sys.path.insert(0, f'{R}/tools/sprites'); import spdata as D
Y = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{B}/symbols.txt').read()))[0]; X = open(f'{B}/SP.bin', 'rb').read(); g = lambda a: X[a - 0x8000]
col, line = int(sys.argv[1]), int(sys.argv[2]); s, pal = (int(sys.argv[3], 16), int(sys.argv[4], 16)) if len(sys.argv) > 4 else (4, 0x3E)
n = next(i for i in range(g(Y['sp_hs'] + 0) and 40) if g(Y['sp_hs'] + i) == s and g(Y['sp_hp'] + i) == pal); a = g(Y['sp_hl'] + 4 * n) | g(Y['sp_hh'] + 4 * n) << 8
wb, h, _ = D.image(s, pal, 0, 0); hdr = [(g(a + 2 * c), g(a + 2 * c + 1)) for c in range(wb)]; at = a + 2 * wb
WX, WY, PA = 150 * 8, 76 * 32, 0x5800            # (the driver's first window: square 150, 76)
rec = []
for c, (t, ln) in enumerate(hdr):
    if (at & 255) + ln > 256: at = (at | 255) + 1
    r = 0
    while r < ln:
        L = WY + line + t + r; k = min(8 - (L & 7), ln - r); ad = 0x3000 + (PA - 0x3000 + 8 * (col + c) + 576 * ((L >> 3) - (WY >> 3)) + (L & 7)) % 0x5000
        rec.append(dict(n=k - 1, f=Y['kh_up'] & 255, d=ad, s=at + r, x=(WX + col + c) & 255, y=(L >> 3) & 255)); r += k
    at += ln
json.dump(rec, open(f'{B}/rec.json', 'w')); print(f'{len(rec)} records, {sum(r["n"] + 1 for r in rec)} bytes; units {sum(2 * (r["n"] + 1) + 11 for r in rec)} (x 6 us = {6 * sum(2 * (r["n"] + 1) + 11 for r in rec)} us)')
