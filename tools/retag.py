#!/usr/bin/env python3
"""retag.py SRC NAME=AREA ...  -- set the area of the blocks that define NAME, by
inserting `; Area:` tags before the block and restoring the previous area after it
(uses build/xrefs.json from the last streams run for the block boundaries)."""
import json, sys
src = sys.argv[1]
import os, subprocess, tempfile
# the source's own blocks, as it is now (a stale build/xrefs0.json once put tags on the wrong blocks)
_t = tempfile.mkdtemp()
subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), 'streams.py'), src, _t] +
               ['src/' + g for g in ('glue.6502', 'glue-common.6502', 'deferred.6502', 'kernels.6502', 'elk.6502',
                                     'fused.6502', 'kq.6502', 'kqk.6502')], env=dict(os.environ, KERN='1'),
               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
d = json.load(open(os.path.join(_t, 'xrefs.json')))
B = d['blocks']
L = open(src).read().split('\n')
ins = []                       # (line index, text)
drop = set()                   # stray tags inside a retagged block (the last tag in a block wins)
for arg in sys.argv[2:]:
    name, area = arg.split('=')
    k = next(i for i, b in enumerate(B) if name in b['names'])
    b = B[k]
    at = b['start'] - 1
    while not L[at].lstrip().startswith('.'):     # just before the label: the last tag in a block wins
        at += 1
    ins.append((at, 0, f'; Area: {area}'))
    for j in range(at, b['end']):
        if L[j].startswith('; Area:'):
            drop.add(j)
    if k + 1 < len(B):
        ins.append((B[k + 1]['start'] - 1, 1, f'; Area: {b["area"]}'))
for j in sorted(drop, reverse=True):
    L[j] = None
ins = [(at, pr, text) for at, pr, text in ins]
for at, pr, text in sorted(ins, key=lambda t: (-t[0], t[1])):   # (at one line: the new tag first, so the
    L.insert(at, text)                                            # restore of the block before ends up above it)
open(src, 'w').write('\n'.join(l for l in L if l is not None))
