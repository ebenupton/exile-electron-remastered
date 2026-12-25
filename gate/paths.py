#!/usr/bin/env python3
"""paths.py PRODUCTSET MEASURINGSET...: the instructions that the product runs and no run of the measuring build does (bench/audset.sh, audrec.sh), routine by routine (the two builds' addresses go by label and offset): what the state gates (tn, posab, the oracle) do not see.  And what neither ran"""
import sys, os, bisect, collections, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import memaudit as M
def load(ss):
    T = open(ss[0] + '/tree').read().strip(); im, kn, S = M.image(T); ins, lab = M.listing(T, im); run = np.zeros(1 << 20, bool); n = 0
    for s in ss:
        for l in os.listdir(s):
            if os.path.exists(f'{s}/{l}/pc.npy'): run |= np.unpackbits(np.load(f'{s}/{l}/pc.npy')).astype(bool)[:1 << 20]; n += 1
    out = set(); reg = lambda a: 0 if a < 0x8000 else (a - 0x8000) // 0x4000 + 1
    def nm(a):
        L = lab[reg(a)]; i = bisect.bisect_right(L, (a, '~')) - 1; return (reg(a), L[i][1], a - L[i][0]) if i >= 0 else (reg(a), '?', a)
    for a in ins:
        r = reg(a); pcs = [(sl << 16) | a for sl in range(16)] if r == 0 else [(M.SL[r - 1] << 16) | (0x8000 + (a - 0x8000) % 0x4000)]
        if any(run[p] for p in pcs): out.add(a)
    return ins, out, nm, n, im
P, V = load([sys.argv[1]]), load(sys.argv[2:]); seen = {V[2](a) for a in V[1]}; allv = {V[2](a) for a in V[0]}; R = ('main', 'tile', 'hot', 'game', 'spr')
only = collections.defaultdict(list); never = collections.Counter(); tot = collections.Counter()
for a in sorted(P[0]):
    k = P[2](a); tot[k[0]] += 1
    if a in P[1]:
        if k not in seen: only[k[0], k[1]].append((k[2], k not in allv))
    elif k not in seen: never[k[0], k[1]] += 1
print(f'{P[3]} product runs, {V[3]} of the measuring build; instructions in all {dict((R[k], v) for k, v in tot.items())}')
print(f'run by the product alone: {sum(map(len, only.values()))} in {len(only)} routines (* not in the measuring build at all):'); [print('  ', R[k[0]], k[1], len(v), '*' * any(x[1] for x in v), [x[0] for x in v[:8]]) for k, v in sorted(only.items(), key=lambda q: (q[0][0], -len(q[1])))]
nr = collections.Counter(); [nr.update({k[0]: v}) for k, v in never.items()]; print('run by neither:', dict((R[k], v) for k, v in nr.items())); 
if '-n' in os.environ.get('PATHS', ''): [print('  ', R[k[0]], k[1], v) for k, v in sorted(never.items(), key=lambda q: (q[0][0], -q[1]))]
