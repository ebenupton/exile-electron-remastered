#!/usr/bin/env python3
"""lntest.py (E49): large images drawn by lines (hot/ln.6502) on a bare 6502 (py65), the hot bank as built, against the picture worked out here byte by byte: the boulder and another large sprite in palettes with
and without black, both alignments, both ways round, every place in a cell, all over the ring and across its end, mixed backgrounds; without the units' room and with it (the queued cell rows then drawn from the
queue's entries, each entry's cost the exact one: the slot's ledger lives by it); cut by the window's edge, with the room and without (E82) and by the bands: the plain loop's, still right.  The next-line tables (ln_mk) against the image.  Then a pair's cycles, main memory at 1 MHz (bench/count/count.py's clock)."""
import re, sys, os, random
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, R + '/hot'); sys.argv = ['mksp.py', 'none']; import mksp as K
from py65.devices.mpu6502 import MPU
Y = {m[1]: int(m[2]) for m in re.finditer(r"'([\w.]+)':(\d+)L?", open(R + '/build/sp/symbols.txt').read())}; SP = open(R + '/build/sp/SP.bin', 'rb').read(); P = SP[Y['bk_h'] - 0x8000] << 8; Y['ln_t'] = P + 544
class Mem:
    def __init__(s): s.m = bytearray(65536); s.n = 0
    def __getitem__(s, a):
        if isinstance(a, slice): return s.m[a]
        s.n += a < 0x8000; return s.m[a]
    def __setitem__(s, a, v):
        if isinstance(a, slice): s.m[a] = v; return
        s.n += a < 0x8000; s.m[a] = v
M = Mem(); m = M.m; c = MPU(memory=M); byline = 0
def call(pc, x=0, y=0):
    global byline
    c.sp = 0xF0; m[0x1F1] = 0xFF; m[0x1F2] = 0x5F; c.pc = pc; c.x, c.y = x, y; t = 0
    while c.pc != 0x6000:
        byline += c.pc == Y['ln_b']; k = c.processorCycles; M.n = 0; c.step(); t += c.processorCycles - k
        for _ in range(M.n): t += 1 + (t & 1)
        assert t < 400000
    return t
random.seed(7); w = lambda n, v: m.__setitem__(Y[n], v & 255); bad = n = 0; ring = lambda a: a - 0x5000 if a >= 0x8000 else a
def scene(bg, jg, cbb, asb=0, ae=200):
    m[0x3000:0x8000] = bg
    for k, v in dict(cl_x=0, cl_w=60, x_ol=0, x_oh=0, x_as=asb, x_ae=ae + 2, xl_m=0, jq_n=0, jq_rd=0, jq_wr=0, jq_g=jg, x_lb1=asb, x_ph1=0, x_lb2=asb, x_ph2=0).items(): w(k, v)
    m[Y['x_cbb']] = cbb & 255; m[Y['x_cbb'] + 1] = cbb >> 8
def rec(x, col, line, o):
    for a, v in (('R_cl', col), ('R_wl', line), ('R_wh', 0), ('R_hc', 32), ('R_r0', 0), ('R_n', 8 + o), ('R_cpl', 0), ('R_cph', (P >> 8) + o), ('R_h', 32), ('R_f', 0x80), ('R_k', 0x84 + 2 * o), ('R_q', 0)): m[Y[a] + x] = v & 255
def cell(cbb, l, k): return ring(ring(((cbb + 576 * ((l >> 3) - 6)) - 0x3000) % 0x5000 + 0x3000) + 8 * k) + (l & 7)
def want(bg, I, o, cbb, col, l0):
    s = bytearray(bg)
    for k in range(8 + o):
        for r in range(32):
            a = cell(cbb, l0 + r, col + k) - 0x3000
            if s[a] & 0x80: s[a] ^= I[k * 32 + r]
    return bytes(s)
def unqueue():      # (rq) the queue's images drawn as the long slot's engine draws them (hot/part.6502; hot/rqtest.py has the engine itself): bit 7 of jq_l upright; up-down operands are 7 less
    q = m[Y['jq_rd']]; tot = 0
    for _ in range(m[Y['jq_n']]):
        g = lambda a: m[Y[a] + q]; a0 = (g('jq_sl') | g('jq_sh') << 8) & ~7; ph = g('jq_sl') & 7; nl = (g('jq_l') & 31) + 1; up = g('jq_l') >> 7; R = (ph + nl + 7) >> 3; w = g('jq_w') // 8; assert g('jq_q') == w * (nl + R) + 9 * R + 9 and R <= 4; tot += g('jq_q')
        for k in range(w):
            for l in range(nl):
                a = ring(ring(((a0 + 576 * (ph + l >> 3)) - 0x3000) % 0x5000 + 0x3000) + 8 * k) + (ph + l & 7); r = l if up else 7 - l; i = (g('jq_il') + r + g('jq_h') * k); assert 0 <= i < 256, 'out of the image\'s page'
                if m[a] & 0x80: m[a] ^= m[(g('jq_ih') << 8) + i]
        q = (q + 1) % 8
    return tot
