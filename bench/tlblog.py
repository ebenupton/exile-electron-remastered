#!/usr/bin/env python3
"""tlblog.py TREE OUTDIR (BLOG=tlblog.py): the display ends (i), the hot bank's entries (a: sp_exec, with the time given), its exits (z: SQ_END), the first op looked at (o), the ops (s, e): where a tail's time goes"""
import sys, re
T, O = sys.argv[1:3]
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
S = sy(T + '/build/sp/symbols.txt'); G = sy(T + '/build/min/e/symbols.txt'); P = sy(T + '/build/pf/symbols.txt')
L = [('i', 99, G['lw_irq'], f"r:fb:1,r:2f02:1,6:{P['pf_nf'] if 'pf_nf' in P else P['pf_job']:x}:1,r:2f05:1"), ('a', 5, S['sp_exec'], 'r:fb:1,r:2f02:1'), ('o', 5, S['xr_g0'], 'r:fb:1'), ('s', 5, S['xe_slot'], f"5:{S['xe_k']:x}:1,r:2f02:1,r:fb:1"), ('e', 5, S['xr_7'], f"5:{S['xe_k']:x}:1,r:2f02:1"), ('g', 4, G['gfx_sync'], 'r:2f02:1'), ('z', 5, S['xr_xk'], 'r:fb:1')]
for k, (n, b, pc, it) in enumerate(L): print(f'blog {k} {O}/{n}.bin {b} {pc:x} {it}')
