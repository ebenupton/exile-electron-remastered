#!/usr/bin/env python3
"""pdtime.py REF NAME...: the time of bench/pdrops.sh's measuring-build sets, loop for loop"""
import os, sys, numpy as np
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/pd-'; N = sys.argv[1:]; F = {n: {l: np.fromfile(f'{B}{n}/{l}/fields.bin', '<u2').astype(int) for l in os.listdir(B + n) if os.path.exists(f'{B}{n}/{l}/fields.bin')} for n in N}
L = sorted(set.intersection(*[set(d) for d in F.values()])); m = {l: min(len(F[n][l]) for n in N) for l in L}; X = {n: np.concatenate([F[n][l][3:m[l]] for l in L]) for n in N}; c = np.all([X[n] <= 60 for n in N], 0); r = X[N[0]][c]; w = lambda f: np.sort(f)[::-1][:len(f) // 100].mean()
for n in N: f = X[n][c]; print(n.ljust(8), f'{len(f)} loops: mean {f.mean():.4f} ({100 * (f.mean() / r.mean() - 1):+.2f}%), worst 1% {w(f):.3f} ({100 * (w(f) / w(r) - 1):+.1f}%), most {f.max()}, of ten fields or more {(f >= 10).sum()}')
