#!/usr/bin/env python3
"""jkcost.py REF NAME...: fields a loop of jk- sets, scene by scene, loop by loop as numbered (the product's games part company in time: bench/same.py compares only while they have not)"""
import os, sys, numpy as np
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/'; F = lambda n, l: np.fromfile(f'{B}{n}/{l}/fields.bin', '<u2').astype(int)[3:]; s = lambda v: np.sort(v)[::-1][:len(v) // 100].mean(); ref = sys.argv[1]
for n in sys.argv[2:]:
    A = []; C = []
    for l in os.listdir(B + n):
        a, b = F(ref, l), F(n, l); m = min(len(a), len(b)); a, b = a[:m], b[:m]; c = (a <= 60) & (b <= 60); A.append(a[c]); C.append(b[c])
    a, b = np.concatenate(A), np.concatenate(C); print(f'{n:12s} against {ref}: mean {a.mean():.3f} -> {b.mean():.3f} ({100 * (b.mean() / a.mean() - 1):+.2f}%), worst 1% {s(a):.2f} -> {s(b):.2f} ({100 * (s(b) / s(a) - 1):+.1f}%), most {a.max()} -> {b.max()}, {len(a)} loops')
