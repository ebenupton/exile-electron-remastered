#!/usr/bin/env python3
"""pdsame.py REF NAME...: bench/pdrops.sh's PRODUCT sets, the time loop for loop (the games part company: scene by scene as numbered; bench/same.py, on the b2 sets, stops where they do)"""
import os, sys, numpy as np
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/pd-'; N = sys.argv[1:]; F = {n: {l: np.fromfile(f'{B}{n}/{l}/fields.bin', '<u2').astype(int) for l in os.listdir(B + n) if os.path.exists(f'{B}{n}/{l}/fields.bin')} for n in N}; L = sorted(set.intersection(*[set(d) for d in F.values()]))
X = {n: np.concatenate([F[n][l][3:] for l in L]) for n in N}; w = lambda f: np.sort(f)[::-1][:len(f) // 100].mean(); r = X[N[0]]; r = r[r <= 60]
for n in N: f = X[n]; f = f[f <= 60]; print(n.ljust(9), f'mean {f.mean():.4f} ({100 * (f.mean() / r.mean() - 1):+.2f}%), worst 1% {w(f):.3f} ({100 * (w(f) / w(r) - 1):+.1f}%), most {f.max()}, of ten or more {(f >= 10).sum()}')
