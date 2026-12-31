#!/usr/bin/env python3
"""cuttest.py [STEP] [SEED]: images the window's bands cut (hot/dx.6502 xi_rn, xe_rn), on the bus-exact model: every hot sprite's shapes, every phase of the window's line with no step prepared and with each step, every first line across both
ends of the bands, both ways up: the time xe_img takes, over the image's own charge whole (R_cs): the most of it is what ci_c must add (XB_CB).  Exit 0: it does."""
import sys, re; ST = int(sys.argv[1]) if len(sys.argv) > 1 else 1; SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 5
from rqtest import *; sys.argv = ['mksp.py', 'none']; import mksp as K, collections
rng = random.Random(SEED); m = Mem(rng); m.ram[0x3000:0x8000] = bytes(rng.choices((0x80, 0x90, 0x05), weights=(8, 1, 1), k=0x5000)); b = m.b[5]; XD = ipc['LW_XD']
CB, C1 = (int(re.search(r'^%s\s*=\s*(\d+)' % q, open(R + '/hot/dx.6502').read(), re.M)[1]) for q in ('XB_CB', 'XB_C1'))
S = sorted({(s, len(K.hotrect(s, p, a, o)) // len(K.full(s)), len(K.full(s)), o, a, p) for s, p, a, _ in K.hot for o in (0, 1)} | {(s, len(K.hotrect(s, 0x35, 0, o)) // len(K.full(s)), len(K.full(s)), o, 0, 0x35) for s in K.sprs if K.bfok(s) for o in (0, 1)})
shapes = {}
for s, n, h, o, a, p in S: shapes.setdefault((n, h), (s, o, a, p))
most = collections.defaultdict(lambda: (-999,)); N = over = 0
def bands(wy, xd):      # (xr_qq's own code: from the window's line and the step prepared)
    cb = 0x3000 + 8 * rng.randrange(0xA00); P(m, 'w_pa', cb); b[Y['w_pa'] + 1 - 0x8000] = cb >> 8; P(m, 'w_x', 0); P(m, 'w_y', wy); b[Y['w_y'] + 1 - 0x8000] = wy >> 8; m.ram[XD] = xd & 255; P(m, 'xr_nw', 1); P(m, 'xl_f', 0); m.ram[ipc['LW_WW']] = 1; P(m, 'q_rd', 0); P(m, 'q_wr', 0); b[Y['D_c'] - 0x8000] = 0
    c = C(m); c.t = 1; c.s = 0xE0; c.pc = Y['xr_q']
    while c.pc != Y['xr_0c']: c.step()
for (n, h), (s, o, a, p) in sorted(shapes.items()):
    r = K.hotrect(s, p, a, o); off = 0 if len(r) > 249 else 7; b[0x9A00 + off - 0x8000:0x9A00 + off - 0x8000 + len(r)] = r
    for wy in range(0x100, 0x110, 2):
        for xd in (0, 2, -2):
            scene(m, 0x3000 + 8 * rng.randrange(0xA00), 0); bands(wy, xd); As, Ae = G(m, 'x_as'), G(m, 'x_ae'); ol = wy & ~7; org = ol - 48
            for ud in (0, 1):
                for l0 in list(range(As - h, As + 2, ST)) + list(range(Ae - h - 2, Ae + 18, ST)):
                    if l0 < -h or l0 > 215: continue
                    cl = rng.randrange(0, 56 - n); rec(m, 4, n, h, ud, off, 0x9A, cl, l0 + org & 255); b[Y['R_wh'] + 4 - 0x8000] = (l0 + org & 0x1FFF) >> 8; P(m, 'q_ks', s); P(m, 'q_ud', 0x40 * ud); P(m, 'q_h', h); c = C(m); c.x = 4; c.run(Y['dw_dn'], Y['dw_mark'])
                    if As <= l0 and l0 + h < Ae: continue
                    P(m, 'cl_x', rng.randrange(8) and 0); ch = b[Y['R_cs'] + 4 - 0x8000]; c = C(m); c.x = 4; c.t = 1; c.s = 0xE0; c.run(Y['xe_img']); u = -(-c.t // 64); N += 1; e = u - ch; one = (cl & 7) + n < 9 or not (((cl >> 3) & 7) + 1 in (G(m, 'x_ph1'), G(m, 'x_ph2'), 8)); over += e > (C1 if one else CB)
                    if e > most[n, h, one][0]: most[n, h, one] = (e, hex(s), ch, u, 'line %d (%d..%d) phase %d step %d ud %d column %d' % (l0, As, Ae, wy & 15, xd, ud, cl & 7))
for one in (False, True): print('two runs not possible' if one else 'two runs possible', *sorted(((k[:2], v) for k, v in most.items() if k[2] == one), key=lambda q: -q[1][0])[:3], sep='\n   ')
print(f'cuttest: {N} images cut by the bands, the most over their own charge {max(v[0] for v in most.values())} units, {over} over what is added ({CB} where two runs are possible, {C1} where not)'); sys.exit(over > 0)
