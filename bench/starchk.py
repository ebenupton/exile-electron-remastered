#!/usr/bin/env python3
"""starchk.py DIR HASH(old|new): bench/starlog.py's log: how many stars' tests, how many read a place that held another square, and how many of those would have been answered otherwise"""
import sys, numpy as np
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from flick import bl
r = bl(sys.argv[1] + '/st.bin', 386); v = r[1].astype(int); x, y = v[:, 0], v[:, 1]; X, Y, M = v[:, 2:130], v[:, 130:258], v[:, 258:386]; i = np.arange(len(v)); old = (y * 16 ^ x) & 127; k = old
bad = (X[i, k] != x) | (Y[i, k] != y); print(f'{len(v)} stars\' tests; the place read held another square: {bad.sum()}')
if len(sys.argv) > 2 and sys.argv[2] == 'new':
    q = (x * 8 ^ y) & 127; ok = (X[i, q] == x) & (Y[i, q] == y); print(f'  the right place, by the new hash, held it {ok.sum()} times; answered otherwise {((M[i, k] ^ M[i, q]) & 128 > 0)[ok].sum()}: {((M[i, k] & 128 == 0) & (M[i, q] & 128 > 0))[ok].sum()} stars asked for inside, {((M[i, k] & 128 > 0) & (M[i, q] & 128 == 0))[ok].sum()} missed')
