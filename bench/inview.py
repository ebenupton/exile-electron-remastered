#!/usr/bin/env python3
"""inview.py SET...: how much of the man the window shows (bench/jdset.sh's logs), field by field, by his place alone: his image taken as 24 lines by 10 pixels from its corner.  `cut`: fields with some of him outside; `gone`: all; by the game's own camera T (the original's view, the same 128 lines and 112 pixels) at the same moments; `less`: fields in which the
window shows less of him than T does, and by how much on the mean"""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import judder as J
H, W, VH, VW = 24, 10, 128, 112
def share(x, y): return np.clip(np.minimum(x + W, VW) - np.maximum(x, 0), 0, W) / W * np.clip(np.minimum(y + H, VH) - np.maximum(y, 0), 0, H) / H
def fig(S):
    a = []
    for l in sorted(os.listdir(S)):
        r = J.load(f'{S}/{l}')
        if r is None: continue
        ok = r['ok'].copy(); k = np.clip(r['lp'], 0, len(r['TX']) - 1); s = share(r['sx'], r['sy']); t = share(r['mx'] - 2 * r['TX'][k], r['my'] - r['TY'][k]); ok &= (np.abs(r['sx']) < 400) & (np.abs(r['sy']) < 400); a.append(np.stack([s, t])[:, ok])
    s, t = np.concatenate(a, 1); d = t - s > .02; return len(s), 100 * (s < .98).mean(), 100 * (s < .02).mean(), 100 * (t < .98).mean(), 100 * (t < .02).mean(), 100 * d.mean(), (t - s)[d].mean() if d.any() else 0
if __name__ == '__main__':
    for S in sys.argv[1:]: f = fig(S); print(f'{os.path.basename(S.rstrip("/"))}: {f[0]} fields; the window: cut {f[1]:.2f}%, gone {f[2]:.2f}%; T: cut {f[3]:.2f}%, gone {f[4]:.2f}%; the window shows less than T in {f[5]:.2f}% (by {f[6]:.2f} of him)')
