#!/usr/bin/env python3
"""pdrops.py NAME...: bench/pdrops.sh's sets side by side: particle requests ON THE SCREEN (within a square of the view, the original's test, worked out here alike for every build from the request's own place: fin13 asks that first and counts no other; the builds since P92 ask first whether the ring is full) refused at a full ring,
as a count and a share; those off it apart; by kind; by scene; the range from resampling whole scenes.  gate NAME REF: a build against the installed one on the same scenes: no more on the screen refused: PDROPS PASS.  trial NAME REF: the rule for a trial (the coordinator, 2026-12-25): FAIL if the
lower end of the 95% interval (whole scenes drawn again, 4,000 times) of its share refused less the installed one's is above 0"""
import sys, os, collections, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/pd-'; K = {0x00: 'plasma', 0x0B: 'jetpack', 0x16: 'explosion', 0x21: 'fireball', 0x2C: 'icer', 0x37: 'thruster', 0x42: 'gun aim', 0x4D: 'stars', 0x58: 'flask', 0x63: 'water', 0x6E: 'wind'}
OWN = {0x0B: 1, 0x16: 1, 0x21: 1, 0x2C: 1, 0x42: 1, 0x58: 1, 0x00: 1}       # (flags' bit 5, particle_tables + 6: the object's place; else its centre, or the caller's)
def scene(d):
    r = bl(d + '/r.bin', 10); g = bl(d + '/g.bin', 1); f = bl(d + '/f.bin', 1)
    if g is None: return None
    if r is None or not len(r[0]): return np.zeros((0, 4), int), len(g[0])
    a = r[1].astype(int); t = r[0].astype(np.int64); own = np.isin(a[:, 0], list(OWN)); X = np.where(own, a[:, 2], a[:, 4]); Y = np.where(own, a[:, 3], a[:, 5]); on = (((X - a[:, 6] + 1) & 255) < 9) & (((Y - a[:, 7] + 1) & 255) < 6); full = np.zeros(len(t), int)
    if f is not None and len(f[0]): full[np.searchsorted(t, f[0].astype(np.int64), 'right') - 1] = 1
    return np.stack([a[:, 0], on.astype(int), full, np.searchsorted(g[0].astype(np.int64), t)], 1), len(g[0])
def load(n): return {l: q for l in os.listdir(B + n) if os.path.isdir(f'{B}{n}/{l}') and (q := scene(f'{B}{n}/{l}')) is not None}
def tab(D, L): return np.array([[(D[l][0][:, 1] == 1).sum(), ((D[l][0][:, 1] == 1) & (D[l][0][:, 2] == 1)).sum(), ((D[l][0][:, 1] == 0) & (D[l][0][:, 2] == 1)).sum()] for l in L])
if __name__ == '__main__':
    A = sys.argv[1:]; Q = A[0] == 'trial'; G = A[0] == 'gate'; A = A[1:] if G or Q else A; D = {n: load(n) for n in A}; L = sorted(set.intersection(*[set(d) for d in D.values()]), key=int); W = np.random.default_rng(1).multinomial(len(L), np.ones(len(L)) / len(L), 4000); T = {n: tab(D[n], L) for n in A}; ref = T[A[-1] if G else A[0]]
    print(f'{len(L)} scenes, the same for all; loops ' + ', '.join(f'{n} {sum(D[n][l][1] for l in L)}' for n in A)); print('build'.ljust(14) + 'on screen: asked  refused   share  [resampled]     less the first: [resampled]        off screen refused')
    for n in A:
        q = T[n]; s = lambda w, z: 100 * (w @ z[:, 1]) / np.maximum(w @ z[:, 0], 1); lo, hi = np.percentile(s(W, q), [2.5, 97.5]); d = s(W, q) - s(W, ref); dl, dh = np.percentile(d, [2.5, 97.5]); o = np.ones((1, len(L))); print(n.ljust(14) + f'{q[:, 0].sum():16d} {q[:, 1].sum():8d}  {s(o, q)[0]:5.2f}%  [{lo:.2f}, {hi:.2f}]   {s(o, q)[0] - s(o, ref)[0]:+6.2f} [{dl:+.2f}, {dh:+.2f}]  {q[:, 2].sum():12d}')
    ks = [k for k in K if any(((D[n][l][0][:, 0] == k)).any() for n in A for l in L)]; print('refused on the screen, of asked, by kind'); print('  '.ljust(12) + ''.join(n.rjust(18) for n in A))
    for k in ks: print('  ' + K[k].ljust(10) + ''.join((lambda z: f'{int(((z[:, 1] == 1) & (z[:, 2] == 1)).sum())} of {int((z[:, 1] == 1).sum())}')(np.concatenate([D[n][l][0][D[n][l][0][:, 0] == k] for l in L])).rjust(18) for n in A))
    o = sorted(range(len(L)), key=lambda i: -max(T[n][i, 1] for n in A)); print('by scene, the most first'); [print('  ' + L[i].ljust(10) + ''.join(f'{T[n][i, 1]} of {T[n][i, 0]}'.rjust(18) for n in A)) for i in o[:14] if max(T[n][i, 1] for n in A)]
    if G: a, b = T[A[0]][:, 1].sum(), T[A[-1]][:, 1].sum(); print(f'PDROPS {"PASS" if a <= b and len(L) >= 112 else "FAIL"}: {A[0]} refuses {a} on the screen, {A[-1]} {b}, {len(L)} scenes'); sys.exit(a > b or len(L) < 112)
    if Q:
        z = lambda n: 100 * (W @ T[n][:, 1]) / np.maximum(W @ T[n][:, 0], 1); dl, dh = np.percentile(z(A[0]) - z(A[-1]), [2.5, 97.5]); bad = dl > 0 or len(L) < 112
        print(f'PDROPS TRIAL {"FAIL" if bad else "PASS"}: {A[0]} less {A[-1]}, on-screen share refused: [{dl:+.2f}, {dh:+.2f}] points; {len(L)} scenes'); sys.exit(bad)
