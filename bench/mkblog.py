#!/usr/bin/env python3
# mkblog.py TREE OUTDIR: elkx-w blog commands (ELKCMDS) for the o4 study: publishes, ops' start/end, loop boundaries, waits
import sys, re
T, O = sys.argv[1], sys.argv[2]
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
S = sy(T + '/build/sp/symbols.txt'); G = sy(T + '/build/min/e/symbols.txt'); h = lambda n: '%x' % n
import os
L = [("p", 5, S['dw_mark'], f"r:aa:1,5:{h(S['D_c'])}:10" if not os.environ.get("MANSPR") else "r:aa:1,r:71:1,r:73:1,r:75:1,r:79:1,r:2f02:1"),
     ("s", 5, S['xe_slot'], f"5:{h(S['xe_k'])}:1,r:2f02:1,r:fb:1"),
     ("e", 5, S['xr_7'], f"5:{h(S['xe_k'])}:1,r:2f02:1"),
     ("g", 4, G['gfx_sync'], "r:2f02:1"),
     ("m", 5, S['pm_dc'], f"r:fb:1,5:{h(S['xr_lc'])}:1,5:{h(S['pm_n'])}:1,r:e2:1,r:2f02:1"),
     ("i", 5, S['sp_init'] if S['sp_init'] >= 0x8000 else S['si_d'], "r:2f02:1")]
if 'dw_bw' in S and 'sd_wt' not in S: L += [("w", 5, S['dw_bw'], "r:aa:1"), ("v", 5, S['dw_bx'], "r:aa:1"), ("d", 5, S['sp_dr'], "r:2f02:1"), ("x", 5, S['sd_x'], "r:2f02:1")]
if 'sd_wt' in S: L += [("w", 5, S['sd_wt'], "r:aa:1"), ("v", 5, S['sw_x'], "r:aa:1"), ("d", 5, S['sp_dr'], "r:2f02:1"), ("x", 5, S['sd_x'], "r:2f02:1")]
for k, (n, sl, pc, it) in enumerate(L): print(f"blog {k} {O}/{n}.bin {sl} {h(pc)} {it}")
