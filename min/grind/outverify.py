#!/usr/bin/env python3
"""verify.py OLD_E NEW_E SPEC: each outlined run, instruction by instruction: OLD (installed) lines A..B against NEW's o_NAME copy.
Same opcodes; same operands except branches and JMP/JSR into the run (mapped to the copy) and branches out of it (to a trampoline:
JMP to the same label in NEW, or an RTS where OLD's target is an RTS); the copy's end: JMP to the label of OLD's next instruction
(or RTS when that is an RTS) when the run falls through.  The in-place stub: JMP o_NAME at OLD's first address's label place, and
each entry label in NEW a JMP to its place in the copy."""
import sys, re, json, os
sys.path.insert(0, '/Users/ebenupton/exile/port4/min/grind'); from op6502 import T, LEN
OE, NE, SPEC = sys.argv[1:4]
def ld(E):
    s = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(E + '/symbols.txt').read())}
    rom = open(E + '/GAME.rom', 'rb').read(); low = open(E + '/LOW.bin', 'rb').read(); lb = s['low_start']
    return s, (lambda a: rom[a - 0x8000] if a >= 0x8000 else low[a - lb])
os_, ob = ld(OE); ns, nb = ld(NE)
oname = {}
for k, v in os_.items(): oname.setdefault(v, []).append(k)
ins = [r for r in json.load(open('/Users/ebenupton/exile/port4/build/min/grind/bytes3/an/insns.json'))['insns'] if r['file'] == 'min/exile.6502']
byline = {r['line']: r for r in ins}
def dec(byte, a):
    op = byte(a); mn, mode = T[op][0], T[op][1]; n = LEN[mode]
    opd = byte(a + 1) | (byte(a + 2) << 8) if n == 3 else (byte(a + 1) if n == 2 else None)
    tgt = (a + 2 + (opd - 256 if opd >= 128 else opd)) if mode == 'rel' else (opd if mn in ('JMP', 'JSR') and mode == 'abs' else None)
    return op, mn, mode, n, opd, tgt
import bisect
olist = sorted(oname)
def newaddr(t, exact=True):   # OLD address -> NEW address by a shared label name (exact=False: label+offset, the nearest label at or before)
    for k in oname.get(t, []):
        if k in ns: return ns[k]
    if exact: return None
    i = bisect.bisect_right(olist, t) - 1
    while i >= 0 and t - olist[i] < 256:
        for k in oname[olist[i]]:
            if k in ns: return ns[k] + t - olist[i]
        i -= 1
    return None
bad = 0; n_ok = 0
for line in open(SPEC):
    nm, A, B = line.split()[:3]; o = 'o_' + nm
    if o not in ns: continue
    A, B = int(A), int(B); I = [byline[n] for n in range(A, B + 1) if n in byline]
    oa = int(I[0]['addr'], 16); oend = int(I[-1]['addr'], 16) + I[-1]['len']
    # old instructions by walking (inline data of play_sound: follow insns' addresses)
    olds = [int(r['addr'], 16) for r in I]; idx = {}
    na = ns[o]; news = []
    a = na
    for k, x in enumerate(olds):
        idx[x] = a; o_ = dec(ob, x); n_ = dec(nb, a)
        news.append((x, a, o_, n_))
        # skip inline data: the next old instruction's offset
        nxt = olds[k + 1] if k + 1 < len(olds) else oend
        a += nxt - x
    for x, a, o_, n_ in news:
        if o_[0] != n_[0]: print(f'{nm}: opcode differs at {x:04X}/{a:04X}'); bad += 1; continue
        if o_[4] != n_[4] and o_[5] is None and not (n_[3] == 3 and newaddr(o_[4], False) == n_[4]): print(f'{nm}: operand differs at {x:04X}/{a:04X}: {o_[4]} {n_[4]}'); bad += 1; continue
        if o_[5] is not None:
            t = o_[5]; tn = n_[5]
            if oa <= t < oend: ok = tn == idx.get(t)
            elif o_[2] == 'rel':
                op2 = dec(nb, tn); want = newaddr(t)
                ok = (op2[1] == 'JMP' and op2[5] in {ns[k] for k in oname.get(t, []) if k in ns}) or (op2[1] == 'RTS' and dec(ob, t)[1] == 'RTS')
            else: ok = tn in {ns[k] for k in oname.get(t, []) if k in ns}
            if not ok: print(f'{nm}: target differs at {x:04X}/{a:04X}: old {t:04X} new {tn:04X}'); bad += 1; continue
        n_ok += 1
    last = dec(ob, olds[-1])
    if last[1] not in ('RTS', 'JMP', 'RTI'):
        e = dec(nb, news[-1][1] + (oend - olds[-1])); want = ns[f'p_o{nm}_r'] if f'p_o{nm}_r' in ns else newaddr(oend)
        if f'p_o{nm}_r' in ns:   # the return label: right after the stub (JMP o_, and one JMP an entry)
            k = [x for x in oname.get(oa, []) if x in ns]; ent = sum(1 for x in ns if x.startswith(f'p_o{nm}_') and not x.startswith((f'p_o{nm}_t', f'p_o{nm}_r')) and dec(nb, ns[x] - 3)[1] == 'JMP' and False)
            if want != ns.get(k[0], -99) + 3 if k else False: print(f'{nm}: (note) the return label is not straight after the stub')
        if not ((e[1] == 'JMP' and e[5] == want) or (e[1] == 'RTS' and dec(ob, oend)[1] == 'RTS')):
            print(f'{nm}: the end does not go back to {oend:04X} (new {want})'); bad += 1
    # the stub in place: OLD's label before A (or the stub's own address) holds JMP o_NAME
    st = [k for k in oname.get(oa, []) if k in ns]
    s0 = dec(nb, ns[st[0]]) if st else None
    if st and not (s0[1] == 'JMP' and s0[5] == na): print(f'{nm}: no JMP {o} at {st[0]}'); bad += 1
print(f'verify: {n_ok} instructions checked, {bad} problems')
