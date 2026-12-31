#!/usr/bin/env python3
"""imgcv.py PT.npz WIN.npz [FOLDS]: is there a better hot set than hot/hotuse.json's, for scenes it was not picked on?  Each image's saving per run (bench/rprank.py's cost
model, bench/rpan.py's draws), in the composite 'd' (the mean loop, the pieces' worst 1%, the worst windows, the windows' worst 1%: a vote each, as cycles a field).
Swaps from the current set, one image in for the cheapest that makes its room, are taken only if they gain in at least AGREE of the training folds.
Every run is held out once.  Prints in-sample and held-out gains for each AGREE, against the current set and against a free re-rank."""
import sys, os, io, json, contextlib, subprocess, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PT, WIN = sys.argv[1:3]; F = int(sys.argv[3]) if len(sys.argv) > 3 else 6
src = open(R + '/bench/rprank.py').read().split('# ---- the weightings')[0]; sys.argv = ['rprank.py', PT, WIN, '/tmp']; ns = {'__file__': R + '/bench/rprank.py', '__name__': 'x'}
src = src.replace("os.makedirs(OUT, exist_ok=True)", "pass")
with contextlib.redirect_stdout(io.StringIO()): exec(src, ns)
D, DIRS, delta = ns['D'], ns['DIRS'], ns['delta']; worst = {e.split(':')[0] for e in open(R + '/bench/win-worst.txt').read().split() if ':' in e}
sys.path.insert(0, R + '/hot/sprites'); import spdata as SD
def key(X, c): s = X[:, c['sprite']].astype(int); p = X[:, c['palette']].astype(int); return s * 65536 + np.where((s < 8) & (p == 0x33), 0x3E, p) * 256 + X[:, c['across']].astype(int)
def size(s): w = (SD.tab('sprite_width_lookup', s) >> 4) + 1; h = (SD.tab('sprite_height_lookup', s) >> 3) + 1; return ((w + 1) // 2 + (w + 2) // 2) * h, ((w + 2) // 2) * h
cur = {tuple(x) for x in json.loads(subprocess.run(['python3', R + '/hot/mksp.py', 'pick'], capture_output=True, text=True).stdout)['hot']}
# per population: a matrix run x image of cycles saved, the loops a run counts, the population's fields a loop
pops = []; keys = {}
def pop(X, c, dl, LF, sel, loops):
    k = key(X, c); u = [keys.setdefault(int(q), len(keys)) for q in np.unique(k)]; m = dict(zip(np.unique(k), u)); nr = int(LF[:, 0].max()) + 1
    A = np.zeros((nr, 1200)); np.add.at(A, (X[sel, c['run']].astype(int), np.array([m[q] for q in k[sel]], int)), dl[sel]); n = np.bincount(LF[loops, 0].astype(int), minlength=nr); f = np.bincount(LF[loops, 0].astype(int), LF[loops, 2], minlength=nr); pops.append((A, n, f))
X, _, LF, c, *_ = D['b1']; dl = delta(X, c); th = np.sort(LF[:, 2])[::-1][max(1, round(.01 * len(LF))) - 1]
pop(X, c, dl, LF, np.ones(len(X), bool), np.ones(len(LF), bool)); pop(X, c, dl, LF, X[:, c['fields']] >= th, LF[:, 2] >= th)
X, _, LF, c, *_ = D['win']; dl = delta(X, c); th = np.sort(LF[:, 2])[::-1][max(1, round(.01 * len(LF))) - 1]; isw = np.array([r in worst for r in DIRS[WIN]])
pop(X, c, dl, LF, isw[X[:, c['run']].astype(int)], isw[LF[:, 0].astype(int)]); pop(X, c, dl, LF, X[:, c['fields']] >= th, LF[:, 2] >= th)
K = len(keys); IK = {v: (k >> 16, k >> 8 & 255, k & 1) for k, v in keys.items()}; by = np.array([size(IK[i][0])[0] + 6 for i in range(K)]); ok = np.array([size(IK[i][0])[1] <= 256 for i in range(K)]); man = np.array([IK[i][0] < 8 for i in range(K)])
C0 = np.array([IK[i] in cur for i in range(K)])
def worth(folds):
    """each image's composite worth over the runs whose fold is in FOLDS: cycles saved a field of the population, a vote a population"""
    v = np.zeros(K); 
    for A, n, f in pops:
        s = np.isin(np.arange(len(n)) % F, folds)
        if f[s].sum() > 0: v += A[s][:, :K].sum(0) / f[s].sum() / 4
    return v
def swaps(tr, agree):
    S = C0.copy(); per = np.array([worth([q]) for q in tr]); v = worth(tr); room = 2
    for _ in range(40):
        best = None; outs = [o for o in np.nonzero(S & ~man)[0]]; outs.sort(key=lambda o: v[o] / by[o])
        for i in np.nonzero(~S & ok & ~man & (v > 0))[0]:
            for w in range(1, 7):
                o = outs[:w] if w > 1 else None
                if o is None:
                    for x in outs[:40]:
                        if by[x] + room >= by[i]:
                            g = v[i] - v[x]
                            if g > 0 and (per[:, i] - per[:, x] >= 0).sum() >= agree and (best is None or g > best[0]): best = (g, i, [x])
                            break
                elif by[o].sum() + room >= by[i]:
                    g = v[i] - v[o].sum()
                    if g > 0 and (per[:, i] - per[:, o].sum(1) >= 0).sum() >= agree and (best is None or g > best[0]): best = (g, i, list(o))
                    break
        if best is None: break
        g, i, o = best; S[i] = True; S[o] = False; room += by[o].sum() - by[i]
    return S
def free(tr):
    v = worth(tr); S = man & C0; cap = by[C0].sum() + 2 - by[S].sum(); n = 127 - S.sum()
    for i in np.argsort(-v / (by + 20)):
        if man[i] or not ok[i] or v[i] <= 0 or by[i] > cap or n == 0: continue
        S[i] = True; cap -= by[i]; n -= 1
    return S
if __name__ == '__main__':
    allf = list(range(F)); base = lambda fo: worth(fo) @ C0; tot = worth(allf); print(f'{K} images drawn; {C0.sum()} hot; the hot set saves {tot @ C0:.1f} cycles a field (composite), what is left {tot @ ~C0:.1f}')
    for nm, pick in [('free re-rank', free)] + [(f'swaps agreed by {a} of {F - 1} folds', lambda tr, a=a: swaps(tr, min(a, len(tr)))) for a in range(F - 4, F)]:
        ins, out, ch = [], [], []
        for q in allf:
            tr = [x for x in allf if x != q]; S = pick(tr); ins.append(worth(tr) @ S - base(tr)); out.append(worth([q]) @ S - base([q])); ch.append((S & ~C0).sum())
        print(f'{nm:34s} images in {np.mean(ch):4.1f}; gain, cycles a field: in-sample {np.mean(ins):+7.1f}; HELD OUT {np.mean(out):+7.1f}  by fold ' + ' '.join(f'{x:+.0f}' for x in out))
