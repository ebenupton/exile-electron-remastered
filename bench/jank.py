#!/usr/bin/env python3
"""jank.py [--causes] SET...: what the eye sees, field by field (bench/jankblog.py's logs of the PRODUCT: jk-NAME recorded scenes, mo-NAME scripted ones; checked against the displayed pixels by bench/janksee.py): his displayed image against the displayed window, and the window's own motion, by the kind of motion.
 kinds   by the window's smoothed speed (pixels of 160, lines, a field): slow, fast across; fall, climb; diagonal; and the 15 fields either side of a start, a stop, a reversal of the scroll
 back    his reversals on the screen a second (one way, then the other within two loops), pixels or lines gone back a second, mean size;  jumps: the root mean square of his moves on the screen from field to field
 even    the window's speed over five fields against the smooth one (dev5), the longest standstill (stop) and the run ahead after hanging back (burst), as bench/even.py
 ladder  the gone-back a second as it is (now); with the same window and each of his plots shown in the best field for it, up to two earlier or later (timed): the difference is what timing can win; if the window made all of a loop's steps in his plot's field (paired): the difference is his going once a loop against a window that goes field by field;
         if the window's aim besides were nothing but him, in whole steps, a step only when he is a step away (follow): the difference is the camera's rule; what is left is the grain.  As shares of now: timing, once a loop, rule, grain
 apart   for loops whose aim moved by one step: fields between that step and his plot that belongs to it"""
import sys, os, collections, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import judder as J, even as E; from flick import bl
K = ('across slow', 'across fast', 'fall', 'climb', 'diagonal', 'start', 'stop', 'reverse')
def runs(b): e = np.flatnonzero(np.diff(np.r_[0, b.astype(int), 0])); return list(zip(e[::2], e[1::2]))
def kinds(W):           # W: the window, pixels and lines, unwrapped
    n = len(W); v = np.stack([np.gradient(E.bell(W[:, a], 7.)) for a in (0, 1)], 1); mx, my = np.abs(v[:, 0]) >= .25, np.abs(v[:, 1]) >= .35; k = np.full(n, -1)
    k[mx & ~my & (np.abs(v[:, 0]) < .8)] = 0; k[mx & ~my & (np.abs(v[:, 0]) >= .8)] = 1; k[my & ~mx & (v[:, 1] > 0)] = 2; k[my & ~mx & (v[:, 1] < 0)] = 3; k[mx & my] = 4
    mv = mx | my
    for a, b in runs(mv): 
        if b - a > 30: k[a:a + 15] = 5; k[b - 15:b] = 6
    for a in (0, 1):
        s = np.sign(v[:, a]) * (np.abs(v[:, a]) > .1); z = np.flatnonzero(s); 
        for i, j in zip(z, z[1:]):
            if s[i] * s[j] < 0 and j - i < 12: k[max(0, i - 15):j + 15] = 7
    return k, v
def follow(m, g):       # a window in steps of g that moves only when he is a step away
    w = np.empty(len(m)); c = m[0]
    for i, x in enumerate(m):
        while x - c >= g: c += g
        while c - x >= g: c -= g
        w[i] = c
    return w
def timed(M, W, pub, k, ax):          # his plots, each shown at the field up to two either side that makes the least movement on the screen in all (order kept): the place on the screen
    n = len(W); w = W[:, ax]; d = np.r_[0, np.diff(w)]; C = np.cumsum(np.abs(d)); ch = np.r_[0, np.flatnonzero(np.diff(pub)) + 1]; m = M[pub[ch], ax]; O = (-2, -1, 0, 1, 2); best = [{0: (0., None)}]
    for i in range(1, len(ch)):
        cur = {}
        for o in O if k[ch[i]] >= 0 else (0,):
            b = ch[i] + o
            if b <= 0 or b >= n: continue
            for o0, (c0, _) in best[-1].items():
                a = ch[i - 1] + o0
                if b <= a: continue
                c = c0 + C[b - 1] - C[a] + abs(m[i] - m[i - 1] - d[b]) + .01 * abs(o)
                if o not in cur or c < cur[o][0]: cur[o] = (c, o0)
        if not cur: cur = {0: (min(v[0] for v in best[-1].values()), min(best[-1], key=lambda q: best[-1][q][0]))}
        best.append(cur)
    o = min(best[-1], key=lambda q: best[-1][q][0]); off = []
    for i in range(len(ch) - 1, -1, -1): off.append(o); o = best[i][o][1]
    off = off[::-1]; x = np.zeros(n); pos = [ch[i] + (off[i] or 0) for i in range(len(ch))] + [n]
    for i in range(len(ch)): x[max(0, pos[i]):max(pos[i], pos[i + 1])] = m[i]
    x[:max(0, pos[0])] = m[0]; return x - w
