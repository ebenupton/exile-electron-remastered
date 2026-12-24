#!/usr/bin/env python3
"""tailblog.py TREE OUTDIR: loggers for bench/tailtime.py (BLOG=tailblog.py bench/posrun.sh): every tail's start (sp_exec: xb, its time by the constants), its first op's start (xe_slot, xb after the
charge), and every display end (the stub's entry, lw_irq)"""
import sys, re
T, O = sys.argv[1:3]
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
S = sy(T + '/build/sp/symbols.txt'); G = sy(T + '/build/min/e/symbols.txt')
L = [('ta', 5, S['sp_exec'], 'r:fb:1'), ('ts', 5, S['xe_slot'], f"5:{S['xe_k']:x}:1,r:fb:1"), ('te', 5, S['xr_7'], 'r:fb:1'), ('ti', 99, G['lw_irq'], 'r:2f02:1'), ('g', 4, G['gfx_sync'], 'r:2f02:1')]
for k, (n, b, pc, it) in enumerate(L): print(f'blog {k} {O}/{n}.bin {b} {pc:x} {it}')
