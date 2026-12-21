#!/usr/bin/env python3
"""reach.py: which sprite- and palette-writing sites of the game each object type's handler can reach.
A conservative control-flow walk of src/exile.6502: every branch both ways, every JSR entered and returned
from, both arms of every IF.  Prints, per site, the object types whose handlers reach it."""
import re, sys, collections
SRC = sys.argv[1] if len(sys.argv) > 1 else 'src/exile.6502'
L = open(SRC).read().split('\n')
code = lambda l: re.sub(r'[;\\].*', '', l)
labels = {}; ins = {}
for i, l in enumerate(L):
    m = re.match(r'^\.(\w+)', l)
    if m: labels[m.group(1)] = i
    m = re.match(r'^\s*([A-Z]{3})\b\s*(.*)$', code(l)) if not l.startswith('.') else None
    if m and m.group(1) not in ('EQU', 'ORG', 'FOR', 'INC'[:0]): ins[i] = (m.group(1), m.group(2).strip())
order = sorted(ins)
nxt = {a: b for a, b in zip(order, order[1:])}
def first_ins(line):
    j = line
    while j not in ins:
        j += 1
        if j >= len(L): return None
    return j
BR = {'BCC', 'BCS', 'BEQ', 'BNE', 'BPL', 'BMI', 'BVC', 'BVS'}
def succ(i):
    op, arg = ins[i]; out = []
    t = re.match(r'(\w+)', arg)
    tgt = first_ins(labels[t.group(1)]) if t and t.group(1) in labels else None
    if op in BR: out += [tgt, nxt.get(i)]
    elif op == 'JMP': out += [tgt] if not arg.startswith('(') else []
    elif op == 'JSR': out += [tgt, nxt.get(i)]
    elif op in ('RTS', 'RTI', 'BRK'): pass
    else: out.append(nxt.get(i))
    return [o for o in out if o is not None]
def reach(start):
    seen = set(); st = [start]
    while st:
        i = st.pop()
        if i in seen: continue
        seen.add(i); st += succ(i)
    return seen
# the handler table: background handlers, then the object types
a = labels['object_handler_table']; ents = []
for l in L[a + 1:]:
    m = re.search(r'equb\s+LO\((\w+)\)', l)
    if m: ents.append(m.group(1))
    elif l.startswith('.'): break
NB = len(ents) - 101
handlers = {t: ents[NB + t] for t in range(101)}
if __name__ == '__main__':
    print(len(ents), 'handler entries;', NB, 'background;', 'type 0:', handlers[0], 'type &64:', handlers[100])
    sites = [int(x) for x in sys.argv[2:]]
    R = {t: reach(first_ins(labels[h])) for t, h in handlers.items()}
    for s in sites:
        i = s - 1
        ts = [t for t in range(101) if i in R[t]]
        print(f'line {s}: {L[i].strip()[:50]:50s} types', ' '.join(f'{t:02X}' for t in ts) if len(ts) < 101 else 'ALL', f'({len(ts)})')
