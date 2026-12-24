#!/usr/bin/env python3
"""jumpcheck.py OLDTREE NEWTREE [PLACES] [SEED] [FIELDS]: (jump) pf_init of two builds against each other on the timed model of bench/pfm.py, at random squares, the
ring full of rubbish before: the whole ring after; the bank's published variables and grid; then FIELDS fields of a scroll each way (left, right, up, down; a
diagonal), slot, strip and tail, the ring and the variables of the two compared after every field"""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pfm import *
O, N = PF(sys.argv[1]), PF(sys.argv[2]); n = int(sys.argv[3]) if len(sys.argv) > 3 else 100; r = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 1); F = int(sys.argv[5]) if len(sys.argv) > 5 else 40
# (not compared: the column step's own patched operands, cj_step's INC or DEC and the like, each written by every step before it is used; and the strip buffer)
EV = ['PA0', 'PA0+1', 'CIN0', 'CIN0+1', 'COUT0', 'COUT0+1', 'HROW', 'WX', 'WY', 'BANK', 'FE02V', 'FE03V', 'TOPMODE', 'PAL8V+1', 'PAL9V+1']
VA = [('pf_x', 4), ('pf_req', 1), ('pf_tgx', 4), ('pf_ep', 1), ('pf_ng', 6), ('pf_spb', 1), ('pf_hold', 1), ('pf_job', 1), ('pf_last', 1), ('pf_done', 1), ('pf_tv', 1), ('pf_busy', 1), ('pf_vx', 4), ('pf_fm', 1), ('pf_tx', 2), ('pf_px', 4), ('eq_m', 1),
      ('pf_jl', 5), ('pf_lk', 1), ('pq_k', 4), ('pw_fx', 4), ('pf_give', 3), ('pgu_none', 1), ('cj_rn', 4), ('cj_e', 1), ('cj_jop', 2), ('cj_step', 0), ('cj_tb', 1), ('cj_bs', 1)]
def state(P, M, first):
    s = [M[P.E['ENG_' + v.split('+')[0]] + (v.endswith('+1'))] for v in EV]
    for v, k in VA: s += M[P.Y[v]:P.Y[v] + k]
    vx, vw, vy, vh = M[P.Y['pf_vx']:P.Y['pf_vx'] + 4]
    for y in range(vh):
        for x in range(vw):
            i = (vx + x) & 15 | ((vy + y) & 7) << 4; s += [M[P.Y['gr_t'] + i], M[P.Y['gr_pl'] + i], M[P.Y['gr_ph'] + i]]
    return s + M[P.Y['pf_water']:P.Y['pt_vq']]      # (the water's code and its patched operands)
def strip(P, mem):      # (tile/sim.py's: the engine's strip for the field)
    E = P.E; w16 = lambda a: mem[a] | mem[a + 1] << 8
    cin, cout, y, wy = w16(E['ENG_CIN0']), w16(E['ENG_COUT0']), mem[E['ENG_HROW']], mem[E['ENG_WY']]; HB = E['ENG_HBUF0']; Q = (wy >> 3) & 1; k = (wy + 1) & 7
    off = lambda Q, k: (9 + k) if (Q == 1 and k < 6) else (1 + k); a = mem[HB + off(Q, k - 1) + y]; row = 0
    for w in range(1, 129):
        mem[0x3000 + (cin - 0x3000 + 576 * row) % 0x5000 + k] = a; mem[0x3000 + (cout - 0x3000 + 576 * row) % 0x5000 + k] = 0
        if (Q, k) in ((0, 0), (1, 6)): y += 8
        a = mem[HB + off(Q, k) + y]; k += 1
        if k == 8: k = 0; Q ^= 1; row += 1
bad = badv = badf = nf = 0; w = 0
for k in range(n):
    X, Y = r.randrange(256), r.choice([r.randrange(65, 224), r.randrange(256)]); f = bytes(r.randrange(256) for _ in range(256)) * 80; ms = []; wl = [r.randrange(256) for _ in range(8)]
    if r.randrange(3): lv = (Y * 32 + r.randrange(-60, 200)) & 8191; wl = [(lv * 8) & 255] * 4 + [(lv >> 5) & 255] * 4; w += 1      # (the water's levels: often in or about the window)
    for P in (O, N): m = P.mpu(f); m.memory[0x2F08:0x2F10] = wl; P.call(m, P.Y['pf_init'], 6, X, Y); ms.append(m)
    A, B = (m.memory for m in ms); bad += A[0x3000:0x8000] != B[0x3000:0x8000]; v = state(O, A, 1) != state(N, B, 1); badv += v
    if v and badv < 4: a, b = state(O, A, 1), state(N, B, 1); print('variables', X, Y, [(i, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y][:12])
    d = k % 5; dx, dy = ((-1, 0), (1, 0), (0, -2), (0, 2), (r.choice((-1, 1)), r.choice((-6, 6))))[d]
    for g in range(F):
        for P, m in zip((O, N), ms):
            M = m.memory; x = M[P.Y['pf_x']] | M[P.Y['pf_x'] + 1] << 8; y = M[P.Y['pf_y']] | M[P.Y['pf_y'] + 1] << 8; x = (x + dx * 2) % 2048; y = (y + dy * 16) % 8192
            M[P.Y['pf_tgx']], M[P.Y['pf_tgx'] + 1], M[P.Y['pf_tgy']], M[P.Y['pf_tgy'] + 1] = x & 255, x >> 8, y & 255, y >> 8
            P.call(m, P.Y['pf_slot']); strip(P, M); P.call(m, P.Y['pf_tail'])
        nf += 1
        if A[0x3000:0x8000] != B[0x3000:0x8000] or state(O, A, 0) != state(N, B, 0): badf += 1
print(f'jumpcheck: {n} places ({w} with the water about the window): {bad} whole rings differ, {badv} with a variable that differs; {nf} fields scrolled after ({F} each: left, right, up, down, diagonal in turn): {badf} differ')
sys.exit(1 if bad or badv or badf else 0)
