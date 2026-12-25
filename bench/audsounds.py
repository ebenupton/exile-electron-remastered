#!/usr/bin/env python3
"""audsounds.py REF NAME...: the same sounds in two builds (bench/audio.sh; the measuring builds, the same game), by their number in each scene: from the game's start of a sound to the first write of the divider whose tick began after it; and the ticks missed or doubled"""
import sys, os, io, contextlib, numpy as np
A_ = sys.argv[1:]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.argv = ['x', A_[0], A_[0]]
with contextlib.redirect_stdout(io.StringIO()): import audio as U
T = U.T
def lat(b):
    R = {}
    for l in os.listdir(U.B + b):
        if not os.path.exists(f'{U.B}{b}/{l}/ok'): continue
        K, A = U.rd(f'{U.B}{b}/{l}'); z = np.array([T(x) for x in K[10]]); z = z[np.r_[True, np.diff(z) > 60]] if len(z) else z; u = np.sort(np.r_[[T(x) for x in K[1]], z]); w = np.array([T(x) for x in K[5]]); o = []; e = np.sort(np.r_[[T(x) for x in K[2]], [T(x) for x in K[4]]])
        for q in (T(x) for x in K[9]): i = np.searchsorted(u, q); j = np.searchsorted(w, u[i]) if i < len(u) else len(w); o.append((w[j] - q) / 312.5 if j < len(w) else np.nan)
        c = np.diff(np.searchsorted(e, w)); R[l] = (np.array(o), int((c != 1).sum()))
    return R
R = lat(A_[0]); v = np.concatenate([x[0] for x in R.values()]); v = v[~np.isnan(v)]; print(f'{A_[0]}: {len(v)} sounds, first written after {v.mean():.3f} fields on average; writes with no tick of their own or two: {sum(x[1] for x in R.values())}')
for n in A_[1:]:
    Q = lat(n); D = []; W = []
    for l in R:
        if l in Q: m = min(len(R[l][0]), len(Q[l][0])); d = Q[l][0][:m] - R[l][0][:m]; D += list(d); W.append((float(np.nansum(d > .5)), l))
    D = np.array(D); D = D[~np.isnan(D)]; v = np.concatenate([x[0] for x in Q.values()]); v = v[~np.isnan(v)]; W.sort(reverse=True)
    print(f'{n}: {len(v)} sounds, after {v.mean():.3f}; the same sound less {A_[0]}: mean {D.mean():+.4f} fields; a field later {100 * (D > .5).mean():.2f}%, sooner {100 * (D < -.5).mean():.2f}%, within a tenth {100 * (abs(D) < .1).mean():.1f}%; ticks not one: {sum(x[1] for x in Q.values())}; most late in {[(l, int(c)) for c, l in W[:4]]}')
