#!/usr/bin/env python3
"""psum.py (plan section 83; hot/posrun.sh PROF=1 runs) RUNSDIR WINLIST OUT: the sum over the windows of (prof.bin - prof0.bin) (elkx pcprof uint64[16][65536][2])."""
import sys, numpy as np
D, W, O = sys.argv[1:4]; acc = None; n = 0
for e in open(W).read().split():
    L = e.split(':')[0]
    a = np.fromfile(f'{D}/{L}/prof.bin', dtype=np.uint64); b = np.fromfile(f'{D}/{L}/prof0.bin', dtype=np.uint64)
    d = a - b; acc = d if acc is None else acc + d; n += 1
acc.tofile(O); print(f'psum: {n} windows -> {O}')
