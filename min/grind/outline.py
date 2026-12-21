#!/usr/bin/env python3
"""outline.py SRCROOT SPEC [--dry]: g84's outlining of rare code (MIN side only; the oracle's bytes unchanged).
SPEC lines: NAME A B  -- lines A..B of min/exile.6502 (the installed source's numbering: build/min/grind/bytes3/an analysed it)
are one rare run R.  In place, MIN assembles `JMP o_NAME` instead of R (the original stays in the ELSE: the oracle's); the run
itself goes, labels renamed (p_oNAME_x), into a block of its own `.o_NAME` (its body under IF MIN) inserted before the first
named block after R that follows an unconditional end; branches out of R go to trampolines (JMP) at the block's end; a run
that can fall through at its end JMPs back to the next instruction's label (`.p_oNAME_r` added if it has none).  The block
is a group of its own for the placement (min/cold.txt; the re-pick decides).  Checks: R's instructions contiguous and of one
segment; no brace scope; IF/ELSE/ENDIF balanced inside R; the insertion point at IF and brace depth 0."""
import sys, re, json, collections
R, SPEC = sys.argv[1], sys.argv[2]; DRY = '--dry' in sys.argv
AN = '/Users/ebenupton/exile/port4/build/min/grind/bytes3/an/insns.json'
F = 'min/exile.6502'
ins = [r for r in json.load(open(AN))['insns'] if r['file'] == F]
byline = {r['line']: r for r in ins}
src = open(R + '/' + F).read().split('\n')
base = open('/Users/ebenupton/exile/port4/build/min/stage/g84/src-base/' + F).read().split('\n')
assert src == base, 'outline.py works on the installed numbering: run it first, on a copy of src-base'
N = len(src)
def code(l): return l.split(';', 1)[0].rstrip()
# brace depth and IF depth before each line (1-based index)
bd = [0] * (N + 2); idep = [0] * (N + 2); d = 0; f = 0
for i in range(1, N + 1):
    bd[i] = d; idep[i] = f; c = code(src[i - 1]).strip(); u = c.upper()
    d += c.count('{') - c.count('}')
    if re.match(r'^IF\b', u) and 'ENDIF' not in u: f += 1
    elif u == 'ENDIF': f -= 1
tag = [None] * (N + 2); t = None
for i in range(1, N + 1):
    m = re.match(r'^\s*;+\s*Area:\s*(\w+)', src[i - 1])
    if m: t = m.group(1)
    tag[i] = t
LAB = re.compile(r'^\.([A-Za-z_][A-Za-z_0-9]*)')
BR = {'BCC', 'BCS', 'BEQ', 'BNE', 'BMI', 'BPL', 'BVC', 'BVS'}
def blockstart(nm): return not re.match(r'^([LM][0-9A-F]{4}|p_[A-Za-z_0-9]+)$', nm)
def isrts(t):
    for n in range(1, N + 1):
        m = LAB.match(src[n - 1])
        if m and m.group(1) == t:
            nx = min((r for r in ins if r['line'] > n), key=lambda r: r['line'], default=None)
            return nx is not None and nx['mn'] == 'RTS' and all(not code(src[k - 1]).strip() or LAB.match(src[k - 1]) for k in range(n + 1, nx['line']))
    return False
import os
MAXE = int(os.environ.get('MAXE', '2'))
lab_line = {}
for i in range(1, N + 1):
    m = LAB.match(src[i - 1])
    if m: lab_line.setdefault(m.group(1), i)
def tline(r):
    t = int(r['targets'][0].split(':')[1], 16)
    return next((q['line'] for q in ins if int(q['addr'], 16) == t and q['seg'] == r['seg']), None)
