#!/usr/bin/env python3
"""srcmap.py: the generated per-bank sources (build/exile-{low,hot,cold,common,stubs}.6502, by way of
build/exile-inl.6502) mapped back to src/exile.6502, line for line, by text from the nearest label.
map_all(port) -> {(genfile, line): srcline}; a line not found is absent.  (The cold copy's NAME_C and
xh_NAME are normalised away; an inlined routine's JMP p_NAME_end is its RTS.)"""
import re, os
GEN = ('build/exile-low.6502', 'build/exile-hot.6502', 'build/exile-cold.6502', 'build/exile-common.6502')
def norm(t):
    t = t.split(';', 1)[0]
    t = re.sub(r'\\.*$', '', t)
    t = re.sub(r'\b(\w+)_C\b', r'\1', t)
    t = re.sub(r'\bxh_(\w+)', r'\1', t)
    return ' '.join(t.split()).lower()
def map_all(port='/Users/ebenupton/exile/port4'):
    S = open(os.path.join(port, 'src/exile.6502'), encoding='latin-1').read().split('\n')
    SN = [norm(t) for t in S]
    lab = {}
    for n, t in enumerate(S):
        m = re.match(r'^\.(\w+)', t)
        if m:
            lab.setdefault(m.group(1), n)
    out = {}
    for g in GEN:
        p = os.path.join(port, g)
        if not os.path.exists(p):
            continue
        L = open(p, encoding='latin-1').read().split('\n')
        cur = None
        for n, t in enumerate(L):
            m = re.match(r'^\.(\w+)', t)
            if m:
                nm = re.sub(r'_C$', '', m.group(1))
                if nm in lab:
                    cur = lab[nm]
            k = norm(t)
            if not k or cur is None:
                continue
            for j in range(cur, min(len(S), cur + 400)):
                if SN[j] == k:
                    out[(g, n + 1)] = j + 1
                    cur = j
                    break
    return out
if __name__ == '__main__':
    import collections
    M = map_all()
    c = collections.Counter(g for g, _ in M)
    for g in GEN:
        L = open('/Users/ebenupton/exile/port4/' + g, encoding='latin-1').read().split('\n')
        code = sum(1 for t in L if norm(t))
        print(g, c[g], 'of', code, 'code lines mapped')
