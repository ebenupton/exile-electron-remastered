#!/usr/bin/env python3
"""fieldmem.py TREE OUTDIR (BLOG=fieldmem.py): the whole machine (main memory, the four banks) at every field's way in to the tail (PF_AFT): 96K a field: a few loops only -> bench/tailmodel.py"""
import sys, re
T, O = sys.argv[1:3]
G = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(T + '/build/min/e/symbols.txt').read())}
print(f"blog 0 {O}/f.bin 6 {G['pfa']:x} r:0:8000,4:8000:4000,5:8000:4000,6:8000:4000,7:8000:4000")
