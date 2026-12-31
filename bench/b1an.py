#!/usr/bin/env python3
"""b1an.py NAME [REF]: B1 figures from bench/b1.sh's fields.bin (loops of 60 fields or fewer): mean, own worst 1% and 0.1%, most"""
import sys, numpy as np
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))   # the repository
BS = ROOT + '/build/stage/bench'
def load(n):
    f = np.fromfile(f'{BS}/b1-{n}/fields.bin', '<u2').astype(float); return f[f <= 60]
def fig(f):
    s = np.sort(f)[::-1]; return f.mean(), s[:max(1, round(0.01 * len(f)))].mean(), s[:max(1, round(0.001 * len(f)))].mean(), f.max(), len(f)
a = fig(load(sys.argv[1])); print(f"B1 {sys.argv[1]}: mean {a[0]:.3f}, own worst 1% {a[1]:.3f}, 0.1% {a[2]:.3f}, most {a[3]:.0f} ({a[4]} loops)")
if len(sys.argv) > 2:
    b = fig(load(sys.argv[2])); print(f"against {sys.argv[2]}: mean {b[0]:.3f} -> {a[0]:.3f} ({100 * (a[0] - b[0]) / b[0]:+.2f}%), own worst 1% {b[1]:.3f} -> {a[1]:.3f} ({100 * (a[1] - b[1]) / b[1]:+.2f}%), 0.1% {b[2]:.3f} -> {a[2]:.3f} ({100 * (a[2] - b[2]) / b[2]:+.2f}%)")
