#!/usr/bin/env python3
"""gianttest.py [N]: the two giant pairs that might fit no tail, on the bus-exact model, the whole of two xe_img and an op's 9 units, with the slot's whole room: the maggot machine &47 in its two palettes, ready-made in both pages (E68), whole and cut by the bands;
the boulder &39 to itself up to 8 lines and a column on, every phase and step of the bands, across both their ends.  Prints the most, and the share over 192.  A report, not a gate"""
import sys, collections; N = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
from rqtest import *; sys.argv = ['mksp.py', 'none']; import mksp as K
rng = random.Random(4); m = Mem(rng); b = m.b[5]; POOL = b[Y['bk_h'] - 0x8000] << 8; XD = ipc['LW_XD']
def bands(wy, xd):
    cb = 0x3000 + 8 * rng.randrange(0xA00); P(m, 'w_pa', cb); b[Y['w_pa'] + 1 - 0x8000] = cb >> 8; P(m, 'w_x', 0); P(m, 'w_y', wy); b[Y['w_y'] + 1 - 0x8000] = wy >> 8; m.ram[XD] = xd & 255; P(m, 'xr_nw', 1); P(m, 'xl_f', 0); m.ram[ipc['LW_WW']] = 1; P(m, 'q_rd', 0); P(m, 'q_wr', 0); b[Y['D_c'] - 0x8000] = 0
    c = C(m); c.t = 1; c.s = 0xE0; c.pc = Y['xr_q']
    while c.pc != Y['xr_0c']: c.step()
def pool(s, p, ac, odd, pg):      # the image at the pool's page pg, its table of lines
    r = K.hotrect(s, p, ac, odd); b[POOL + 256 * pg - 0x8000:POOL + 256 * pg - 0x8000 + len(r)] = r; c = C(m); c.y = 2 * pg; c.run(Y['ln_mk']); return len(r) // 32
def pair(recs, room):      # recs: (page, columns, cl, line)
    P(m, 'jq_n', 0); P(m, 'jq_rd', 0); P(m, 'jq_wr', 0); P(m, 'jq_g', room); P(m, 'xl_m', 0); t = 0; sp = 0
    for z, (pg, n, cl, ln) in enumerate(recs): rec(m, 4 + z, n, 32, 0, 0, (POOL >> 8) + pg, cl, ln & 255, 0x84 + 2 * pg); b[Y['R_wh'] + 4 + z - 0x8000] = ln >> 8 & 0x1F
    for z in range(2): c = C(m); c.x = 4 + z; c.t = t & 1; c.s = 0xE0; c.run(Y['xe_img']); t += c.t
    return t / 64 + 9
def report(nm, v): v.sort(reverse=True); print(f"{nm}: {len(v)} pairs, the most {v[0][0]:.0f} units, over 192: {100 * sum(x[0] > 192 for x in v) / len(v):.2f}%   {v[0][1:]}")
m.ram[0x3000:0x8000] = bytes(rng.choices((0x80, 0x90, 0x05), weights=(8, 1, 1), k=0x5000)); scene(m, 0x3000, 0)
for ac in (0, 1):
    n1, n2 = pool(0x47, 0x52, ac, 0, 0), pool(0x47, 0x62, ac, 0, 1)
    for room in (145, 0):
        v = []; w = []
        for t in range(N // 8):
            wy = rng.randrange(0x100, 0x200, 2); xd = rng.choice((0, 0, 2, -2)); bands(wy, xd); cl = rng.randrange(0, 48); l0 = rng.randrange(20, 200); ln = (wy & ~7) - 48 + l0; u = pair([(0, n1, cl, ln), (1, n2, cl, ln)] if t & 1 else [(1, n2, cl, ln), (0, n1, cl, ln)], room)
            (v if G(m, 'x_as') <= l0 and l0 + 32 < G(m, 'x_ae') else w).append((u, 'line %d phase %d step %d' % (l0, wy & 15, xd)))
        report(f'maggot machine, across {ac}, room {room}, whole', v); report('   ... cut', w)
pal = [q[1] for q in K.U if q[0] == 0x39][0]
for ac in (0, 1):
    for odd in (0, 1):
        n1 = pool(0x39, pal, ac, odd, odd); v = []; w = []
        for t in range(N // 2):
            wy = rng.randrange(0x100, 0x200, 2); xd = rng.choice((0, 0, 2, -2)); bands(wy, xd); cl = rng.randrange(0, 47); l0 = rng.randrange(18, 205); ln = (wy & ~7) - 48 + l0; d = rng.randrange(-8, 9); u = pair([(odd, n1, cl, ln), (odd, n1, cl, ln + d)], 145)
            (v if G(m, 'x_as') <= min(l0, l0 + d) and max(l0, l0 + d) + 32 < G(m, 'x_ae') else w).append((u, 'line %d then %+d phase %d step %d column %d' % (l0, d, wy & 15, xd, cl & 7)))
        report(f'boulder, across {ac}, odd {odd}, whole', v); report('   ... cut', w)
