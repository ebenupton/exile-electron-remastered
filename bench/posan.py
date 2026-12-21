#!/usr/bin/env python3
"""posan.py LIST SETA SETB TREEA TREEB: fields a loop over a position set (delta/pos/SET/L, posset.sh's runs), as o4an: loops from the
fourth on; all loops of each run, and like for like (the man at the same place in both, and <= 60 fields)."""
import sys, re, os, numpy as np
D = '/Users/ebenupton/exile/port/build/min/stage/delta'
LIST, A, B, TA, TB = sys.argv[1:6]
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
def loadf(st, S, L):
    d = f'{st}/{L}'
    f = np.fromfile(d + '/fields.bin', dtype=np.uint16).astype(float)
    t = np.fromfile(d + '/trace', dtype=np.uint8); m = t.size // 0x459; t = t[:m * 0x459].reshape(m, 0x459)
    b = S['game_time'] + 1; p = np.stack([t[:, 0xE0 + S['object_stack_' + k] - b] for k in ('x', 'x_low', 'y', 'y_low')], 1)
    m = min(len(f), len(p)); return f[:m], p[:m]
SA, SB = sy(open(A + '/tree').read().strip() + '/build/min/e/symbols.txt'), sy(open(B + '/tree').read().strip() + '/build/min/e/symbols.txt')
allA, allB, pair, npos, short = [], [], [], 0, 0
for e in open(LIST).read().split():
    L, N = map(int, e.split(':'))
    try: fa, pa = loadf(A, SA, L); fb, pb = loadf(B, SB, L)
    except Exception as ex: print('missing', L, ex); continue
    npos += 1; short += (len(fa) < N) + (len(fb) < N)
    allA += list(fa[3:]); allB += list(fb[3:])
    m = min(len(fa), len(fb))
    for i in range(3, m):
        if (pa[i] == pb[i]).all() and max(fa[i], fb[i]) <= 60: pair.append((fa[i], fb[i]))
allA, allB, pair = np.array(allA), np.array(allB), np.array(pair)
pc = lambda a, b: f"{a:.3f} -> {b:.3f} ({100 * (b - a) / a:+.2f}%)"
print(f"{os.path.basename(LIST)}: {npos} positions ({short} runs short of N); loops from the fourth on: {len(allA)} / {len(allB)}")
print("mean, all loops:            " + pc(allA.mean(), allB.mean()))
print(f"like for like ({len(pair)} loops, the man at the same place): mean " + pc(pair[:, 0].mean(), pair[:, 1].mean()))
for q, nm in ((0.01, '1%'), (0.001, '0.1%')):
    n = max(1, int(round(q * len(pair)))); print(f"  own worst {nm} ({n} loops): " + pc(np.sort(pair[:, 0])[::-1][:n].mean(), np.sort(pair[:, 1])[::-1][:n].mean()))
print(f"  most fields in a loop: {pair[:, 0].max():.0f} -> {pair[:, 1].max():.0f}; all loops: {allA.max():.0f} -> {allB.max():.0f}")
