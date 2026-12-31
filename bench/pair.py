#!/usr/bin/env python3
"""pair.py A B: is a change in the own worst 1% (0.1%) real?  Sets w-, b2-, b4- of A and B, loop by loop (the same loops of the same game): the change, its 95% range with
the positions redrawn (bootstrap), the mean change on each build's OWN worst 1% (noise moves the two by equal and opposite amounts; a loss moves their sum, 'net', up), and
the positions that carry it."""
import os, sys, numpy as np
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/build/stage/bench/'; A, C = sys.argv[1:3]; rng = np.random.default_rng(1)
top = lambda F, q: np.sort(F)[-max(1, int(len(F) * q)):].mean()
for k in ('w-%s', 'b2-%s-log', 'b4-%s-log'):
    if not os.path.isdir(B + k % C): continue
    P = []; N = []
    for l in sorted((x for x in os.listdir(B + k % C) if x.isdigit()), key=int):
        a, b = [np.fromfile(f'{B}{k % n}/{l}/fields.bin', '<u2').astype(float)[3:] for n in (A, C)]; m = min(len(a), len(b)); ok = (a[:m] <= 60) & (b[:m] <= 60); P.append((a[:m][ok], b[:m][ok])); N.append(l)
    a = np.concatenate([p[0] for p in P]); b = np.concatenate([p[1] for p in P]); w = np.concatenate([[i] * len(p[0]) for i, p in enumerate(P)])
    for q in (.01, .001):
        d = []
        for _ in range(1000): i = rng.integers(0, len(P), len(P)); d.append((top(np.concatenate([P[j][1] for j in i]), q) / top(np.concatenate([P[j][0] for j in i]), q) - 1) * 100)
        s = np.argsort(-a, kind='stable')[:max(1, int(len(a) * q))]; t = np.argsort(-b, kind='stable')[:max(1, int(len(b) * q))]; e = b - a
        print(f"{k % C:14s} worst {q * 100:g}%: {top(a, q):.3f} -> {top(b, q):.3f} ({(top(b, q) / top(a, q) - 1) * 100:+.2f}%), 95% range {np.percentile(d, 2.5):+.2f} to {np.percentile(d, 97.5):+.2f}; on {A}'s worst {e[s].mean():+.3f}, on {C}'s {e[t].mean():+.3f}, net {e[s].mean() + e[t].mean():+.3f} fields")
    print(f"   mean change {e.mean():+.4f} fields a loop; the positions with most added to {C}'s worst 1%:", [(N[i], round(float(v), 1)) for i, v in sorted(((i, e[t2][w[t2] == i].sum()) for t2 in [np.argsort(-b, kind='stable')[:len(b) // 100]] for i in set(w[t2])), key=lambda x: -x[1])[:5]])
