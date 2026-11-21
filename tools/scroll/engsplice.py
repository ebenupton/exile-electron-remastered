"""Fill the engine bank's extension (build/elk-ENGX.bin, src/engr.6502) with the game's tile set for the
background: the sprite sheet's byte columns, transposed and packed (each column only the lines the background's
sprites use -- every sprite background_sprite_lookup names -- a run of them, none across a page; the base and
first line of each in ex_bl/ex_bh/ex_lo), and the sprite and palette tables (from the common area)."""
import re, ast, sys
ENG_TABS = {'eng_swl': 0x8710, 'eng_shl': 0x8781, 'eng_soa': 0xA528, 'eng_sob': 0x8060}   # (src/engr.6502's: must agree)
ENG_GAPS = {'eng_ptv': (0x85D8, 16), 'eng_pvv': (0x85E8, 16), 'ex_bl': (0xA2A0, 40), 'ex_bh': (0xA2C8, 40), 'ex_lo': (0xA7CA, 40)}
B = sys.argv[1] if len(sys.argv) > 1 else 'build'
Y = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{B}/elk-symbols.txt').read()))[0]
if 'eng_t' not in Y:
    sys.exit(0)
X = bytearray(open(f'{B}/elk-ENGX.bin', 'rb').read())
H = open(f'{B}/elk-EXH.bin', 'rb').read()             # the hot bank from &8000 (its common area)
C = open(f'{B}/elk-EXC.bin', 'rb').read()             # the cold bank from COMMON_END
L = open(f'{B}/elk-EXL.bin', 'rb').read()             # the low image
org = 0xA800
def tab(n, i):
    a = Y[n]
    return H[a - 0x8000 + i] if a >= 0x8000 else L[a - Y['LOW_START'] + i]
ce = Y['COMMON_END']
s0, e0 = Y['sprite_data_C'] - ce, Y['cold_sheet_end'] - ce
rows = (e0 - s0) // 32
sheet = C[s0:s0 + rows * 32]
spr = sorted(set(tab('background_sprite_lookup', i) & 0x7F for i in range(64)))
# each background sprite's width, lines, start pixel and first line; a sprite whose start pixel is odd gets a copy
# that starts on a byte (virtual byte columns from 32: the sheet's own are 0-31), so that every square's pixel
# pairs fall within sheet bytes (the renderer has no other path)
info, rng, vnext, vpix = {}, {}, 32, {}
def pix(x, y):                                       # the sheet's pixel x of line y (0-3)
    b = sheet[y * 32 + (x >> 2)]; k = x & 3
    return ((b >> (7 - k)) & 1) << 1 | ((b >> (3 - k)) & 1)
for s in spr:
    w, h = tab('sprite_width_lookup', s), tab('sprite_height_lookup', s)
    a, b = tab('sprite_offset_a_lookup', s), tab('sprite_offset_b_lookup', s)
    W, Hh = (w >> 4) + 1, (h >> 3) + 1
    sp = ((a & 7) << 2 | a >> 6) * 4 + ((a >> 4) & 3)
    lb = ((b >> 3) & 31) + 32 * (b & 3)
    Hh = min(Hh, rows - lb)
    if sp & 1:                                       # a copy at virtual column vnext, pixel 0 at its first pixel
        nc = (W + 3) >> 2
        for c in range(nc):
            col = vnext + c
            vpix[col] = {}
            for y in range(lb, lb + Hh):
                v = 0
                for k in range(4):
                    i2 = c * 4 + k
                    pv = pix(sp + i2, y) if i2 < W else 0
                    v |= ((pv >> 1) << (7 - k)) | ((pv & 1) << (3 - k))
                vpix[col][y] = v
            rng[col] = (lb, lb + Hh - 1)
        sp = vnext * 4
        vnext += nc
    else:
        for x in range(sp, sp + W):
            c = x >> 2
            lo, hi = rng.get(c, (999, -1))
            rng[c] = (min(lo, lb), max(hi, lb + Hh - 1))
    info[s] = (W, (h >> 3) + 1, ((w & 1) << 7) | ((h & 1) << 6), sp, lb)
NCOL = 40
assert vnext <= NCOL, f'{vnext} byte columns: more than ex_bl and the rest hold ({NCOL})'
t0 = Y['eng_t'] - org
size = 7 * 256 + 64
for o in range(t0, t0 + size):
    X[o] = 0
items = sorted(((hi - lo + 1, c) for c, (lo, hi) in rng.items()), reverse=True)
pages, place = [], {}
for sz, c in items:                                   # (first fit, largest first: no column across a page)
    for p in pages:
        if p[0] + sz <= 256 and p[1] * 256 + p[0] + sz <= size:
            place[c] = p[1] * 256 + p[0]; p[0] += sz; break
    else:
        n = len(pages)
        assert n * 256 + sz <= size, f'the background sheet does not fit in eng_t ({size} bytes)'
        pages.append([sz, n]); place[c] = n * 256
