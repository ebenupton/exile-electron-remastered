#!/usr/bin/env python3
"""tailroom.py TREE OUT (BLOG=): the tail's course: pf (pf_tail entered: a new target? , job, tv), x (sp_exec: xb, PF_TV, job chosen, CT), s (an op begun: slot, xb left, charge), y (passed over: slot, xb, charge), q (tail's end), sh, po, tg as jankblog"""
import sys, re, subprocess, os
T, O = sys.argv[1:3]; sy = lambda p: {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}; P, G, S = sy(T + '/build/pf/symbols.txt'), sy(T + '/build/min/e/symbols.txt'), sy(T + '/build/sp/symbols.txt'); h = lambda n: '%x' % n
AFT = int(re.search(r'^PF_AFT\s*=\s*&(\w+)', open('/Users/ebenupton/exile/port4/common/ipc.6502', encoding='latin-1').read(), re.M)[1], 16)
L = [('sh', 6, AFT, ','.join(f"6:{h(P[v])}:2" for v in ('pf_x', 'pf_y', 'pf_tgx', 'pf_tgy'))), ('pf', 6, P['pf_tail'], f"6:{h(P['pf_nf'])}:1,6:{h(P['pf_last'])}:1,r:2f07:1,r:2f02:1"), ('x', 5, S['sp_exec'], f"r:fb:1,6:{h(P['pf_job'])}:1,6:{h(P['pf_tv'])}:1,r:2f13:1,5:{h(S['D_c'])}:1"),
     ('s', 5, S['xe_slot'], f"5:{h(S['xe_k'])}:1,r:2f02:1,r:fb:1,5:{h(S['xe_t'])}:1"), ('y', 5, S['xr_yf'], f"5:{h(S['xe_k'])}:1,r:fb:1,5:{h(S['xe_t'])}:1"), ('hd', 5, S['xr_hd'], f"5:{h(S['xe_k'])}:1,r:fb:1,5:{h(S['xe_t'])}:1"), ('e', 5, S['xr_7'], f"5:{h(S['xe_k'])}:1,r:2f02:1"), ('po', 5, S['dw_mark'], 'r:aa:1'), ('g', 4, G['gfx_sync'], 'r:c7:4')]
for k, (n, b, pc, it) in enumerate(L): print(f'blog {k} {O}/{n}.bin {b} {h(pc)} {it}')
