#!/usr/bin/env python3
"""indexed.py [REACH]: the other half of a dead-scratch byte's static argument: every READ, in any bank's listing, by an indexed instruction whose base is 1 to
REACH (8) bytes below a byte of gate/dead-scratch.txt.  A search for a byte's name does not find these: `this_object_timer,Y` with Y = 1 is
this_object_timer_old, which P53's first form took for write-only (the whole recording's taint run caught it: the teleport shrink,
spr/pl.6502 tpr_loop).  Each line printed needs its index's range known, in docs/audits/dead-scratch.md."""
import re, sys, os
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); N = int(sys.argv[1]) if len(sys.argv) > 1 else 8
A = [int(l.split()[0], 16) for l in open(R + '/gate/dead-scratch.txt') if re.match(r'^[0-9a-f]{2} ', l)]
RD = {0x75, 0x35, 0xD5, 0xB5, 0x15, 0xF5, 0x55, 0x16, 0xD6, 0xF6, 0x56, 0x36, 0x76, 0xB4, 0xB6, 0x79, 0x7D, 0x39, 0x3D, 0xD9, 0xDD, 0xB9, 0xBD, 0x19, 0x1D, 0xF9, 0xFD, 0xBC, 0xBE, 0x1E, 0xDE, 0xFE, 0x5E, 0x3E, 0x7E, 0x59, 0x5D, 0x01, 0x21, 0x41, 0x61, 0x81, 0xA1, 0xC1, 0xE1}
out = set()
for f in ('build/min/e/compile.txt', 'build/sp/compile.txt', 'build/pf/compile.txt', 'build/pf/aux.txt'):
    lab = ''
    for l in open(f'{R}/{f}', encoding='latin-1'):
        m = re.match(r'^\.(\w+)\s*$', l)
        if m: lab = m[1]; continue
        m = re.match(r'^\s{5}([0-9A-F]{4})\s{3}((?:[0-9A-F]{2} )+)\s*([A-Z]{3}\b.*)$', l.rstrip() + ' ')
        if m:
            b = [int(x, 16) for x in m[2].split()]
            if b[0] in RD:
                base = b[1] | (b[2] << 8 if len(b) == 3 else 0)
                for a in A:
                    if 0 < a - base <= N: out.add((a, base, f.split('/')[1], lab, m[3].strip()))
for a, base, f, lab, t in sorted(out): print(f'&{a:02X} = &{base:02X} + {a - base}  {f:4s} {lab:32s} {t}')
print(len(out), 'indexed reads to account for')