def drawn(d, r):         # the place really drawn: every draw of slot 0 by its own record, against the first draw after the same publish, whose place is the publish's (J3: between two publishes he may be drawn again, moved)
    q = bl(d + '/rp.bin', 6); e = bl(d + '/e.bin', 2)
    if q is None: return r
    a = q[1].astype(int); m = a[:, 0] == 0; t = q[0].astype(np.int64)[m]; a = a[m]; n = 1 - (a[:, 1] & 1); i = np.arange(len(a)); cl, wl = a[i, 2 + n], a[i, 4 + n]; k = np.searchsorted(r['PT'], t) - 1; f = np.r_[True, np.diff(k) != 0]; b = np.maximum.accumulate(np.where(f, i, 0)); s8 = lambda x: (x + 128) % 256 - 128; dx, dy = 2 * s8(cl - cl[b]), s8(wl - wl[b])
    E_ = e[0].astype(np.int64)[e[1][:, 0] == 0]; T = r['T']; o = np.searchsorted(E_, T - int(.42 * J.F)) - 1; j = (np.searchsorted(t, E_[o.clip(0)]) - 1).clip(0); ok = o >= 0; dx, dy = np.where(ok, dx[j], 0), np.where(ok, dy[j], 0); ok2 = (np.abs(dx) < 40) & (np.abs(dy) < 40)
    mv = bl(d + '/mv.bin', 2) if os.path.exists(d + '/mv.bin') else None; hm = 0; dx, dy = dx.copy(), dy.copy()
    if mv is not None and len(mv[0]):       # (J7: he is moved, not drawn again: every move since the last true drawing shown)
        M = mv[0].astype(np.int64); w = mv[1].astype(int); s9 = lambda x: (x + 128) % 256 - 128; cx, cy = np.r_[0, np.cumsum(2 * s9(w[:, 0]))], np.r_[0, np.cumsum(s9(w[:, 1]))]; a0 = np.searchsorted(M, t[j]); b0 = np.maximum(a0, np.searchsorted(M, T - int(.42 * J.F))); dx += np.where(ok, cx[b0] - cx[a0], 0); dy += np.where(ok, cy[b0] - cy[a0], 0); hm = len(M)
    ok2 = (np.abs(dx) < 40) & (np.abs(dy) < 40)
    r = dict(r); r['ox'], r['oy'] = dx * ok2, dy * ok2; r['mx'] = r['mx'] + r['ox']; r['my'] = r['my'] + r['oy']; r['sx'] = r['sx'] + r['ox']; r['sy'] = r['sy'] + r['oy']; r['holds'] = int((~f).sum()) + hm; r['draws'] = len(a); return r
def one(d):
    r = J.load(d); tg = bl(d + '/tg.bin', 4)
    if r is not None: r = drawn(d, r)
    if r is None or tg is None or len(tg[0]) < 3: return None
    W = np.stack([np.unwrap(r['W'][:, 0].astype(float), period=2048) * 2, np.unwrap(r['W'][:, 1].astype(float), period=8192)], 1); T = r['T']; n = len(T); cut = np.r_[0, np.flatnonzero((np.abs(np.diff(W, axis=0)) > (16, 8)).any(1)) + 1, n]; k = np.full(n, -1); v = np.zeros((n, 2))
    for a, b in zip(cut, cut[1:]):
        if b - a > 80: k[a:b], v[a:b] = kinds(W[a:b])
    t = tg[0].astype(np.int64); g = tg[1].astype(int); gx, gy = (g[:, 0] + 256 * g[:, 1]) * 2, g[:, 2] + 256 * g[:, 3]; PT = r['PT']; i = np.searchsorted(t, np.r_[PT[1:], PT[-1] + 10 * J.F]) - 1; i = i.clip(0); A = np.stack([gx[i], gy[i]], 1).astype(float); M = np.stack([r['MX'], r['MY']], 1).astype(float); pub = r['pub']; s = np.stack([r['mx'], r['my']], 1) - (np.stack([r['W'][:, 0] * 2, r['W'][:, 1]], 1)); ok = r['ok'] & (np.abs(s) < 200).all(1)
    fl = np.r_[r['fl'], 3]; L = np.clip(r['lp'], 0, len(fl) - 1); gap = np.maximum(2, np.round(fl[np.maximum(L - 1, 0)] + fl[L])); F = np.stack([follow(M[:, 0], 2.), follow(M[:, 1], 2.)], 1)
    TM = np.stack([timed(M, W, pub, k, ax) for ax in (0, 1)], 1)
    P = (M - A)[pub]; Q = (M - F)[pub]; return dict(TM=TM, r=r, W=W, k=k, v=v, s=s, ok=ok, gap=gap, P=P, Q=Q, A=A, M=M, pub=pub)
def back(s, ok, gap, k, ax, N, S, Z):
    for q in J.rev(s[:, ax].astype(int), ok, gap): N[k[q[0]]] += 1; S[k[q[0]]] += q[1]; Z[k[q[0]]].append(q[1])
