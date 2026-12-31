#!/usr/bin/env python3
"""janksim.py SET [N]: other ways of stepping the window tried on recorded runs (bench/jank.py's reading): his plots at the fields they were shown in (or, `op`, with the step held for them), the aims as sent; each rule makes the window's steps field by field, two lines or four, a column or none.  His going back, his wander (the place on the screen less its smooth, rms), the window's dev5 and its lag"""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import jank as K, judder as J, even as E
S = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 999
def sim(d, ax, rule):
    pub, A, W, k = d['pub'], d['A'][:, ax], d['W'][:, ax], d['k']; n = len(W); w = np.empty(n); x = W[0]; ch = np.r_[False, np.diff(pub) != 0]; last = 0; since = 0; ln = 3.
    for f in range(n):
        if abs(W[f] - x) > 40 or k[f] < 0: x = W[f]
        else:
            t = A[pub[f]] ; b = t - x; s = np.sign(b); b = abs(b)
            if ch[f]: ln = .5 * ln + .5 * since if since < 8 else ln; since = 0
            if rule == 'now2': st = min(b, 2)
            elif rule == 'heavy': st = min(b, 4 if ch[f] and ax else 2)
            elif rule == 'heavy2': st = min(b, 4 if ch[f] and ax and b >= 6 else 2)
            elif rule == 'burst': st = min(b, 4 if ax and since < 2 else 2)
            elif rule == 'all': st = b
            elif rule == 'atplot': st = min(b, (4 if ax else 2)) if ch[f] or b > (8 if ax else 4) else 0
            elif rule.startswith('hold'): lim, tmo = (int(v) for v in rule[4:].split('/')); st = min(b, 2) if ch[f] or b > (lim if ax else 2 * (lim // 4)) or since > tmo else 0; st = min(b, 4) if ax and b > 16 and not ch[f] else st
            elif rule == 'half': st = 0 if b <= 4 and last and ax and not ch[f] else min(b, 2); st = min(b, 4) if ax and b > 16 and not ch[f] else st
            elif rule == 'spread': r = max(1, round(ln) - since); st = min(b, max(2 * round(b / r / 2), 2 if b >= 2 * r else 0), 4 if ax else 2)
            x += s * 2 * (st // 2); last = st
        since += 1; w[f] = x
    return w
if __name__ == '__main__':
    D = [q for q in (K.one(f'{S}/{l}') for l in sorted(os.listdir(S))[:N] if os.path.isdir(f'{S}/{l}')) if q]
    for ax, nm, zs in ((1, 'down', (2, 3, 4)), (0, 'across', (0, 1, 4))):
        print(nm, len(D), 'runs')
        for rule in (sys.argv[3].split(',') if len(sys.argv) > 3 else ('actual', 'now2', 'heavy', 'atplot', 'all', 'redrawn')):
            rv = px = n = 0; wn = 0.; d5 = 0.; lag = 0.; tv = 0.
            for d in D:
                w = d['W'][:, ax] if rule in ('actual',) else sim(d, ax, 'now2' if rule == 'redrawn' else rule); m = d['M'][d['pub'], ax]; s = m - w if rule != 'redrawn' else K.J.np.convolve(np.pad(m, 4, 'edge'), np.ones(9) / 9, 'valid') - np.convolve(np.pad(w, 4, 'edge'), np.ones(9) / 9, 'valid')
                a = np.isin(d['k'], zs) & d['ok']; n += a.sum()
                for q in J.rev(np.round(s).astype(int), d['ok'], d['gap']):
                    if a[q[0]]: rv += 1; px += q[1]
                h = s - E.bell(s, 6.); h[np.abs(h) > 12] = 0; wn += (h[a] ** 2).sum(); v = np.diff(np.r_[w[0], w]); v[np.abs(v) > 8] = 0; g = np.convolve(v, np.ones(5) / 5, 'same') - np.gradient(E.bell(w, 12.)); g[np.abs(g) > 5] = 0; d5 += (g[a] ** 2).sum(); lag += np.abs(d['A'][d['pub'], ax] - w)[a].clip(0, 60).sum()
            print(f'  {rule:8s} {rv / n * 50:5.1f} reversals a second, {px / n * 50:5.1f} back; wander {(wn / n) ** .5:.2f}; window dev5 {(d5 / n) ** .5:.3f}; behind {lag / n:.1f}')
