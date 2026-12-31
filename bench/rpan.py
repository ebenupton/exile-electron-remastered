#!/usr/bin/env python3
# rpan.py OUT.npz DIR [DIR...]: the hot set study's logs (RP=1 bench/mkblog.py: q, f, b, c, p, g) of one or more runs -> one row an image drawn (erase or draw of an op): image, path, size, op time, loop's fields
import sys, os, re, numpy as np
out = sys.argv[1]; dirs = sys.argv[2:]
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
def bl(f, n):
    rs = 20 + n; r = np.fromfile(f, np.uint8); r = r[: len(r) // rs * rs].reshape(-1, rs)
    F = r[:, 0:4].copy().view('<u4')[:, 0].astype(np.int64); G = r[:, 4:12].copy().view('<u8')[:, 0].astype(np.int64)
    k = np.ones(len(G), bool); k[1:] = G[1:] != G[:-1]
    return F[k], G[k], r[k][:, 20:]
def tables(tree):
    S = sy(tree + '/build/sp/symbols.txt'); X = open(tree + '/build/sp/SP.bin', 'rb').read(); g = lambda a, n: np.frombuffer(X[a - 0x8000:a - 0x8000 + n], np.uint8).astype(int)
    hs = g(S['sp_hs'], 128); nh = int(np.argmax(hs == 255)); hs = hs[:nh]; hp = g(S['sp_hp'], nh); hl = g(S['sp_hl'], 2 * nh); hh = g(S['sp_hh'], 2 * nh)
    W = (g(S['sprite_width_lookup'], 0x7D) >> 4) + 1; H = (g(S['sprite_height_lookup'], 0x7D) >> 3) + 1
    iv = []   # (start, end, hot, sprite, palette, across, alignment)
    for n in range(nh):
        s = hs[n] & 127
        for v in (0, 1): a = hl[2 * n + v] | hh[2 * n + v] << 8; iv.append((a, a + ((W[s] + v + 1) // 2) * H[s], 1, s, hp[n], hs[n] >> 7, v))
    sl = g(S['sp_sl'], 0x7D); sh = g(S['sp_sh'], 0x7D) & 0xBF; sa = sorted((sl[s] | sh[s] << 8, s) for s in range(0x7D) if sh[s])
    hiv = sorted(iv); return S, W, H, hiv, sa, g(S['sp_xt'], 16)
BIG6 = lambda S: 'bg_fd' in S
NB = lambda S: 6 if BIG6(S) else 4      # (the pool's places)
rows = []; pub = []; mxt = 0; nloops = 0; lf = []
for di, d in enumerate(dirs):
    tree = open(d + '/tree').read().strip() if os.path.exists(d + '/tree') else open(os.path.dirname(d) + '/tree').read().strip()
    S, W, H, hiv, sa, xt = tables(tree)
    qF, qG, q = bl(d + '/q.bin', (296 + 3 * NB(S)) if 'bk_s' in S else 296); fF, fG, f = bl(d + '/f.bin', 5); gF, gG, g = bl(d + '/g.bin', 1)
    m = min(len(qG), len(fG)); qF, qG, q, fF, fG, f = qF[:m], qG[:m], q[:m], fF[:m], fG[:m], f[:m]
    assert (q[:, 0] == f[:, 0]).all() and (fG >= qG).all(), d
    k = q[:, 0].astype(int); dd = q[:, 1].astype(int); torn = q[:, 4] != f[:, 1]; mx = q[:, 5] >> 7; dur = (fG - qG) / 8.0
    mxt += int((np.diff(mx.astype(int)) != 0).sum())
    jg0 = q[:, 6].astype(int); jg1 = f[:, 2].astype(int); xb0 = q[:, 3].astype(int); lc = q[:, 2].astype(int)
    ctp = q[:, 8:24].astype(int); A = {n: q[:, 40 + 32 * i: 72 + 32 * i].astype(int) for i, n in enumerate(("n", "f", "hc", "cpl", "cph", "h", "ct", "k"))}
    lp = np.searchsorted(gG, qG) - 1; fl = np.diff(gF); nl = len(fl); ok = (lp >= 3) & (lp < nl); fld = np.where(ok, fl[np.clip(lp, 0, nl - 1)], 0)   # (the restored start's first loops left out, as o4an)
    lf.append(np.stack([np.full(nl - 3, di), np.arange(3, nl), fl[3:]], 1)); nloops += nl - 3
    ix = np.arange(m); hst = np.array([a for a, *_ in hiv]); hinf = np.array(hiv); sst = np.array([a for a, _ in sa]); ssp = np.array([s for _, s in sa]); inv = {int(v): i for i, v in enumerate(xt)}
    for role in (0, 1):
        r = dd ^ role; n = A['n'][ix, r]; ff = A['f'][ix, r]; hc = A['hc'][ix, r]; cp = A['cpl'][ix, r] | A['cph'][ix, r] << 8; hot = (ff >> 7) & 1
        use = (n > 0) & ok
        j = np.clip(np.searchsorted(hst, cp, 'right') - 1, 0, len(hst) - 1); hok = (cp >= hinf[j, 0]) & (cp < hinf[j, 1])
        bf = np.zeros(m, bool) if 'bk_s' not in S else (hot == 1) & (A['k'][ix, r] >= 0x80) & (A['k'][ix, r] < 0x90); bi = np.where(A['k'][ix, r] >= (0x88 if BIG6(S) else 0x84), A['k'][ix, r] & 3, A['k'][ix, r] & 7) % NB(S)   # (E42, E43: an image in the pool: hot/bf.6502)
        assert (hok | bf | (hot == 0) | ~use).all(), (d, 'a hot record outside every rectangle')
        js = np.clip(np.searchsorted(sst, cp, 'right') - 1, 0, len(sst) - 1)
        spr = np.where(hot == 1, hinf[j, 3], ssp[js]); ac = np.where(hot == 1, hinf[j, 5], ff & 1)
        cti = np.array([inv.get(int(v), 0) for v in A["ct"][ix, r]], dtype=int); pal = np.where(hot == 1, hinf[j, 4], ctp[ix, cti])
        man = (hot == 1) & (spr < 8) & ((pal == 0x3E) | (pal == 0x33)); pal = np.where(man, np.where(mx == 1, 0x33, 0x3E), pal)
        odd = np.where(hot == 1, hinf[j, 6], np.where(ac == 1, (A['k'][ix, r] - W[spr]) & 1, A['k'][ix, r] & 1))
        if bf.any(): bs, bp, ba = (q[ix, 296 + NB(S) * i + bi].astype(int) for i in range(3)); spr, pal, ac, odd = np.where(bf, bs, spr), np.where(bf, bp, pal), np.where(bf, ba & 1, ac), np.where(bf, ba >> 4, odd)
        other = A['n'][ix, r ^ 1] > 0
        rows.append(np.stack([np.full(m, di), lp, fld, k, np.full(m, role), spr, pal, ac, odd, hot, n, hc, dur, torn, other, jg0 - jg1, xb0, lc, ix], 1)[use])
    # the records' building: dw_bs -> the next dw_mark of the slot; hot / sheet by q_all between them
    try:
        bF, bG, b = bl(d + '/b.bin', 1); pF, pG, p = bl(d + '/p.bin', 17); cF, cG, c = bl(d + '/c.bin', 5)
        jb = np.searchsorted(bG, cG, 'right') - 1; jp = np.searchsorted(pG, cG); okc = (jb >= 0) & (jp < len(pG)); jb, jp, cc = jb[okc], jp[okc], c[okc]
        dt = (pG[jp] - bG[jb]) / 8.0; kind = np.where(cc[:, 4] != 0, 2, 1)      # (2 hot, 1 sheet)
        pub.append(np.stack([kind, dt, np.searchsorted(gG, bG[jb]) - 1], 1))
    except FileNotFoundError: pass
R = np.concatenate(rows); P = np.concatenate(pub) if pub else np.zeros((0, 3)); LF = np.concatenate(lf)
np.savez_compressed(out, R=R, P=P, LF=LF, cols="run loop fields slot role sprite palette across odd hot n lines dur torn other jobs xb lc op".split(), mxt=mxt, nloops=nloops, dirs=[os.path.basename(d.rstrip("/")) for d in dirs])
print(f"{out}: {len(dirs)} runs, {nloops} loops, mean {LF[:, 2].mean():.3f} fields a loop; {len(R)} images drawn ({R[:, 9].mean() * 100:.1f}% hot), the man's block turned {mxt} times")
