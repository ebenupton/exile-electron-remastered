#!/usr/bin/env python3
"""pairs.py [N] [SEED] [CLASS...]: whole ops (xe_slot to xr_7: the old image off, the new one on) of the image pairs that might pass a clean tail, on the bus-exact model, both published by the game's own code, with the slot's whole room, at every phase and step of the bands, over both their ends and inside,
the new image up to 16 lines and 4 columns from the old (more than any object goes in a loop).  A clean tail holds 192 units (XB_NT; 193.0 the least seen).  Prints, a class: pairs, the most, how many over"""
import sys; A_ = sys.argv[1:]
sys.argv = ['singles.py']; import singles as S; from singles import *
N = int(A_[0]) if A_ else 400; SEED = int(A_[1]) if len(A_) > 1 else 1; ONLY = [a for a in A_[2:] if a != 'check']
S.rng = rng = random.Random(SEED); LIM = 192; CHECK = 'check' in A_
def tail(c):
    r = []
    for i in range(40): r.append(c.pc); c.step()
    return r
def picture(m):      # the ring with the queued rows in it, drawn as the long slot's engine does (columns of lines, each byte exclusive-or unless its bit 7 would clear)
    B = m.b[5]; r = bytearray(m.ram[0x3000:0x8000]); z = lambda n, i: B[Y[n] + i - 0x8000]
    for i in range(G(m, 'jq_n')):
        n, w, h, a0, l = (z('jq_l', i) & 127) + 1, z('jq_w', i) // 8, z('jq_h', i), z('jq_sh', i) << 8 | z('jq_sl', i) & 0xF8, z('jq_sl', i) & 7; src = z('jq_ih', i) << 8 | z('jq_il', i); up = z('jq_l', i) >> 7
        for c in range(w):
            for k in range(n):
                li = l + k; a = a0 + c * 8 + 576 * (li >> 3) + (li & 7); a -= 0x5000 if a >= 0x8000 else 0; o = src + c * h + k if up else src + 7 + c * h - k; v = r[a - 0x3000] ^ B[o - 0x8000]
                if v & 0x80: r[a - 0x3000] = v
    return r
def at_(m, l, cc): return ((G(m, 'x_cbb') | m.b[5][Y['x_cbb'] + 1 - 0x8000] << 8) - 0x3000 + 8 * cc + 576 * ((l >> 3) - 6) + (l & 7)) % 0x5000
def held(m, l, cc):      # does this column's square hold this line, now and after the step?
    k = (G(m, 'cl_x') + cc >> 3) & 7; f = lambda ph, lb: G(m, lb) - 16 * (k >= G(m, ph)); a, b = f('x_ph1', 'x_lb1'), f('x_ph2', 'x_lb2'); return max(a, b) <= l < min(a, b) + 160
def model(m, scr, recs):
    r = bytearray(scr); B = m.b[5]
    for cl, wl, hc, n, img in recs:
        for c in range(n):
            for k in range(hc):
                l = (wl + k - (G(m, 'x_ol') | m.b[5][Y['x_oh'] - 0x8000] << 8)) & 0x1FFF; cc = (cl + c - G(m, 'cl_x')) & 255
                if l < 256 and cc < 56 and held(m, l, cc):
                    q = at_(m, l, cc); v = r[q] ^ img[c * hc + k]
                    if v & 0x80: r[q] = v
    return r
def record(m, e):        # a hot upright or up-down image's record as (column, line, lines, columns, its bytes)
    B = m.b[5]; z = lambda n: B[Y[n] + e - 0x8000]; h = z('R_h'); a = z('R_cph') << 8 | z('R_cpl'); up = not z('R_f') & 0x40
    return z('R_cl'), z('R_wh') << 8 | z('R_wl'), z('R_hc'), z('R_n'), bytes(B[a + c * h + (z('R_r0') + k if up else z('R_r0') - k) - 0x8000] for c in range(z('R_n')) for k in range(z('R_hc')))
CL = {}      # name: (old sprite, palette, mode), (new ...), same place
for s, p in ((0x17, 0x10), (0x17, 0x12), (0x17, 0x34), (0x5D, 0x2E), (0x56, 0x33), (0x70, 0x65), (0x41, 0x42), (0x4B, 0x6B), (0x4A, 0x6B), (0x16, 0x33), (0x61, 0xF7), (0x3C, 0x42)):
    CL[f'{s:02x}/{p:02x} sheet to ready'] = ((s, p, 'sheet'), (s, p, 'ready'), 0); CL[f'{s:02x}/{p:02x} sheet to sheet'] = ((s, p, 'sheet'), (s, p, 'sheet'), 0)
