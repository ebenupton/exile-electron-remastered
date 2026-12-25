#!/usr/bin/env python3
"""reqblog.py TREE OUT (BLOG=reqblog.py bench/posrun.sh): every particle request the ring takes (q: its record's ring, the head), every loop (g), every particle made (m): what the game asks for on the screen against what is made"""
import sys, re
T, O = sys.argv[1:3]; sy = lambda p: {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}; G, S = sy(T + '/build/min/e/symbols.txt'), sy(T + '/build/sp/symbols.txt')
print(f"blog 0 {O}/q.bin 4 {G['pqp_nh']:x} r:2f80:80,r:2f70:1"); print(f"blog 1 {O}/g.bin 4 {G['gfx_sync']:x} r:58:3"); 
for b in (5, 7): print(f"blog {b} {O}/m{b}.bin {b} {S['kt_make']:x} r:2f70:1")
