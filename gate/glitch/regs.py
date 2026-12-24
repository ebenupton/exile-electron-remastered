#!/usr/bin/env python3
"""regs.py SET [FERRANTI SET]: gate/glitch/regs.sh's table: register, value, part of the field, field's length: accesses, least and most h (ticks of 1/16 us; the display's fetches are h 0-639, the sync 768-831)"""
import sys, glob
T = {}; nf = 0
for f in glob.glob(sys.argv[1] + '/*/h.txt'):
    for x in open(f):
        q = x.split()
        if q[0] == 'N': nf += int(q[1]); continue
        if q[0] not in 'WR': continue
        k = (q[0], q[1], q[3], q[2] if q[1] == '7' else '*'); n, a, b = map(int, q[5:]); e = T.setdefault(k, [0, 9999, -1]); e[0] += n; e[1] = min(e[1], a); e[2] = max(e[2], b)
print(nf, 'fields'); Z = ['0', '1-8', '9', '10-18', '19', '20-28', '29', '30-198', '199', '200-254', '255-299', '300-310', '311', '312']
for k, e in sorted(T.items(), key=lambda t: (t[0][0] != 'W', t[0][1], Z.index(t[0][2]), t[0][3])):
    w = 'in the fetches' if e[1] < 640 and e[2] < 640 else 'in the blanking' if e[1] >= 640 else 'BOTH'; print(f'{k[0]} &FE0{k[1].upper()} {k[3]:>3} lines {k[2]:>8}: {e[0]:8d}  h {e[1]:4d}-{e[2]:4d}  {w}')
for d in sys.argv[2:]:
    n = w = l = m = 0
    for f in glob.glob(d + '/*/h.txt'):
        a = open(f).read().split('\n'); n += int(a[0].split()[1]); q = a[1].split(); w += int(q[2]); l += int(q[4]); m = max(m, int(q[6]))
    print(f'Ferranti (mode value 7 wraps to &5800): {n} fields, {w} with lines fetched from &5800 on after &7FFF ({100 * w / max(n, 1):.2f}%), {l} lines, the most in a field {m}')
