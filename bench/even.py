#!/usr/bin/env python3
"""even.py [--ref NAME] SET...: how evenly the window scrolls (bench/jdset.sh's logs: the window as shown in every field, and its target).  In long scrolls (a stretch of 30 fields and more in which the target, smoothed, keeps one way at 0.75 lines a field, or 0.15 columns, and more):
 dev     the shown speed less the smooth one, root mean square, lines (columns) a field.  The smooth one: the target's speed through a bell of 12 fields.  A step is two lines or a column: what no pacing removes (2 2 2 4 for 2.5) is worked out for each stretch and given as `best`
 dev5    the same of the speed over five fields, what an eye follows (a step's own size mostly gone); stop: the longest standstill in a stretch, fields, the mean over the stretches
 chg     changes of speed in 30 fields; jolt: the mean size of a change
 burst   the window's place against its own smooth curve: the most it runs ahead after having hung back, peak to peak within 40 fields, lines (columns): the mean over the stretches, and the worst
 share   of the fields at each speed;  behind: how far behind the target, mean and 99%
By the smooth speed.  --ref: a gate against that set: no worse in any class (3% for chance), "EVEN PASS" """
import sys, os, numpy as np, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
def bell(x, s=12.):
    k = np.arange(-36, 37); g = np.exp(-.5 * (k / s) ** 2); g /= g.sum(); return np.convolve(np.pad(x, 36, 'edge'), g, 'valid')
CL = {'down': ((.75, 1.5), (1.5, 2.5), (2.5, 3.5), (3.5, 9)), 'across': ((.15, .3), (.3, .5), (.5, .8), (.8, 3))}
def stretches(d):
    r = bl(d + '/sh.bin', 8)
    if r is None or len(r[0]) < 40: return
    w = r[1].astype(int); w = w[:, 0::2] + 256 * w[:, 1::2]
    for ax, i, m, st, lo in (('down', 1, 8192, 2, .75), ('across', 0, 2048, 1, .15)):
        W, T = (np.unwrap(w[:, c].astype(float), period=m) for c in (i, i + 2)); j = np.abs(np.diff(W)) > 8; cut = np.concatenate([[0], np.flatnonzero(j) + 1, [len(W)]])
        for a, b in zip(cut, cut[1:]):
            if b - a < 45: continue
            v = np.diff(bell(T[a:b])); s = np.where(np.abs(v) >= lo, np.sign(v), 0); e = np.concatenate([[0], np.flatnonzero(np.diff(s)) + 1, [len(s)]])
            for p, q in zip(e, e[1:]):
                if s[p] and q - p >= 30: yield ax, st, W[a + p:a + q + 1] * s[p], T[a + p:a + q + 1] * s[p], v[p:q] * s[p]
def fig(ax, st, W, T, v):
    x = np.diff(W); S = bell(W); o = W - S; n = len(x); best = np.floor((np.cumsum(v)) / st + .5) * st; best = np.diff(np.concatenate([[0], best]))
    pp = max((o[k:k + 40].max() - o[k:k + 40][:max(1, int(np.argmax(o[k:k + 40])))].min()) for k in range(0, max(1, n - 39), 5))
    m5 = lambda a: np.convolve(a, np.ones(5) / 5, 'valid'); z = np.concatenate([[1], x, [1]]); z = np.flatnonzero(z); stop = int(np.diff(z).max() - 1)
    return dict(n=n, s5=((m5(x) - m5(v)) ** 2).sum() * n / max(1, n - 4), b5=((m5(best) - m5(v)) ** 2).sum() * n / max(1, n - 4), stop=stop, sq=((x - v) ** 2).sum(), bq=((best - v) ** 2).sum(), chg=(np.diff(x) != 0).sum(), bchg=(np.diff(best) != 0).sum(), jolt=np.abs(np.diff(x)).sum(), burst=pp, x=x, beh=(T - W), v=v.mean())
def load(S):
    A = collections.defaultdict(list)
    for l in sorted(os.listdir(S)):
        for q in stretches(f'{S}/{l}') or ():
            f = fig(*q); f['l'] = l
            for c in CL[q[0]]:
                if c[0] <= f['v'] < c[1]: A[q[0], c].append(f)
    return A
def summ(F):
    n = sum(f['n'] for f in F); x = np.concatenate([f['x'] for f in F]); b = np.concatenate([f['beh'] for f in F]); w = max(F, key=lambda f: f['burst'])
    return dict(n=n, k=len(F), dev=(sum(f['sq'] for f in F) / n) ** .5, dev5=(sum(f['s5'] for f in F) / n) ** .5, best5=(sum(f['b5'] for f in F) / n) ** .5, stop=sum(f['stop'] * f['n'] for f in F) / n, best=(sum(f['bq'] for f in F) / n) ** .5, chg=30 * sum(f['chg'] for f in F) / n, bchg=30 * sum(f['bchg'] for f in F) / n, jolt=sum(f['jolt'] for f in F) / max(1, sum(f['chg'] for f in F)),
                burst=sum(f['burst'] * f['n'] for f in F) / n, worst=w['burst'], at=w['l'], share={int(k): round(100 * float((x == k).mean())) for k in np.unique(x) if (x == k).mean() > .005}, beh=b.mean(), b99=np.percentile(b, 99))
def main():
    a = sys.argv[1:]; ref = None
    if a[0] == '--ref': ref, a = summ_all(a[1]), a[2:]
    for S in a:
        R = summ_all(S); print(os.path.basename(S.rstrip('/')))
        for (ax, c), r in sorted(R.items(), reverse=True):
            print(f'  {ax:6s} {c[0]}-{c[1]}: {r["k"]} stretches, {r["n"]} fields; dev {r["dev"]:.2f} (best {r["best"]:.2f}); dev5 {r["dev5"]:.2f} (best {r["best5"]:.2f}); stop {r["stop"]:.1f}; chg {r["chg"]:.1f} (best {r["bchg"]:.1f}), jolt {r["jolt"]:.2f}; burst {r["burst"]:.1f}, worst {r["worst"]:.0f} at {r["at"]}; share {r["share"]}; behind {r["beh"]:.1f}, 99% {r["b99"]:.0f}')
        if ref:
            bad = [(k, f, round(R[k][f], 2), round(ref[k][f], 2)) for k in R if k in ref and R[k]['n'] > 300 for f in ('dev', 'dev5', 'stop', 'burst') if R[k][f] > 1.03 * ref[k][f]]
            print('EVEN PASS' if not bad else 'EVEN FAIL: ' + '; '.join(f'{k[0]} {k[1][0]}-{k[1][1]} {f} {x} for {y}' for k, f, x, y in bad))
summ_all = lambda S: {k: summ(F) for k, F in load(S).items()}
if __name__ == '__main__': main()
