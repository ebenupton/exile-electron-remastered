#!/usr/bin/env python3
"""dpwhy.py TREE OUT (MBLOG=): the drawn-place trial's decisions: g (rm_go: RM_W, xb, w_x, w_y), x (rm_x: not done), b (its bound made: xe_t, xb), sh (display ends), v (vs_wait entered: LW_VS)"""
import sys, re, os
T, O = sys.argv[1:3]; sy = lambda p: {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}; P, G, S = sy(T + '/build/pf/symbols.txt'), sy(T + '/build/min/e/symbols.txt'), sy(T + '/build/sp/symbols.txt'); h = lambda n: '%x' % n
AFT = int(re.search(r'^PF_AFT\s*=\s*&(\w+)', open('/Users/ebenupton/exile/port4/common/ipc.6502', encoding='latin-1').read(), re.M)[1], 16)
for k, (n, b, pc, it) in enumerate([('sh', 6, AFT, 'r:2f06:1,r:230:1'), ('g', 5, S['rm_go'], f"r:230:1,r:fb:1,5:{h(S['rm_u'])}:1,5:{h(S['W_own'])}:1"), ('d', 5, S['rm_2'], 'r:230:1,r:fb:1'), ('o', 5, S['rm_op'], f"5:{h(S['rm_f'])}:1,r:fb:1")]): print(f'blog {k} {O}/{n}.bin {b} {h(pc)} {it}')