def stats(S):
    O = {ax: {w: (collections.Counter(), collections.Counter(), collections.defaultdict(list)) for w in ('now', 'timed', 'paired', 'follow')} for ax in (0, 1)}; n = collections.Counter(); sq = collections.defaultdict(lambda: [0., 0.]); ap = {0: collections.Counter(), 1: collections.Counter()}; ev = collections.defaultdict(list); beh = collections.Counter(); late = collections.Counter()
    for l in sorted(os.listdir(S)):
        d = one(f'{S}/{l}') if os.path.isdir(f'{S}/{l}') else None
        if d is None: continue
        k, ok = d['k'], d['ok']
        for z in range(8): n[z] += int(((k == z) & ok).sum())
        for ax in (0, 1):
            for w, s in (('now', d['s']), ('timed', d['TM']), ('paired', d['P']), ('follow', d['Q'])): back(s, ok, d['gap'], k, ax, *O[ax][w])
            m = np.r_[0, np.diff(d['s'][:, ax])].astype(float); m[(np.abs(m) > 12) | ~ok] = 0
            for z in range(8): sq[z][ax] += float((m[(k == z)] ** 2).sum())
            # one step's aim: his plot's field less the step's
            pub, A, W = d['pub'], d['A'], d['W']; gr = 2.
            for q in range(1, len(A) - 1):
                da = A[q, ax] - A[q - 1, ax]
                if abs(da) != gr: continue
                f = np.flatnonzero(pub == q)
                if not len(f) or k[f[0]] < 0 or k[f[0]] > 4: continue
                f = f[0]; lo, hi = max(1, f - 8), min(len(W), f + 9); w = np.flatnonzero(np.diff(W[lo - 1:hi, ax]) * da > 0) + lo
                if len(w): x = w[np.abs(w - f).argmin()]; ap[ax][int(np.clip(f - x, -4, 4))] += 1
        r = d['r']; w = bl(f'{S}/{l}/sh.bin', 8)[1].astype(int); w = w[:, 0::2] + 256 * w[:, 1::2]; dd = np.abs(w[:, 2:] - w[:, :2]).max(1); st = np.r_[False, (np.diff(w[:, :2], axis=0) == 0).all(1)]; mvk = k >= 0; beh['n'] += int(mvk.sum()); beh['still'] += int((st & (np.r_[0, dd[:-1]] > 0) & mvk & (dd < 60)).sum())
        for ax, st_, W, T, v in E.stretches(f'{S}/{l}') or ():
            f = E.fig(ax, st_, W, T, v)
            f['l'] = l
            if f['n'] >= 45:
                for c in E.CL[ax]:
                    if c[0] <= f['v'] < c[1]: ev[ax, c].append(f)
    return O, n, sq, ap, ev, beh
def show(S):
    O, n, sq, ap, ev, beh = stats(S); nm = os.path.basename(S.rstrip('/')); W4 = ('now', 'timed', 'paired', 'follow'); print(f'== {nm}')
    print('  gone back a second: now -> timed -> paired -> follow; shares: timing, once a loop, the rule, the grain'); tot = {ax: np.zeros(4) for ax in (0, 1)}; S_ = 0
    sh = lambda q: f"timing {100 * (q[0] - q[1]) / q[0]:3.0f}%  once a loop {100 * (q[1] - q[2]) / q[0]:3.0f}%  rule {100 * (q[2] - q[3]) / q[0]:4.0f}%  grain {100 * q[3] / q[0]:3.0f}%" if q[0] > .5 else ''
    for z in range(8):
        if n[z] < 50: continue
        sec = n[z] / 50; S_ += sec
        for ax, un in ((0, 'across'), (1, 'down  ')):
            q = np.array([O[ax][w][1][z] / sec for w in W4]); tot[ax] += q * sec; rv = O[ax]['now'][0][z]
            if (ax == 0 and z in (2, 3)) or (ax == 1 and z in (0, 1)): continue
            print(f"  {K[z] if ax == 0 or z in (2, 3) else '':12s} {un} {sec:5.0f} s: {rv / sec:5.1f} reversals a second of {np.mean(O[ax]['now'][2][z]) if rv else 0:4.2f}; " + ' -> '.join(f'{x:5.1f}' for x in q) + f'; {sh(q)}; jumps rms {(sq[z][ax] / n[z]) ** .5:.2f}')
    for ax, w in ((0, 'across, px'), (1, 'down, lines')): print(f'  ALL {w}: ' + ' -> '.join(f'{x:5.2f}' for x in tot[ax] / S_) + '; ' + sh(tot[ax] / S_))
    for ax, w in ((0, 'column'), (1, 'two lines')): t = sum(ap[ax].values()); print(f'  one step a loop ({w}), {t} loops: his plot less the step, fields:', ' '.join(f'{x:+d}:{100 * v / max(t, 1):.0f}%' for x, v in sorted(ap[ax].items())))
    print(f"  still while behind: {100 * beh['still'] / max(1, beh['n']):.1f}% of moving fields")
    for (ax, c), F in sorted(ev.items(), reverse=True):
        r = E.summ(F); print(f"  even {ax:6s} {c[0]}-{c[1]}: {r['n']:6d} fields; dev {r['dev']:.2f} (best {r['best']:.2f}); dev5 {r['dev5']:.3f} (best {r['best5']:.3f}); stop {r['stop']:.1f}; burst {r['burst']:.1f}; behind {r['beh']:.1f}")
if __name__ == '__main__':
    for S in [a for a in sys.argv[1:] if not a.startswith('--')]: show(S.rstrip('/'))
