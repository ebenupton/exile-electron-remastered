#!/usr/bin/env python3
"""capped.py NEW OLD NEWCAP OLDCAP: the speed tables both ways: as the builds run, and with the original's minimum of two fields a loop (P59) in both (NEWCAP: the build with it;
OLDCAP: a copy of the baseline's image with it, bench/capbase.py).  Windows (random, worst: bench/o4an.py's lists), B2, B4, and B1 if its runs are there: mean, own worst 1%, 0.1%; the share of
loops under two fields; and what max(fields, 2) of the runs without it would have said."""
import sys, os, re, subprocess, numpy as np
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))   # the repository
R = ROOT + '/'; B = R + 'build/stage/bench/'; NEW, OLD, NC, OC = sys.argv[1:5]
wor, ran = [[int(e.split(':')[0]) for e in l.split() if ':' in e] for l in open(R + 'bench/win-all.txt').read().strip().split('\n')[:2]] if len(open(R + 'bench/win-all.txt').read().strip().split('\n')) >= 2 else (None, None)
def load(k, n):
    d = {}; p = B + f'{k}-{n}'; p = p if os.path.isdir(p) else p + '-log'
    if k == 'b1': f = np.fromfile(f'{B}b1-{n}/fields.bin', '<u2').astype(float); return {0: f}
    for l in os.listdir(p):
        if l.isdigit(): d[int(l)] = np.fromfile(f'{p}/{l}/fields.bin', '<u2').astype(float)[3:]
    return d
def fig(a, b, sel=None):                       # the same loops of both
    x, y = [], []
    for l in a:
        if sel is not None and l not in sel or l not in b: continue
        n = min(len(a[l]), len(b[l])); u, v = a[l][:n], b[l][:n]; ok = (u <= 60) & (v <= 60); x.append(u[ok]); y.append(v[ok])
    x, y = np.concatenate(x), np.concatenate(y); t = lambda f, q: np.sort(f)[-max(1, int(round(len(f) * q))):].mean(); return [(f.mean(), t(f, .01), t(f, .001), (f < 2).mean() * 100) for f in (x, y)], x, y
pc = lambda a, b: f'{(a / b - 1) * 100:+.2f}%'
print('| | as they run: base | now | change | with the two-field minimum: base | now | change | (max(fields, 2) said) |\n|---|---|---|---|---|---|---|---|')
for nm, k, sel in (('windows, random', 'w', 'ran'), ('windows, worst', 'w', 'wor'), ('windows, all', 'w', None), ('B2', 'b2', None), ('B4', 'b4', None), ('B1', 'b1', None)):
    try: a, b, c, d = load(k, NEW), load(k, OLD), load(k, NC), load(k, OC)
    except FileNotFoundError: print(f'| {nm} | not run |'); continue
    s = {'ran': ran, 'wor': wor, None: None}[sel]; (n, o), x, y = fig(a, b, s); (m, p), _, _ = fig(c, d, s); X, Y = np.maximum(x, 2).mean(), np.maximum(y, 2).mean()
    print(f'| {nm}: mean | {o[0]:.3f} | {n[0]:.3f} | {pc(n[0], o[0])} | {p[0]:.3f} | {m[0]:.3f} | **{pc(m[0], p[0])}** | {pc(X, Y)} |')
    if nm != 'windows, random' and nm != 'windows, worst': print(f'| {nm}: own worst 1% / 0.1% | {o[1]:.3f} / {o[2]:.3f} | {n[1]:.3f} / {n[2]:.3f} | {pc(n[1], o[1])} / {pc(n[2], o[2])} | {p[1]:.3f} / {p[2]:.3f} | {m[1]:.3f} / {m[2]:.3f} | {pc(m[1], p[1])} / {pc(m[2], p[2])} | |\n| {nm}: loops counted under two fields | {o[3]:.1f}% | {n[3]:.1f}% | | {p[3]:.1f}% | {m[3]:.1f}% | | |')
