#!/usr/bin/env python3
"""opsee.py DIR [LOOP SLOT]: bench/opblog.py's log of a run: the ops that took more than their images' charges, or that a display fell in; or those of one loop and slot"""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
D = sys.argv[1] + '/'; Q = tuple(map(int, sys.argv[2:4])); s, e, g = bl(D + 's.bin', 335), bl(D + 'e.bin', 4), bl(D + 'g.bin', 1); T = s[0].astype(np.int64); E = e[0].astype(np.int64); L = np.searchsorted(g[0].astype(np.int64), T)
N = 'n cl wl wh hc h f k cs q'.split()
for i in range(min(len(T), len(E))):
    r = s[1][i].astype(int); d = r[3]; R = [{n: int(r[15 + 32 * j + x]) for j, n in enumerate(N)} for x in (d, d ^ 1)]; u = (E[i] - T[i]) / 512; dis = (e[1][i, 1] - r[1]) & 255; ch = sum(x['cs'] for x in R if x['n']) + 9
    if Q and (L[i], r[0]) != Q: continue
    if Q or dis or u > ch + 45: print(f'loop {L[i]} slot {r[0]} took {u:.0f}' + (f' with {dis} display' if dis else '') + f', left {r[2]}, room {r[4]} jobs {r[5]} (then {e[1][i, 2]}, {e[1][i, 3]}), bands {r[6]}..{r[7]} ph {r[10]} {r[11]} cl_x {r[12]} w {r[13]}: ' + ' | '.join(('line %d ' % ((((x['wh'] << 8 | x['wl']) - (r[9] << 8 | r[8]) + 4096) & 0x1FFF) - 4096) + ' '.join(f'{k}={v:x}' for k, v in x.items())) for x in R))
