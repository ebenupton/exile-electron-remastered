#!/usr/bin/env python3
"""paplace.py (pa): pads before AUX's timed blocks (spr/pa.6502's #PBLOCK marks, in their order) so that no branch of them crosses a page:
from the build as it is (hot/build.sh first), each block put at the first address from the last one's end where its branches are in their
pages; spr/papads.6502 rewritten (then hot/build.sh again).  The blocks' sizes do not depend on their places."""
import os, re, sys, importlib
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
pc = importlib.import_module('patcheck'); Y = pc.Y
names = re.findall(r'(?m)^\\ #PBLOCK (\w+)$', open(f'{here}/pa.6502').read())
pads = {m.group(1): int(m.group(2)) for m in re.finditer(r'^PAD_(\w+)\s*=\s*(\d+)', open(f'{here}/papads.6502').read(), re.M)}
start = {n: Y['kb_' + n] for n in names}
end = {n: (start[names[i + 1]] - pads.get(names[i + 1], 0) if i + 1 < len(names) else Y['pa_tend']) for i, n in enumerate(names)}
which = lambda a: next(n for n in names if start[n] <= a < end[n])
cons = {n: [] for n in names}
for a, t in pc.branches:
    n = which(a); assert start[n] <= t < end[n], f'a branch from block {n} to another: &{a:04X}'
    cons[n].append((a + 2 - start[n], t - start[n]))
at = start[names[0]] - pads.get(names[0], 0); new = {}
for n in names:
    p = 0
    while any(((at + p + a) >> 8) != ((at + p + b) >> 8) for a, b in cons[n]): p += 1
    new[n] = p; at += p + end[n] - start[n]
open(f'{here}/papads.6502', 'w').write('\\ spr/papads.6502: written by spr/paplace.py: the pads before AUX\'s timed blocks (spr/pa.6502)\n' + ''.join(f'PAD_{n} = {new[n]}\n' for n in names))
print(f'paplace: pads {new}; the timed code ends at &{at:04X}' + ('' if new == {n: pads.get(n, 0) for n in names} else ': hot/build.sh again'))
