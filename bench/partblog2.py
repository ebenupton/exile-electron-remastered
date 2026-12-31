#!/usr/bin/env python3
"""partblog2.py TREE OUTDIR (BLOG=partblog2.py): as partblog.py, and at each loop how many particles are alive (the last's number, &FF none), the requests dropped at a full ring (two bytes), and the ring's head and tail"""
import sys, re
T, O = sys.argv[1:3]
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
S = sy(T + '/build/sp/symbols.txt'); G = sy(T + '/build/min/e/symbols.txt')
for k, (n, b, pc, it) in enumerate([('pt', 7, S['kp_step'], 'r:2f02:1'), ('pm', 7, S['kt_make'], 'r:2f02:1'), ('g', 4, G['gfx_sync'], f"7:{S['kp_n']:x}:1,r:2f78:2,r:2f70:2")]): print(f'blog {k} {O}/{n}.bin {b} {pc:x} {it}')
