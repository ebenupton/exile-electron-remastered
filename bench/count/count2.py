#!/usr/bin/env python3
"""count2.py: the line-ordered loop (lines.6502), counted.  From count.py:  The boulder's pair by the hot bank's own code (hot/dx.6502 xe_img on the built SP.bin), the one-pass
union (union.6502, its cells and fringes set up here at a stated charge) and a precomputed difference image (one image, by the bank's own code again), for every move, both
alignments, over all eight places in a cell; on py65 with main memory charged at 1 MHz (an access waits for the 1 MHz edge and takes two cycles).  Units of 64 cycles."""
import re, sys, os
H = os.path.dirname(os.path.abspath(__file__)); R = H + '/../..'; sys.argv = ['x', 'none']; sys.path.insert(0, R + '/hot'); import mksp as K
from py65.devices.mpu6502 import MPU
sy = lambda f: {m[1]: int(m[2]) for m in re.finditer(r"'([\w.]+)':(\d+)L?", open(f).read())}
Y = sy(R + '/build/sp/symbols.txt'); SP = open(R + '/build/sp/SP.bin', 'rb').read(); U = open(H + '/union.bin', 'rb').read(); US = sy(H + '/union.sym')
class Mem:
    def __init__(s): s.m = bytearray(65536); s.n = 0
    def __getitem__(s, a):
        if isinstance(a, slice): return s.m[a]
        if a < 0x8000: s.n += 1
        return s.m[a]
    def __setitem__(s, a, v):
        if isinstance(a, slice): s.m[a] = v; return
        if a < 0x8000: s.n += 1
        s.m[a] = v
M = Mem(); c = MPU(memory=M)
def run(pc):
    c.sp = 0xF0; M.m[0x1F1] = 0xFF; M.m[0x1F2] = 0x5F; c.pc = pc; t = 0
    while c.pc != 0x6000:
        k = c.processorCycles; M.n = 0; c.step(); t += c.processorCycles - k
        for _ in range(M.n): t += 1 + (t & 1)
    return t
S = 0x39; P = [q[1] for q in K.U if q[0] == S][0]; IM = [K.hotrect(S, P, 0, o) for o in (0, 1)]; POOL = 0x8600
def setup(l0):
    M.m[0x8000:0xC000] = SP; M.m[0x3000:0x8000] = bytes([0x80]) * 0x5000; w = lambda n, v: M.m.__setitem__(Y[n], v & 255)
    for n, v in dict(cl_x=0, cl_w=60, x_ol=0, x_oh=0, x_as=0, x_ae=200, xl_m=0, jq_m0=2, jq_n=0, jq_rd=0, jq_wr=0).items(): w(n, v)
    M.m[Y['x_cbb']] = 0; M.m[Y['x_cbb'] + 1] = 0x40; w('jq_g', 0)
def rec(x, col, line, n, hc, addr, h, up=0):
    for a, v in (('R_cl', col), ('R_wl', line), ('R_wh', 0), ('R_hc', hc), ('R_r0', 0), ('R_n', n), ('R_cpl', addr & 255), ('R_cph', addr >> 8), ('R_h', h), ('R_f', 0x80), ('R_k', 0x84)): M.m[Y[a] + x] = v
def img(x): c.x = x; return run(Y['xe_img'])
SETSEG, SETIMG = 100, 500        # a cell row's set-up and an image's, as the bank's own take (qu_cell, xe_img): measured below, 'overhead'
def moves(): return ((0, 1), (1, 0), (0, 2), (1, 1), (0, 3), (1, 2))
def pic(o, dc, dy):              # the image's bytes by (column, line)
    return {(k + dc, r + dy): IM[o][k * 32 + r] for k in range(8 + o) for r in range(32)}

