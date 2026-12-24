#!/usr/bin/env python3
"""lagruns.py SET...: fields standing still while the window is behind its target (bench/lagset.sh's sets), as runs: how many of each length, and where the longest are"""
import sys, os, numpy as np, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
for S in sys.argv[1:]:
    H = collections.Counter(); out = []; nb = tot = 0
    for l in sorted(os.listdir(S)):
        r = bl(f'{S}/{l}/la.bin', 8)
        if r is None or len(r[0]) < 3: continue
        w = r[1].astype(int); w = w[:, 0::2] + 256 * w[:, 1::2]; dx = abs((w[:, 2] - w[:, 0] + 1024) % 2048 - 1024); dy = abs((w[:, 3] - w[:, 1] + 4096) % 8192 - 4096); ok = (dx < 60) & (dy < 120); b = ((dx + dy) > 0)[:-1] & ok[:-1] & ~np.any(np.diff(w[:, :2], axis=0) != 0, axis=1); i = 0; nb += int(b.sum()); tot += len(b)
        while i < len(b):
            if not b[i]: i += 1; continue
            j = i
            while j < len(b) and b[j]: j += 1
            H[j - i] += 1; out.append((j - i, l, i, int(dx[i]), int(dy[i]))); i = j
    out.sort(reverse=True); print(f"{os.path.basename(S)}: {nb} still while behind of {tot} fields; runs {dict(sorted(H.items()))}; the longest {out[:10]}")
