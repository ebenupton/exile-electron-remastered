#!/usr/bin/env python3
"""same.py REF NAME...: the PRODUCT builds' B2 and window sets, loop for loop, for as long as both play the same game from a scene's saved state (the objects' places the same): fields a loop, and the scenes that differ most.
The measuring build (bench/like.py) plots what the game's own camera sees, so it does not show what following the man costs or saves in objects drawn: this does (2026-12-25)"""
import sys, os, re, numpy as np
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/'
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
def rd(S, l):
    d = f'{B}{S}/{l}'; y = SY.setdefault(S, sy(open(f'{B}{S}/tree').read().strip() + '/build/min/e/symbols.txt')); f = np.fromfile(d + '/fields.bin', '<u2').astype(int); t = np.fromfile(d + '/trace', 'u1'); m = t.size // 0x459
    t = t[:m * 0x459].reshape(m, 0x459); b = y['game_time'] + 1; p = np.concatenate([t[:, 0xE0 + y['object_stack_' + k] - b:0xE0 + y['object_stack_' + k] - b + 16] for k in ('x', 'y')], 1); m = min(m, len(f)); return f[:m], p[:m]
SY = {}
if __name__ != '__main__': sys.argv = ['same', '']
R = sys.argv[1]
def st(v): s = np.sort(v)[::-1]; return v.mean(), s[:max(1, len(s) // 100)].mean(), s[0]
for n in sys.argv[2:]:
    for k in ('b2-%s-log', 'w-%s'):
        X, Y, D = [], [], []; a, b = k % R, k % n
        if not (os.path.isdir(B + a) and os.path.isdir(B + b)): continue
        for l in sorted((x for x in os.listdir(B + a) if x.isdigit()), key=int):
            try: (f, p), (g, q) = rd(a, l), rd(b, l)
            except Exception as e: continue
            m = min(len(f), len(g)); d = np.flatnonzero((p[:m] != q[:m]).any(1)); m = int(d[0]) if len(d) else m
            if m < 6: continue
            x, y = f[3:m], g[3:m]; c = (x <= 60) & (y <= 60); c[1:] &= c[:-1]; X.append(x[c]); Y.append(y[c]); D.append((int(y[c].sum() - x[c].sum()), l, int(c.sum())))
        x, y = np.concatenate(X), np.concatenate(Y); u, v = st(x), st(y); D.sort()
        print(f'{k % n:14s} against {R}: {len(D)} scenes, {len(x)} loops the same: mean {u[0]:.3f} -> {v[0]:.3f} ({100 * (v[0] / u[0] - 1):+.1f}%), worst 1% {u[1]:.2f} -> {v[1]:.2f} ({100 * (v[1] / u[1] - 1):+.1f}%), most {u[2]} -> {v[2]}; fields lost (scene, loops) {D[-6:][::-1]}, won {D[:4]}')
