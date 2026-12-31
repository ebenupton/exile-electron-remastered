#!/usr/bin/env python3
"""largecost.py [N]: the time of one large image (xe_img, units, hot/bus6502.c) by sprite, alignment and the queue's room, at every line, phase and column of a square and random places in the ring: whole (inside every square's lines) and cut: what hot/mksp.py's sp_cu and hot/dx.6502 xr_ci may charge"""
import sys; AV = sys.argv[1:]; sys.argv = ['x']
from pairs import *; from fast import F
N = int(AV[0]) if AV else 3; rng = random.Random(9); S.rng = rng; m = fresh(); B = m.b[5]; m.ram[0x3000:0x8000] = b'\x80' * 0x5000; f = F(m); q = f.q; y_ = lambda n, i=0: Y[n] + i - 0x8000; W = {}
C_ = sorted({(s, p) for s, p in list(OBJ) + [(u[0], u[1]) for u in K.U] if K.bflarge(s)}); print('large:', [(hex(a), hex(b)) for a, b in C_])
for s, p in C_:
    for ac in (0, 1):
        for odd in (0, 1):
            B[y_('q_ks')] = 255; B[y_('R_n'):y_('R_n', 32)] = bytes(32); B[y_('R_k'):y_('R_k', 32)] = bytes(32); B[y_('bk_s'):y_('bk_s', 4)] = b'\xff' * 4; B[y_('ct_a'):y_('ct_a', 20)] = b'\xff' * 20; B[y_('W_own')] = 255; B[y_('jq_n')] = 0; S.publish(m, s, p, ac, 0, 80 + odd, 0x140, 0); e = 9; assert B[y_('R_k', e)] >= 0x84 and B[y_('R_f', e)] & 0x80
            for l0 in range(17, 206):
                for w in range(0, 16, 2):
                    for c in range(8):
                        for _ in range(N):
                            wy = 0x100 + w; cb = 0x3000 + 8 * rng.randrange(0xA00) if _ % 2 else 0x7000 + 8 * rng.randrange(0x200); cl = (20 + c); wl = (wy & ~7) - 48 + l0; B[y_('R_wl', e)] = wl & 255; B[y_('R_wh', e)] = wl >> 8; clx = c; B[y_('R_cl', e)] = clx + rng.randrange(0, 47)
                            for a, v in (('w_pa', cb), ('w_x', clx), ('cl_x', clx), ('cl_w', 56), ('w_y', wy), ('xr_nw', 1), ('xl_f', 0), ('xl_m', 0), ('jq_n', 0), ('jq_rd', 0), ('jq_wr', 0), ('jq_g', rng.choice((145, 145, 0, rng.randrange(145))))): B[y_(a)] = v & 255
                            room = B[y_('jq_g')]; B[y_('w_pa') + 1] = cb >> 8; B[y_('w_y') + 1] = wy >> 8; m.ram[ipc['LW_XD']] = 0; q.cur = 5; q.t = 1; q.s = 0xE0; q.pc = Y['xr_q']; m.ram[ipc['LW_WW']] = 1; f.go((Y['xr_0c'],)); q.x = e; q.t = 1; t = f.call(Y['xe_img']) / 64
                            cut = not (B[y_('x_as')] <= l0 and l0 + 33 < B[y_('x_ae')] + 0); k = (hex(s), hex(p), 'odd' if odd else 'even', 'room 145' if room == 145 else 'less' if room else 'none', 'cut' if cut else 'whole')
                            if t > W.get(k, (0,))[0]: W[k] = (round(t, 1), l0, w, c, hex(cb))
for k in sorted(W): print(*k, *W[k])