L = open(H + '/lines.bin', 'rb').read(); LS = sy(H + '/lines.sym'); SETL = 260      # an image's set-up outside the loop: the record's place and cuts as xe_img takes them (its units are counted by difference below)
def bg(): M.m[0x3000:0x8000] = bytes([0x80]) * 0x5000
def lines(im, cols, H_, l0, col, wrap=0):
    """draw im {(col, row): byte} by lines at column col, line l0; cost, lines drawn"""
    M.m[0x8000:0x8000 + len(L)] = L; rows = [r for r in range(H_) if any(im.get((k, r), 0) for k in range(cols))]
    st = 32 if H_ == 32 else H_; base = 0x9000 if H_ == 32 else 0x9000 + (256 - 6 * 33 if H_ == 33 else 256 - 6 * 34)
    for k in range(9):
        a = base + st * k; b = LS['blk'] + 11 * k; M.m[b + 1] = a & 255; M.m[b + 2] = a >> 8
        for r in range(H_): M.m[a + r] = im.get((k, r), 0)
    for r in range(64): M.m[LS['next'] + r] = min([z for z in rows if z > r] + [99])
    t = SETL; nl = 0; r = rows[0]
    while r < 99:
        c0 = (l0 + r) >> 3; lim = 8 * (c0 + 1) - l0; s = (0x4000 + 8 * col + (c0 - 6) * 576 + (l0 & 7) * 0 + ((l0 + r) & 7) - r + wrap) & 0xFFFF
        M.m[LS['cell'] + 1] = s & 255; M.m[LS['c_lo'] + 1] = s >> 8; M.m[LS['first'] + 1] = r; M.m[LS['lim'] - 1] = lim; c.p &= ~1; t += run(LS['cell']) + 90      # (90: the cell's address, first row and limit worked out)
        n = [z for z in rows if r <= z < lim]; nl += len(n); r = min([z for z in rows if z >= lim] + [99])
    return t, nl
res = {}
W = {(0, 1): 74, (1, 0): 55, (0, 2): 24, (1, 1): 6, (0, 3): 4, (1, 2): 3}
for dx, dy in moves():
    for o in (0, 1):
        o2 = o ^ (dx & 1); dc = 1 if dx and o else 0; A, B = pic(o, 0, 0), pic(o2, dc, dy); al = set(A) | set(B); cols = 1 + max(k for k, _ in al); H_ = 32 + dy; D = {q: A.get(q, 0) ^ B.get(q, 0) for q in al}; B0 = pic(o2, 0, 0); v = []; q = []; nl = nd = 0
        for ph in range(8):
            l0 = 64 + ph; setup(l0); M.m[POOL:POOL + 256] = IM[0]; M.m[POOL + 256:POOL + 544] = IM[1]; rec(0, 4, l0, 8 + o, 32, POOL + 256 * o, 32); rec(1, 4 + dc, l0 + dy, 8 + o2, 32, POOL + 256 * o2, 32); img(0); img(1); want = bytes(M.m[0x3000:0x8000])
            bg(); a, na = lines(A, 9, 32, l0, 4); b, nb = lines(B0, 9, 32, l0 + dy, 4 + dc); assert bytes(M.m[0x3000:0x8000]) == want, ('pair', dx, dy, o, ph); v.append(a + b); nl = na + nb
            bg()
            if H_ <= 34: a, nd = lines(D, 9, H_, l0, 4); assert bytes(M.m[0x3000:0x8000]) == want, ('difference', dx, dy, o, ph); q.append(a)
        res[(dx, dy, o)] = (sum(v) / 8 / 64, max(v) / 64, nl, sum(q) / 8 / 64 if q else 0, max(q) / 64 if q else 0, nd)
print('units, no line jobs (blocks always 9 columns)\nmove, old alignment      | pair by lines (worst) lines | difference by lines (worst) lines')
for (dx, dy, o), v in res.items(): print(f'  {dx},{dy} {"odd " if o else "even"} ({W[(dx, dy)]:2d} of 167)   | {v[0]:5.0f} ({v[1]:.0f}) {v[2]} | ' + (f'{v[3]:5.0f} ({v[4]:.0f}) {v[5]}' if v[3] else '   (3 lines: not taken)'))
n = sum(W.values()); print('weighted by the moves: pair', round(sum(W[k[:2]] * v[0] / 2 for k, v in res.items()) / n), ' difference', round(sum(W[k[:2]] * (v[3] or v[0]) / 2 for k, v in res.items()) / n))
print('code: the loop and its patching', LS['next'] - LS['start'], 'bytes, a next-row table of 32 to 34 an image, and its set-up')
k = [(hex(s), len(K.full(s)[0]), len(K.full(s)), sum(not any(r) for r in K.full(s))) for s in K.sprs]; print('sprites with 4 or more blank lines (width, lines, blank):', [x for x in k if x[3] >= 4])
