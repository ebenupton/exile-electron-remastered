#!/usr/bin/env python3
"""chblog.py TREE OUTDIR (BLOG=chblog.py bench/posrun.sh): every op's charge against the clock: c (xr_4: the time left before its charge, its records), s (xe_slot: after it), e (xr_7), x (sq_end: the tail's end, the time
left by the charges), i (the stub's entry: the display end), v (xv_go: an op with all of the tail) -> bench/chsee.py"""
import sys, re
T, O = sys.argv[1:3]
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
S = sy(T + '/build/sp/symbols.txt'); G = sy(T + '/build/min/e/symbols.txt'); f = lambda n, k: f"5:{S[n]:x}:{k:x}"
it = ','.join(['r:fb:1'] + [f(n, 1) for n in ('xe_k', 'xe_d', 'q_rm', 'jq_g', 'jq_n')] + [f(n, 32) for n in ('R_n', 'R_f', 'R_k', 'R_cs', 'R_hc')])
SQ = S.get('sq_end', G.get('sq_end', S.get('SQ_END')))
L = [('c', 5, S['xr_4'], it), ('s', 5, S['xe_slot'], 'r:fb:1'), ('e', 5, S['xr_7'], 'r:fb:1'), ('x', 5, SQ, 'r:fb:1,r:2f70:2'), ('i', 99, G['lw_irq'], 'r:fb:1'), ('v', 5, S['xv_go'], f('xe_d', 1))]
for k, (n, b, pc, i) in enumerate(L): print(f'blog {k} {O}/{n}.bin {b} {pc:x} {i}')
