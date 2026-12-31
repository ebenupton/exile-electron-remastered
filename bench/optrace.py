#!/usr/bin/env python3
"""optrace.py TREE TRACE SLOT: every op of SLOT in an instruction trace (bench/worst10/w10cmds.py's): its own cycles, by routine, and the path its images took through the executor"""
import re, sys, collections, bisect, itertools
T, F, K = sys.argv[1], sys.argv[2], int(sys.argv[3], 16)
S = {m[1]: int(m[2]) for m in re.finditer(r"'(\w+)':(\d+)L?", open(T + '/build/sp/symbols.txt').read())}; tab = sorted((v, k) for k, v in S.items() if 0x8000 <= v < 0xC000); nm = lambda p: tab[bisect.bisect(tab, (p, '~')) - 1][1]
W = {S[a]: b for a, b in (('x_span', 'span'), ('xe_img', 'IMAGE'), ('ln_no', 'plain'), ('ln_g0', 'lines'), ('ln_o', '.cell to the plain loop'), ('ln_r', '.cell by lines'), ('xe_rn', 'cut by runs'), ('xe_cut', 'cut by columns'), ('qg_c', '.queued')) if a in S}
on = False
for ln in open(F):
    f = ln.split()
    if ln[0] == '#':
        if f[1] == 'm' and f[2] == 'xs' and int(f[4], 16) == K: on = True; d0 = None; tot = collections.Counter(); seq = []; head = f[3]; it = 0
        continue
    if not on: continue
    kv = dict(x.split('=') for x in f if '=' in x); p = int(f[1], 16); d0 = d0 or kv['I']
    if kv['I'] != d0 or kv['B'] == '7' and p >= 0x8000: it += int(kv['c']); continue
    if p == S['xr_7']:
        on = False; print(f"\nop at {head}: {sum(tot.values())} cycles its own ({sum(tot.values()) / 64:.0f} units), {it} interrupted or in the sheet's bank;", ', '.join(f'{a} {b}' for a, b in tot.most_common(14))); print('  ', ' '.join(f'{k}{"x" + str(n) if n > 1 else ""}' for k, n in ((k, len(list(g))) for k, g in itertools.groupby(seq)))); continue
    if kv['B'] == '5' or p < 0x8000: tot[nm(p) if p >= 0x8000 else 'main'] += int(kv['c'])
    if p in W and kv['B'] == '5': seq.append(W[p])