CL['machine, two colours, ready'] = ((0x47, 0x52, 'ready'), (0x47, 0x62, 'ready'), 1); CL['machine to its explosion, ready'] = ((0x47, 0x62, 'ready'), (0x17, 0x12, 'ready'), 2); CL['machine to its explosion from the sheet'] = ((0x47, 0x62, 'ready'), (0x17, 0x12, 'sheet'), 2)
CL['giant wall, ready'] = ((0x39, 0x0C, 'ready'), (0x39, 0x0C, 'ready'), 0)
def one(m, sh, a, b, same, near=None):
    B = m.b[5]; h = len(K.full(a[0])); ac = rng.randrange(2) if a[0] != 0x39 or 1 else 0; ud = rng.randrange(2) if not K.bflarge(a[0]) else 0; wy = rng.randrange(0x100, 0x200, 2); xd = 0
    l0 = rng.choice((rng.randrange(48 - h, 206), rng.choice((48, 40, 56)) - rng.randrange(-3, h + 3), rng.choice((194, 186, 202)) - rng.randrange(-3, h + 3))); y = (wy & ~7) - 48 + l0; x = 2 * rng.randrange(8, 44) + rng.randrange(2) if not same == 1 else 2 * 8 * rng.randrange(1, 6)
    dx, dy = (0, 0) if same else (rng.choice((0, 0, 0, 1, -1, 2, -2, 5, -5, 8, -8)), rng.choice((0, 1, 1, 2, -1, -1, -2, 4, -4, 8, -8, 16, -16)))
    P(m, 'q_ks', 0xFF); 
    for i in range(32): B[Y['R_n'] + i - 0x8000] = 0; B[Y['R_k'] + i - 0x8000] = 0
    for i in range(4): B[Y['bk_s'] + i - 0x8000] = 0xFF
    for i in range(20): B[Y['ct_a'] + i - 0x8000] = 0xFF
    P(m, 'jq_n', 0); P(m, 'W_own', 0xFF); r = []
    for z, (s, p, mode) in enumerate((a, b)):
        B[Y['sp_sh'] - 0x8000:Y['sp_sh'] - 0x8000 + 128] = sh
        if mode == 'sheet': B[Y['sp_sh'] + s - 0x8000] &= 0xBF
        P(m, 'jq_n', 0); keep = B[Y['D_b'] + 4 - 0x8000]
        S.publish(m, s, p, ac, ud, x + z * dx, (y + z * dy) & 0x1FFF, z); f = B[Y['R_f'] + 9 - z - 0x8000] >> 7
        if f != (mode == 'ready'): return None
    keep_r = [record(m, 9), record(m, 8)] if CHECK and all(B[Y['R_f'] + e - 0x8000] & 0x80 for e in (8, 9)) else None
    S.bands(m, wy, xd); B[Y['D_b'] + 4 - 0x8000] = 1
    for v, q in (('xe_k', 4), ('xe_d', 9), ('jq_n', 0), ('jq_rd', 0), ('jq_wr', 0), ('jq_g', 145), ('D_ln', 0)): P(m, v, q)
    for i in range(16): B[Y['D_lp'] + i - 0x8000] = 0
    scr = bytes(m.ram[0x3000:0x8000]); m.ram[0xFB] = 192; P(m, 'W_own', 0xFF); B[Y['D_c'] + 4 - 0x8000] = 1; end = (Y['xr_7'], Y['xr_wt'])
    c = C(m); c.t = 1; c.s = 0xE0; c.x = 4; c.pc = Y['xr_g0']; seen = None
    while c.pc not in end:
        if c.pc == Y['xv_vis']: seen = c.t; at = picture(m)
        c.step(); assert c.t < 64 * 2000, 'it does not end: ' + str([hex(p) for p in tail(c)])
    assert c.pc == end[0], 'not begun in a clean tail'
    if CHECK and keep_r:       # the picture: as the two records drawn one byte at a time by the model
        want = model(m, scr, keep_r); got = picture(m); v0 = 48 + (wy & 7)
        if got != want: return 999, 'WRONG in %d places ' % sum(p != q for p, q in zip(got, want)) + str((l0, dy, x, dx, wy))
        if seen and at != want:
            vis = {at_(m, l, cc) for l in range(v0, v0 + 128) for cc in range(56)}; z = [i for i in range(0x5000) if at[i] != want[i] and i in vis]
            if z: return 999, 'NOT YET in %d places ' % len(z) + str((l0, dy, x, dx, wy))
    return (seen or c.t) / 64 + 3, 'line %d%+d of %d..%d step %d column %d%+d/2 odd %d across %d ud %d%s' % (l0, dy, G(m, 'x_as'), G(m, 'x_ae'), xd, x // 2 & 7, dx, x & 1, ac, ud, ' (all %.0f)' % (c.t / 64) if seen else '')
if __name__ == '__main__':
    m = fresh(); B = m.b[5]; m.ram[0x3000:0x8000] = bytes(rng.choices((0x80, 0x90, 0x05), weights=(8, 1, 1), k=0x5000)); sh = bytes(B[Y['sp_sh'] - 0x8000:Y['sp_sh'] - 0x8000 + 128]); tot = 0
    for nm, (a, b, same) in CL.items():
        if ONLY and not any(o in nm for o in ONLY): continue
        v = [q for q in (one(m, sh, a, b, same) for t in range(N)) if q]; 
        if not v: print(f'{nm:42s} never'); continue
        v.sort(reverse=True); over = sum(q[0] > LIM for q in v); tot += over; print(f'{nm:42s} {len(v):6d} pairs, the most {v[0][0]:6.1f}, over {LIM}: {over:5d} ({100 * over / len(v):.1f}%)   {v[0][1]}')
    print('pairs:', 'PASS' if not tot else f'FAIL: {tot} over'); sys.exit(tot > 0)
