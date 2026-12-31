#!/usr/bin/env python3
"""cutest.py [PLACES] (rq): an op's cost bound (hot/plot.6502 dw_dn, R_cs from hot/mksp.py's sp_cu, 64-cycle units) against the built tail (xe_img) on the bus-exact model: every sprite that can be hot or in the pool, both
alignments, both ways round, both ways up, every first line of a cell, at random places and at the ring's end, with every kind of room in the queue (none; too little for the whole; for a part; plenty; no free
entry).  Prints the least margin (bound less time, units) by kind of image and any image over its bound.  Exit 0: none over."""
import sys; N = int(sys.argv[1]) if len(sys.argv) > 1 else 2
from rqtest import *; sys.argv = ['mksp.py', 'none']; import mksp as K
rng = random.Random(3); m = Mem(rng); m.ram[0x3000:0x8000] = bytes([0x80]) * 0x5000; least = {}; over = 0; n = 0; b = m.b[5]; hot = {(s, a): p for s, p, a, _ in K.hot}
QU = int(re.search(r'^XB_QU  = (\d+)', open(R + '/hot/dx.6502').read(), re.M)[1]); POOL = b[Y['bk_h'] - 0x8000] << 8
PAL = {s: sorted({p for q, p, *_ in K.U if q == s}) for s in K.sprs if K.bflarge(s)}
def cost(X, s, ud, room, jn):      # (hot/plot.6502 dw_dn .. dc_q, hot/dx.6502 xr_ci, run)
    P(m, 'q_odd', 0x10 * (b[Y['R_n'] + X - 0x8000] == 9)); P(m, 'q_ks', s); P(m, 'q_ud', 0x40 * ud); P(m, 'q_h', b[Y['R_h'] + X - 0x8000]); c = C(m); c.x = X; c.run(Y['dw_dn'], Y['dw_mark']); P(m, 'q_rm', 0 if jn >= 7 else room); c = C(m); c.x = X; c.run(Y['xr_ci']); return c.a
for s in K.sprs:
    if not (K.bfok(s) or K.bflarge(s) or (s, 0) in hot or (s, 1) in hot): continue
    big = K.bflarge(s); H_ = len(K.full(s))
    for ac in (0, 1):
        for p, odd in ((p, o) for p in (PAL[s] if big else [hot.get((s, ac), 0x35)]) for o in (0, 1)):
            r = K.hotrect(s, p, ac, odd); cols = len(r) // H_; off = 0 if big else rng.choice((0, 6, 256 - len(r))) if len(r) < 250 else 256 - len(r); at = POOL + 256 * odd if big else 0x9B00 + off; b[at - 0x8000:at - 0x8000 + len(r)] = r
            if big: c = C(m); c.y = 2 * odd; c.run(Y['ln_mk'])
            for ud in ((0,) if big else (0, 1)):      # (an upside-down giant wall is never shown: handle_giant_wall writes no flip; docs: night/out/refute1.md H4)
                for ph in range(8):
                    for room, jn in ((0, 0), (13, 0), (16, 0), (24, 0), (32, 0), (48, 0), (72, 0), (145, 8), (145, 7), (145, 0)):
                        for z in range(N):
                            cb = 0x3000 + 8 * rng.randrange(0xA00) if z else 0x7E00 + 8 * rng.randrange(64); scene(m, cb, room); P(m, 'jq_n', jn)
                            cl = rng.randrange(0, 56 - cols) if z % 3 else rng.choice((-rng.randrange(0, cols), 56 - rng.randrange(1, cols + 1))); rec(m, 4, cols, H_, ud, at & 255, at >> 8, cl, 64 + ph, 0x84 + 2 * odd if big else 0x7F)
                            bd = cost(4, s, ud, room, jn); nq = G(m, 'jq_n'); c = C(m); c.x = 4; c.t = z & 1; t = c.run(Y['xe_img']); u = -(-t // 64); g = bd - u; n += 1; big and None
                            k = ('large' if big else 'hot') + (' up-down' if ud else ' upright') + (' no room' if not room else ' no entry' if jn == 8 else ' one entry' if jn else f' room {room}') + (' (promised %d)' % bd + '' if bd in (7, 14) and room else '')
                            if g < least.get(k, (999,))[0]: least[k] = (g, hex(s), ac, odd, ph, u, t)
                            if g < 0: over += 1
for k in sorted(least): print(f'{k:28s} least margin {least[k][0]:4d} units: sprite {least[k][1]} across {least[k][2]} odd {least[k][3]} line {least[k][4]}: {least[k][5]} units')
print(f'cutest: {n} images, {over} over their bound'); sys.exit(over > 0)
