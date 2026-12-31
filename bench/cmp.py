#!/usr/bin/env python3
"""cmp.py OLD NEW [TWIN...]: the 108 windows, the same loops of two builds, in cycles (a loop's time between its marks, g.bin: not whole fields), the mean over the build and its jittered twins given (j2 j5 j8):
the 1% heaviest by OLD, by NEW, by the two's average; each build's own worst 1% and 0.1%; the mean; the lightest quarter by OLD; the wait for the second display end (vs_wait) is in every figure"""
import sys, os, re, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl, B
a, b = sys.argv[1:3]; J = [''] + sys.argv[3:]; U = 39936.0
def load(t):
    o = {}
    for j in ([''] + sorted(d[len(f'w-{t}'):] for d in os.listdir(B) if re.fullmatch(re.escape(f'w-{t}') + r'j\d', d)) if J == ['', 'all'] else J):      # (all: every twin that build has)
        d = f'{B}w-{t}{j}/'
        if not os.path.isdir(d): print('no', d); continue
        for l in os.listdir(d):
            if l.isdigit():
                g = bl(f'{d}{l}/g.bin', 1)[0].astype(np.int64); c = np.diff(g)[3:] / 8 / U; i = bl(f'{d}{l}/i.bin', 1)      # (a loop with a jump in it, sp_init: a teleport's picture made anew: 100 is added, told apart below)
                if i is not None and len(i[0]) and not os.environ.get('JUMPS'):
                    k = np.unique(np.searchsorted(g, i[0].astype(np.int64), 'right') - 1) - 3; k = k[(k >= 0) & (k < len(c))]; c[k] += 1000
                o.setdefault(l, []).append(c)
    return o
X, Y = load(a), load(b); A = []; C = []; W = []
for l in sorted(set(X) & set(Y)):
    n = min(min(map(len, X[l])), min(map(len, Y[l]))); A.append(np.mean([v[:n] for v in X[l]], 0)); C.append(np.mean([v[:n] for v in Y[l]], 0)); W += [l] * n
A, C, W = np.concatenate(A), np.concatenate(C), np.array(W); J = (A > 900) | (C > 900); print(f'{J.sum()} loops with a teleport in them, left out (JUMPS=1: in): {A[J].mean() % 1000 if J.any() else 0:.1f} -> {C[J].mean() % 1000 if J.any() else 0:.1f} fields each'); k = (A < 60) & (C < 60); A, C, W = A[k], C[k], W[k]; n = len(A); q = n // 100
p = lambda nm, i: print(f'{nm:42s} {A[i].mean():7.3f} -> {C[i].mean():7.3f} fields  {100 * (C[i].mean() / A[i].mean() - 1):+6.2f}%   ({A[i].mean() * U:8.0f} -> {C[i].mean() * U:8.0f} cycles)')
print(f'{a} -> {b}: {n} loops, builds: {len(next(iter(X.values())))} and {len(next(iter(Y.values())))}')
p('mean', slice(None)); p('the 1% heaviest by the average of the two', np.argsort(A + C)[-q:]); p(f'the 1% heaviest of {a}', np.argsort(A)[-q:]); p(f'the 1% heaviest of {b}', np.argsort(C)[-q:])
s, t = np.sort(A), np.sort(C); print(f'own worst 1%: {s[-q:].mean():.3f} -> {t[-q:].mean():.3f} ({100 * (t[-q:].mean() / s[-q:].mean() - 1):+.2f}%); own worst 0.1%: {s[-n // 1000:].mean():.3f} -> {t[-n // 1000:].mean():.3f} ({100 * (t[-n // 1000:].mean() / s[-n // 1000:].mean() - 1):+.2f}%)')
p('the lightest quarter', np.argsort(A)[:n // 4]); p('the lightest quarter by the average', np.argsort(A + C)[:n // 4])
