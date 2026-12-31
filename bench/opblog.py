#!/usr/bin/env python3
"""opblog.py TREE OUTDIR (BLOG=opblog.py): every op's start with all the records and the bands (small: no memory), and its end -> bench/opsee.py"""
import sys, re
T, O = sys.argv[1:3]
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
S = sy(T + '/build/sp/symbols.txt'); G = sy(T + '/build/min/e/symbols.txt'); f = lambda n, k: f"5:{S[n]:x}:{k:x}"
it = ','.join([f('xe_k', 1), 'r:2f02:1', 'r:fb:1', f('xe_d', 1), f('jq_g', 1), f('jq_n', 1), f('x_as', 1), f('x_ae', 1), f('x_ol', 1), f('x_oh', 1), f('x_ph1', 1), f('x_ph2', 1), f('cl_x', 1), f('cl_w', 1), f('q_rm', 1)] + [f(n, 32) for n in ('R_n', 'R_cl', 'R_wl', 'R_wh', 'R_hc', 'R_h', 'R_f', 'R_k', 'R_cs', 'R_q')])
L = [('s', 5, S['xe_slot'], it), ('e', 5, S['xr_7'], f('xe_k', 1) + ',r:2f02:1,' + f('jq_g', 1) + ',' + f('jq_n', 1)), ('g', 4, G['gfx_sync'], 'r:2f02:1')] + ([('t', 5, S['xv_go'], it)] if 'xv_go' in S else [])
for k, (n, b, pc, i) in enumerate(L): print(f'blog {k} {O}/{n}.bin {b} {pc:x} {i}')
