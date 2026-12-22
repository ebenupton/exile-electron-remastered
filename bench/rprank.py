#!/usr/bin/env python3
# rprank.py B1.npz WIN.npz OUTDIR: the hot set's re-rank: the cost model fitted on the ops' measured times, each image's benefit of being hot under the weightings, the use files (OUTDIR/hotuse-*.json) and the table (OUTDIR/rank.json)
import sys, os, json, re, numpy as np, collections
B1, WIN, OUT = sys.argv[1:4]; here = os.path.dirname(os.path.abspath(__file__)); os.makedirs(OUT, exist_ok=True)
def load(f):
    Z = np.load(f, allow_pickle=True); c = {n: i for i, n in enumerate(Z['cols'])}; DIRS[f] = [str(x) for x in Z['dirs']]; return Z['R'], Z['P'], Z['LF'], c, int(Z['mxt']), int(Z['nloops'])
DIRS = {}
D = {'b1': load(B1), 'win': load(WIN)}
def start(f): return np.array([int(x) + 1 if x.isdigit() else 0 for x in DIRS[f]])   # (a piece's first loop in the playthrough: its position's + 1)
# ---- the cost model, from "pure" ops (not torn; one image, or an erase and a draw of the same size by the same path): the median time of each
# (path, the man's slot or another's, columns, lines, one or two images) cell with 8 samples or more; an image's cost = a + b x bytes by path
# and slot class, fitted to the cells' medians (weight: the root of the samples).  The man's sheet images are too few to fit: the others' line
import collections as _c
def pure(R, c):
    key = R[:, c['run']] * 10000000 + R[:, c['op']]; o = np.argsort(key, kind='stable'); R = R[o]; u, idx, cnt = np.unique(key[o], return_index=True, return_counts=True); out = []
    A = R[idx[cnt == 1]]; out.append((A[A[:, c['torn']] == 0], 1)); two = idx[cnt == 2]; A = R[two]; B = R[two + 1]
    same = (A[:, c['hot']] == B[:, c['hot']]) & (A[:, c['n']] == B[:, c['n']]) & (A[:, c['lines']] == B[:, c['lines']]) & (A[:, c['torn']] == 0); out.append((A[same], 2)); return out, len(u), float(R[:, c['torn']].mean())
cells = _c.defaultdict(list); nops = 0
for k in D:
    pr, n, _ = pure(D[k][0], D[k][3]); nops += n; c = D[k][3]
    for A, m in pr:
        for r in A: cells[(int(r[c['hot']]), int(r[c['slot']] == 0), int(r[c['n']]), int(r[c['lines']]), m)].append(r[c['dur']])
model = dict(ops=nops, pure=sum(len(v) for v in cells.values()), cells=[]); CO = {}
for hot in (1, 0):
    for man in (1, 0):
        rows = [(k, float(np.median(v)), len(v)) for k, v in cells.items() if k[0] == hot and k[1] == man and len(v) >= 8]
        if len(rows) < 6: continue
        X = np.array([[k[4], k[4] * k[2] * k[3]] for k, _, _ in rows], float); y = np.array([m for _, m, _ in rows]); w = np.sqrt([n for *_, n in rows])
        co = np.linalg.lstsq(X * w[:, None], y * w, rcond=None)[0]; CO[(hot, man)] = co
        model[('hot' if hot else 'sheet') + ('_man' if man else '_other')] = dict(a=float(co[0]), b=float(co[1]), cells=len(rows), samples=int(sum(n for *_, n in rows)), err=float(np.median(abs(X @ co - y) / y)))
        model['cells'] += [dict(hot=hot, man=man, cols=k[2], lines=k[3], images=k[4], median=m, n=n, model=float(np.array([k[4], k[4] * k[2] * k[3]]) @ co)) for k, m, n in rows]
