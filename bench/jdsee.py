#!/usr/bin/env python3
"""jdsee.py DIR A B: fields A to B of a run (bench/jdblog.py): the window, its step, the man in the world and on the screen (. a reversal's wrong place), the target, the loop; and in the field: L a loop begun, P his publish, D his drawing's end"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import judder as J
from flick import bl
d, a, b = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); r = J.load(d); sh = bl(d + '/sh.bin', 8); w = sh[1].astype(int); w = w[:, 0::2] + 256 * w[:, 1::2]; e = bl(d + '/e.bin', 2); E = e[0].astype(np.int64)[e[1][:, 0] == 0]
for i in range(a, min(b, len(r['T']))):
    t0, t1 = r['T'][i - 1], r['T'][i]; ev = sorted([(t, 'L') for t in r['G'] if t0 < t <= t1] + [(t, 'P') for t in r['PT'] if t0 < t <= t1] + [(t, 'D') for t in E if t0 < t <= t1])
    print(i, 'win', w[i, 0], w[i, 1], 'step', *(w[i, :2] - w[i - 1, :2]), '| tgt-win', *(w[i, 2:] - w[i, :2]), '| man', r['mx'][i], r['my'][i], '| screen', r['sx'][i], r['sy'][i], '|', ' '.join(f'{k}{(t - t0) / J.F:.2f}' for t, k in ev))
