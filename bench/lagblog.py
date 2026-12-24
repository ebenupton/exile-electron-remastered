#!/usr/bin/env python3
"""lagblog.py TREE OUTDIR: loggers for bench/lag.py (BLOG=lagblog.py bench/posrun.sh): at every display end the window's place (pf_x, pf_y) and its target (pf_tgx, pf_tgy)"""
import sys, re
T, O = sys.argv[1:3]
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
P = sy(T + '/build/pf/symbols.txt'); G = sy(T + '/build/min/e/symbols.txt')
for k, (n, b, pc, it) in enumerate([('la', 99, G['lw_irq'], ','.join(f"6:{P[v]:x}:2" for v in ('pf_x', 'pf_y', 'pf_tgx', 'pf_tgy'))), ('g', 4, G['gfx_sync'], 'r:2f02:1')]): print(f'blog {k} {O}/{n}.bin {b} {pc:x} {it}')