if (0, 1) not in CO: CO[(0, 1)] = CO[(0, 0)]; model['sheet_man'] = dict(model['sheet_other'], note="the others' line: too few of the man's")
P = np.concatenate([D[k][1] for k in D]); pc = {k: float(np.median(P[P[:, 0] == k][:, 1])) for k in (1, 2)}; dpub = pc[1] - pc[2]
model.update(publish_sheet=pc[1], publish_hot=pc[2], publishes=[int((P[:, 0] == 1).sum()), int((P[:, 0] == 2).sum())])
def delta(R, c):
    man = R[:, c['slot']] == 0; by = R[:, c['n']] * R[:, c['lines']]
    d = np.where(man, (CO[(0, 1)][0] - CO[(1, 1)][0]) + (CO[(0, 1)][1] - CO[(1, 1)][1]) * by, (CO[(0, 0)][0] - CO[(1, 0)][0]) + (CO[(0, 0)][1] - CO[(1, 0)][1]) * by)
    return np.maximum(d, 0) + dpub * (R[:, c['role']] == 1)
# ---- the weightings
wins = {k: [tuple(map(int, e.split(':'))) for e in open(f'{here}/win-{k}.txt').read().split() if ':' in e] for k in ('rand', 'worst', 'all')}
inwin = np.zeros(200000, bool)
for L, n in wins['all']: inwin[L:L + n + 1] = True
def keyof(R, c):
    s = R[:, c['sprite']].astype(int); p = R[:, c['palette']].astype(int); p = np.where((s < 8) & (p == 0x33), 0x3E, p); return s * 65536 + p * 256 + R[:, c['across']].astype(int)
T = collections.defaultdict(lambda: collections.Counter()); tot = collections.Counter()
def acc(name, R, c, w, dl):
    k = keyof(R, c); sh = R[:, c['hot']] == 0
    for sfx, m in (('', w > 0), ('_s', (w > 0) & sh)):
        u, inv = np.unique(k[m], return_inverse=True); v = np.bincount(inv, (w * dl)[m])
        for a, b in zip(u, v): T[int(a)][name + sfx] += float(b)
R, _, LF, c, mxt_b1, nl_b1 = D['b1']; dl = delta(R, c); f = R[:, c['fields']]; st = start(B1); lp = R[:, c['loop']].astype(int) + st[R[:, c['run']].astype(int)]; LF = LF.copy(); LF[:, 1] += st[LF[:, 0].astype(int)]
th = np.sort(LF[:, 2])[::-1][max(1, round(0.01 * len(LF))) - 1]; n1 = int((LF[:, 2] >= th).sum())
norm = {'a': nl_b1, 'b': float(LF[:, 2].sum()), 'bx': float(LF[~inwin[LF[:, 1].astype(int)], 2].sum()), 'c1': n1}
FM = {'a': float(LF[:, 2].mean()), 'c1': float(LF[LF[:, 2] >= th, 2].mean())}      # (the mean fields a loop of each population)
acc('a', R, c, np.ones(len(R)), dl); acc('b', R, c, f, dl); acc('bx', R, c, f * ~inwin[np.clip(lp, 0, 199999)], dl); acc('c1', R, c, (f >= th) * 1.0, dl)
Rw, _, LFw, cw, mxt_w, nl_w = D['win']; dlw = delta(Rw, cw); nr = len(wins['rand'])   # (bench/rpan.py's runs are in the directories' order: sorted by name; map by the tree's list)
runs = DIRS[WIN]; worstset = {str(L) for L, _ in wins['worst']}; isw = np.array([r in worstset for r in runs])
wr = isw[Rw[:, cw['run']].astype(int)]; fw = Rw[:, cw['fields']]
thw = np.sort(LFw[:, 2])[::-1][max(1, round(0.01 * len(LFw))) - 1]
norm.update(c2=int(isw[LFw[:, 0].astype(int)].sum()), wa=nl_w, wb=float(LFw[:, 2].sum()), w1=int((LFw[:, 2] >= thw).sum()))
FM.update(c2=float(LFw[isw[LFw[:, 0].astype(int)], 2].mean()), w1=float(LFw[LFw[:, 2] >= thw, 2].mean()), wa=float(LFw[:, 2].mean()))
acc('c2', Rw, cw, wr * 1.0, dlw); acc('wa', Rw, cw, np.ones(len(Rw)), dlw); acc('wb', Rw, cw, fw, dlw); acc('w1', Rw, cw, (fw >= thw) * 1.0, dlw)
# ---- draws by path, alignment (the whole recording; the windows)
cnt = collections.defaultdict(lambda: collections.Counter())
for nm, (RR, _, _, cc, _, _) in D.items():
    k = keyof(RR, cc); h = RR[:, cc['hot']].astype(int); o = RR[:, cc['odd']].astype(int); by = RR[:, cc['n']] * RR[:, cc['lines']]
    for tag, sel in (('hot', h == 1), ('sheet', h == 0), ('odd0', o == 0), ('odd1', o == 1)):
        u, n = np.unique(k[sel], return_counts=True)
        for a, b in zip(u, n): cnt[int(a)][f'{nm}_{tag}'] += int(b)
    u, inv = np.unique(k, return_inverse=True); v = np.bincount(inv, by)
    for a, b in zip(u, v): cnt[int(a)][f'{nm}_bytes'] += float(b)
