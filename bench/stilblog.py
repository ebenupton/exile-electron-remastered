#!/usr/bin/env python3
"""stilblog.py TREE OUTDIR (BLOG=stilblog.py): bench/lagblog.py's log with, at every tail's first look at an op, the time left, what is asked of the playfield, the game's wait, the slot's step, the tail's own, a square due, the queue; the waits (w, v), the ops (s) -> bench/still.py"""
import sys, re
T, O = sys.argv[1:3]
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
S = sy(T + '/build/sp/symbols.txt'); G = sy(T + '/build/min/e/symbols.txt'); P = sy(T + '/build/pf/symbols.txt'); h = lambda n: '%x' % n; Z = lambda n: f"5:{h(S[n])}:1" if n in S else "r:fb:1"
L = [('la', 99, G['lw_irq'], ','.join(f"6:{P[v]:x}:2" for v in ('pf_x', 'pf_y', 'pf_tgx', 'pf_tgy'))), ('g', 4, G['gfx_sync'], 'r:2f02:1'),
     ('n', 5, S['xr_0'], f"r:fb:1,r:2f07:1,{Z('dw_wf')},5:{h(S['D_c'])}:1,6:{h(P['pf_job'])}:1,6:{h(P['pf_busy'])}:1,6:{h(P['pf_tv'])}:1,6:{h(P['pf_req'])}:1,5:{h(S['q_rd'])}:1,5:{h(S['q_wr'])}:1"),
     ('w', 5, S['sd_wt'], 'r:aa:1'), ('v', 5, S['sw_x'], 'r:aa:1'), ('s', 5, S['xe_slot'], f"5:{h(S['xe_k'])}:1,r:2f02:1,r:fb:1"), ('e', 5, S['xr_7'], f"5:{h(S['xe_k'])}:1,r:2f02:1"), ('y', 5, S['xr_hd'], f"5:{h(S['xe_k'])}:1,5:{h(S['xe_t'])}:1,r:fb:1")]
if 'xv_go' in S: L.append(('t', 5, S['xv_go'], f"5:{h(S['xe_k'])}:1,r:2f02:1,r:fb:1"))
for k, (n, b, pc, it) in enumerate(L): print(f'blog {k} {O}/{n}.bin {b} {pc:x} {it}')
