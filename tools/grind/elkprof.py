#!/usr/bin/env python3
"""elkprof.py PCPROF LOOPS OUT: elkx's per-(slot, PC) profile (harness/elkloop.mjs PROF=1 PCPROF=file)
-> profile.json in tools/grind's format (one scenario, 'flight', its iterations the game loops).
Keys: M:<pc> main RAM, H:/C:/K: the hot, cold and kernel banks (the common area below COMMON_END is H's,
whichever bank was paged), MOS:<pc> the engine (bank 6).  Cycles are 2 MHz cycles (elkx counts 1/16 us)."""
import sys, json, struct, re, ast, collections
src, loops, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
P = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open('/Users/ebenupton/exile/port4/build/elk-symbols.txt').read()))[0]
CE = P['COMMON_END']
raw = open(src, 'rb').read()
n = len(raw) // 16
pcs = collections.Counter(); execs = collections.Counter(); tot = 0
import array
a = array.array('Q'); a.frombytes(raw)
for idx in range(0, len(a), 2):
    t = a[idx]
    if not t:
        continue
    k = idx // 2; slot, pc = k >> 16, k & 0xFFFF
    cyc = t / 8.0
    tot += cyc
    if pc < 0x8000 or pc >= 0xC000:
        key = f'M:{pc:04X}' if pc < 0x8000 else f'MOS:{pc:04X}'
    elif slot == 6:
        key = f'MOS:{pc:04X}'
    elif pc < CE and slot in (4, 5, 7):
        key = f'H:{pc:04X}'
    else:
        key = {4: 'H', 5: 'C', 7: 'K'}.get(slot, 'MOS') + f':{pc:04X}'
    pcs[key] += cyc; execs[key] += a[idx + 1]
json.dump(dict(disc='elk', scenarios=dict(flight=dict(iterations=loops, cycles_per_iteration=tot / loops,
          pcs={k: round(v, 1) for k, v in pcs.items()}, execs=dict(execs)))), open(out, 'w'))
print(f'{len(pcs)} PCs, {tot / loops:.0f} cycles a loop')
