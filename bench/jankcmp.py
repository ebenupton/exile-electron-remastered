#!/usr/bin/env python3
"""jankcmp.py KIND NAME...: bench/jank.py's figures side by side: KIND mo (scripted scenes) or jk (recorded): gone back a second by kind of motion, his jumps, the window's evenness, the fields a loop"""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import jank as K, even as E
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/'; kd, N = sys.argv[1], sys.argv[2:]; R = {}
for n in N:
    O, c, sq, ap, ev, beh = K.stats(B + f'{kd}-{n}'); r = {}
    for z in range(8):
        for ax in (0, 1):
            if c[z] < 100 or (ax == 0 and z in (2, 3)) or (ax == 1 and z in (0, 1)): continue
            r[f'{K.K[z]} {"across" if ax == 0 else "down"}'] = (O[ax]['now'][1][z] / c[z] * 50, O[ax]['now'][0][z] / c[z] * 50, (sq[z][ax] / c[z]) ** .5)
    m = sum(c.values()); T = lambda ax, w: sum(v for z, v in O[ax]['now'][w].items() if z >= 0)      # (only the fields of the eight kinds, as they alone are divided by: with the unclassified ones (-1) in the sum too, the totals first given on 25 Dec were a third too high: 9.6 across for 7.0)
    for ax, w in ((0, 'ALL across'), (1, 'ALL down')): r[w] = (T(ax, 1) / m * 50, T(ax, 0) / m * 50, (sum(v[ax] for z, v in sq.items() if z >= 0) / m) ** .5)
    e = {f"{ax} {cl[0]}-{cl[1]}": E.summ(F) for (ax, cl), F in ev.items()}; f = np.concatenate([x[3:][x[3:] <= 60] for x in (np.fromfile(f'{B}{kd}-{n}/{l}/fields.bin', '<u2').astype(int) for l in os.listdir(f'{B}{kd}-{n}') if os.path.exists(f'{B}{kd}-{n}/{l}/fields.bin'))]); s = np.sort(f)[::-1]
    R[n] = (r, e, (f.mean(), s[:len(s) // 100].mean(), s[0], 100 * beh['still'] / max(1, beh['n'])), {ax: (100 * ap[ax][0] / max(1, sum(ap[ax].values()))) for ax in (0, 1)})
w = max(len(n) for n in N) + 20; print('gone back a second (reversals; jumps rms)'.ljust(24)); print(''.ljust(20) + ''.join(n.rjust(24) for n in N))
for k in R[N[0]][0]: print(k.ljust(20) + ''.join((f'{q[0]:.1f} ({q[1]:.1f}; {q[2]:.2f})' if (q := R[n][0].get(k)) else '-').rjust(24) for n in N))
print('window: dev5 / stop / burst')
for k in sorted(R[N[0]][1]): print(k.ljust(20) + ''.join((f"{q['dev5']:.3f} / {q['stop']:.1f} / {q['burst']:.1f}" if (q := R[n][1].get(k)) else '-').rjust(24) for n in N))
print('still while behind %'.ljust(20) + ''.join(f'{R[n][2][3]:.1f}'.rjust(24) for n in N)); print('step with his plot %'.ljust(20) + ''.join(f'{R[n][3][0]:.0f} across {R[n][3][1]:.0f} down'.rjust(24) for n in N)); print('fields a loop'.ljust(20) + ''.join(f'{R[n][2][0]:.3f}, 1% {R[n][2][1]:.2f}, {R[n][2][2]}'.rjust(24) for n in N))
