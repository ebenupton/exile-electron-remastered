#!/usr/bin/env python3
"""cutmem-see.py TREE DIR LOOP SLOT: bench/cutmem.py's states of a loop's ops run on from there to the op's end (hot/fast.py): units by routine"""
import sys, re, bisect, collections, numpy as np
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))   # the repository
R = ROOT; sys.path.insert(0, R + '/hot'); from bus6502 import C
T, D = sys.argv[1:3]; LO, SL = map(int, sys.argv[3:5]); Y = {m[1]: int(m[2]) for m in re.finditer(r"'([\w.]+)':(\d+)L?", open(T + '/build/sp/symbols.txt').read())}
rs = 21 + 0xC000; r = np.memmap(D + '/c.bin', np.uint8, 'r'); r = r[:len(r) // rs * rs].reshape(-1, rs); g = np.fromfile(D + '/g.bin', np.uint8); g = g[:len(g) // 21 * 21].reshape(-1, 21); tm = lambda q: np.array(q[:, 4:12]).copy().view('<u8')[:, 0].astype(np.int64); L = np.searchsorted(tm(g), tm(r))
src = set(re.findall(r'^\.(\w+)', ''.join(open(f'{R}/hot/{f}.6502', encoding='latin-1').read() for f in ('dx', 'ln', 'loops', 'plot', 'sp', 'bf', 'po')), re.M)); lab = sorted((v, k) for k, v in Y.items() if 0x8000 <= v < 0xC000 and k in src); A = [a for a, _ in lab]
for i in range(len(r)):
    if L[i] != LO or r[i, 20] != SL: continue
    m = bytearray(np.array(r[i, 21:]).tobytes()) + bytearray(0x4000); c = C(m); c.pc = Y['xi_rn']; c.s = 0xE0; c.t = 1; m[0x1E1] = 0; x = lambda n: m[Y[n]]; pr = collections.Counter(); nc = collections.Counter(); last = None; sp = []
    print('image', x('xe_i'), {n: x(n) for n in ('x_l0', 'x_cnt', 'x_nc', 'x_wc', 'x_sk', 'x_r', 'x_h', 'x_as', 'x_ae', 'x_ph1', 'x_ph2', 'x_lb1', 'x_lb2', 'jq_g', 'jq_n', 'x_vf', 'xl_m')}, 'cb %x' % (m[Y['x_cb']] | m[Y['x_cb'] + 1] << 8))
    d = c.s; stop = None
    while c.t < 60000:      # to this image's end: the return from its first routine
        if c.pc == Y['x_span']: sp.append({n: x(n) for n in ('x_l0', 'x_cnt', 'x_nc', 'x_r')})
        t = c.t; q = lab[bisect.bisect_right(A, c.pc) - 1][1]
        if m[c.pc] == 0x60 and c.s == d: break
        c.step(); pr[q] += c.t - t; nc[q] += q != last; last = q
    print('   units %.1f' % (c.t / 64), sp, 'then room', x('jq_g'), 'jobs', x('jq_n')); print('   ', ' '.join('%s %.1f/%d' % (k, v / 64, nc[k]) for k, v in pr.most_common(16)))
