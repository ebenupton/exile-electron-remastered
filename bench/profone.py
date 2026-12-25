#!/usr/bin/env python3
"""profone.py DIRA TREEA DIRB TREEB [TOP]: two profiles of one scene (elkrun's PCPROF, PCPROF0, as bench/prof.sh makes them): cycles a loop by context and by routine, those that differ most first"""
import sys, os, numpy as np
src = open(os.path.dirname(os.path.abspath(__file__)) + '/profan.py').read(); a = src.index("G = sy(T"); b = src.index("R = {k: agg"); hd = src[src.index("def sy"):src.index("def wins")]
import re
def load(d, t):
    E = {'re': re, 'os': os, 'np': np, 'T': t}; exec(hd + src[a:b], E); f = np.fromfile(d + '/fields.bin', '<u2'); p, q = (np.fromfile(f'{d}/{n}', '<u8').reshape(-1, 2).astype(float) for n in ('prof.bin', 'prof0.bin')); n = len(f) - 3
    r, k = E['agg'](p - q); return {x: v / n for x, v in r.items()}, {x: v / n for x, v in k.items()}, f[3:].mean()
A, B = load(*sys.argv[1:3]), load(*sys.argv[3:5]); print('fields a loop', round(A[2], 2), round(B[2], 2))
for i in (0, 1):
    for k in sorted(set(A[i]) | set(B[i]), key=lambda k: -abs(B[i].get(k, 0) - A[i].get(k, 0)))[:int(sys.argv[5]) if len(sys.argv) > 5 else 40]: x, y = A[i].get(k, 0), B[i].get(k, 0); print(f'  {str(k):52s} {x:8.0f} {y:8.0f} {y - x:+8.0f}')
