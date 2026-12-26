#!/usr/bin/env python3
"""roomtest.py [N]: the room of the long slot's queue is never overdrawn: every hot, pool and large image the game has, in its own forms, drawn (xe_img) with every room jq_g from 0 to 145: what is left may not be more than there was (it wrapped round under 0 at
a room of exactly 128 (E100), three whole cell rows of eight columns: edge seed 415, 2026-12-26), and the entries' cost, two quanta a unit, not more than was taken"""
import sys, collections; N_ = int(sys.argv[1]) if len(sys.argv) > 1 else 3; sys.argv = ['x']
from pairs import *; from fast import F
rng = random.Random(3); S.rng = rng; m = fresh(); B = m.b[5]; m.ram[0x3000:0x8000] = b'\x80' * 0x5000; f = F(m); q = f.q; y_ = lambda n, i=0: Y[n] + i - 0x8000; bad = collections.Counter(); ex = {}; n = 0
def pub(s, p, ac, ud, x, y):
    r = m.ram
    for a, v in (('current_object', 4), ('this_object_sprite', s), ('this_object_palette', p), ('this_object_flags', 0), ('skip_sprite_calculation_flags', 0), ('this_object_x', x >> 4), ('this_object_x_low', (x & 15) << 4), ('this_object_y', y >> 5), ('this_object_y_low', (y & 31) << 3)): r[ZP[a]] = v & 255
    r[ipc.get('SH_FLIP', 0x5B)] = ac << 7 | ud << 6; B[y_('q_ks')] = 255; B[y_('R_n'):y_('R_n', 32)] = bytes(32); B[y_('R_k'):y_('R_k', 32)] = bytes(32); B[y_('bk_s'):y_('bk_s', 4)] = b'\xff' * 4; B[y_('ct_a'):y_('ct_a', 20)] = b'\xff' * 20; B[y_('W_own')] = 255
    B[y_('jq_n')] = B[y_('q_rd')] = B[y_('q_wr')] = 0; B[y_('D_c'):y_('D_c', 16)] = bytes(16); B[y_('D_b'):y_('D_b', 16)] = bytes(16); q.cur = 5; q.s = 0xE0; f.call(Y['dw_show'])
# ---- first the two places that measure rows against the room, their own instructions, every room 0 to 255 against everything they can be offered
def G_(n): return B[y_(n)] if Y[n] >= 0x8000 else m.ram[Y[n]]
def P_(n, v):
    if Y[n] >= 0x8000: B[y_(n)] = v & 255
    else: m.ram[Y[n]] = v & 255
def whole():      # ln_c1's (a large image's whole cell rows): the limit it makes of the room, then 1 to 4 rows of 1 to 8 columns against it
    n = b_ = lost = far = 0; w = []
    for g in range(49, 256):      # (under 49 it does not come here: CMP #49)
        q.cur = 5; q.s = 0xE0; q.p = 0; q.pc = Y['ln_c2'] - 20; P_('jq_g', g); f.go((Y['ln_c2'],)); lim_ = B[y_('ln_qr') + 1]
        for c in range(18, 82, 9):
            for r in range(1, 5):
                x = 9 + r * c; n += 1; t = (x + 6 + 1) >> 1
                if x > 255: continue
                if x < lim_ and t > g: b_ += 1; w.append((g, x, t))
                lost += x >= lim_ and t <= g and g <= 145; far += x >= lim_ and t <= g and g > 145
    print(f'whole cell rows: {n} cases, taken with too little room {b_} {w[:3]}; refused though there was room {lost} (at rooms over 145, which there never are, {far})'); return b_
def rows():      # sj_put's (any hot image's rows): 1 to 9 columns, 1 to 32 lines, eight places in the first row, a page's end in it or not
    n = b_ = 0; w = []; E = (Y['sj_e'], Y['qh_cell'], Y['sj_no'])
    for g in range(256):
        for nc in range(1, 10):
            for ln in range(1, 33):
                for ph in range(8):
                    pg = (g + ln + ph) & 1; P_('jq_g', g); P_('jq_n', 0); P_('x_nc', nc); P_('x_n8', 8 * nc); P_('x_cnt', ln); P_('x_a', 0xF8 & (0x40 - 8 * nc if not pg and nc < 8 else 0x3F & ~7)); P_('x_q', 0); q.cur = 5; q.s = 0xE0; q.a = ph; q.pc = Y['sj_put']; e = f.go(E); n += 1
                    if e == 2 or not G_('x_q'): continue
                    t = (G_('x_q') + B[y_('sj_pg') + 1] + 1) >> 1
                    if t > g: b_ += 1; w.append((g, nc, ln, ph, G_('x_q'), t))
    print(f'any rows: {n} cases, taken with too little room {b_} {w[:3]}'); return b_
over = whole() + rows()
for s, p in OBJ:
    big = K.bflarge(s); h = len(K.full(s))
    for g0 in range(146):
        for _ in range(N_ * (12 if big else 1)):
            ac, odd, ud = rng.randrange(2), rng.randrange(2), 0 if big else rng.randrange(2); w = 2 * rng.randrange(8); wy = 0x100 + w; l0 = rng.randrange(48, max(49, 186 - h)) if rng.random() < .7 else rng.randrange(-h, 208); c = rng.randrange(8) + 16; y = ((wy & ~7) - 48 + l0) & 0x1FFF; x = 2 * (c + rng.randrange(0, 47)) + odd
            pub(s, p, ac, ud, x, y); e = 9
            if not B[y_('R_n', e)] or not B[y_('R_f', e)] & 0x80: continue
            cb = 0x3000 + 8 * rng.randrange(0xA00) if _ % 2 else 0x7000 + 8 * rng.randrange(0x200); jn = rng.randrange(0, 4); jw = rng.randrange(8)
            for a, v in (('w_pa', cb), ('w_x', c), ('cl_x', c), ('cl_w', 56), ('w_y', wy), ('xr_nw', 1), ('xl_f', 0), ('xl_m', 0), ('jq_n', jn), ('jq_rd', jw - jn & 7), ('jq_wr', jw), ('jq_g', g0)): B[y_(a)] = v & 255
            B[y_('w_pa') + 1] = cb >> 8; B[y_('w_y') + 1] = wy >> 8; m.ram[ipc['LW_XD']] = 0; m.ram[ipc['LW_WW']] = 1; q.cur = 5; q.t = 1; q.s = 0xE0; q.pc = Y['xr_q']; f.go((Y['xr_0c'],)); q.x = e; q.t = 1; f.call(Y['xe_img']); n += 1
            g1 = B[y_('jq_g')]; k = B[y_('jq_n')] - jn; cost = sum(B[y_('jq_q', jw + i & 7)] for i in range(k))
            if g1 > g0 or cost > 2 * (g0 - g1): kd = ('large' if big else 'other', g0); bad[kd] += 1; ex.setdefault(kd, f'sprite {s:02x} palette {p:02x} {"odd" if odd else "even"} line {l0}: room {g0} -> {g1}, {k} entries, {cost} quanta')
print(f'roomtest: {n} images; the room overdrawn {sum(bad.values())} times'); [print('  ', k, v, ex[k]) for k, v in sorted(bad.items())]; print('ROOMTEST', 'FAIL' if bad or over else 'PASS'); sys.exit(bool(bad or over))
