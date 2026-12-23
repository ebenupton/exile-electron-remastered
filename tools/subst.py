#!/usr/bin/env python3
"""subst.py FILE EDITS [-n]: replaces pieces of a 6502 source.  EDITS: blocks
  <<<
  original instructions
  ===
  new text
  >>>
The original is matched by its code (comments, blank lines and spacing ignored, case kept) and must be there exactly once: anything else, and nothing is written.  -n: only checks."""
import sys, re
def norm(l):
    q = None; out = ''
    for c in l:
        if q: out += c; q = None if c == q else q; continue
        if c in ';\\': break
        if c == '"': q = c
        out += c
    return re.sub(r'\s+', ' ', out).strip()
f, e = sys.argv[1:3]; L = open(f, encoding='latin-1').read().split('\n')
for k, m in enumerate(re.finditer(r'^<<<[^\n]*\n(.*?)^===[^\n]*\n(.*?)^>>>', open(e, encoding='latin-1').read(), re.S | re.M)):
    old = [x for x in map(norm, m[1].split('\n')) if x]; new = m[2].rstrip('\n').split('\n') if m[2].strip() else []
    C = [(i, x) for i, x in enumerate(map(norm, L)) if x]; hit = [i for i in range(len(C) - len(old) + 1) if C[i][1] == old[0] and all(C[i + j][1] == old[j] for j in range(len(old)))]
    if len(hit) != 1:
        best = max(range(len(C)), key=lambda i: next((j for j in range(len(old)) if i + j >= len(C) or C[i + j][1] != old[j]), len(old))); j = next((j for j in range(len(old)) if C[best + j][1] != old[j]), 0)
        sys.exit(f'edit {k + 1}: {len(hit)} matches; nearest at line {C[best][0] + 1}, differs at its line {j + 1}: source "{C[best + j][1]}" (line {C[best + j][0] + 1}), edit "{old[j]}"')
    a, b = C[hit[0]][0], C[hit[0] + len(old) - 1][0]; L[a:b + 1] = new; print(f'edit {k + 1}: lines {a + 1}-{b + 1} -> {len(new)} lines')
if '-n' not in sys.argv: open(f, 'w', encoding='latin-1').write('\n'.join(L))
