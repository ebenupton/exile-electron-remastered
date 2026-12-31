#!/usr/bin/env python3
"""mksp.py: the sprite bank's data (docs/minimal-port-plan.md section 13): every image a plain rectangle.
  mksp.py report        sizes, and what the hot set covers of the recorded game's plotted bytes
  mksp.py prep          build/sp/data.6502: the sizes the assembly needs
  mksp.py image         fill build/sp/SP.bin's data and tables from build/sp/symbols.txt
A rectangle is columns x rows, a column after a column, each the image's whole height (the sprite's rows, top
first): the byte of column c, row r is at (the rectangle's address) + c x rows + r.  Nothing else is stored with
it: its rows and pixels across are the game's own sprite_width_lookup and sprite_height_lookup (copied here), its
address is in a table.  Exile's clipped rectangle (first column, columns, first row, rows) indexes it directly.
  Hot: a sprite in a palette, one way round across, at one pixel alignment (the image begins at the left or the
    right pixel of its first byte): the screen's bytes as they are stored.  A column is a byte column: (pixels +
    alignment + 1) / 2 of them.  Kept at both alignments; a sprite that is drawn both ways round is kept both
    ways round if the use pays for it (the two are chosen separately).
  Cold: the sheet's own pixels, kept once for both alignments (section 34): an empty pixel, then the image's; a
    stored column is four pixels: (pixels + 4) / 4 columns; pixel k of the four at bits 7 - k and 3 - k.  A byte
    column is two neighbouring pixels (the plotter shifts them to bits 6 2 and 5 1: an index into a sixteen-entry
    colour table made for the palette); a pair that straddles two stored columns is read from both.  Mirrored
    across, the pairs are taken from the far end, through a colour table with the two pixels changed over.
Up-down no image is stored twice: the rows are taken in reverse.
The hot set: hot/hotuse.json (hot/hotuse.py: the bytes the recorded game plots of each sprite, palette and way
round), the most plotted bytes a stored byte first, NHOT of them (SP_NHOT: another number)."""
import ast, json, os, re, sys, collections
here = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(here, '..'); B = f'{R}/build/sp'
sys.path.insert(0, f'{R}/hot/sprites'); import spdata as D
NHOT = 38                           # hot images kept (sprite, palette, way round across: each at both alignments)
HOTBYTES = 9100                     # E12: 150 bytes for the queueing's code (coverage 90.1% -> 89.9%); E2: 9250; before:                     # port4: the plot logic left the bank (spr/pl.6502): 8584 -> 9250; before:                     # g91 (plan section 91): the man's block (his sixteen images in the palette he wears) and d6, refitted: 2852; g89 (plan section 90): the hot set picked by the p20 playthrough's use (hotuse.json: fields a loop, the 108 windows left out), refitted: 2975; ret (section 60): the player first: 4221 -> 4200 (the fit); ret (section 59): LW_DQ gone, W_w in: 4214 -> 4221; clip (section 53): the views' machinery out, the edge cut in: 3982 -> 4214; s48 (section 44): the byte grind, 3092 -> 3982, at 6 bytes of tables an image; section 38: 70 to the keyboard columns' copy in slot 7, 198 to sp_eb's dry plot (5440 in section 34: the sheet kept once freed 2,380; 3060 before)                  # the hot set by bytes (SP_HOTB below; 0: by NHOT): section 26, the set-up trim took 210 (3270 in section 24, slot 7's kp_kbd took 124; 3394 in section 23, 3330 in section 22, 3490 in section 20 before kp_forget's keys took 160; 3095 in section 17; 4080 in section 16)
sprs = json.load(open(f'{R}/hot/sprites/sprite-combos.json'))['sprites']; NSPR = 0x7D
def full(s):
    """The sprite's pixel values, rows of W, the game's own number of rows (rows beyond the sheet's end are empty)."""
    px = D.pixels(s); W = (D.tab('sprite_width_lookup', s) >> 4) + 1; H = (D.tab('sprite_height_lookup', s) >> 3) + 1
    assert len(px[0]) == W and len(px) <= H; return px + [[0] * W] * (H - len(px))
