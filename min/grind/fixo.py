#!/usr/bin/env python3
"""fixo.py OLD_E NEW_E SPEC OLDPROF REMAPPED OUT: in a remapped profile, the outlined copies (o_NAME) take the counts and times of the
OLD build's run (OLDPROF, a profile of OLD_E), instruction by instruction; the stub JMP and the trampolines/back JMPs those of the
run's first / last instruction, with the time of a JMP (3 cycles a run at the bank's rate, 6 in main memory, x8 units)."""
import sys, re, json, numpy as np
sys.path.insert(0, '/Users/ebenupton/exile/port4/min/grind'); from op6502 import T, LEN
OE, NE, SPEC, OP, RP, OUT = sys.argv[1:7]
def syms(E): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(E + '/symbols.txt').read())}
ns = syms(NE)
rom = open(NE + '/GAME.rom', 'rb').read(); low = open(NE + '/LOW.bin', 'rb').read(); lb = ns['low_start']
nb = lambda a: rom[a - 0x8000] if a >= 0x8000 else low[a - lb]
ins = [r for r in json.load(open('/Users/ebenupton/exile/port4/build/min/grind/bytes3/an/insns.json'))['insns'] if r['file'] == 'min/exile.6502']
byline = {r['line']: r for r in ins}
O = np.fromfile(OP, dtype=np.uint64).reshape(16, 65536, 2); P = np.fromfile(RP, dtype=np.uint64).reshape(16, 65536, 2).copy()
def slot(a): return 4 if a >= 0x8000 else None
def get(A, a): return A[4, a].copy() if a >= 0x8000 else A[:, a].sum(0)
def put(a, v, jmp=False):
    v = v.copy()
    if jmp: v[0] = v[1] * (3 if a >= 0x8000 else 6) * 8
    if a >= 0x8000: P[4, a] = v
    else: P[:, a] = 0; P[0, a] = v
n = 0
for line in open(SPEC):
    nm, A, B = line.split()[:3]; o = 'o_' + nm
    if o not in ns: continue
    I = [byline[k] for k in range(int(A), int(B) + 1) if k in byline]
    olds = [int(r['addr'], 16) for r in I]; oend = olds[-1] + I[-1]['len']; a = ns[o]
    for k, x in enumerate(olds):
        v = get(O, x)
        if (x >= 0x8000) != (a >= 0x8000):   # the time at the other place: scale the measured time by the bus rate (x2 / x0.5)
            v = v.copy(); v[0] = int(v[0] * (2 if a < 0x8000 else 0.5))
        put(a, v); n += 1
        a += (olds[k + 1] if k + 1 < len(olds) else oend) - x
    endv = get(O, olds[-1])
    # everything after the copy up to the block's ENDIF: the back JMP and the trampolines (JMP/RTS)
    nxt = min([v for k, v in ns.items() if v > a and re.match(r'^o_', k)] + [a + 64])
    while a < nxt:
        op = nb(a)
        if op not in T or T[op][0] not in ('JMP', 'RTS'): break
        put(a, endv * 0 if True else endv, jmp=True); a += LEN[T[op][1]]
    # the stub: JMP o_ at the old run's place
    for k, v in ns.items():
        if (0x8000 <= v < 0xBFF0 or ns["cold_start"] <= v < ns["cold_x_end"]) and nb(v) == 0x4C and nb(v + 1) | nb(v + 2) << 8 == ns[o]: put(v, get(O, olds[0]), jmp=True)
np.ascontiguousarray(P).tofile(OUT); print(f'fixo: {n} instructions of the outlined copies carried')
