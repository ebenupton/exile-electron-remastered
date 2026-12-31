#!/usr/bin/env python3
"""budget.py SETDIR [xb]: does the tail's budget follow the clock?  (BT=1 runs: bench/mkblog.py.)  For each op: the budget it began with and the one it left, its records' modelled cost, its
length by the clock; by who it was (the man, the others) and how it was started; then the budget against the clock where the next op begins."""
import sys, os, re, numpy as np, collections
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))   # the repository
D = sys.argv[1]
def bl(f, n):
    rs = 20 + n; r = np.fromfile(f, np.uint8); r = r[:len(r) // rs * rs].reshape(-1, rs); G = r[:, 4:12].copy().view('<u8')[:, 0].astype(np.int64)
    k = np.ones(len(G), bool); k[1:] = G[1:] != G[:-1]; return G[k], r[k][:, 20:].astype(int)
T = []
for l in sorted((x for x in os.listdir(D) if x.isdigit()), key=int):
    d = f'{D}/{l}'; q, f, tc, ta = bl(d + '/bq.bin', 9 + 32 * 12), bl(d + '/bf.bin', 4), bl(d + '/tc.bin', 3), bl(d + '/ta.bin', 2); m = min(len(q[0]), len(f[0])); pt = -1
    for i in range(m):
        v = q[1][i]; e = v[3]; w = np.searchsorted(tc[0], q[0][i], 'right') - 1; a = np.searchsorted(ta[0], q[0][i], 'right') - 1; n = v[9:41]; cs = v[9 + 32 * 11:]; hot = v[9 + 32 * 6:]
        T.append((int(l), i, v[2], v[0], f[1][i][0], sum(cs[r] for r in (e, e ^ 1) if n[r]), all(cs[r] for r in (e, e ^ 1) if n[r]), (f[0][i] - q[0][i]) / 512, (f[1][i][1] - v[1]) & 255, ta[1][a][0] - (q[0][i] - ta[0][a]) / 512 if v[1] == ta[1][a][1] else -1, w, int(w == pt), max(0, int(tc[1][w][0])), all(hot[r] & 0x80 for r in (e, e ^ 1) if n[r]))); pt = w
T = np.array(T, float); np.save(ROOT + '/build/stage/budget.npy', T)
P = lambda v: ' '.join(f'{x:6.0f}' for x in np.percentile(v, [1, 10, 50, 90, 99])) if len(v) else '-'
S, B0, B1, C, CK, DU, TN, RL, W, NX = (T[:, i] for i in (2, 3, 4, 5, 6, 7, 8, 9, 10, 11)); man = S == 0; ok = (TN == 0) & (CK > 0)
print(f'{len(T)} ops, {man.sum()} the man\'s'); print('                                                        1%    10%    50%    90%    99%')
for nm, k in (("the man's, costed, no display in it", man & ok), ("  of them that left 0", man & ok & (B1 == 0) & (B0 > 0)), ("  of them that did not", man & ok & (B1 > 0)), ("the others', costed, no display in it", ~man & ok)):
    print(f'{nm} ({k.sum()})'); print('    length by the clock                              ', P(DU[k])); print('    modelled cost                                    ', P(C[k])); print('    taken from the budget                            ', P((B0 - B1)[k])); print('    taken from the budget - length                   ', P((B0 - B1 - DU)[k])); print('    modelled cost - length                           ', P((C - DU)[k]))
nx = np.roll(NX, -1) > 0; af = np.where(np.roll(man, 1) & (NX > 0) & (RL >= 0))[0]; print(f"ops right behind the man's in a tail ({len(af)}): budget", P(B0[af])); print('    by the clock                                     ', P(RL[af])); print('    clock - budget                                   ', P((RL - B0)[af])); z = af[B0[af] == 0]; print(f'    of them with 0 in the budget: {len(z)}; by the clock', P(RL[z])); print('    torn', int((TN[af] > 0).sum()), 'of them with 0', int((TN[z] > 0).sum()))
print("the man's ops with a display in them:", int((TN[man] > 0).sum())); j = [i for i in z[:200] if RL[i] > 100][:6]
for i in j: print('  trace: scene %d op %d: the man\'s began with %d, modelled %d, took %.0f by the clock, left %d; the next (slot %d) began with %d, %.0f by the clock' % (T[i - 1][0], T[i - 1][1], B0[i - 1], C[i - 1], DU[i - 1], B1[i - 1], S[i], B0[i], RL[i]))
