#!/usr/bin/env python3
"""o4an.py BASESET VARSET [...MORESETS]: the o4 study's figures over the 108 windows (o4run.sh's runs, real time on elkx-o4).
Fields a loop as winan85 (like for like: loops from the fourth on where the man is at the same place in every set; mean over the random and
the worst windows; the base's worst 1% / 0.1% and each set on the same loops; each set's own worst 1% / 0.1%), then for each set the display
figures from the loggers: positions never shown (a publish that found its slot's last op not drawn: replaced; or dropped by sp_init), all /
the man's; ops half drawn (a display end during the op); lateness of each shown publish (publish -> the end of the op that drew it) in loop
boundaries (gfx_sync) and in fields; the waits (dw_bw publish waits, sp_dr loop-start drains): count and cycles a loop."""
import sys, os, re, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); S0 = os.path.join(os.path.dirname(H), 'build', 'stage', 'bench')
SETS = sys.argv[1:]; KIND = os.environ.get('KIND', 'w')   # (w: the 108 windows; b2, b4: those positions, lateness only: LATE=1)
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
SZ = dict(j=1, m=5, p=17, s=3, e=2, g=1, i=1, w=1, v=1, d=1, x=1)
def bl(d, n):
    f = f'{d}/{n}.bin'
    if not os.path.exists(f): return None
    rs = 20 + SZ[n]; r = np.fromfile(f, np.uint8); r = r[: len(r) // rs * rs].reshape(-1, rs)
    F = r[:, 0:4].copy().view('<u4')[:, 0].astype(np.int64); G = r[:, 4:12].copy().view('<u8')[:, 0].astype(np.int64)
    I = r[:, 12:20].copy().view('<u8')[:, 0].astype(np.int64); B = r[:, 20:]
    k = np.ones(len(G), bool); k[1:] = G[1:] != G[:-1]   # (a breakpoint's repeat)
    return F[k], G[k], I[k], B[k]
def bnd(d, G, X):
    """the loops' starts: gs_mx (j) if the set has it: the point every loop passes with its drain done or skipped.  A tail that comes between gfx_sync and the
    drain's own test draws what the drain would have waited for, and the drain is then rightly skipped: by gfx_sync such an op read a loop late (2026-12-24)"""
    r = bl(d, 'j'); return r[1] if r is not None and len(r[1]) else bounds(G, X)
def bounds(G, X):
    """the loop boundaries for lateness, one rule for every build: a loop starts for the player's eye when its start's drain (sp_dr) has
    ended, if it had one (X), else at gfx_sync (G).  (Until 2026-12-22 the drain's end was used only for a build that drains every loop, as
    the baseline does; one that skips the empty drains (P18) was measured from gfx_sync, and an op drawn by the drain read a loop late.)"""
    b = G.copy(); j = np.searchsorted(X, G); nxt = np.append(G[1:], np.iinfo(np.int64).max)
    ok = j < len(X); ok[ok] &= X[j[ok]] < nxt[ok]; b[ok] = X[j[ok]]; return b
def sd(st): return st if st.startswith('/') else f'{S0}/{KIND}-{st}'
def tree(st):
    c = open(f'{sd(st)}/tree').read().strip(); return c
def symsof(st): return sy(tree(st) + '/build/min/e/symbols.txt')
def wins(kind):
    if KIND != 'w': return [tuple(map(int, e.split(':'))) for e in open(f'{H}/' + dict(b2='gate-list.txt', b4='b4-list.txt')[KIND]).read().split() if ':' in e] if kind == 'rand' else []
    return [tuple(map(int, e.split(':'))) for e in open(f'{H}/win-{kind}.txt').read().split()]
def loadf(st, S, L):
    d = f'{sd(st)}/{L}'
    f = np.fromfile(d + '/fields.bin', dtype=np.uint16).astype(float)
    t = np.fromfile(d + '/trace', dtype=np.uint8); m = t.size // 0x459; t = t[:m * 0x459].reshape(m, 0x459)
    b = S['game_time'] + 1; p = np.stack([t[:, 0xE0 + S['object_stack_' + k] - b] for k in ('x', 'x_low', 'y', 'y_low')], 1)
    m = min(len(f), len(p)); return f[:m], p[:m]
# ---- fields a loop, like for like
if not os.environ.get('LATE'):
    Ss = {st: symsof(st) for st in SETS}
    rows = {'rand': [], 'worst': []}
    for kind in rows:
        for L, n in wins(kind):
            try: D = [loadf(st, Ss[st], L) for st in SETS]
            except Exception as ex: continue
            m = min(len(f) for f, p in D)
            for i in range(3, m):
                if all((D[0][1][i] == p[i]).all() for f, p in D[1:]) and max(f[i] for f, p in D) <= 60: rows[kind].append([f[i] for f, p in D])
    for k in rows: rows[k] = np.array(rows[k]).reshape(-1, len(SETS))
    allr = np.concatenate([rows['rand'], rows['worst']])
    def pc(a, b): return f"{b:.3f} ({100 * (b - a) / a:+.2f}%)"
    print(f"loops compared (the man in the same place in all {len(SETS)} sets): random {len(rows['rand'])}, worst windows {len(rows['worst'])}")
    print("fields a loop:        " + " | ".join(SETS))
    r = rows['rand']
    if len(r): print("mean, random windows: " + " | ".join([f"{r[:, 0].mean():.3f}"] + [pc(r[:, 0].mean(), r[:, j].mean()) for j in range(1, len(SETS))]))
    w = rows['worst']
    if len(w): print("mean, worst windows:  " + " | ".join([f"{w[:, 0].mean():.3f}"] + [pc(w[:, 0].mean(), w[:, j].mean()) for j in range(1, len(SETS))]))
    o = np.argsort(-allr[:, 0], kind='stable')
    for q, nm in ((0.01, '1%'), (0.001, '0.1%')):
        n = max(1, int(round(q * len(allr)))); s = allr[o[:n]]
        print(f"base's worst {nm} ({n} loops): " + " | ".join([f"{s[:, 0].mean():.3f}"] + [pc(s[:, 0].mean(), s[:, j].mean()) for j in range(1, len(SETS))]))
        own = [np.sort(allr[:, j])[::-1][:n].mean() for j in range(len(SETS))]
        print(f"own worst {nm}:            " + " | ".join([f"{own[0]:.3f}"] + [pc(own[0], own[j]) for j in range(1, len(SETS))]))
    print(f"most fields in a loop: " + " | ".join(f"{allr[:, j].max():.0f}" for j in range(len(SETS))))
# ---- display figures
def disp(st):
    symsp = sy(tree(st) + '/build/sp/symbols.txt')
    A = dict(pub=0, pub0=0, rep=0, rep0=0, drop=0, drop0=0, ops=0, ops0=0, torn=0, torn0=0, latl=[], latf=[], latl0=[], latf0=[], nw=0, wc=0, nd=0, dc=0, ndw=0, loops=0, unm=0)
    for kind in ('rand', 'worst'):
        for L, n in wins(kind):
            d = f'{sd(st)}/{L}'
            p, s, e, g, ii = (bl(d, k) for k in 'pseg' + 'i')
            if p is None or g is None: continue
            A['loops'] += len(g[0])
            ps = p[3][:, 0] & 15; rep = p[3][np.arange(len(ps)), 1 + ps] != 0
            A['pub'] += len(ps); A['pub0'] += (ps == 0).sum(); A['rep'] += rep.sum(); A['rep0'] += (rep & (ps == 0)).sum()
            m = min(len(s[0]), len(e[0])); sk = s[3][:m, 0]; ek = e[3][:m, 0]
            assert (sk == ek).all(), (st, L)
            torn = s[3][:m, 1] != e[3][:m, 1]
            A['ops'] += m; A['ops0'] += (sk == 0).sum(); A['torn'] += torn.sum(); A['torn0'] += (torn & (sk == 0)).sum()
            xx = bl(d, 'x'); gg = bnd(d, g[1], xx[1] if xx is not None else np.zeros(0, np.int64)); ig = ii[1] if ii is not None else np.zeros(0, np.int64)
            for k in range(16):
                P = np.nonzero((ps == k))[0]; O = np.nonzero(sk == k)[0]
                if not len(P): continue
                og = s[1][O]; nx = np.searchsorted(og, p[1][P], 'right')
                nxp = np.append(p[1][P][1:], np.iinfo(np.int64).max)
                for a, j in zip(P, nx):
                    if rep[a] if False else False: pass
                for idx, (a, j) in enumerate(zip(P, nx)):
                    if j >= len(O) or og[j] >= nxp[idx]:
                        # not drawn before the slot's next publish: replaced (counted at that publish) or dropped by sp_init, or the run's end
                        if idx + 1 < len(P) and rep[P[idx + 1]]: continue
                        if (ig > p[1][a]).any() and (j >= len(O) or ig[np.searchsorted(ig, p[1][a])] < (og[j] if j < len(O) else 1 << 62)):
                            A['drop'] += 1; A['drop0'] += k == 0
                        else: A['unm'] += 1
                        continue
                    if idx + 1 < len(P) and rep[P[idx + 1]] and og[j] >= p[1][P[idx + 1]]: continue
                    ee = O[j]; lf = e[0][ee] - p[0][a]; ll = np.searchsorted(gg, e[1][ee]) - np.searchsorted(gg, p[1][a])
                    A['latf'].append(lf); A['latl'].append(ll)
                    if k == 0: A['latf0'].append(lf); A['latl0'].append(ll)
            DX = []
            for a, b, cn, nn in (('d', 'x', 'dc', 'nd'), ('w', 'v', 'wc', 'nw')):
                W, V = bl(d, a), bl(d, b)
                if W is None or not len(W[1]): continue
                vi = np.searchsorted(V[1], W[1]); nxt = np.append(W[1][1:], np.iinfo(np.int64).max)
                ok = (vi < len(V[1])); ok[ok] &= V[1][vi[ok]] < nxt[ok]; ok &= W[1] > g[1][min(2, len(g[1]) - 1)]   # (paired; not the restored start's first loops)
                dt = (V[1][vi[ok]] - W[1][ok]) / 8.0
                if a == 'd': DX = list(zip(W[1][ok], V[1][vi[ok]]))
                if a == 'w' and DX:   # (sd_wt: a wait inside the loop start's drain is the drain's)
                    dd = np.array(DX); t = W[1][ok]; j = np.searchsorted(dd[:, 0], t) - 1; ind = (j >= 0) & (t < dd[np.maximum(j, 0), 1])
                    A['ndw'] += ind.sum(); dt = dt[~ind]
                A[cn] += dt.sum(); A[nn] += len(dt)
                if a == 'd' and 'sd_wt' not in symsp: A['ndw'] += (dt > 200).sum()
    return A
def hist(v, edges):
    v = np.asarray(v); out = []
    for lo, hi in edges:
        c = ((v >= lo) & (v <= hi)).sum() if hi is not None else (v >= lo).sum(); out.append(f"{lo}{'' if hi == lo else ('+' if hi is None else '-' + str(hi))}: {c} ({100 * c / max(1, len(v)):.2f}%)")
    return ", ".join(out)
for st in SETS:
    A = disp(st); L = max(1, A['loops'])
    print(f"\n== {st}: {A['loops']} loops logged, {A['pub']} publishes ({A['pub0']} the man's), {A['ops']} ops")
    print(f"positions never shown: replaced {A['rep']} ({100 * A['rep'] / max(1, A['pub']):.2f}%), the man's {A['rep0']} ({100 * A['rep0'] / max(1, A['pub0']):.2f}%); dropped by sp_init {A['drop']} (man {A['drop0']}); unmatched at the end {A['unm']}")
    print(f"ops half drawn: {A['torn']} ({100 * A['torn'] / max(1, A['ops']):.2f}%), the man's {A['torn0']} ({100 * A['torn0'] / max(1, A['ops0']):.2f}%)")
    for nm, ll, lf in (('all', A['latl'], A['latf']), ('man', A['latl0'], A['latf0'])):
        ll = np.array(ll); lf = np.array(lf)
        print(f"lateness ({nm}, {len(ll)} shown): loops {hist(ll, [(0, 0), (1, 1), (2, 2), (3, None)])}; max {ll.max() if len(ll) else 0}")
        print(f"   fields: mean {lf.mean():.2f}, {hist(lf, [(0, 0), (1, 1), (2, 2), (3, 4), (5, 9), (10, None)])}; p99 {np.percentile(lf, 99) if len(lf) else 0:.0f}, max {lf.max() if len(lf) else 0}")
    print(f"waits: publish {A['nw']} ({A['nw'] / L:.3f} a loop, {A['wc'] / L:.0f} cycles a loop, {A['wc'] / max(1, A['nw']):.0f} each); loop-start drain {A['nd']} calls, {A['dc'] / L:.0f} cycles a loop, {A['ndw']} that waited")
