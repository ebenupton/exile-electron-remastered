#!/usr/bin/env python3
"""unitsafe.py SPRITE N SEED: (E99) every large image in every form, the game's or not (palettes by the lines they leave black, both ways round and up, both alignments), alone: what xr_ci charges it and what xe_img takes (hot/bus6502.c), at every line,
N random draws of phase, column, step, place in the ring, room and entries in the queue for each: for each charge the most time taken -> build/stage/us-SPRITE.json; unitsafe.py sum: the least time by the clock behind each count of time left"""
import sys, json, os; AV = sys.argv[1:]; R0 = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/'
if AV[0] == 'sum':
    T = {}
    for s in ('23', '24', '39', '47'):
        for k, v in json.load(open(R0 + f'us-{s}.json')).items(): T[int(k)] = max(T.get(int(k), (0,)), tuple(v))
    # images' charges add up; an op has 9 (XB_OP), true at the most, for one image or two; f[C]: the most over its charges a tail may be that was charged C or less
    B = 192; f = [0.0] * (B + 1)
    items = [(c + 9, v[0] - c) for c, v in T.items()] + [(c + d + 9, v[0] - c + w[0] - d) for c, v in T.items() for d, w in T.items() if c + d + 9 <= B]
    for C in range(1, B + 1): f[C] = max([f[C - 1]] + [f[C - c] + e for c, e in items if c <= C and e > 0])
    print('charge of one image: the most over it (sprite, palette, ...)'); [print(f'  {c:4d}: {v[0] - c:+.1f} took {v[0]}', *v[1:]) for c, v in sorted(T.items()) if v[0] > c]
    print('time left by the charges -> the least left by the clock (less 3.3 more: the tail\'s own count, bench/chsee.py)'); print('  ' + '  '.join(f'{x}:{x - f[B - x] - 3.3:.0f}' for x in range(48, B + 1, 4)))
    for n in (2, 3, 4, 5):
        need = 1.5 + 8.3 * n; ok = [x for x in range(B + 1) if all(y - f[B - y] - 3.3 >= need for y in range(x, B + 1))]; print(f'  {n} units want {need:.1f}: the least safe count {min(ok) if ok else None}')
    sys.exit()
from_ = AV; sys.argv = ['x']
from pairs import *; from fast import F
SPN, N, SEED = int(from_[0], 16), int(from_[1]), int(from_[2])
OUT = R + '/build/stage/'; rng = random.Random(SEED); S.rng = rng; m = fresh(); B = m.b[5]; m.ram[0x3000:0x8000] = b'\x80' * 0x5000; f = F(m); q = f.q; y_ = lambda n, i=0: Y[n] + i - 0x8000; W = {}; n = 0
def pub(s, p, ac, ud, x, y):
    r = m.ram
    for a, v in (('current_object', 4), ('this_object_sprite', s), ('this_object_palette', p), ('this_object_flags', 0), ('skip_sprite_calculation_flags', 0), ('this_object_x', x >> 4), ('this_object_x_low', (x & 15) << 4), ('this_object_y', y >> 5), ('this_object_y_low', (y & 31) << 3)): r[ZP[a]] = v & 255
    r[ipc.get('SH_FLIP', 0x5B)] = ac << 7 | ud << 6; B[y_('q_rd')] = B[y_('q_wr')] = 0; B[y_('D_c'):y_('D_c', 16)] = bytes(16); B[y_('D_b'):y_('D_b', 16)] = bytes(16); q.cur = 5; q.s = 0xE0; f.call(Y['dw_show'])
def clean():
    B[y_('q_ks')] = 255; B[y_('R_n'):y_('R_n', 32)] = bytes(32); B[y_('R_k'):y_('R_k', 32)] = bytes(32); B[y_('bk_s'):y_('bk_s', 4)] = b'\xff' * 4; B[y_('ct_a'):y_('ct_a', 20)] = b'\xff' * 20; B[y_('W_own')] = 255; B[y_('jq_n')] = 0
PG = {}      # palettes by the image's pages (the bytes it is drawn from): one of each that is not a subset of another in painted bytes, and the game's own
for p in range(128):
    clean(); pub(SPN, p, 0, 0, 80, 0x140); e = 9
    if B[y_('R_k', e)] < 0x84: continue
    a = B[y_('R_cph', e)] << 8 | B[y_('R_cpl', e)]; h = bytes(1 if v else 0 for v in B[a - 0x8000:a - 0x8000 + 256]); PG.setdefault(h, p)
I = {h: int.from_bytes(h, 'big') for h in PG}; keep = [p for h, p in PG.items() if not any(I[h] != I[g] and I[h] & I[g] == I[h] for g in PG)] + [p for s, p in OBJ if s == SPN]; print(hex(SPN), len(PG), 'kinds of palette; tried', [hex(p) for p in keep])
for p in sorted(set(keep)):
    for ac in (0, 1):
        for ud in (0, 1):
            for odd in (0, 1):
                clean(); pub(SPN, p, ac, ud, 80 + odd, 0x140); e = 9
                if B[y_('R_k', e)] < 0x84: continue
                cs0 = None
                for l0 in range(-31, 208):
                    for _ in range(N):
                        w = 2 * rng.randrange(8); c = rng.randrange(8); wy = 0x100 + w; wl = (wy & ~7) - 48 + l0; clx = c; col = clx + rng.randrange(0, 47) if rng.random() < .8 else clx + rng.randrange(-7, 56); y = wl & 0x1FFF; x = 2 * (col + 16) + odd
                        clean(); pub(SPN, p, ac, ud, x, y)       # (published in its place: R_cs goes by the line)
                        if B[y_('R_k', e)] < 0x84 or not B[y_('R_n', e)]: continue
                        cb = 0x3000 + 8 * rng.randrange(0xA00) if _ % 2 else 0x7000 + 8 * rng.randrange(0x200); jn = rng.choice((0, 0, 0, 1, 6, 7, 8)); jg = rng.choice((145, 145, 130, 131, 136, 129, 60, 0)); xd = rng.choice((0, 0, 0, 2, -2, 4, -4)); clx += 16
                        for a, v in (('w_pa', cb), ('w_x', clx), ('cl_x', clx), ('cl_w', 56), ('w_y', wy), ('xr_nw', 1), ('xl_f', 0), ('xl_m', 0), ('jq_n', jn), ('jq_rd', 0), ('jq_wr', jn & 7), ('jq_g', jg)): B[y_(a)] = v & 255
                        B[y_('w_pa') + 1] = cb >> 8; B[y_('w_y') + 1] = wy >> 8; m.ram[ipc['LW_XD']] = xd & 255; m.ram[ipc['LW_WW']] = 1; q.cur = 5; q.t = 1; q.s = 0xE0; q.pc = Y['xr_q']; f.go((Y['xr_0c'],))
                        B[y_('q_rm')] = 0 if jn >= 7 else jg; q.x = e; q.t = 1; f.call(Y['xr_ci']); C_ = q.a & 255; q.x = e; q.t = 1; t = round(f.call(Y['xe_img']) / 64, 1); n += 1
                        if t > W.get(C_, (0,))[0]: W[C_] = (t, f'{SPN:02x}', f'{p:02x}', 'up-down' if ud else 'upright', 'odd' if odd else 'even', f'line {l0} phase {w} room {jg} jobs {jn}')
json.dump(W, open(OUT + f'us-{SPN:02x}.json', 'w')); print(n, 'images'); print(len(W), 'charges')
