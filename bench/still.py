#!/usr/bin/env python3
"""still.py SET [N]: bench/stilblog.py's logs (bench/lagsome.sh with BLOG=stilblog.py): every field the window stood still in while behind, with what the tails before it did: 'n left/asked/wait/man's op/slot step/square due/own step/moves wanted', ops drawn (s slot:left), refused (y slot:time left)"""
import sys, os, numpy as np, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
S = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 12; W = dict(n=10, w=1, v=1, s=3, y=3, g=1)
for l in sorted(os.listdir(S)):
    if l == 'tree': continue
    d = f'{S}/{l}/'; r = bl(d + 'la.bin', 8); T = r[0].astype(np.int64); w = r[1].astype(int); w = w[:, 0::2] + 256 * w[:, 1::2]; dx = (w[:, 2] - w[:, 0] + 1024) % 2048 - 1024; dy = (w[:, 3] - w[:, 1] + 4096) % 8192 - 4096; ok = (abs(dx) < 60) & (abs(dy) < 120); b = ((abs(dx) + abs(dy)) > 0)[:-1] & ok[:-1] & ~np.any(np.diff(w[:, :2], axis=0) != 0, axis=1)
    R = {k: bl(d + k + '.bin', n) for k, n in W.items()}; print(l, int(b.sum()), 'still of', len(b)); i = 0; done = 0
    while i < len(b) and done < N:
        if not b[i]: i += 1; continue
        j = i
        while j < len(b) and b[j]: j += 1
        a, z = T[max(0, i - 2)], T[min(j + 1, len(T) - 1)]; ev = []
        for k, q in R.items():
            if q is None: continue
            t = q[0].astype(np.int64)
            for y in range(*np.searchsorted(t, [a, z])): v = q[1][y].tolist(); ev.append((int(t[y]), k + (('%d/%x/%x/%d/%x/%x/%x/%x q%d' % (*v[:8], (v[9] - v[8]) & 31)) if k == 'n' else ':'.join(map(str, v if k == 'y' else v[::2] if k == 's' else v)))))
        for y in range(max(0, i - 2), min(j + 2, len(T))): ev.append((int(T[y]), f'\n     [{y}{"*" if y < len(b) and b[y] else ""} at {w[y, 0]},{w[y, 1]} behind {dx[y]},{dy[y]}]'))
        print(f'  still {j - i} from field {i}:', ' '.join(e for _, e in sorted(ev))); i = j; done += 1
