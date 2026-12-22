#!/usr/bin/env python3
# rpptan.py REF NAME...: fields a loop over the playthrough in pieces (bench/rppt.sh's pt-NAME/L/fields.bin: loops from the fourth on, 60 fields or fewer): mean, own worst 1% and 0.1%, most; all pieces, and the loops outside the 108 windows
import sys, os, numpy as np
here = os.path.dirname(os.path.abspath(__file__)); BS = f'{here}/../build/stage/bench'
inwin = np.zeros(200000, bool)
for e in open(f'{here}/win-all.txt').read().split():
    if ':' in e: L, n = map(int, e.split(':')); inwin[L:L + n + 1] = True
def load(n):
    out = []
    for d in sorted(os.listdir(f'{BS}/pt-{n}'), key=lambda x: int(x) if x.isdigit() else -1):
        f = f'{BS}/pt-{n}/{d}/fields.bin'
        if not d.isdigit() or not os.path.exists(f): continue
        if os.environ.get('PIECES') == 'even' and int(d) % 2000: continue      # (PIECES=even / odd: the pieces from the even or the odd thousands only)
        if os.environ.get('PIECES') == 'odd' and int(d) % 2000 == 0: continue
        v = np.fromfile(f, '<u2').astype(float); L = int(d) + 1 + np.arange(len(v)); k = (np.arange(len(v)) >= 3) & (v <= 60); out.append(np.stack([L[k], v[k]], 1))
    return np.concatenate(out), len(out)
def fig(f): s = np.sort(f)[::-1]; return f.mean(), s[:max(1, round(0.01 * len(f)))].mean(), s[:max(1, round(0.001 * len(f)))].mean(), f.max(), len(f)
ref = None
for n in sys.argv[1:]:
    A, np_ = load(n); rows = [('all', A[:, 1]), ('outside the windows', A[~inwin[A[:, 0].astype(int)], 1]), ('loops 88,001 on', A[A[:, 0] > 88000, 1])]
    for i, (nm, f) in enumerate(rows):
        a = fig(f); r = '' if ref is None else '   against %s: %+.2f%% / %+.2f%% / %+.2f%%' % (sys.argv[1], *(100 * (a[j] - ref[i][j]) / ref[i][j] for j in range(3)))
        print(f"pt-{n} ({np_} pieces) {nm}: mean {a[0]:.3f}, own worst 1% {a[1]:.3f}, 0.1% {a[2]:.3f}, most {a[3]:.0f} ({a[4]} loops){r}")
    if ref is None: ref = [fig(f) for _, f in rows]