rows = []
for k in sorted(set(T) | set(cnt)):
    t = T[k]; r = dict(sprite=k >> 16, palette=(k >> 8) & 255, across=k & 1, **{n: t[n] / norm[n] for n in norm}, **{n + '_s': t[n + '_s'] / norm[n] for n in norm}, **cnt[k]); 
    for sfx in ('', '_s'):      # (c: the heavy frames only; d: the composite: each population's saving in cycles a field of its loops, averaged)
        r['c' + sfx] = (r['c1' + sfx] / FM['c1'] + r['c2' + sfx] / FM['c2'] + r['w1' + sfx] / FM['w1']) / 3; r['d' + sfx] = (r['a' + sfx] / FM['a'] + r['c1' + sfx] / FM['c1'] + r['c2' + sfx] / FM['c2'] + r['w1' + sfx] / FM['w1']) / 4; r['e' + sfx] = (5 * r['a' + sfx] / FM['a'] + r['c1' + sfx] / FM['c1'] + r['c2' + sfx] / FM['c2'] + r['w1' + sfx] / FM['w1']) / 8     # (e: the mean loop counted five times)
        r['f' + sfx] = (5 * r['a' + sfx] / FM['a'] + r['c1' + sfx] / FM['c1']) / 6       # (f: e without the windows: for the split-half check)
    rows.append(r)
json.dump(dict(model=model, norm=norm, fm=FM, fields_1pc_b1=float(th), fields_1pc_win=float(thw), mx_turns=dict(b1=mxt_b1, win=mxt_w), rows=rows), open(f'{OUT}/rank.json', 'w'))
for nm in ('a', 'b', 'bx', 'c', 'd', 'e', 'f', 'wb'):   # (hot/mksp.py reads 'bytes' as the image's worth: here the cycles a loop its being hot saves, x 1e6)
    json.dump({'log': f'{B1} {WIN}', 'weight': nm, 'use': [dict(sprite=r['sprite'], palette=r['palette'], across=r['across'], bytes=round(r[nm] * 1e6), images=r.get('b1_hot', 0) + r.get('b1_sheet', 0)) for r in sorted(rows, key=lambda r: -r[nm]) if r[nm] > 0]}, open(f'{OUT}/hotuse-{nm}.json', 'w'), indent=0)
print(json.dumps({k: v for k, v in model.items() if k != 'cells'}, indent=1)); print(norm, 'worst 1% from', th, thw)
print('mean fields a loop:', FM)
for nm in ('a', 'b', 'c1', 'c2', 'w1', 'wa', 'c', 'd'):
    print(f"{nm}: being hot saves {sum(r[nm] - r[nm + '_s'] for r in rows):.0f} cycles a loop now; the draws still on the sheet would save {sum(r[nm + '_s'] for r in rows):.0f} more" + (" (a loop weighted by its fields)" if nm == 'b' else ""))
