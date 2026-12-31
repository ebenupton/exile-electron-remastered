#!/usr/bin/env python3
"""prtest.py [N] [SEED]: (E73) pairs of large images in one pass, against the two images drawn one after the other: the same picture, the same records, and the time; on the bus-exact model.  Every place, phase, step, cut (above, below, left, right), alignment and image pair the game makes, moves up to 31 lines and 6 columns"""
import sys; A = sys.argv[1:]; N = int(A[0]) if A else 500; SEED = int(A[1]) if len(A) > 1 else 1; ROOM = int(A[2]) if len(A) > 2 else None
sys.argv = ['x']; import singles as S; from singles import *; import collections
S.rng = rng = random.Random(SEED); m = fresh(); B = m.b[5]; sh = bytes(B[Y['sp_sh'] - 0x8000:Y['sp_sh'] - 0x8000 + 128]); bad = 0; top = collections.defaultdict(lambda: (0, '')); hist = collections.Counter(); one = 0
for t in range(N):
    s, p, q = rng.choice(((0x47, 0x52, 0x62), (0x47, 0x62, 0x52), (0x39, 0x0C, 0x0C), (0x39, 0x0C, 0x0C), (0x39, 0x0C, 0x0C))); ac = rng.randrange(2); wy = rng.randrange(0x100, 0x1F0, 2); xd = rng.choice((0, 0, 0, 2, -2, 4, -4)); l0 = rng.choice((rng.randrange(-30, 206), rng.choice((48, 40, 56)) - rng.randrange(-3, 35), rng.choice((194, 186, 202)) - rng.randrange(-3, 35)))
    y = (wy & ~7) - 48 + l0; still = s == 0x47; x = 2 * rng.randrange(-8, 60) + (0 if still else rng.randrange(2)); dx, dy = (0, 0) if still else (rng.choice((0, 0, 1, -1, 2, -2, 5, -5, 8, -8, 13)), rng.choice((0, 1, -1, 2, -2, 4, -5, 8, -8, 16, -16, 31, -31)))
    if x < 0 or x + dx < 0: x += 32
    P(m, 'q_ks', 0xFF); P(m, 'jq_n', 0); P(m, 'W_own', 0xFF)
    for i in range(32): B[Y['R_n'] + i - 0x8000] = 0; B[Y['R_k'] + i - 0x8000] = 0
    for i in range(4): B[Y['bk_s'] + i - 0x8000] = 0xFF
    for i in range(20): B[Y['ct_a'] + i - 0x8000] = 0xFF
    S.publish(m, s, p, ac, 0, x, y & 0x1FFF, 0); S.publish(m, s, q, ac, 0, x + dx, (y + dy) & 0x1FFF, 1); f = [B[Y['R_f'] + 9 - z - 0x8000] for z in (0, 1)]
    if not f[0] & f[1] & 0x80: hist['NOT READY ' + str((hex(s), hex(p), hex(q), x & 1, dx & 1, f, [hex(B[Y['R_k'] + 9 - z - 0x8000]) for z in (0, 1)]))] += 1; continue
    S.bands(m, wy, xd); wcl = rng.choice((0, 0, 0, 1, 5)); P(m, 'cl_x', wcl); P(m, 'x_cbb', G(m, 'x_cbb') + 8 * 0); scr = bytes(rng.choices((0x80, 0x90, 0x05, 0xF3), weights=(6, 1, 1, 1), k=0x5000)); room = ROOM if ROOM is not None else rng.choice((145, 145, 0, 60)); base = bytes(B); cb = G(m, 'x_cbb') | B[Y['x_cbb'] + 1 - 0x8000] << 8
    res = []
    for way in (0, 1):
        B[:] = base; m.ram[0x3000:0x8000] = scr
        for v, z in (('xe_k', 4), ('xe_d', 9), ('jq_n', 0), ('jq_rd', 0), ('jq_wr', 0), ('jq_g', room), ('D_ln', 0)): P(m, v, z)
        m.ram[0xFB] = 192
        P(m, 'q_rm', room); B[Y['D_b'] + 4 - 0x8000] = 1; c = C(m); c.t = 1; c.s = 0xE0; c.x = 9; c.pc = Y['xp_bg'] if way else Y['xe_slot']; k = 0; took = 0; tr = []
        while c.pc != Y['xr_7'] and c.pc != Y['xr_hd']:
            if c.pc == Y['xp_go']: took = 1
            tr.append(c.pc)
            try: c.step()
            except KeyError: print('CRASH', way, B[Y['l2_nx']-0x8000:Y['l2_e']-0x7FFD].hex(' '), G(m,'l2_j'), [hex(q) for q in tr[-24:]]); sys.exit(1)
            k += 1
            if k > 60000: print('LOOP', t, hex(c.pc)); sys.exit(1)
        if way and not took: break
        u = c.t / 64 + 7; jobs = sorted((B[Y['jq_sh'] + i - 0x8000] << 8 | B[Y['jq_sl'] + i - 0x8000],) + tuple(B[Y[n] + i - 0x8000] for n in ('jq_ih', 'jq_il', 'jq_l', 'jq_w', 'jq_h')) for i in range(G(m, 'jq_n')))
        scr1 = bytearray(m.ram[0x3000:0x8000])      # the queued rows, drawn as the engine does
        for sl, ih, il, ln, w, h in jobs:
            n = (ln & 127) + 1; a0 = sl & ~7; l = sl & 7
            for cc in range(w // 8):
                for i in range(n):
                    li = l + i; a = a0 + cc * 8 + 576 * (li >> 3) + (li & 7); a = a - 0x5000 if a >= 0x8000 else a; v = scr1[a - 0x3000] ^ B[(ih << 8 | il) + cc * h + i - 0x8000]
                    if v & 0x80: scr1[a - 0x3000] = v
        res.append((bytes(scr1), bytes(B[Y['R_cl'] + 8 + 32 * z - 0x8000] for z in range(10)), G(m, 'D_ln'), B[Y['R_n'] + 9 - 0x8000], u))
    if len(res) < 2: hist['not taken'] += 1; continue
    a, b = res; one += 1; cut = not (G(m, 'x_as') <= min(l0, l0 + dy) and max(l0, l0 + dy) + 32 < G(m, 'x_ae')); d = 'line %d%+d of %d..%d step %d columns %d %+d/2 cl %d room %d' % (l0, dy, G(m, 'x_as'), G(m, 'x_ae'), xd, x, dx, wcl, room)
    if a[:4] != b[:4]:
        bad += 1
        if bad < 6: print('BAD', t, hex(s), d, [i for i in range(4) if a[i] != b[i]], sum(q != r for q, r in zip(a[0], b[0])))
    far = abs(dy) > 16 or abs(dx) > 8; k = (('machine' if still else 'boulder'), 'cut' if cut else 'whole', 'room %d' % room, 'far' if far else ''); hist[k, 'n'] += 1; hist[k, 'over'] += b[4] > 192; top[k] = max(top[k], (round(b[4], 1), d + ' (two passes %.0f)' % a[4]))
for k in sorted(top): print(k, hist[k, 'n'], 'over 192:', hist[k, 'over'], 'most', *top[k])
for k in hist:
    if 'NOT' in str(k): print(k, hist[k])
print(f'prtest: {one} pairs, {bad} wrong, {hist["not taken"]} not for it'); sys.exit(bad > 0)
