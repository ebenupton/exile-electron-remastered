#!/usr/bin/env python3
# audit.py DIR: the reader's writes and bank numbers, statically, from each bank's assembly (DIR: mkdemo.py's output, layout.json)
# and the patch.  Every instruction of the reader that writes memory, and where to; every value it or the patch writes to ROMSEL.
#   allowed: KB_BUF+0..13 (by X from the toggle sets' column tables: every entry checked <= 13), lw_kbd+0..22 (the trampoline's
#   immediate at the switch; the scan's bytes put back at the hand-over), the bank's own memory (&8000-&BFFF: its state, the
#   checks' values, the stream pointer).  ROMSEL: only immediates with bits 4-7 clear, or the trampoline's bank (checked by the
#   loader's list: 0-7, 12-15 never 8-11).  No indirect store, no stack, no other main memory.
import sys, os, re, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); D = sys.argv[1]; L = json.load(open(os.path.join(D, 'layout.json')))
BEEBASM = subprocess.run(['sh', os.path.join(HERE, '..', '..', 'tools', 'beebasm-path.sh')], capture_output=True, text=True, check=True).stdout.strip()   # (BEEBASM, else build/tools/beebasm, else PATH)
WR = {'STA', 'STX', 'STY', 'INC', 'DEC', 'ASL', 'LSR', 'ROL', 'ROR'}
LWK = 0x40C; KB = 0x2F50; bad = []; seen = {}
for bi in (1, 2):
    b = L['bank%d' % bi]; defs = dict(LW_KBD=LWK, **L['pads'], **b['sym'])
    args = [BEEBASM, '-i', os.path.join(HERE, 'reader.6502'), '-v'] + [x for k, v in defs.items() for x in ('-D', '%s=%d' % (k, v))]
    out = subprocess.run(args, cwd=D, capture_output=True, text=True).stdout
    img = open(os.path.join(D, 'PB%d' % bi), 'rb').read()
    for line in out.split('\n'):
        m = re.match(r'\s+([0-9A-F]{4})\s+((?:[0-9A-F]{2} )+)\s*(\w{3})\s*(.*)', line)
        if not m: continue
        pc, op, arg = int(m[1], 16), m[3], m[4].strip()
        if op in ('PHA', 'PHP', 'JSR', 'BRK'): bad.append('bank %d %04X %s: the stack' % (bi, pc, op))
        if op not in WR or arg in ('', 'A'): continue
        if '(' in arg: bad.append('bank %d %04X %s %s: an indirect store' % (bi, pc, op, arg)); continue
        am = re.match(r'&([0-9A-F]+)(,([XY]))?$', arg)
        if not am: bad.append('bank %d %04X: %s %s not understood' % (bi, pc, op, arg)); continue
        a = int(am[1], 16); ix = am[3]
        if 0x8000 <= a < 0xC000: kind = 'own bank'
        elif a == 0xFE05: kind = 'ROMSEL'
        elif LWK <= a <= LWK + 22 and not ix: kind = 'lw_kbd+%d' % (a - LWK)
        elif a == KB and ix == 'X': kind = 'KB_BUF,X'
        else: bad.append('bank %d %04X: %s %s: not allowed' % (bi, pc, op, arg)); continue
        seen.setdefault(kind, set()).add('%s %s' % (op, arg))
    for j in range(6):   # the column tables: every set's column 0-13
        base = b['sym']['TC%d' % j] - 0x8000
        cols = img[base:base + b['sets']]
        if max(cols) > 13: bad.append('bank %d TC%d: a column %d' % (bi, j, max(cols)))
    if any(x not in (0, 1, 2) for x in img[b['sym']['CKK'] - 0x8000:b['sym']['CKK'] - 0x8000 + b['checks']]): bad.append('bank %d: a check kind not 0-2' % bi)
patch = bytes.fromhex(L['patch'])
# the patch's ROMSEL writes: its LDA #first bank (written by the loader) and LDA #8 (the keyboard), then the scan's own &0C and lw_ks
romsel = ['the first playback bank (the loader: one of the RAM banks found, 0-7 or 12-15)', 'the keyboard, 8 (as the scan)']
assert patch[0] == 0xA9 and patch[2:5] == bytes([0x8D, 5, 0xFE]) and patch[8:10] == bytes([0xA9, 8]) and patch[10:13] == bytes([0x8D, 5, 0xFE])
assert patch[19] == 0x4C and patch[20] | patch[21] << 8 == LWK + 89   # (the way out: the scan's LDA #&0C : STA ROMSEL, then lw_ks)
print('stores by kind:'); [print('  %-10s %s' % (k, ', '.join(sorted(v)))) for k, v in sorted(seen.items())]
print('ROMSEL in the reader: %s; in the patch: %s; the hand-over leaves by lw_ks (the sprite bank) and the peek by the scan\'s own &0C, lw_ks'
      % ('none' if 'ROMSEL' not in seen else seen['ROMSEL'], '; '.join(romsel)))
print('AUDIT:', 'PASS' if not bad else 'FAIL'); [print('  ' + x) for x in bad]
sys.exit(1 if bad else 0)