for c, (lo, hi) in rng.items():
    for r in range(lo, hi + 1):
        X[t0 + place[c] + r - lo] = vpix[c][r] if c >= 32 else sheet[r * 32 + c]
fallback = place[min(place)]                          # (columns no background sprite uses: any column, never shown)
gapdata = {'ex_bl': bytearray(NCOL), 'ex_bh': bytearray(NCOL), 'ex_lo': bytearray(NCOL)}
for b in range(NCOL):
    if b in place:
        addr, lo = Y['eng_t'] + place[b], rng[b][0]
    else:
        addr, lo = Y['eng_t'] + fallback, rng[min(place)][0]
    gapdata['ex_bl'][b] = addr & 255
    gapdata['ex_bh'][b] = addr >> 8
    gapdata['ex_lo'][b] = lo
gapdata['eng_ptv'] = bytes(tab('pixel_table', i) for i in range(16))
gapdata['eng_pvv'] = bytes(tab('palette_value_to_pixel_lookup', i) for i in range(16))
open(f'{B}/elk-ENGX.bin', 'wb').write(X)
# the sprite tables: into gaps in elkgame's own image (build/elk-ENG.bin, from &8000), each 113 bytes (sprites 0 - &70),
# checked free against elkgame's link map and within one page
import os
E = bytearray(open(f'{B}/elk-ENG.bin', 'rb').read())
emap = os.path.expanduser(os.environ.get('ELKGAME', '~/exile/elkgame')) + '/build/hosted/elk.map'
segs = []
txt = open(emap).read().split('Segment list:')[1]
for l in txt.splitlines():
    m = re.match(r'(\w+)\s+([0-9A-F]{6})\s+([0-9A-F]{6})\s+([0-9A-F]{6})', l)
    if m and int(m.group(2), 16) >= 0x8000:
        segs.append((int(m.group(2), 16), int(m.group(3), 16)))
assert max(s for s in spr) <= 0x70, 'a background sprite above &70'
for a0, a1, what in ((0x9800, 0x9800 + 124, 'the slot cache (SC_ORG)'), (0xA7B0, 0xA7B0 + 25, 'the job state (EV_ORG)')):
    for s0, s1 in segs:
        assert a1 < s0 or a0 > s1, f'{what} overlaps elkgame segment &{s0:X}-&{s1:X}'
def stab(k):                                         # 0: width | flips (w bit 0 << 7, h bit 0 << 6); 1: lines;
    def v(s):                                        # 2: start pixel (a copy's if re-aligned); 3: first line
        W, H, fl, sp, lb = info[s]
        return (W | fl, H, sp, lb)[k]
    return bytes(v(s) if s in info else 0 for s in range(0x71))
for k, dst in enumerate(('eng_swl', 'eng_shl', 'eng_soa', 'eng_sob')):
    src = None
    a0 = ENG_TABS[dst]; a1 = a0 + 0x70
    assert a0 >> 8 == a1 >> 8, f'{dst} across a page'
    for s0, s1 in segs:
        assert a1 < s0 or a0 > s1, f'{dst} (&{a0:X}) overlaps elkgame segment &{s0:X}-&{s1:X}'
    if len(E) < a1 - 0x8000 + 1:
        E.extend(bytes(a1 - 0x8000 + 1 - len(E)))
    E[a0 - 0x8000:a1 - 0x8000 + 1] = stab(k)
for dst, (a0, n) in ENG_GAPS.items():
    a1 = a0 + n - 1
    assert a0 >> 8 == a1 >> 8, f'{dst} across a page'
    for s0, s1 in segs:
        assert a1 < s0 or a0 > s1, f'{dst} (&{a0:X}) overlaps elkgame segment &{s0:X}-&{s1:X}'
    if len(E) < a1 - 0x8000 + 1:
        E.extend(bytes(a1 - 0x8000 + 1 - len(E)))
    E[a0 - 0x8000:a1 - 0x8000 + 1] = gapdata[dst]
open(f'{B}/elk-ENG.bin', 'wb').write(E)
print(f'engsplice: re-aligned copies {sorted(hex(s) for s in spr if info[s][3] >= 128)}; the sprite tables (width|flips, lines, start pixel, first line) in elkgame\'s gaps', ', '.join(f'{k} &{v:X}' for k, v in ENG_TABS.items()))
print(f'engsplice: {len(rng)} sheet columns, {sum(i[0] for i in items)} bytes in {len(pages)} pages of eng_t')
