#!/usr/bin/env python3
"""ljtest.py N SEED: (E78) the L job's drawing of a record (xe_img with xl_m: hot/dx.6502 xe_cut) against its rule worked out byte by byte: the column a step brought in (xl_c) whole, a square of a class a vertical step moved (xl_k1, xl_k2) in its sixteen lines, nothing else, all cut to what each class holds; every kind of image, ready, pooled and from the sheet,
both ways up; random windows, bands, steps, room in the queue.  And the time, over the image's own charge"""
import sys, hashlib; DG = hashlib.md5(); AV = sys.argv[1:]; sys.argv = ['x']
from pairs import *; from fast import F
N = int(AV[0]) if AV else 4000; rng = random.Random(int(AV[1]) if len(AV) > 1 else 1); S.rng = rng; m = fresh(); B = m.b[5]; f = F(m); q = f.q; y_ = lambda n, i=0: Y[n] + i - 0x8000; sh = bytes(B[y_('sp_sh'):y_('sp_sh') + 128]); bad = drew = 0; W = {}
def g(n, i=0): return B[y_(n, i)] if Y[n] >= 0x8000 else m.ram[Y[n] + i]
for t in range(N):
    s, p = rng.choice(OBJ); big = K.bflarge(s); sheet = rng.random() < .25; ac = rng.randrange(2); ud = 0 if big else rng.randrange(2); wy = 0x100 + 2 * rng.randrange(128); xd = rng.choice((0, 0, 2, -2)); h = len(K.full(s)); l0 = rng.choice((48, 40, 184, 192, 176, 200)) + rng.randrange(-h - 4, 12); clx = rng.randrange(8, 24); x = 2 * (clx + rng.randrange(-6, 58)) + rng.randrange(2); y = ((wy & ~7) - 48 + l0) & 0x1FFF
    B[y_('q_ks')] = 255; B[y_('R_n'):y_('R_n', 32)] = bytes(32); B[y_('R_k'):y_('R_k', 32)] = bytes(32); B[y_('bk_s'):y_('bk_s', 4)] = b'\xff' * 4; B[y_('ct_a'):y_('ct_a', 20)] = b'\xff' * 20; B[y_('W_own')] = 255; B[y_('sp_sh', s)] = sh[s] & (0xBF if sheet else 0xFF)
    for a, v in (('current_object', 4), ('this_object_sprite', s), ('this_object_palette', p), ('this_object_flags', 0), ('skip_sprite_calculation_flags', 0), ('this_object_x', x >> 4), ('this_object_x_low', (x & 15) << 4), ('this_object_y', y >> 5), ('this_object_y_low', (y & 31) << 3)): m.ram[ZP[a]] = v & 255
    m.ram[ipc.get('SH_FLIP', 0x5B)] = ac << 7 | ud << 6; B[y_('jq_n')] = B[y_('q_rd')] = B[y_('q_wr')] = B[y_('D_c', 4)] = B[y_('D_b', 4)] = 0; q.cur = 5; f.call(Y['dw_show']); e = 9
    cb = 0x3000 + 8 * rng.randrange(0xA00) if t % 3 else 0x7000 + 8 * rng.randrange(0x200); k1, k2 = rng.sample(range(8), 2); k1, k2 = (rng.choice((k1, 0xFF)), rng.choice((k2, 0xFF, 0xFF))); s1, s2 = (8 * rng.choice((3, 4, 5, 6, 7, 20, 21, 22, 23, 24)) for _ in (0, 1)); w_ = rng.choice((56, 55)); xc = rng.choice((clx, clx + w_ - 1, clx ^ 0x80, clx ^ 0x80)); room = rng.choice((145, 0, 40))
    for a, v in (('w_pa', cb), ('w_x', clx), ('cl_x', clx), ('cl_w', w_), ('w_y', wy), ('xr_nw', 1), ('xl_f', 0), ('xl_m', 0), ('jq_n', 0), ('jq_rd', 0), ('jq_wr', 0), ('jq_g', room), ('D_ln', 0), ('xl_c', xc), ('xl_k1', k1), ('xl_k2', k2), ('xl_s1', s1), ('xl_s2', s2)): B[y_(a)] = v & 255
    B[y_('w_pa') + 1] = cb >> 8; B[y_('w_y') + 1] = wy >> 8; m.ram[XD] = xd & 255; m.ram[ipc['LW_WW']] = 1; q.cur = 5; q.t = 1; q.s = 0xE0; q.pc = Y['xr_q']; f.go((Y['xr_0c'],)); scr = bytes(rng.choices((0x80, 0x90, 0x05, 0xF3), weights=(6, 1, 1, 1), k=0x5000)); m.ram[0x3000:0x8000] = scr
    ready = B[y_('R_f', e)] & 0x80; cs = B[y_('R_cs', e)]; img = None
    if ready: rec_ = record(m, e)
    keep_as = B[y_('x_as')]; B[y_('x_as')] = B[y_('xl_m')] = 255; q.t = 1; q.x = e; u = f.call(Y['xe_img']) / 64; B[y_('xl_m')] = 0; B[y_('x_as')] = keep_as; kind = ('ready' if ready else 'sheet') + (' up-down' if ud else '')
    if u - cs > W.get(kind, (-99,))[0]: W[kind] = (round(u - cs, 1), hex(s), f'took {u:.1f}, its charge {cs}', l0, wy & 15, xd, hex(k1), s1, hex(k2), s2, xc - clx)
    if not ready:      # the sheet's image: its bytes are its whole picture's, drawn alone on a clear ring
        if big: continue
        keep = bytes(m.ram); kb = bytes(B); m.ram[0x3000:0x8000] = b'\x80' * 0x5000; B[y_('x_as')] = 0; B[y_('x_ae')] = 255; B[y_('jq_g')] = 0
        # (put where nothing cuts it)
        wl = ((B[y_('x_oh')] << 8 | B[y_('x_ol')]) + 80) & 0x1FFF; B[y_('R_wl', e)] = wl & 255; B[y_('R_wh', e)] = wl >> 8; B[y_('R_cl', e)] = clx + 20; q.cur = 5; f.call(Y['xe_img']); n, hc = B[y_('R_n', e)], B[y_('R_hc', e)]
        img = bytes(m.ram[0x3000 + at_(m, 80 + k, 20 + c)] ^ 0x80 for c in range(n) for k in range(hc)); m.ram[:] = keep; B[:] = kb; wl, cl = B[y_('R_wl', e)] | B[y_('R_wh', e)] << 8, B[y_('R_cl', e)]; rec_ = (cl, wl, hc, n, img)
    want = bytearray(scr); cl, wl, hc, n, im = rec_; any_ = 0
    for c in range(n):
        cc = (cl + c - clx) & 255; w = (cl + c) & 255; k = w >> 3 & 7
        if cc >= w_: continue
        for r in range(hc):
            l = (wl + r - (B[y_('x_oh')] << 8 | B[y_('x_ol')]) + 4096 & 0x1FFF) - 4096
            if not 0 <= l < 256 or not held(m, l, cc): continue
            if w != xc & 255 and not (k == k1 and s1 <= l < s1 + 16 or k == k2 and s2 <= l < s2 + 16): continue
            o = at_(m, l, cc); v = want[o] ^ im[c * hc + r]; any_ = 1
            if v & 0x80: want[o] = v
    drew += any_; DG.update(bytes(picture(m)))
    if ready and picture(m) != want:
        bad += 1
        if bad < 6: print('WRONG', t, hex(s), kind, 'line', l0, 'phase', wy & 15, 'step', xd, 'k1 %x %d k2 %x %d' % (k1, s1, k2, s2), 'column', xc - clx, 'image at', cl - clx, 'n', n, 'room', room, sum(a != b for a, b in zip(picture(m), want)))
for k in W: print(f'{k:16s} most over its charge', *W[k])
print(f'ljtest: {N} records, {drew} with something to draw, {bad} wrong (ready-made ones: those from the sheet by the digest of all the pictures, against another build of the same images: TREE=...); digest {DG.hexdigest()}'); sys.exit(bad > 0)
