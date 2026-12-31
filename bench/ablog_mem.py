#!/usr/bin/env python3
"""ablog_mem.py TREE OUTDIR (BLOG=ablog_mem.py bench/posrun.sh ...): main memory and the hot bank at the start of every op, for bench/oprep.py's replay (49 KB an op: a short run only)"""
import sys,re
T,O=sys.argv[1:3]
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
S=sy(T+'/build/sp/symbols.txt'); G=sy(T+'/build/min/e/symbols.txt')
print(f"blog 0 {O}/s.bin 5 {S['xe_slot']:x} 5:{S['xe_k']:x}:1,r:0:8000,5:8000:4000"); print(f"blog 1 {O}/g.bin 4 {G['gfx_sync']:x} r:2f02:1")
