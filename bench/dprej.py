#!/usr/bin/env python3
"""dprej.py TREE OUT (MBLOG=): what refuses a move of the man's (hot/rm.6502): rm_go's inputs at each call, rm_dr when done"""
import sys, re
T, O = sys.argv[1:3]; S = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(T + '/build/sp/symbols.txt').read())}; h = lambda n: '%x' % n
print(f"blog 0 {O}/g.bin 5 {h(S['rm_go'])} 5:{h(S['rm_u'])}:1,5:{h(S['W_own'])}:1,5:{h(S['D_b'])}:1,r:fb:1,5:{h(S['w_x'])}:1,5:{h(S['w_y'])}:1,5:{h(S['rm_by'])}:1,5:{h(S['rm_bx'])}:1,5:{h(S['rm_vy'])}:1,5:{h(S['rm_vx'])}:1," + ','.join(f"5:{h(S[n])}:2" for n in ('R_f', 'R_cph', 'R_hc', 'R_h', 'R_n')))
print(f"blog 1 {O}/r.bin 5 {h(S['rm_dr'])} 5:{h(S['rm_my'])}:1")
