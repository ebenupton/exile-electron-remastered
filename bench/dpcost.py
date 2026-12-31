#!/usr/bin/env python3
"""dpcost.py TREE OUT (MBLOG=): the stages of a drawing of the man's, by time: a (rm_go), b (rm_2: the place differs: its record made), c (xe_slot: slot, a redraw?), d (xs_1: off done), e (xs_2: on done), f (xr_7), x (sp_exec), q (xr_xk: the tail's drawing over), sh (display end), v (vs_wait)"""
import sys, re, os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))   # the repository
T, O = sys.argv[1:3]; sy = lambda p: {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}; S = sy(T + '/build/sp/symbols.txt'); G = sy(T + '/build/min/e/symbols.txt'); h = lambda n: '%x' % n
AFT = int(re.search(r'^PF_AFT\s*=\s*&(\w+)', open(ROOT + '/common/ipc.6502', encoding='latin-1').read(), re.M)[1], 16)
L = [('sh', 6, AFT, 'r:2f06:1'), ('a', 5, S['rm_go'], 'r:fb:1'), ('b', 5, S.get('rm_2', 0), 'r:fb:1'), ('c', 5, S['xe_slot'], f"5:{h(S['xe_k'])}:1,"+(f"5:{h(S['rm_f'])}:1" if 'rm_f' in S else 'r:0:1')+f",5:{h(S['xe_t'])}:1"), ('d', 5, S['xs_1'], f"5:{h(S['xe_k'])}:1"), ('e', 5, S['xs_2'], f"5:{h(S['xe_k'])}:1"), ('f', 5, S['xr_7'], f"5:{h(S['xe_k'])}:1"), ('x', 5, S['sp_exec'], 'r:fb:1'), ('q', 5, S['xr_xk'], 'r:fb:1')]
if 'rm_dr' in S: L = [q for q in L if q[0] not in 'bef'] + [('m', 5, S.get('rm_mk', S.get('rm_5')), 'r:fb:1'), ('r', 5, S.get('rm_dd', S['rm_dr']), 'r:fb:1'), ('i', 5, S['xe_img'], 'r:fb:1')]
for k, (n, b, pc, it) in enumerate(L): print(f'blog {k} {O}/{n}.bin {b} {h(pc)} {it}')
