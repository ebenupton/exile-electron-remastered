#!/usr/bin/env python3
"""starlog.py TREE OUTDIR (BLOG): at the star particles' test (o_st: "no stars inside the spaceships"), the square and the whole table of kept squares' tags: the place it reads must hold its own square (bench/starchk.py)"""
import sys,re
T,O=sys.argv[1:3]; G={m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(T+'/build/min/e/symbols.txt').read())}
print(f"blog 0 {O}/st.bin 99 {G['p_ost_t0']-13:x} r:95:1,r:97:1,r:{G['mm_x']:x}:80,r:{G['mm_y']:x}:80,r:{G['mm_m']:x}:80")