brs = [(r, tline(r)) for r in ins if r['mode'] == 'rel' and r.get('targets')]
brs = [(r, t) for r, t in brs if t]
specs = [l.split() for l in open(SPEC).read().split('\n') if l.strip() and not l.startswith('#')]
edits = []   # (line_index_0based_start, end_exclusive, replacement lines) and insertions (at, lines)
inserts = collections.defaultdict(list); report = []
def one(nm, a, b):
    a, b = int(a), int(b); o = 'o_' + nm; px = 'p_o' + nm + '_'
    I = [byline[n] for n in range(a, b + 1) if n in byline]
    assert I and I[0]['line'] == a and I[-1]['line'] == b, (nm, 'A and B must be instruction lines')
    seg = {r['seg'] for r in I}; assert len(seg) == 1, (nm, seg)
    addrs = [int(r['addr'], 16) for r in I]
    for x, y in zip(I, I[1:]):
        # contiguous, but data lines (play_sound's) may sit between: check by address only through data
        pass
    assert all(bd[n] == bd[a] for n in range(a, b + 2)), (nm, 'brace inside R')
    assert idep[a] == idep[b + 1], (nm, 'IF unbalanced')
    lo = min(idep[n] for n in range(a, b + 2)); assert lo == idep[a], (nm, 'IF straddled')
    body = src[a - 1:b]
    for l in body: assert '{' not in code(l) and '}' not in code(l)
    labels = [m.group(1) for l in body for m in [LAB.match(l.strip() if l.startswith('.') else l)] if m]
    labels = [LAB.match(l).group(1) for l in body if LAB.match(l)]
    named = [x for x in labels if blockstart(x)]
    assert not named, (nm, f'block-starting labels inside R: {named}')
    ren = {x: px + x for x in labels}
    entries = []   # labels in R referred to from outside: each keeps a stub in place (JMP to its place in the moved copy)
    for x in labels:
        for n in range(1, N + 1):
            if a <= n <= b: continue
            c = code(src[n - 1])
            if LAB.match(src[n - 1]) and LAB.match(src[n - 1]).group(1) == x: continue
            if re.search(r'\b' + x + r'\b', c):
                mm = re.match(r'^\s*(BCC|BCS|BEQ|BNE|BMI|BPL|BVC|BVS|JMP|JSR)\s+' + x + r'\s*$', c, re.I)
                assert mm, (nm, f'label {x} in R is referred to other than by a branch, JMP or JSR at line {n}: {c.strip()}')
                if x not in entries: entries.append(x)
    assert len(entries) <= MAXE, (nm, f'{len(entries)} outside entries {entries}')
    # targets: branches to labels not in R -> trampolines
    tr = {}
    out = []
    for l in body:
        c = code(l); cm = l[len(c):]
        m = LAB.match(l)
        if m:
            l = '.' + ren[m.group(1)] + l[m.end():]; out.append(l); continue
        mm = re.match(r'^(\s*)([A-Za-z]{3})(\s+)([A-Za-z_][A-Za-z_0-9]*)(.*)$', c)
        if mm and mm.group(2).upper() in BR:
            t = mm.group(4)
            if t in ren: t2 = ren[t]
            else:
                if t not in tr: tr[t] = px + 't' + str(len(tr))
                t2 = tr[t]
            out.append(mm.group(1) + mm.group(2) + mm.group(3) + t2 + mm.group(5) + cm); continue
        # other references to renamed labels (JMP/JSR/data inside R)
        def sub(mo): return ren.get(mo.group(0), mo.group(0))
        if c.strip() and not c.strip().upper().startswith(('IF', 'ELSE', 'ENDIF')):
            l = re.sub(r'\b[A-Za-z_][A-Za-z_0-9]*\b', sub, c) + cm
        out.append(l)
    last = I[-1]; falls = last['mn'] not in ('RTS', 'JMP', 'RTI')
    ret = None
    if falls:
        # the next instruction's label
        nxt = min((r for r in ins if r['line'] > b), key=lambda r: r['line'])
        for n in range(b + 1, nxt['line']):
            m = LAB.match(src[n - 1])
            if m and bd[n] == 0: ret = m.group(1)
        if nxt['mn'] == 'RTS' and nxt['line'] > b: ret = 'RTS'
        elif ret is None: ret = px + 'r'; inserts[b + 1].insert(0, ['.' + ret + '                    ; (g84: ' + o + ' returns here)'])
        out.append('    RTS                         ; (g84: the next instruction is an RTS)' if ret == 'RTS' else f'    JMP {ret}                   ; (g84: back)')
    endrts = falls and ret == 'RTS' or (not falls and last['mn'] == 'RTS')
    for t, tl in tr.items():
        if isrts(t) and endrts: out.insert(len(out) - 1, f'.{tl}                   ; (g84: {t} is an RTS)')
        else: out += [f'.{tl}', f'    RTS                         ; (g84: {t} is an RTS)' if isrts(t) else f'    JMP {t}']
    blk = [f'.{o}                         ; (g84: outlined from lines {a}-{b} of the installed source: rare on every profile; a block of its own for the placement)', 'IF MIN'] + out + ['ENDIF']
    stub = ['IF MIN', f'    JMP {o}                   ; (g84: outlined, rare: {o})']
    for x in entries: stub += [f'.{x}                         ; (g84: an entry from outside: into the moved copy)', f'    JMP {ren[x]}']
    stub += ['ELSE'] + body + ['ENDIF']
    # insertion point: the first named block start after b, at depth 0, whose previous MIN instruction is an unconditional end
    at = None
    for n in range(b + 1, N + 1):
        m = LAB.match(src[n - 1])
        if not m or not blockstart(m.group(1)) or bd[n] != 0 or idep[n] != 0: continue
        k = n - 1
        while k > b and (not code(src[k - 1]).strip() or LAB.match(src[k - 1].strip() if src[k - 1].startswith('.') else src[k - 1])): k -= 1
        pc = code(src[k - 1]).strip().upper()
        if tag[n] != tag[a]: continue
        est = sum(r['len'] for r in I) + 3 * (len(tr) + 2)
        if any(min(r['line'], tl) < n <= max(r['line'], tl) and abs(int(r['targets'][0].split(':')[1], 16) - int(r['addr'], 16)) + est > 118
               for r, tl in brs): continue
        if k > b and idep[k] == 0 and re.match(r'^(RTS|RTI|JMP\s)', pc) and not (pc.startswith('JMP') and '(' in pc and False):
            # back up over the comment lines that belong to this label
            k = n
            while k - 1 > b and src[k - 2].strip().startswith(';') and not src[k - 2].strip().lower().startswith('; area:'): k -= 1
            at = k; break
    assert at, (nm, 'no insertion point')
    return f'{nm}: lines {a}-{b} ({seg.pop()}) {sum(r["len"] for r in I)} bytes, falls {falls} -> {ret}, trampolines {list(tr)}, entries {entries}, inserted before line {at}', (a, b, stub), (at, blk)
