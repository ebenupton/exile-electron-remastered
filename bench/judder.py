#!/usr/bin/env python3
"""judder.py SET...: how the man stands on the screen while the camera follows him (bench/jdset.sh's logs).  For every field shown: his image's place in the world (the last op of his that ended before the display) less the window shown: pixels
across (of 160), lines down.  Where the window scrolls on an axis (a step of it in the 12 fields before and in the 12 after), a REVERSAL is a move one way and then the other within two loops: counted, with its size (the lesser of the two) and how many fields the
wrong place lasted; by the window's speed (pixels or lines a field, over 25) and by the fields a loop.  FLOOR: the same of a perfect pairing: each loop's man with that loop's target, all shown for the loop's own fields: his finer steps against the window's of two"""
import sys, os, numpy as np, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
F = 319500.
def load(d):
    sh, po, s, e, g = (bl(f'{d}/{n}.bin', k) for n, k in (('sh', 8), ('po', 5), ('s', 3), ('e', 2), ('g', 4)))
    if any(r is None or len(r[0]) < 20 for r in (sh, po, s, e, g)): return None
    t = lambda r: r[0].astype(np.int64); w = sh[1].astype(int); w = w[:, 0::2] + 256 * w[:, 1::2]; p = po[1].astype(int); m = p[:, 0] == 0
    if m.sum() < 5: return None
    PT, MX, MY = t(po)[m], (p[m, 2] * 256 + p[m, 1]) >> 4, (p[m, 4] * 256 + p[m, 3]) >> 3; ms, me = s[1][:, 0] == 0, e[1][:, 0] == 0; S, E = t(s)[ms], t(e)[me]
    T = t(sh); q = np.searchsorted(E, T - int(.42 * F)) - 1; ok = q >= 0; b = np.searchsorted(S, E[q.clip(0)]) - 1; pi = np.searchsorted(PT, S[b.clip(0)]) - 1; ok &= (b >= 0) & (pi >= 0); pi = pi.clip(0)
    G = t(g); gg = g[1].astype(int); TX, TY = (gg[:, 0] + 256 * gg[:, 1]) >> 5, (gg[:, 2] + 256 * gg[:, 3]) >> 3; lp = np.searchsorted(G, T) - 1; fl = np.diff(G) / F
    return dict(T=T, ok=ok, W=w[:, :2], sx=MX[pi] - 2 * w[:, 0], sy=MY[pi] - w[:, 1], mx=MX[pi], my=MY[pi], pub=pi, lp=lp, fl=fl, G=G, PT=PT, MX=MX, MY=MY, TX=TX, TY=TY & ~1)
def rev(s, ok, gap):      # the reversals of a series: (where, size, fields wrong)
    out = []; d = np.diff(s); k = np.flatnonzero(d); 
    for a, b in zip(k, k[1:]):
        if d[a] * d[b] < 0 and b - a <= gap[min(b, len(gap) - 1)] and ok[a] and ok[b + 1 if b + 1 < len(ok) else b] and abs(d[a]) < 12 and abs(d[b]) < 12: out.append((int(a) + 1, int(min(abs(d[a]), abs(d[b]))), int(b - a)))
    return out
def scan(r):
    n = len(r['T']); L = r['lp']; fl = np.concatenate([r['fl'], [3]]); gap = np.array([max(2, round(fl[max(0, l - 1)] + fl[min(max(l, 0), len(fl) - 1)])) for l in L]); res = {}
    idx = np.clip(np.searchsorted(r['PT'], r['G']) - 1, 0, None)          # (the publish of the loop that ends at each g)
    for ax, (sh, wi, man, tg, M, u) in dict(across=(r['sx'], 0, r['mx'], r['TX'], r['MX'], 2), down=(r['sy'], 1, r['my'], r['TY'], r['MY'], 1)).items():
        w = r['W'][:, wi]; mv = np.concatenate([[0], np.abs(np.diff(w))]); mv[mv > 8] = 0; c = np.cumsum(np.concatenate([[0], mv > 0])); at = lambda i, a, b: c[np.clip(i + b, 0, n)] - c[np.clip(i + a, 0, n)]; i = np.arange(n)
        run = (at(i, -12, 0) > 0) & (at(i, 0, 12) > 0) & r['ok']; cs = np.cumsum(np.concatenate([[0], mv * u])); sp = (cs[np.clip(i + 13, 0, n)] - cs[np.clip(i - 12, 0, n)]) / 25.
        R = [q for q in rev(sh, r['ok'], gap) if run[q[0]]]
        best = None
        for o in (0, 1):      # a perfect pairing: loop l's man with the target of loop l (or the one after), in l's fields
            g = np.clip(L + 0, 0, len(tg) - 1); f = M[idx[g]] - u * tg[np.clip(g + o - 1, 0, len(tg) - 1)]; Q = [q for q in rev(f, r['ok'], gap) if run[q[0]]]
            if best is None or len(Q) < len(best): best = Q
        res[ax] = (run, sp, R, best, fl[np.clip(L, 0, len(fl) - 1)])
    return res
B = (0, .25, .5, 1, 2, 99)
def main():
    for S in sys.argv[1:]:
        A = {ax: collections.defaultdict(lambda: [0, [], []]) for ax in ('across', 'down')}; C = {ax: collections.defaultdict(lambda: [0, 0]) for ax in A}
        for l in sorted(os.listdir(S)):
            r = load(f'{S}/{l}')
            if r is None: continue
            for ax, (run, sp, R, Q, fl) in scan(r).items():
                k = np.digitize(sp, B) - 1
                for z in range(5): A[ax][z][0] += int((run & (k == z)).sum())
                for q in R: A[ax][k[q[0]]][1].append(q); C[ax][min(6, int(round(fl[q[0]])))][1] += 1
                for q in Q: A[ax][k[q[0]]][2].append(q)
                for v in np.round(fl[run]).astype(int): C[ax][min(6, v)][0] += 1
        print(os.path.basename(S))
        for ax, un in (('across', 'px'), ('down', 'lines')):
            tot = [0, [], []]
            for z in range(5):
                n, R, Q = A[ax][z]; tot[0] += n; tot[1] += R; tot[2] += Q
                if n: print(f'  {ax:6s} {B[z]:>4}-{B[z + 1] if z < 4 else "":<4} {un} a field: {n:6d} fields scrolling; reversals {len(R):5d}, {50 * len(R) / n:5.2f} a second; floor {50 * len(Q) / n:5.2f}; size', dict(sorted(collections.Counter(q[1] for q in R).items())), 'fields wrong', dict(sorted(collections.Counter(q[2] for q in R).items())))
            n, R, Q = tot; print(f'  {ax:6s} ALL: {n} fields; {len(R)} reversals, {50 * len(R) / max(n, 1):.2f} a second (floor {50 * len(Q) / max(n, 1):.2f}); wrong {sum(q[2] for q in R)} fields, {100 * sum(q[2] for q in R) / max(n, 1):.1f}%, {sum(q[1] * q[2] for q in R) / max(n, 1):.3f} {un} on the mean field; by fields a loop, reversals a second:', {f: round(50 * b / a, 2) for f, (a, b) in sorted(C[ax].items()) if a > 50})
if __name__ == '__main__': main()
