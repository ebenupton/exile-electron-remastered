#!/usr/bin/env python3
"""slack.py SET...: at each tail's first look at an op (bench/stilblog.py): the time really left before the next display end less what the constants say (xb), units, by the step prepared, a square due and the tail's own step.  A tail whose time was used up (xb 0) or cut by an L job is left out"""
import sys, os, numpy as np, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
A = collections.defaultdict(list)
for S in sys.argv[1:]:
    for l in sorted(os.listdir(S)):
        if l == 'tree': continue
        r = bl(f'{S}/{l}/la.bin', 8); n = bl(f'{S}/{l}/n.bin', 10)
        if r is None or n is None: continue
        T = r[0].astype(np.int64); t = n[0].astype(np.int64); k = np.searchsorted(T, t, 'right'); ok = k < len(T); left = (T[np.minimum(k, len(T) - 1)] - t) / 512
        for i in np.nonzero(ok)[0]:
            v = n[1][i]
            if v[0] in (192, 165, 147, 136, 101, 56, 28): A[int(v[0]), int(v[4]), int(v[5]), int(v[6]) > 0].append(left[i] - v[0])
for k in sorted(A, reverse=True):
    x = np.array(A[k]); print('time given %3d step %x due %02x own step %d: %6d tails; more than given by: least %5.1f, 1%% %5.1f, median %5.1f' % (*k, len(x), x.min(), np.percentile(x, 1), np.median(x)))