import functools
@functools.lru_cache(None)
def hotrect(s, pal, across, odd):
    px = full(s); c = D.colours(pal); W = len(px[0]); wb = (W + odd + 1) // 2; cols = [bytearray() for _ in range(wb)]
    for row in px:
        r = row[::-1] if across else row; line = [0] * odd + r + [0] * (2 * wb - W - odd)
        for k in range(wb): cols[k].append((c[line[2 * k]] << 1) | c[line[2 * k + 1]])
    return b''.join(bytes(c) for c in cols)
@functools.lru_cache(None)
def cost(s):
    """(E54) The most cycles a sprite's image takes to draw, 64-cycle units (hot/plot.6502 dw_dn): ready-made, upright; and what covers the other ways.  The fit is to runs of the built loops on a
    bus-exact 6502 over every shape (build/stage/night/out/bound.md section 1, residual within 30 cycles): cell rows (the most: 7 lines into the first), bytes drawn, blank bytes; + 90 for the
    ring's end and the page's; nothing in front of it; no row left to the units.  Over both alignments and ways round across.  A large one goes by lines (hot/ln.6502): 110"""
    px = full(s); W, h = len(px[0]), len(px); r = (h + 14) // 8; m = [0, 0, 0, 0]
    for ac in (0, 1):
        for odd in (0, 1):
            n = (W + odd + 1) // 2; q = [[0] * odd + (l[::-1] if ac else l) + [0] * (2 * n - W - odd) for l in px]; d = sum(1 for l in q for k in range(n) if l[2 * k] or l[2 * k + 1]); b = n * h - d; two = 0 if odd else (n + 1) // 2
            for k, v in enumerate((293 + 147 * r + 33 * n * r + 26.3 * d + 12.3 * b, 254 + 161 * r + 35 * n * r + 28.3 * d + 14.3 * b,
                                   516 + 178 * r + 79 * n * r + 35.7 * d + 15.8 * b + two * (38 * r + 20.5 * h), 538 + 178 * r + 83 * n * r + 41.5 * d + 17.9 * b + two * (39 * r + 21 * h))): m[k] = max(m[k], v + 120)
    m = [-int(-v // 64) for v in m]; a = {0x39: 98}.get(s, 140) if bflarge(s) else m[0]; u = a + (a >> 3); sh = lambda v: min(255, 2 * v + 2)
    assert bflarge(s) or u >= m[1] and sh(a) >= min(255, m[2]) and sh(u) >= min(255, m[3]), (hex(s), a, m); return a, m
def spread(v): return sum(((v >> k) & 1) << (2 * k) for k in range(4))        # (four bits to the even places)
def coldrect(s):
    """The sheet's image, kept once (section 34): an empty pixel, then the row's; four to a stored byte: pixel k of the four has
    its two bits at bits 7 - k and 3 - k."""
    px = full(s); W = len(px[0]); rows = [[0] + r + [0] * ((-(W + 1)) % 4) for r in px]
    return b''.join(bytes(sum(((r[4 * q + k] >> 1) & 1) << (7 - k) | (r[4 * q + k] & 1) << (3 - k) for k in range(4)) for r in rows) for q in range(len(rows[0]) // 4))
def coldorder():
    """The sheet's images lowest first: an image whose pixels across are 3 more than a multiple of 4 has a pair that is its last
    pixel and the first pixel of the stored column after its last: the next image's first column, whose first pixel is the empty
    one, for at least as many rows (build() checks it, and pads after the last)."""
    return sorted(sprs, key=lambda s: (D.tab('sprite_height_lookup', s) >> 3, s))
def hotsize(s): W = (D.tab('sprite_width_lookup', s) >> 4) + 1; H = (D.tab('sprite_height_lookup', s) >> 3) + 1; return ((W + 1) // 2 + (W + 2) // 2) * H
LAM = int(os.environ.get('SP_LAM') or 20)     # (repick) an image's price in the ranking: its stored bytes + LAM (its tables, and its place among the 127 images the tables can index)
def use():
    """[(sprite, palette, across, plotted bytes)], best first: hot/hotuse.json; without it, the old hot set's order."""
    f = os.environ.get('SP_HOTUSE') or f'{here}/hotuse.json'      # (repick: SP_HOTUSE: another ranking's file, for trials)
    if os.path.exists(f):
        u = [(q['sprite'], q['palette'], q['across'], q['bytes']) for q in json.load(open(f))['use'] if q['sprite'] in sprs]
        return sorted(u, key=lambda q: -q[3] / (hotsize(q[0]) + LAM))
    out = []
    for p in json.load(open(f'{R}/hot/sprites/hotset.json'))['pairs']:
        for ac in ((0, 1) if p['both_ways'] else (0,)): out.append((p['sprite'], p['palette'], ac, 0))
    return out
BFW = int(os.environ.get('SP_BFW') or 70)
MXA, MXB = 0x3E, 0x33                # (g91, plan section 91) the man's two steady palettes: his images kept hot in one (the sprite bank swaps
def mxu(u):                          # the block to the other when he wears it: hot/po.6502 mx_go); his use in both counts for the one
    w = collections.Counter(); o = []
    for s, p, ac, n in u:
        if s < 8 and p in (MXA, MXB): w[(s, ac)] += n
        else: o.append((s, p, ac, n))
    m = sorted(((s, MXA, ac, w[(s, ac)]) for s in range(8) for ac in (0, 1)), key=lambda q: -q[3])
    if MANSEL: m = [q for q in m if q[3] > 0]         # (repick: a man's image the use file gives no use is not kept)
    med = lambda s: ((len(full(s)[0]) + 1) // 2) * len(full(s)) >= 40 and ((len(full(s)[0]) + 2) // 2) * len(full(s)) <= 133      # (E48) an image the pool can hold (bfok) is worth BFW / 100 of its use: without it, it is filled now and then, not drawn from the sheet
    return m + sorted(o, key=lambda q: -q[3] * (BFW / 100 if med(q[0]) else 1) / (hotsize(q[0]) + LAM))
def _env(n, d): v = os.environ.get(n); return d if v is None or v == '' else int(v, 0)
# (repick, docs/history/repick.md) DEDUP: a rectangle whose bytes are another's (a sprite that is its own mirror image, kept both ways round) is stored
# once.  ROOMS: the bank's spare runs outside sp_data ([from, to), each within a page) hold rectangles too (image checks they are spare).
# HOTCAP: the hot set is the best images, by rank, whose rectangles as placed (sp_data's length) and tables (6 bytes an image) fit in it:
# what the bank really has (sp_data + the tables + the spare before the timed code); 0: by HOTBYTES, as before.
DEDUP = _env('SP_DEDUP', 1); ROOMS = [(0x80CD, 0x80F3), (0x82C3, 0x8300)] if _env('SP_ROOMS', 1) else []; HOTCAP = _env('SP_CAP', 6560); MANSEL = _env('SP_MANSEL', 0)
# (the set before the re-pick: SP_DEDUP=0 SP_ROOMS=0 SP_CAP=0 SP_LAM=0 with hot/hotuse.json.orig0: HOTBYTES 9100, 95 images)
U = mxu(use()); hot = U[:int(os.environ.get('SP_NHOT') or NHOT)]
DATA_AT = 0x84B0                    # (fj, plan section 72) sp_data's address (hot/sp.6502): the hot rectangles are placed by page from it
HOTB = int(os.environ.get('SP_HOTB') or HOTBYTES)   # (0: by NHOT.  Else the hot set is the best images, by rank, whose stored
if HOTB:                                            # bytes and tables (s48: 6 bytes an image) fit in HOTB: greedy, so a small
    hot, used = [], 0                               # image further down may fill what a big one leaves)
    for q in U:
        c = hotsize(q[0]) + 6
        W_ = (D.tab('sprite_width_lookup', q[0]) >> 4) + 1; H_ = (D.tab('sprite_height_lookup', q[0]) >> 3) + 1
        if ((W_ + 2) // 2) * H_ > 256: continue      # (port4: a rectangle must lie within a page: a sprite too big for one stays on the sheet)
        if used + c <= HOTB and len(hot) < 127: hot.append(q); used += c      # (repick: 127 images at most: the tables' index and sp_hs's end mark)
if HOTCAP:                                          # (repick: by what the placed data really takes; build() is below: the pick is made after it, pick())
    hot = []
pairs = sorted({(s, p) for s, p, ac, _ in hot})
imgs = [(s, p, ac) for s, p, ac, n in sorted(hot, key=lambda q: (q[0], -q[3], q[1], q[2]))]; assert len(imgs) < 128     # (w10, finding 16: a sprite's images together, the most plotted first: q_locate's probes)     # (s48: the tables by image: sprite + 128 x across, palette, two rectangles)
AX_DATA = 0x8D00                    # (o5) the sheet's address in AUX (spr/ax.6502 ax_data; image checks it)
BF_N, BF_SZ, BF_POOL, BF_MIN = 4, 133, 544 + 66, _env('SP_BFMIN', 40)      # (E42, hot/bf.6502) the buffers; a sheet image is made hot in one if its bytes at either alignment are BF_MIN to BF_SZ
def bflarge(s): return (len(full(s)[0]), len(full(s))) == (16, 32)      # (E43)
def bfok(s): W, H = len(full(s)[0]), len(full(s)); return ((W + 1) // 2) * H >= BF_MIN and ((W + 2) // 2) * H <= BF_SZ and H <= 32
EXTRA = {}                          # (repick) the rectangles placed in ROOMS: address -> bytes (image writes them)
def build(base, cbase=None):
    """(fj, plan section 72) The hot rectangles each within a page (the line-loop jobs read a column indexed and must not cross one: hot/part.6502
    kj_go): placed largest first, each in the first room left in a page that holds it; then the sheet's after the last."""
    blob = bytearray(); where = {}; free = [[a - base, b - base] for a, b in ROOMS]   # (rooms: [start, end) in one page, relative to base; ROOMS' are below it)
    EXTRA.clear(); seen = {}
    rs = sorted(((len(r), k, r) for k, r in (((s, p, ac, odd), hotrect(s, p, ac, odd)) for s, p, ac, _ in hot for odd in (0, 1))), key=lambda q: (-q[0], q[1]))
    pb = ((base + 255) & ~255) - base; free.append([0, pb]); top = pb + BF_POOL; free.append([top, ((base + top) | 255) + 1 - base]); top = free[-1][1]; blob += bytes(pb + BF_POOL); where['pool'] = base + pb      # (E43: the pool: from a page's start)
    for n, k, r in rs:
        if k[0] < 8 and k[1] == MXA: continue
        assert n <= 256
        if DEDUP and r in seen: where[('hot',) + k] = seen[r]; continue
        for f in free:
            if f[1] - f[0] >= n: at = f[0]; f[0] += n; break
        else:                                               # (a new page's room: from the top to its page's end; the next page if it does not hold it)
            pe = ((base + top) | 255) + 1 - base
            if pe - top < n: free.append([top, pe]); top = pe; pe = top + 256
            at = top; free.append([top + n, pe]); top = pe
        where[('hot',) + k] = seen[r] = base + at
        if at < 0: EXTRA[base + at] = r; continue
        if len(blob) < at + n: blob += bytes(at + n - len(blob))
        blob[at:at + n] = r
    mrs = [q for q in rs if q[1][0] < 8 and q[1][1] == MXA]; p = mlo = len(blob)     # (g91: the man's block after the rest: each page
    while mrs:                                                       # filled as full as a subset of his rectangles can, so the block
        room = ((base + p) | 255) + 1 - base - p; best = {0: ()}      # [MX_LO, MX_HI) holds his rectangles and nothing else)
        for i, q in enumerate(mrs):
            for s, c in list(best.items()):
                if s + q[0] <= room and s + q[0] not in best: best[s + q[0]] = c + (i,)
        pick = best[max(best)]
        if not pick: p += room; continue
        for i in pick:
            n, k, r = mrs[i]; where[('hot',) + k] = base + p
            if len(blob) < p + n: blob += bytes(p + n - len(blob))
            blob[p:p + n] = r; p += n
        mrs = [q for i, q in enumerate(mrs) if i not in pick]
        if mrs: p = ((base + p + 255) & ~255) - base
    # (rq) in each page the smallest image first: one at a page's start cannot always go to the long slot's queue upside down (hot/plot.6502 dc_q), and the big ones are the dear ones to draw
    sz = {}
    for q, a in where.items():
        if q != 'pool' and a >= base + pb: sz[a] = len(hotrect(*q[1:]))
    for pg in sorted({a >> 8 for a in sz}):
        at = [a for a in sorted(sz) if a >> 8 == pg and (a >= base + mlo) == (sorted(b for b in sz if b >> 8 == pg)[0] >= base + mlo)]
        if at[0] & 255 or max(sz[a] for a in at) < 7 or any(a + sz[a] != b for a, b in zip(at, at[1:])): continue      # (a run from the page's start, all of the man's block or none)
        m = min((a for a in at if sz[a] >= 7), key=lambda a: sz[a]); new = {}; p = at[0]; old = bytes(blob)
        for a in [m] + [a for a in at if a != m]: new[a] = p; blob[p - base:p - base + sz[a]] = old[a - base:a - base + sz[a]]; p += sz[a]
        for q, a in list(where.items()):
            if a in new and q != 'pool': where[q] = new[a]
    for (_, *k), a in ((q, a) for q, a in where.items() if q != 'pool'): assert (a >> 8) == ((a + len(hotrect(*k)) - 1) >> 8)
    hs = len(blob); global MX; MX = (base + mlo, base + hs)
    assert all((a < MX[0]) == (k[0] >= 8 or k[1] != MXA) for (_, *k), a in ((q, a) for q, a in where.items() if q != 'pool'))
    cb = bytearray(); cbase = AX_DATA if cbase is None else cbase     # (o5: the sheet in AUX, spr/ax.6502 ax_data; its own blob)
    for s in coldorder(): where[('cold', s)] = cbase + len(cb); cb += coldrect(s)
    for s in sprs:                                      # (the column after an image's last: its first pixel's bits empty for the image's rows)
        W = (D.tab('sprite_width_lookup', s) >> 4) + 1; H = (D.tab('sprite_height_lookup', s) >> 3) + 1
        if W % 4 == 3:
            e = where[('cold', s)] - cbase + ((W + 1) // 4) * H
            if e + H > len(cb): cb += bytes(e + H - len(cb))
            assert not any(b & 0x88 for b in cb[e:e + H]), f'sprite &{s:02X}: the column after its last is not empty'
    return bytes(blob), where, hs, bytes(cb)
# (E89) left out: an image the pool takes, too seldom drawn for its 146 bytes; first: one it does not take, whose scenes (40303 to 41000) lost 3 to 5% without it
PLEFT, PFIRST = {(0x16, 0x7B, 1)}, {(0x20, 0x4B, 0)}
if HOTCAP:                          # (repick) pick(): greedy by rank against the placed size
    if _env('SP_BYHAND', 1): U = [q for q in U if tuple(q[:3]) in PFIRST] + [q for q in U if tuple(q[:3]) not in PLEFT | PFIRST]
    for q in U:
        W_ = (D.tab('sprite_width_lookup', q[0]) >> 4) + 1; H_ = (D.tab('sprite_height_lookup', q[0]) >> 3) + 1
        if ((W_ + 2) // 2) * H_ > 256: continue
        hot.append(q)
        if len(hot) > 127 or len(build(DATA_AT)[0]) + 6 * len(hot) > HOTCAP: hot.pop()
    pairs = sorted({(s, p) for s, p, ac, _ in hot}); imgs = [(s, p, ac) for s, p, ac, n in sorted(hot, key=lambda q: (q[0], -q[3], q[1], q[2]))]
cmd = sys.argv[1] if len(sys.argv) > 1 else 'report'
if cmd == 'report':
    blob, where, hs, cb = build(0x8000); tot = sum(q[3] for q in U); got = sum(q[3] for q in hot)
    print(f'hot: {len(hot)} images (sprite, palette, way round) of {len(pairs)} pairs, at both alignments: {hs} bytes; cold: {len(sprs)} sprites, each once: {len(cb)} bytes (AUX); tables {2 * NSPR + NSPR + 6 * len(imgs) + 1 + 2 * NSPR}')
    if tot: print(f'the recorded game plots {tot} bytes of rectangles; the hot set covers {got} ({100 * got / tot:.1f}%)')
    for s, p, ac, n in U[:70]: print(f"  {'*' if (s, p, ac, n) in hot else ' '} sprite &{s:02X} palette &{p:02X} {'across' if ac else 'as it is'}: {n} bytes plotted, {hotsize(s)} stored ({n / hotsize(s):.0f} a byte)")
elif cmd == 'pick':                                  # (repick: the hot set as picked, for bench/rptab.py)
    print(json.dumps(dict(hot=[[s, p, ac] for s, p, ac, _ in hot], data=len(build(DATA_AT)[0]), rooms=sum(len(v) for v in EXTRA.values()))))
elif cmd == 'prep':                                  # (fj: the data's size at its address, DATA_AT: the hot rectangles' rooms depend on it; image checks it)
    os.makedirs(B, exist_ok=True); blob, where, hs, cb = build(DATA_AT)
    open(f'{B}/data.6502', 'w').write(f'SP_NHOT = {len(imgs)}\nSP_DATA = {len(blob)}\nSP_CDATA = {len(cb)}\nMX_LO = {MX[0]}\nMX_HI = {MX[1]}\n')
    print(f'mksp: {len(hot)} hot images of {len(pairs)} pairs ({hs} bytes); data {len(blob)} bytes')
    # (port4) the game's two size tables for the spr bank's plot logic (spr/pl.6502): pl_swl, pl_shl
    open(f'{B}/swl.6502', 'w').write(''.join(f".{nm}\n" + ''.join('    EQUB ' + ', '.join(f'&{D.tab(t, s):02X}' for s in range(k, min(k + 16, 0x7D))) + '\n' for k in range(0, 0x7D, 16)) for nm, t in (('pl_swl', 'sprite_width_lookup'), ('pl_shl', 'sprite_height_lookup'))))
elif cmd == 'image':
    Y = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{B}/symbols.txt').read()))[0]; X = bytearray(open(f'{B}/SP.bin', 'rb').read())
    def put(a, data): X[a - 0x8000:a - 0x8000 + len(data)] = data
    assert Y['sp_data'] == DATA_AT, f"sp_data is &{Y['sp_data']:04X}: DATA_AT (hot/mksp.py) must be it"
    assert Y['ax_data'] == AX_DATA, f"ax_data is &{Y['ax_data']:04X}: AX_DATA (hot/mksp.py) must be it"
    blob, where, hs, cb = build(Y['sp_data']); assert Y['ax_data'] + len(cb) <= Y['ax_dend'], 'the sheet does not fit in AUX'; assert Y['sp_data'] + len(blob) <= Y['sp_dend'], 'the data does not fit'; put(Y['sp_data'], blob)
    if ROOMS: assert Y['ln_e2'] <= ROOMS[0][0] and ROOMS[0][1] <= 0x80F6 and Y['cu_3'] + 14 <= ROOMS[1][0] and ROOMS[1][1] <= Y['qh_cell'] & 0xFF00, 'ROOMS (hot/mksp.py) are not spare'
    for a, data in EXTRA.items(): assert X[a - 0x8000:a - 0x8000 + len(data)] in (bytes(len(data)), data), 'a room is not empty'; put(a, data)
    put(Y['sp_hs'], bytes(s | ac << 7 for s, p, ac in imgs) + b'\xff'); put(Y['sp_hp'], bytes(p for s, p, ac in imgs))
    hx = bytearray(b'\xff' * NSPR)
    for n, (s, p, ac) in reversed(list(enumerate(imgs))): hx[s] = n
    put(Y['sp_hx'], hx)
    for n, (s, p, ac) in enumerate(imgs):
        for v in range(2):                         # (s48: by image: each alignment)
            a = where[('hot', s, p, ac, v)]; X[Y['sp_hl'] - 0x8000 + 2 * n + v] = a & 255; X[Y['sp_hh'] - 0x8000 + 2 * n + v] = a >> 8
    put(Y['sp_cu'], bytes(cost(s)[0] if s in sprs else 255 for s in range(NSPR)))
    for s in range(NSPR):
        X[Y['sprite_width_lookup'] - 0x8000 + s] = D.tab('sprite_width_lookup', s); X[Y['sprite_height_lookup'] - 0x8000 + s] = D.tab('sprite_height_lookup', s)
    for s in sprs: w = where[('cold', s)]; X[Y['sp_sl'] - 0x8000 + s] = w & 255; assert not (w >> 8) & 0x40; X[Y['sp_sh'] - 0x8000 + s] = w >> 8 | (0x40 if bfok(s) or bflarge(s) else 0)
    p = where['pool']; assert p & 255 == 0 and X[Y['ln_nx'] - 0x8000] == 0xB9 and X[Y['ln_nx'] - 0x7FFF] | X[Y['ln_nx'] - 0x7FFE] << 8 == p + 544, 'hot/ln.6502 ln_t is not in the pool'; put(Y['bk_l'], bytes((7, 140, 7, 140))); put(Y['bk_h'], bytes(p + d >> 8 for d in (0, 0, 256, 256)))
    assert all((len(full(s)[0]) + 2) // 2 <= 9 for s in sprs), 'an image of more than nine columns'      # (rq, hot/plot.6502 sj_put: at most one page's end inside a row in four cell rows)
    for s in sprs:                                    # (E43: what hot/bf.6502 takes for granted)
        W, H = len(full(s)[0]), len(full(s)); z = [((W + o + 1) // 2) * H for o in (0, 1)]
        if bfok(s): assert z[0] <= 116 and (z[1] <= 116 or s in (0x17, 0x5D)) and z[1] <= 133 and not (H == 32 and W > 8)
        if bflarge(s): assert z == [256, 288] and H == 32 and W - 1 >= 8
    for f, lo, ws in (('AXC', Y['ax_lo'], ((Y['ax_data'], cb),)), ('AXB', Y['axb_lo'], ((Y['a_ptv'], D.ptv), (Y['a_pvv'], D.pvv)))):
        A = bytearray(open(f'{B}/{f}.bin', 'rb').read())                     # (o5: AUX's cold area, the sheet; its tables' palettes)
        for a, data in ws: A[a - lo:a - lo + len(data)] = data
        open(f'{B}/{f}.bin', 'wb').write(A)
    assert MX == (Y['sp_data'] + (MX[0] - Y['sp_data']), MX[1])
    ca, cb = D.colours(MXA), D.colours(MXB); t = list(range(64))      # (g91: the involution between the two palettes' screen bytes)
    for a in range(4):
        for b in range(4): x, y = (ca[a] << 1) | ca[b], (cb[a] << 1) | cb[b]; assert x < 64 and y < 64; t[x], t[y] = y, x
    assert all(t[t[v]] == v for v in range(64))
    for a in range(4):                                                # (E39: hot/pot.6502's arithmetic is it, for every pair of his colours)
        for b in range(4): v = (ca[a] << 1) | ca[b]; w = (cb[a] << 1) | cb[b]; g = lambda v: v ^ (((v & ~(v >> 2)) & 3) << 4 | ((v >> 2) & (v >> 4) & 3)); assert g(v) == w and g(w) == v
    open(f'{B}/SP.bin', 'wb').write(X); print(f'mksp: data &{Y["sp_data"]:04X}-&{Y["sp_data"] + len(blob) - 1:04X}; {Y["sp_dend"] - Y["sp_data"] - len(blob)} bytes spare')
