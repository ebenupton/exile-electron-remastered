#!/usr/bin/env python3
"""callprice.py [LOOPS]: from build/elk-pcprof.bin, the Electron's calls by callee (dynamic calls a
loop, call sites, recursion) priced three ways, and its stack pushes and pulls by site.
Electron costs (measured, 2 MHz cycles): JSR 9.6 + RTS 9.7 = 19.3 a call.  Patch-jump return (the
caller stores its return address into the operand of the callee's final JMP, then JMPs):
  full   LDA #lo:STA r+1:LDA #hi:STA r+2:JMP f ... JMP ret   2+4+2+4+3+3 = 18  (A lost)
  page   LDA #lo:STA r+1:JMP f ... JMP ret                   2+4+3+3     = 12  (every return point of
         f's callers in one page, the high byte fixed)"""
import re, ast, struct, sys, collections
B = '/Users/ebenupton/exile/port4/build/'
P = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(B + 'elk-symbols.txt').read()))[0]
raw = open(B + 'elk-pcprof.bin', 'rb').read()
hot = open(B + 'elk-EXH.bin', 'rb').read(); cold = open(B + 'elk-EXC.bin', 'rb').read(); low = open(B + 'elk-EXL.bin', 'rb').read()
CE = P['COMMON_END']; LOOPS = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
def byte(slot, a):
    if a < 0x8000:
        o = a - P['LOW_START']; return low[o] if 0 <= o < len(low) else 0
    if slot == 4 or a < CE:
        o = a - 0x8000; return hot[o] if o < len(hot) else 0
    o = a - CE; return cold[o] if 0 <= o < len(cold) else 0
named = sorted((v, k) for k, v in P.items() if not re.match(r'^(L|M)[0-9A-F]{4}(_C)?$', k) and not k.startswith('p_'))
allsym = sorted((v, k) for k, v in P.items())
def sym(slot, a, table=named, exact=False):
    best = None
    for v, k in table:
        if v > a: break
        if a >= CE and v >= CE and ((slot == 5) != k.endswith('_C')): continue
        if exact and v != a: continue
        best = k
    return best or '?'
def area(slot, a): return 'low' if a < 0x8000 else 'common' if a < CE else 'hot' if slot == 4 else 'cold'
irq_lo, irq_hi = P['elk_start'], P['elk_state']
calls = collections.Counter(); sites = collections.defaultdict(set); graph = collections.defaultdict(set); carea = {}; pages = collections.defaultdict(set)
stack = collections.Counter(); stackr = collections.Counter(); OPS = {0x48: 'PHA', 0x68: 'PLA', 0x08: 'PHP', 0x28: 'PLP'}
for slot in (4, 5):
    for a in range(P['LOW_START'], 0xC000):
        t, n = struct.unpack_from('<QQ', raw, ((slot << 16) | a) * 16)
        if not n or irq_lo <= a < irq_hi: continue
        op = byte(slot, a)
        if op == 0x20:
            tgt = byte(slot, a + 1) | byte(slot, a + 2) << 8
            ts = slot if tgt >= CE else slot
            callee = sym(ts, tgt, allsym, True) if sym(ts, tgt, allsym, True) != '?' else sym(ts, tgt)
            calls[callee] += n; sites[callee].add((slot, a)); graph[sym(slot, a)].add(sym(ts, tgt)); carea[callee] = (area(slot, a), area(ts, tgt)); pages[callee].add((slot, (a + 3) >> 8))
        if op in OPS:
            stack[(sym(slot, a), OPS[op])] += n; stackr[sym(slot, a)] += n
# recursion: a routine that can reach itself
def reaches(f, seen=None, start=None):
    start = start or f; seen = seen if seen is not None else set()
    for g in graph.get(f, ()):
        if g == start: return True
        if g not in seen:
            seen.add(g)
            if reaches(g, seen, start): return True
    return False
tot = sum(calls.values())
print(f'{tot / LOOPS:.0f} calls a loop; JSR+RTS {19.3 * tot / LOOPS:.0f} cycles a loop')
print('\ncallee                                      calls/loop sites pages  JSR/RTS   full(18)  page(12)  note')
sf = sp = 0
for c, n in calls.most_common(45):
    rec = reaches(sym(4, P.get(c, 0)) if c in P else c)
    a = carea[c]; note = ('recursive ' if rec else '') + ('' if a[0] == a[1] or a[1] in ('low', 'common') else f'{a[0]}->{a[1]} ')
    k = n / LOOPS
    if not rec: sf += 1.3 * k; sp += (7.3 if len(pages[c]) == 1 else 1.3) * k
    print(f'{c[:42]:42s} {k:9.1f} {len(sites[c]):5d} {len(pages[c]):5d} {19.3 * k:8.0f} {("-" if rec else f"{-1.3 * k:8.0f}"):>9s} {("-" if rec or len(pages[c]) > 1 else f"{-7.3 * k:8.0f}"):>9s}  {note}')
print(f'\nall non-recursive callees: full patch-jump saves {sum(1.3 * n / LOOPS for c, n in calls.items()):.0f} cycles a loop; with the page form where a callee\'s executed call sites share a page: {sum((7.3 if len(pages[c]) == 1 else 1.3) * n / LOOPS for c, n in calls.items()):.0f}')
print('\nstack pushes and pulls by routine (a loop):')
for r, n in stackr.most_common(22):
    d = ' '.join(f'{o} {stack[(r, o)] / LOOPS:.1f}' for o in ('PHA', 'PLA', 'PHP', 'PLP') if stack[(r, o)])
    print(f'  {r[:40]:40s} {n / LOOPS:7.1f}   {d}')
print(f'  total {sum(stackr.values()) / LOOPS:.0f}')
