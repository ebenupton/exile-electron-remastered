#!/usr/bin/env python3
"""polsee.py NAME...: bench/pdrops.sh sets over the eleven busiest scenes: refused on the screen, the time"""
import sys, os, numpy as np; A = sys.argv[1:]; sys.argv = ['x']; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import pdrops as P
SC = '72209 53906 55611 68541 61000 65000 82206 83000 57802 85404 83192'.split()
for n in A:
    d = {l: P.scene(f'{P.B}{n}/{l}') for l in SC if os.path.exists(f'{P.B}{n}/{l}/ok')}; t = P.tab(d, list(d)); f = np.concatenate([np.fromfile(f'{P.B}{n}/{l}/fields.bin', '<u2')[3:].astype(int) for l in d]); f = f[f <= 60]; s = np.sort(f)[::-1]
    print(n.ljust(12), len(d), 'scenes: refused', str(t[:, 1].sum()).rjust(5), f'of {t[:, 0].sum()} ({100 * t[:, 1].sum() / t[:, 0].sum():.2f}%); fields a loop {f.mean():.3f}, worst 1% {s[:len(s) // 100].mean():.2f}, most {s[0]};', ' '.join(f'{l}:{v}' for l, v in zip(d, t[:, 1].tolist())))
