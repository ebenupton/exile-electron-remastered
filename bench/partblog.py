#!/usr/bin/env python3
"""partblog.py TREE OUTDIR: loggers for bench/parts.py: every particle's step and making (the units' own code, in the spr bank), and the loops"""
import sys, re
T, O = sys.argv[1:3]
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
S = sy(T + '/build/sp/symbols.txt'); G = sy(T + '/build/min/e/symbols.txt')
for k, (n, b, pc, it) in enumerate([('pt', 7, S['kp_step'], 'r:2f02:1'), ('pm', 7, S['kt_make'], 'r:2f02:1'), ('g', 4, G['gfx_sync'], 'r:2f02:1')]): print(f'blog {k} {O}/{n}.bin {b} {pc:x} {it}')
