#!/usr/bin/env python3
"""tmap.py TRACE -- histogram of an xt trace by routine (bank-aware: R=CBANK -> _C labels)."""
import re, ast, sys, collections, bisect
d = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open('build/symbols.txt').read()))[0]
lab = [(a, n) for n, a in d.items() if not re.match(r'^[LM][0-9A-F]{4}(_C)?$', n) and not n.startswith('p_')]
H = sorted((a, n) for a, n in lab if not n.endswith('_C'))
C = sorted((a, n) for a, n in lab if n.endswith('_C') or a < 0x8000)
def find(tab, pc):
    i = bisect.bisect_right([a for a, n in tab], pc) - 1
    return tab[i][1] if i >= 0 else hex(pc)
c = collections.Counter()
for l in open(sys.argv[1]):
    if not l.startswith('@t'):
        continue
    f = l.split(); pc = int(f[1], 16); R = f[7]
    tab = C if (R == 'R=07' and 0x8000 <= pc < 0xC000) else H
    c[(R[2:], find(tab, pc) if pc < 0xC000 else hex(pc))] += 1
for k, v in c.most_common(int(sys.argv[2]) if len(sys.argv) > 2 else 15):
    print(v, *k)
