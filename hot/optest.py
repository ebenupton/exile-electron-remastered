#!/usr/bin/env python3
"""optest.py [N] (rq): whole ops (hot/dx.6502 xr_g0 to the next op's look at the ring) of two hot images on the bus-exact model, two to five in a tail so that the queue's room runs down: the time each takes against what
it was charged (xb, 64-cycle units); the queue then drawn by the slot: the picture against the ops' with no room.  Exit 0: none over its charge, every picture right."""
import sys; N = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
from rqtest import *; sys.argv = ['mksp.py', 'none']; import mksp as K, collections
rng = random.Random(9); m = Mem(rng); b = m.b[5]; hot = [(s, p, a) for s, p, a, _ in K.hot] + [(s, 0x35, 0) for s in K.sprs if K.bfok(s)]; XB = 0xFB; R16 = lambda n: Y[n] - 0x8000; least = collections.defaultdict(lambda: (999,)); over = n = wrong = waits = 0; tot = ch = 0; hist = collections.Counter()
def setup(ops, room, cb, scr):
    m.ram[0x3000:0x8000] = scr; scene(m, cb, room); P(m, 'W_own', 255); P(m, 'q_rd', 0); P(m, 'q_wr', len(ops)); m.ram[XB] = 255
    for i, (k, recs) in enumerate(ops):
        b[R16('D_q') + i] = k; b[R16('D_b') + k] = 0; b[R16('D_c') + k] = 1; b[R16('D_lp') + k] = 0
        for z, r in enumerate(recs):
            rec(m, 2 * k + z, *r[1:]); P(m, 'q_ks', r[0]); P(m, 'q_ud', 0x40 * r[3]); P(m, 'q_h', r[2]); c = C(m); c.x = 2 * k + z; c.run(Y['dw_dn'], Y['dw_mark'])
    P(m, 'D_ln', 0)
for t in range(N):
    if not t % 100: scr = bytes(rng.choices((0x80, 0x90, 0x05), weights=(8, 1, 1), k=0x5000))
    ops = []; pg = 0x8D
    for k in rng.sample(range(1, 16), rng.randrange(2, 6)):
        s, p, a = rng.choice(hot); H_ = len(K.full(s)); cl = rng.choice((rng.randrange(-6, 57), rng.randrange(0, 48))); ln = 60 + rng.randrange(60); ud = rng.randrange(2); q = []
        for z in (0, 1):
            odd = rng.randrange(2); r = K.hotrect(s, p, a, odd)
            if len(r) > 250: break
            pg += 1; off = rng.choice((0, rng.randrange(0, 257 - len(r)))); b[(pg << 8) + off - 0x8000:(pg << 8) + off - 0x8000 + len(r)] = r; q.append((s, len(r) // H_, H_, ud, off, pg, cl + rng.randrange(-1, 2), ln + rng.randrange(-4, 5)))
        if len(q) == 2: ops.append((k, q))
    cb = rng.choice((0x3000 + 8 * rng.randrange(0xA00), 0x7C00 + 8 * rng.randrange(128))); room = rng.choice((145, 145, 75, 40, 0)); res = []
    for g in (0, room):
        setup(ops, g, cb, scr); c = C(m); c.t = t & 1; c.s = 0xE0; c.pc = Y['xr_pw']
        while 1:
            if c.pc == Y['xr_g0']: t0 = c.t; x0 = m.ram[XB]; g0 = G(m, 'jq_g')
            if c.pc == Y['xr_1'] and 'x0' in globals() and x0 is not None:
                u = (c.t - t0) / 64; d = x0 - m.ram[XB]; n += 1; tot += u; ch += d; kind = 'no room' if not g else 'queued' if G(m, 'jq_g') < g0 else 'looked'; hist[kind] += 1
                if d - u < least[kind][0]: least[kind] = (d - u, d, u, g0)
                over += u > d; x0 = None
            if c.pc in (Y['xr_x'], Y['xr_w'], Y['xr_hd'], Y['xr_yf']): break
            c.step()
        waits += c.pc in (Y['xr_hd'], Y['xr_yf']); x0 = None      # (an op that waits is not one that ran)
        if G(m, 'jq_n'): run(m, Y['ss_lf'], Y['ipc_back'], 1)
        res.append((bytes(m.ram[0x3000:0x8000]), G(m, 'q_rd')))
    if res[0][1] == res[1][1] and res[0][0] != res[1][0]: wrong += 1
for k, v in least.items(): print(f'{k:8s} x{hist[k]}: the least margin {v[0]:.1f} units (charged {v[1]}, took {v[2]:.1f}, room {v[3]})')
print(f'optest: {n} ops, {tot / n:.1f} units an op, {ch / n:.1f} charged; {waits} tails ended by an op that waits; {over} over their charge; {wrong} tails another picture'); sys.exit(over + wrong > 0)
