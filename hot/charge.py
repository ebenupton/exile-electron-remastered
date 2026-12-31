#!/usr/bin/env python3
"""charge.py N SEED [SPRITE...]: is an op's charge (hot/dx.6502 xr_ci and what its images' records carry) at least the time it takes?  Random pairs of every image the game's objects have (one after the other of the same object: moved, turned, recoloured from the pool, or from the sheet), every line, phase, step prepared or not, column, edge,
place in the ring, room and entries left in the queue; begun by the executor's own rule with time enough; hot/bus6502.c.  By kind: the most over, and where"""
import sys; AV = sys.argv[1:]; sys.argv = ['x']
from pairs import *; from fast import F; import time, os
TR = os.environ.get('TRACE'); top = (-999,)
N = int(AV[0]); rng = random.Random(int(AV[1])); S.rng = rng; ONLYS = [int(a, 16) for a in AV[2:]]; m = fresh(); B = m.b[5]; m.ram[0x3000:0x8000] = b'\x80' * 0x5000; f = F(m); q = f.q; sh = bytes(B[Y['sp_sh'] - 0x8000:Y['sp_sh'] - 0x7F80]); y_ = lambda n, i=0: Y[n] + i - 0x8000
f.run = f.call; w = {}; n = 0; over = 0; obj = [o for o in OBJ if not ONLYS or o[0] in ONLYS]
FORMS = os.environ.get('FORMS')      # (FORMS=1: the large images in every palette and both ways up: what the edge scenario deals and the game has not)
if FORMS: obj = [(s, p) for s in K.sprs if K.bflarge(s) and (not ONLYS or s in ONLYS) for p in range(128)]
def pub(s, p, mode, ac, ud, x, y, db):
    B[y_('sp_sh', s)] = sh[s] & (0xBF if mode else 0xFF); r = m.ram
    for a, v in (('current_object', 4), ('this_object_sprite', s), ('this_object_palette', p), ('this_object_flags', 0), ('skip_sprite_calculation_flags', 0), ('this_object_x', x >> 4), ('this_object_x_low', (x & 15) << 4), ('this_object_y', y >> 5), ('this_object_y_low', (y & 31) << 3)): r[ZP[a]] = v & 255
    r[ipc.get('SH_FLIP', 0x5B)] = ac << 7 | ud << 6; B[y_('jq_n')] = B[y_('q_rd')] = B[y_('q_wr')] = 0; B[y_('D_c', 4)] = 0; B[y_('D_b', 4)] = db; q.cur = 5; f.call(Y['dw_show'])
