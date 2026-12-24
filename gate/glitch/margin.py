#!/usr/bin/env python3
"""margin.py SETDIR...: where the display registers' writes fall at the field's end (elkx-g's glog), in ticks of 1/16 us from the last line's start: least, median, 99.9%, most; and every field whose start was not the one written, with the displacement"""
import sys, os, collections, numpy as np
def rows(d):
    for l in sorted(os.listdir(d)):
        f = f'{d}/{l}/g.txt'
        if os.path.exists(f): r = np.array([v for v in (list(map(int, x.split())) for x in open(f)) if len(v) == 18][12:]); yield l, r
def shift(got, want):      # the picture's displacement, from the start's difference: (characters left, lines down)
    d = (got - want + 0x2800) % 0x5000 - 0x2800; r = round(d / 576); return (d - 576 * r) // 8, -8 * r
if __name__ == '__main__':
    for d in sys.argv[1:]:
        A = collections.defaultdict(list); odd = []
        for l, r in rows(d):
            for i in range(1, len(r)):
                p, q = r[i - 1], r[i]
                if p[4] < 0 or p[7] < 0 or q[15] == 0xffff: continue
                for k, c in (('FE02', 2), ('FE03', 5), ('FE07', 8)): A[k].append((p[c] - 311) * 1024 + p[c + 1])
                A['irq'].append((p[13] - 255) * 1024 + p[14]); want = (p[7] & 63) << 9 | (p[4] & 0xE0) << 1
                if q[15] != want: odd.append((l, int(q[0]), hex(want), hex(q[15]), shift(q[15], want), (int(p[2]), int(p[3]), int(p[5]), int(p[6]))))
        print(os.path.basename(d), len(A['irq']), 'fields;', len(odd), 'with another start than written', odd[:4])
        for k in ('irq', 'FE02', 'FE03', 'FE07'): v = np.array(A[k]); print(f'   {k}: least {v.min()}, median {int(np.median(v))}, 99.9% {int(np.percentile(v, 99.9))}, most {v.max()}; most at', [int(x) for x in np.sort(v)[-5:]])
