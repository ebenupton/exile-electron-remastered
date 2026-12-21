#!/usr/bin/env python3
"""longbranch.py SRC 'Bxx target' [N]: rewrite the Nth (default every) source line whose statement is the
branch 'Bxx target' as the opposite branch over a JMP (for a branch the oracle build, which has no
inliner and so no inlfix, finds out of range).  Labels p_lbN are added."""
import re, sys
INV = {'BCC': 'BCS', 'BCS': 'BCC', 'BEQ': 'BNE', 'BNE': 'BEQ', 'BMI': 'BPL', 'BPL': 'BMI', 'BVC': 'BVS', 'BVS': 'BVC'}
src, br = sys.argv[1], sys.argv[2].split()
s = open(src).read(); L = s.split('\n'); n = 0
k = max([int(m) for m in re.findall(r'\.p_lb(\d+)', s)] + [0])
for i, l in enumerate(L):
    m = re.match(r'^(\s+)(B[A-Z]{2})\s+(\w+)\b(.*)$', l)
    if m and m.group(2) == br[0] and m.group(3) == br[1]:
        k += 1; n += 1
        L[i] = f'{m.group(1)}{INV[br[0]]} p_lb{k}                ; (Port: {br[0]} {br[1]}: out of a branch\'s reach)\n{m.group(1)}JMP {br[1]}{m.group(4)}\n.p_lb{k}'
open(src, 'w').write('\n'.join(L)); print(n, 'rewritten')
