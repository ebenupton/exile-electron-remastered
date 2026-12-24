#!/usr/bin/env python3
"""ring.py OUT E768: play.sh's run with END='romm 1 a000 1000': the recorder's own ring against the emulator's log: is every field there with the start that was written, and by how much its idea of the writes' place differs from the truth (us)"""
import sys, re, numpy as np
O, E = sys.argv[1], int(sys.argv[2]); h = re.search(r'romm 1 a000 1000: @m ([0-9a-f]+)', open(O + '/log').read())[1]; b = bytes.fromhex(h); r = {n: b[256 * k:256 * k + 256] for k, n in enumerate('tl th sl sh f2 f3 x y j p b l g pl ph k'.split())}
G = [v for v in (list(map(int, x.split())) for x in open(O + '/g.txt')) if len(v) == 18 and v[4] >= 0]; T = [r['tl'][i] | r['th'][i] << 8 for i in range(256)]
# the newest entry: where the times stop going down by a field
nw = next(i for i in range(256) if (T[i] - T[(i + 1) & 255]) & 0xFFFF not in range(19940, 20060)); seq = [(nw - 255 + k) & 255 for k in range(256)]; f = [(r['f2'][i], r['f3'][i]) for i in seq]; g = [(v[4], v[7]) for v in G]
def at(o):
    d = []
    for k in range(1, 256):
        i, p = seq[k], seq[k - 1]; v = G[o + k]
        if r['j'][i] & 0x40 or v[5] != 311 or v[1]: continue
        d.append(((T[p] - (r['sl'][i] | r['sh'][i] << 8)) & 0xFFFF) - (v[6] - 768) / 16)
    return np.array(d) if len(d) > 100 else None
c = [(a.max() - a.min(), o, a) for o in range(max(0, len(G) - 300), len(G) - 255) for a in [at(o)] if a is not None]; w, o, a = min(c, key=lambda q: q[0])
m = sum(a_ == c_ for a_, c_ in zip(f, g[o:o + 256])); print('fields in step', m, 'of 256;', len(a), 'short fields: the zero is', a.min(), 'to', a.max(), 'median', np.median(a), '(the next best place', sorted(q[0] for q in c)[1], 'wide)')
