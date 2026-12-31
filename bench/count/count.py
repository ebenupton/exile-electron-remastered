#!/usr/bin/env python3
"""count.py: the time round's step 2, counted before anything is built.  The boulder's pair by the hot bank's own code (hot/dx.6502 xe_img on the built SP.bin), the one-pass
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
res = {}
for dx, dy in moves():
    for o in (0, 1):
        o2 = o ^ (dx & 1); dc = 1 if dx and o else 0; A, B = pic(o, 0, 0), pic(o2, dc, dy); al = set(A) | set(B); cols = 1 + max(k for k, _ in al); H_ = 32 + dy; D = {q: A.get(q, 0) ^ B.get(q, 0) for q in al}
        tot = dict(pair=[], pairj=[], union=[], diff=[], diffj=[])
        for ph in range(8):
            l0 = 64 + ph
            for nm, jg in (('pair', 0), ('pairj', 16)):
                setup(l0); M.m[POOL:POOL + 256] = IM[0]; M.m[POOL + 256:POOL + 544] = IM[1]; M.m[Y['jq_g']] = jg
                rec(0, 4, l0, 8 + o, 32, POOL + 256 * o, 32); rec(1, 4 + dc, l0 + dy, 8 + o2, 32, POOL + 256 * o2, 32); tot[nm].append(img(0) + img(1)); 
                if jg == 0: want = bytes(M.m[0x3000:0x8000])
            for nm, jg in (('diff', 0), ('diffj', 16)):
                setup(l0); M.m[Y['jq_g']] = jg; M.m[0x9000:0x9000 + cols * H_] = bytes(D.get((k, r), 0) for k in range(cols) for r in range(H_)); rec(0, 4, l0, cols, H_, 0x9000, H_); tot[nm].append(img(0))
                if jg == 0: assert bytes(M.m[0x3000:0x8000]) == want, 'the difference image does not leave the same picture'
            t = SETIMG; M.m[0x8000:0x8000 + len(U)] = U; M.m[0x3000:0x8000] = bytes([0x80]) * 0x5000; M.m[0xA000:0xB000] = bytes(0x1000)
            M.m[0x9000:0x9000 + 32 * cols] = bytes(A.get((k, r), 0) for k in range(cols) for r in range(32)); M.m[0x9400:0x9400 + 32 * cols] = bytes(B.get((k, r + dy), 0) for k in range(cols) for r in range(32)); r = 0
            while r < H_:                      # segments: to the cell's end, or where one image begins or ends
                e = min([H_, r + 8 - ((l0 + r) & 7)] + [z for z in (dy, 32) if z > r]); y0 = (l0 + r) & 7; n = e - r; s = 0x4000 + 32 + (((l0 + r) >> 3) - 6) * 576 + y0
                a = 0x9000 + r if r < 32 else 0xA000; b = 0x9400 + r - dy if r >= dy else 0xA000
                for lab, v in (('u_ld', a), ('u_l2', b), ('u_e', s), ('u_st', s)): M.m[US[lab] + 1] = v & 255; M.m[US[lab] + 2] = v >> 8
                M.m[US['u_y'] + 1] = n - 1; M.m[US['u_end'] + 1] = (s + 8 * cols) & 255; c.p &= ~1; t += SETSEG + run(US['u_y']); r = e
            tot['union'].append(t); assert bytes(M.m[0x3000:0x8000]) == want, ('the union does not leave the same picture', dx, dy, o, ph)
        res[(dx, dy, o)] = {k: sum(v) / len(v) / 64 for k, v in tot.items()} | {'max_diffj': max(tot['diffj']) / 64, 'nz': sum(v != 0 for v in D.values()), 'size': cols * H_}
W = {(0, 1): 74, (1, 0): 55, (0, 2): 24, (1, 1): 6, (0, 3): 4, (1, 2): 3}
print('units; j: with the 16 job columns a field without a step has')
print('move (across, down), old alignment | pair  pair j | union | difference  diff. j  (worst place) | bytes changed of')
for (dx, dy, o), v in res.items(): print(f'  {dx},{dy} {"odd " if o else "even"} ({W[(dx, dy)]:2d} of 167)   | {v["pair"]:5.0f} {v["pairj"]:5.0f} | {v["union"]:5.0f} | {v["diff"]:5.0f} {v["diffj"]:5.0f} ({v["max_diffj"]:.0f}) | {v["nz"]} of {v["size"]}')
n = sum(W.values()); print('weighted by the moves:', {k: round(sum(W[(dx, dy)] * res[(dx, dy, o)][k] / 2 for dx, dy, o in res) / n) for k in ('pair', 'pairj', 'union', 'diff', 'diffj')})
print('union loop and column step:', US['u_x'] - US['start'], 'bytes, without its cell set-up')
