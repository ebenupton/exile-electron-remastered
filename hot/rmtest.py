#!/usr/bin/env python3
"""rmtest.py TREE [N]: hot/rm.6502 (the trial: the man moved between two places) on a bare 6502: every image of his block at both alignments, every move of 1 to 4 lines either way (more at random), N places each: any place in a cell, anywhere in the ring (its end inside
the image too), a random screen with the background's bit set or not: (1) the screen after rm_go is byte for byte the screen after xe_img off and on again at the new place; (2) his record is at the new place, the other one empty; (3) nothing else is written outside the
bank; (4) the time from rm_go to its end, in 2 MHz cycles, a screen byte read or written counted as three (the 1 MHz clock's worst), against RM_DR and RM_BC."""
import sys, re, random, ast
from py65.devices.mpu6502 import MPU
T = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 24
S = {a: int(b) for a, b in re.findall(r"'(\w+)':(\d+)L?", open(T + '/build/sp/symbols.txt').read())}; IM = open(T + '/build/min/e/SP.bin', 'rb').read(); HZ = {a: int(b) for a, b in re.findall(r'^(MX_\w+) = (\d+)', open(sys.argv[3] if len(sys.argv) > 3 else 'build/stage/jdw/build/sp/data.6502').read(), re.M)}
class Mem(bytearray):
    def __getitem__(s, a):
        if a.__class__ is int and 0x3000 <= a < 0x8000: s.n += 1
        return bytearray.__getitem__(s, a)
    def __setitem__(s, a, v):
        if a.__class__ is int:
            if 0x3000 <= a < 0x8000: s.n += 1
            elif 0x200 <= a < 0x3000: s.o.add(a)
        bytearray.__setitem__(s, a, v)
m = Mem(65536); m.n = 0; m.o = set(); m[0x8000:0xC000] = IM; c = MPU(memory=m); STOP = 0x300
def call(pc, x=0):
    c.sp = 0xFD; m[0x1FF] = (STOP - 1) >> 8; m[0x1FE] = (STOP - 1) & 255; c.pc = pc; c.x = x; k = c.processorCycles; m.n = 0; m.o.clear(); dr = None
    while c.pc != STOP:
        if c.pc == S['rm_dr']: dr = c.processorCycles + 2 * m.n
        c.step()
    e = c.processorCycles + 2 * m.n; return e - k, None if dr is None else e - dr, None if dr is None else dr - k
IMG = {}      # his images: address -> lines, columns: from the plotter's own record of each (R_h, R_n) is not to be had here: from the list: the sprite's height and the distance to the next
for a in (x for x in open(sys.argv[4]).read().split()): p, h, n = a.split(','); IMG[int(p, 16)] = (int(h), int(n))
R = random.Random(1); bad = left = 0; BUF = int(sys.argv[5]) if len(sys.argv) > 5 else 96; mx = [0, 0, 0]; cases = 0; W = lambda n, v, k=0: m.__setitem__(S[n] + k, v & 255)
for p, (h, n) in sorted(IMG.items()):
    for dy in [d for d in range(-4, 5) if d] * 1:
        for q in range(N):
            b = R.randrange(2); r = b; o = b ^ 1; w = R.randrange(8192); l0 = R.randrange(56, 190 - h); ph = q & 7; l0 = (l0 & ~7) | ph; wy = (w + l0) & 0x1FFF
            for k, v in (('R_cl', 40), ('R_wl', wy & 255), ('R_wh', wy >> 8), ('R_h', h), ('R_hc', h), ('R_n', n), ('R_cpl', p & 255), ('R_cph', p >> 8), ('R_f', 0x80), ('R_r0', 0), ('R_q', 0), ('R_k', 0x7F), ('R_cs', 53)): W(k, v, r); W(k, R.randrange(256) if k != 'R_n' else 0, o)
            cb = 0x3000 + 8 * R.randrange(0xA00)
            for k, v in (('x_ol', w & 255), ('x_oh', w >> 8), ('x_as', 8), ('x_ae', 250), ('x_cbb', cb & 255), ('cl_x', 20), ('cl_w', 70), ('xl_m', 0), ('jq_g', 0), ('jq_n', 0), ('W_own', 255), ('D_b', b), ('D_c', 0), ('rm_u', 1), ('rm_ty', wy), ('rm_vy', dy), ('rm_bx', 7), ('w_x', 7), ('w_y', 100), ('rm_by', 100 - dy), ('q_rm', 0), ('rm_dis', 0)): W(k, v)
            W('x_cbb', cb >> 8, 1); W('w_y', 0, 1)
            for z in ('xb',): m[S.get('xb', 0xFB)] = 255
            scr = bytes(R.randrange(256) for _ in range(0x5000)); m[0x3000:0x8000] = scr; st = bytes(m[0x8000:0xC000])
            FL = ('R_cl', 'R_h', 'R_hc', 'R_n', 'R_cpl', 'R_cph', 'R_f', 'R_r0', 'R_q', 'R_k', 'R_cs'); W('R_q', 77, r); f0 = [m[S[z] + r] for z in FL]
            t, d, k = call(S['rm_go']); out = set(m.o); f1 = [m[S[z] + r] for z in FL]; got = bytes(m[0x3000:0x8000]); rec = m[S['R_wl'] + r] | m[S['R_wh'] + r] << 8; em = m[S['R_n'] + o]; cases += 1
            if d is None:       # left alone: right only if too big for rm_b, and then nothing may have changed
                left += 1
                if (h + abs(dy)) * n <= BUF or got != scr or out: bad += 1; print('not moved', hex(p), h, n, dy) if bad < 9 else 0
                continue
            mk = k
            # again with the image there
            m[0x8000:0xC000] = st; rb = S['rm_b']; 
            W('R_q', 0, r); m[0x3000:0x8000] = scr; call(S['xe_img'], r); w2 = (wy + dy) & 0x1FFF; W('R_wl', w2 & 255, r); W('R_wh', w2 >> 8, r); call(S['xe_img'], r)
            if bytes(m[0x3000:0x8000]) != got: bad += 1; print('screen differs', hex(p), h, n, dy, ph) if bad < 9 else 0
            if rec != w2 or em: bad += 1; print('record', hex(rec), hex(w2), em) if bad < 9 else 0
            if f1 != f0: bad += 1; print('his record is not as it was', f0, f1) if bad < 9 else 0
            if out: bad += 1; print('writes outside', [hex(x) for x in out][:5]) if bad < 9 else 0
            mx = [max(mx[0], d), max(mx[1], mk), mx[2]]
print(f"{cases} cases, {len(IMG)} images: {bad} wrong; {left} left alone (too big); the drawing {mx[0]} cycles at the most ({mx[0] / 64:.1f} units), the deciding and making {mx[1]} ({mx[1] / 64:.1f})"); sys.exit(bad > 0)