cost = {}; full = 0
for s, p in ((0x39, 0x0C), (0x39, 0x35), (0x23, 0x0C), (0x47, 0x3E)):
    for ac in (0, 1):
        I = [K.hotrect(s, p, ac, o) for o in (0, 1)]; m[0x8000:0xC000] = SP; m[P:P + 256] = I[0]; m[P + 256:P + 544] = I[1]
        for o in (0, 1):
            m[Y['q_odd']] = 16 * o; call(Y['ln_mk'], y=2 * o); T = m[Y['ln_t'] + 33 * o:Y['ln_t'] + 33 * o + 33]; L = [r for r in range(32) if any(I[o][k * 32 + r] for k in range(8 + o))]; nx = lambda r: min([z for z in L if z > r] + [64])
            if [*T] != [nx(r) for r in range(32)] + [nx(-1)] or c.y != 2 * o: bad += 1; print('TABLE', hex(s), hex(p), o)
        for o in (0, 1):
            m[Y['q_odd']] = 16 * o; call(Y['ln_mk'], y=2 * o)
            for ph in range(8):
                for t in range(10):
                    for jg in (0, 145, 60):
                        cbb = 0x3000 + 8 * random.randrange(2560) if t else 0x7E00 + 8 * random.randrange(64); col = random.randrange(20); l0 = 64 + ph + 8 * random.randrange(6); bg = bytes(random.choice((0x80 | random.randrange(64), random.randrange(128))) for _ in range(0x5000)); n += 1
                        scene(bg, jg, cbb); rec(4, col, l0, o); b0 = byline; call(Y['xe_img'], 4); full += byline > b0; q = 145 - m[Y['jq_g']] if jg == 145 else 0; tot = unqueue(); q = sum((m[Y['jq_l'] + i] & 31) + 1 for i in range(m[Y['jq_n']])) if jg == 145 else 0; assert jg - m[Y['jq_g']] >= tot / 2
                        if bytes(m[0x3000:0x8000]) != want(bg, I[o], o, cbb, col, l0): bad += 1; print('ANOTHER PICTURE', hex(s), hex(p), ac, o, ph, jg, hex(cbb)) if bad < 12 else None
                        if jg == 145 and q < 16: bad += 1; print('QUEUED', q, 'at', o, ph) if bad < 12 else None
        if (s, p, ac) == (0x39, 0x0C, 0):       # cut: the window's left edge, right edge; the bands
            for t in range(200):
                o = t & 1; bg = bytes([0x80]) * 0x5000; ph = random.randrange(8); scene(bg, 145 * (t % 4 > 1), 0x4000); m[Y['cl_x']] = 3; k = random.randrange(4); m[Y['cl_w']] = 60; rec(4, k, 64 + ph, o); call(Y['xe_img'], 4); unqueue(); W = bytearray(want(bg, I[o], o, 0x4000 - 24, k, 64 + ph))
                for r in range(32):
                    for q in range(k, 3): W[cell(0x4000 - 24, 64 + ph + r, q) - 0x3000] = 0x80
                n += 1
                if bytes(m[0x3000:0x8000]) != bytes(W): bad += 1; print('CUT LEFT', k, o, ph) if bad < 12 else None
            two = 0                              # the bands staggered by class (a square's place in the row): each holds 160 lines from its own first; the picture cut to what each column's class holds before and after the step
            for t in range(1500):
                o = t & 1; ph1, ph2 = random.randrange(9), random.randrange(9); lb1, lb2 = 16 + 16 * random.randrange(3), 16 + 16 * random.randrange(3); band = lambda k: (max(lb1 - 16 * (k >= ph1), lb2 - 16 * (k >= ph2)), min(lb1 - 16 * (k >= ph1), lb2 - 16 * (k >= ph2)) + 160)
                bs = [band(k) for k in range(8)]; bg = bytes(random.choice((0x80, 5)) for _ in range(0x5000)); scene(bg, 0, 0x4000); w('x_lb1', lb1); w('x_lb2', lb2); w('x_ph1', ph1); w('x_ph2', ph2); w('x_as', max(b[0] for b in bs)); w('x_ae', min(b[1] for b in bs))
                cl = random.randrange(40); l0 = random.choice((random.randrange(8, 60), random.randrange(150, 215))); rec(4, cl, l0, o); b0 = byline; two += 0; call(Y['xe_img'], 4); W = bytearray(bg)
                for k in range(8 + o):
                    lo, hi = bs[(cl + k) >> 3 & 7]
                    for r in range(32):
                        q = cell(0x4000, l0 + r, cl + k) - 0x3000
                        if lo <= l0 + r < hi and W[q] & 0x80: W[q] ^= I[o][k * 32 + r]
                n += 1; full += byline > b0
                if bytes(m[0x3000:0x8000]) != bytes(W): bad += 1; print('CUT BY THE BANDS', o, cl, l0, bs) if bad < 12 else None
            pal = K.hotrect(s, p, 0, 0)
            for a, b in ((0, 0), (0, 1), (1, 0), (1, 1)):
                for jg in (0, 145):
                    v = []
                    for ph in range(8):
                        for dy in (0, 1, 2):
                            scene(bytes([0x80]) * 0x5000, jg, 0x4000); rec(4, 10, 64 + ph, a); rec(5, 10, 64 + ph + dy, b); v.append(call(Y['xe_img'], 4) + call(Y['xe_img'], 5))
                    cost[(a, b, jg)] = (sum(v) / len(v) / 64, max(v) / 64)
if not full: bad += 1; print('NONE DRAWN BY LINES')
print(f'lntest: {n} images, {full} with lines drawn by the line loop, {bad} wrong'); print('a pair, units (mean, most):', '; '.join(f'{"odd" if a else "even"}+{"odd" if b else "even"} room {j}: {x:.0f} {y:.0f}' for (a, b, j), (x, y) in cost.items())); sys.exit(bad > 0)