for t in range(N):
    s, p = rng.choice(obj); big = K.bflarge(s); md = [rng.random() < .15 for _ in (0, 1)]; ac = rng.randrange(2); ud = 0 if big and not FORMS else rng.randrange(2); wy = 0x100 + 2 * rng.randrange(128); xd = rng.choice((0, 0, 0, 2, -2, 4, -4)); h = len(K.full(s)); l0 = rng.choice((rng.randrange(-h, 210), 48 - rng.randrange(0, h + 9), 186 - rng.randrange(-9, h + 2)))
    B[y_('q_ks')] = 0xFF; B[y_('R_n'):y_('R_n', 32)] = bytes(32); B[y_('R_k'):y_('R_k', 32)] = bytes(32); B[y_('bk_s'):y_('bk_s', 4)] = b'\xff' * 4; B[y_('ct_a'):y_('ct_a', 20)] = b'\xff' * 20; B[y_('W_own')] = 255
    clx = rng.randrange(8); x = 2 * (clx + 8 + rng.choice((rng.randrange(0, 48), rng.randrange(-6, 60)))) + rng.randrange(2); y = ((wy & ~7) - 48 + l0) & 0x1FFF
    pub(s, p, md[0], ac, ud, x, y, 0); pub(s, p, md[1], ac if rng.random() < .8 else 1 - ac, ud, max(0, x + rng.randrange(-6, 7)), (y + rng.randrange(-8, 9)) & 0x1FFF, 1); one = rng.choice((8, 9, 0)) if FORMS else 0; B[y_('R_n', one)] = 0 if one else B[y_('R_n', one)]; cb = 0x3000 + 8 * rng.randrange(0xA00) if t % 3 else 0x7000 + 8 * rng.randrange(0x200); jn = rng.choice((0, 0, 1, 2, 7, 8)); jg = 145 if not jn else rng.choice((0, 5, 16, 27, 40, 60, 80, 120))
    for a, v in (('w_pa', cb), ('w_x', clx + 8), ('cl_x', clx + 8), ('cl_w', 56), ('w_y', wy), ('xr_nw', 1), ('xl_f', 0), ('xl_m', 0), ('jq_n', jn), ('jq_rd', 0), ('jq_wr', jn & 7), ('jq_g', jg), ('D_ln', 0), ('D_b', 0)): B[y_(a)] = v & 255
    B[y_('w_pa') + 1] = cb >> 8; B[y_('w_y') + 1] = wy >> 8; B[y_('D_b', 4)] = 1; B[y_('D_c', 4)] = 1; m.ram[ipc['LW_XD']] = xd & 255; m.ram[ipc['LW_WW']] = 1; q.cur = 5; q.t = 1; q.s = 0xE0; q.pc = Y['xr_q']; f.go((Y['xr_0c'],)); m.ram[0xFB] = 191; q.t = 1; q.x = 4; q.s = 0xE0; q.pc = Y['xr_g0']
    keep = (bytes(m.ram), {i: bytes(b) for i, b in m.b.items()}) if TR else None
    r = f.go((Y['xv_go'], Y['xr_7'], Y['xr_wt']))
    if r != 1: continue
    n += 1; u = q.t / 64; c = 191 - m.ram[0xFB]; F_ = [B[y_('R_f', e)] for e in (9, 8)]; Rk = [B[y_('R_k', e)] for e in (9, 8)]; kind = ' '.join(('sheet' if not z & 128 else 'large' if big else 'pool' if k_ & 128 else 'hot') for z, k_ in zip(F_, Rk)) + (' up-down' if ud else ''); cut = [not (B[y_('x_as')] <= l < B[y_('x_ae')] - h - 1) for l in (l0,)][0]; kind += ' cut' if cut else ' whole'; kind += f' {s:02x}' + (' game' if (s, p) in OBJ else '') + (' one' if one else ' two') if FORMS else ''; g = u - c
    if TR and g > top[0]: top = (g, keep, kind)
    if g > w.get(kind, (-999,))[0]: w[kind] = (round(g, 1), hex(s), f'took {u:.1f} for {c}; line {l0} phase {wy & 15} step {xd} room {jg} jobs {jn} cs', [B[y_('R_cs', e)] for e in (9, 8)])
    over += g > 0
if TR:      # (TRACE=1) the one furthest over, by routine
    import bisect; m.ram[:] = top[1][0]
    for i in m.b: m.b[i][:] = top[1][1][i]
    m.cur = 5; c = C(m); c.t = 1; c.s = 0xE0; c.x = 4; c.pc = Y['xr_g0']; own = set(re.findall(r'^\.(\w+)', ''.join(open(R + '/hot/' + g, encoding='latin-1').read() for g in ('dx.6502', 'ln.6502', 'plot.6502', 'loops.6502', 'sp.6502')), re.M)); labs = sorted((v, k) for k, v in Y.items() if k in own and 0x8000 <= v < 0xC000); av = [a for a, _ in labs]; A = collections.Counter(); N_ = collections.Counter(); last = None
    while c.pc != Y['xr_7']:
        if c.pc in (Y['ln_c1'], Y['ln_go'], Y['x_span']) and TR == '2': print('    ', labs[bisect.bisect_right(av, c.pc) - 1][1], 'Y', c.y, {v: G(m, v) for v in ('ln_l', 'x_r', 'x_cnt', 'x_nc', 'x_l0', 'jq_g', 'jq_n', 'q_rm')})
        t = c.t; g = labs[bisect.bisect_right(av, c.pc) - 1][1]; c.step(); A[g] += c.t - t; N_[g] += g != last; last = g
    print(round(top[0], 1), top[2], ' '.join(f'{g} {v / 64:.1f}/{N_[g]}' for g, v in A.most_common(30)))
for k in sorted(w, key=lambda k: -w[k][0]): print(f'{k:28s}', *w[k])
print(f'charge: {n} ops, {over} took more than their charge'); sys.exit(over > 0)
