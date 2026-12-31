#!/usr/bin/env python3
"""cutmem.py TREE OUTDIR (BLOG=cutmem.py): all of main memory and the hot bank at every cut image of an op (xi_rn): bench/cutmem-see.py runs them on"""
import sys, re
T, O = sys.argv[1:3]
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
S = sy(T + '/build/sp/symbols.txt'); G = sy(T + '/build/min/e/symbols.txt'); print(f"blog 0 {O}/c.bin 5 {S['xi_rn']:x} 5:{S['xe_k']:x}:1,r:0:8000,5:8000:4000"); print(f"blog 1 {O}/g.bin 4 {G['gfx_sync']:x} r:2f02:1")
