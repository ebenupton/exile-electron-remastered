#!/usr/bin/env python3
"""ledblog.py TREE OUTDIR (BLOG=ledblog.py bench/posrun.sh): the long slot's ledger in every slot that draws queued images: q (rq_go, before it: the entries and their costs), l (sr_u, after the images and after every unit: what is
left) -> gate/ledger.py.  The emulator only looks: nothing of the game's is changed"""
import sys, re
T, O = sys.argv[1:3]
S = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(T + '/build/sp/symbols.txt').read())}; f = lambda n, k: f"5:{S[n]:x}:{k:x}"
print(f"blog 0 {O}/q.bin 5 {S['rq_go']:x} {f('jq_n', 1)},{f('jq_rd', 1)},{f('jq_q', 8)},{f('jq_g', 1)}"); print(f"blog 1 {O}/l.bin 5 {S['sr_u']:x} {f('lq_r', 1)},{f('lq_h', 1)}")