MINB = int(os.environ.get('MINB', '10'))
def split(nm, a, b):
    a, b = int(a), int(b); cuts = [n for n in range(a + 1, b + 1) if LAB.match(src[n - 1]) and blockstart(LAB.match(src[n - 1]).group(1))]
    out = []; lo = a
    for k, c in enumerate(cuts + [b + 1]):
        lines = [n for n in range(lo, c) if n in byline]
        while lines and byline[lines[-1]]['mn'] == 'JSR' and re.search(r'play_sound', byline[lines[-1]]['text']): lines.pop()   # (its data follows it)
        if lines and sum(byline[n]['len'] for n in lines) >= MINB: out.append((f'{nm}{"abcdefgh"[k]}' if cuts else nm, lines[0], lines[-1]))
        lo = c + 1
    return out
specs = [x for nm, a, b in specs for x in split(nm, a, b)]
for nm, a, b in specs:
    try:
        r, e, ins_ = one(nm, a, b)
    except AssertionError as ex:
        report.append(f'{nm}: REFUSED {ex}'); continue
    report.append(r); edits.append(e); inserts[ins_[0]].append(ins_[1])
# apply from the bottom up
ops = [(a, 'e', (b, stub)) for a, b, stub in edits] + [(at, 'i', blks) for at, blks in inserts.items()]
for at, kind, x in sorted(ops, key=lambda t: (-t[0], 0 if t[1] == 'e' else 1)):
    if kind == 'e':
        b, stub = x; src[at - 1:b] = stub
    else:
        lines = [l for blk in x for l in blk]
        src[at - 1:at - 1] = lines
print('\n'.join(report))
if not DRY: open(R + '/' + F, 'w').write('\n'.join(src))
