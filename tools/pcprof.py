#!/usr/bin/env python3
"""pcprof.py [N]: the Electron's game time by addressing mode and by site, from build/elk-pcprof.bin
(PROF=1 PCPROF=build/elk-pcprof.bin node harness/elkloop.mjs LOOPS).  Times are 2 MHz cycles."""
import re, ast, struct, sys, collections
B = '/Users/ebenupton/exile/port4/build/'
P = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(B + 'elk-symbols.txt').read()))[0]
raw = open(B + 'elk-pcprof.bin', 'rb').read()
hot = open(B + 'elk-EXH.bin', 'rb').read(); cold = open(B + 'elk-EXC.bin', 'rb').read(); low = open(B + 'elk-EXL.bin', 'rb').read()
CE = P['COMMON_END']
def byte(slot, a):
    if a < 0x8000:
        o = a - P['LOW_START']; return low[o] if 0 <= o < len(low) else None
    if slot == 4 or a < CE:
        o = a - 0x8000; return hot[o] if o < len(hot) else None
    o = a - CE; return cold[o] if 0 <= o < len(cold) else None
# addressing modes by opcode
M = {}
for op in range(256):
    lo, hi = op & 15, op >> 4
    if lo == 1: m = '(zp),Y' if hi & 1 else '(zp,X)'
    elif lo == 5: m = 'zp,X' if hi & 1 else 'zp'
    elif lo == 6: m = ('zp,Y' if op in (0x96, 0xB6) else 'zp,X') if hi & 1 else 'zp'
    elif lo == 4: m = {0x24: 'zp', 0x84: 'zp', 0xA4: 'zp', 0xC4: 'zp', 0xE4: 'zp', 0x94: 'zp,X', 0xB4: 'zp,X'}.get(op, '?')
    elif lo == 9: m = 'abs,Y' if hi & 1 else 'imm'
    elif lo == 0xD: m = 'abs,X' if hi & 1 else 'abs'
    elif lo == 0xE: m = ('abs,Y' if op == 0xBE else 'abs,X') if hi & 1 else 'abs'
    elif lo == 0xC: m = {0x2C: 'abs', 0x4C: 'jmp', 0x6C: 'jmp', 0x8C: 'abs', 0xAC: 'abs', 0xCC: 'abs', 0xEC: 'abs', 0xBC: 'abs,X'}.get(op, '?')
    elif lo == 0: m = {0x00: 'brk', 0x20: 'jsr', 0x40: 'rti', 0x60: 'rts', 0xA0: 'imm', 0xC0: 'imm', 0xE0: 'imm'}.get(op, 'branch' if hi & 1 else '?')
    elif lo == 2: m = 'imm' if op == 0xA2 else '?'
    elif lo == 8: m = 'stack' if op in (0x08, 0x28, 0x48, 0x68) else 'implied'
    elif lo == 0xA: m = 'implied'
    else: m = '?'
    M[op] = m
syms = sorted((v, k) for k, v in P.items())
def name(slot, a):
    best = '?'
    for v, k in syms:
        if v > a: break
        if a >= CE and v >= CE and ((slot == 5) != (k.endswith('_C') or v >= P.get('f_ptab', 1 << 20))): continue
        if a - v < 0x400 and not re.match(r'^(L[0-9A-F]{4}|M[0-9A-F]{4})(_C)?$', k): best = k
    return best
zpname = collections.defaultdict(list)
for line in open('/Users/ebenupton/exile/port4/src/exile.6502'):
    m = re.match(r'^(\w+)\s*=\s*[&$]([0-9A-Fa-f]{2})\b', line)
    if m: zpname[int(m.group(2), 16)].append(m.group(1))
irq_lo, irq_hi = P['elk_start'], P['elk_state']
tot = 0; bymode = collections.Counter(); cnt = collections.Counter(); ptr = collections.Counter(); ptrn = collections.Counter(); site = collections.Counter(); siten = {}
zpacc = collections.Counter(); zpaccn = collections.Counter(); rout = collections.Counter(); routzy = collections.Counter()
for slot in (4, 5, 11, 12, 8):
    for a in range(0x10000):
        t, n = struct.unpack_from('<QQ', raw, ((slot << 16) | a) * 16)
        if not n: continue
        if a >= 0xC000 or (irq_lo <= a < irq_hi) or (slot not in (4, 5) and a >= 0x8000): continue
        if P['irq_routine'] <= a < P['irq_routine'] + 3: continue
        op = byte(slot, a)
        if op is None: continue
        c = t / 8; tot += c; m = M[op]; bymode[m] += c; cnt[m] += n; r = name(slot, a); rout[r] += c
        if m == '(zp),Y':
            z = byte(slot, a + 1); ptr[z] += c; ptrn[z] += n; site[(slot, a)] = c; siten[(slot, a)] = (n, z, op); routzy[r] += c
        if m in ('zp', 'zp,X', 'zp,Y'):
            z = byte(slot, a + 1); zpacc[z] += c; zpaccn[z] += n
LOOPS = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
print(f'game time: {tot / LOOPS / 1000:.1f}k cycles a loop ({LOOPS} loops)')
print('\nby addressing mode:      share   cycles/loop   executions/loop   cycles each')
for m, c in bymode.most_common():
    print(f'  {m:10s} {100 * c / tot:10.1f}% {c / LOOPS:12.0f} {cnt[m] / LOOPS:14.0f} {c / cnt[m]:12.2f}')
print('\n(zp),Y by pointer:')
for z, c in ptr.most_common(12):
    print(f'  &{z:02X} {"/".join(zpname[z])[:44]:44s} {100 * c / tot:5.1f}%  {c / LOOPS:7.0f} cycles/loop  {ptrn[z] / LOOPS:6.0f} a loop')
print('\n(zp),Y by routine:')
for r, c in routzy.most_common(14):
    print(f'  {r:44s} {100 * c / tot:5.1f}%  {c / LOOPS:7.0f} cycles/loop')
print('\nzero-page direct, by byte (top 24):')
for z, c in zpacc.most_common(24):
    print(f'  &{z:02X} {"/".join(zpname[z])[:44]:44s} {100 * c / tot:5.1f}%  {zpaccn[z] / LOOPS:6.0f} a loop')
print('\nby routine (top 24):')
for r, c in rout.most_common(24):
    print(f'  {r:44s} {100 * c / tot:5.1f}%  {c / LOOPS:7.0f} cycles/loop')
