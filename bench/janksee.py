#!/usr/bin/env python3
"""janksee.py DIR: the displayed fields (shots.bin) against what the logs say (bench/jank.py's reading: the window and his image in every field): the man's image is looked for in the pixels.  For two fields running in which he has the same image: the move of his pixels on the screen (the shift, up to 12 pixels and 12 lines, that fits best where his image is) against the move the logs give.   --png A B OUT: fields A to B, his surroundings, one above the other, his logged place marked"""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import judder as J
def shots(d): q = np.memmap(d + '/shots.bin', 'u1', 'r'); n = 8 + 152 * 1024; q = q[:len(q) // n * n].reshape(-1, n); return np.array(q[:, :8]).copy().view('<u8')[:, 0].astype(np.int64), q[:, 8:]
def pic(q, i): return np.array(q[i]).reshape(152, 1024)
X0, Y0 = 32, 10          # the window's corner in a shot: pixel 32 (of 4 places), line 30 of the field: 10 of the shot
def small(p): return p[:, 2::4]
def check(d):
    import jank; t, q = shots(d); r = jank.drawn(d, J.load(d)); j = np.searchsorted(r['T'], t) - 1; res = []; bad = []
    for i in range(1, len(t)):
        a, b = j[i - 1], j[i]
        if a < 1 or b != a + 1 or not (r['ok'][a] and r['ok'][b]): continue
        x, y = int(r['sx'][a]), int(r['sy'][a])
        if not (0 <= x <= 100 and 0 <= y <= 100): continue
        A, B = small(pic(q, i - 1)), small(pic(q, i)); T = A[Y0 + y:Y0 + y + 22, X0 + x:X0 + x + 10]; m = T > 0
        if m.sum() < 25: continue
        best = None
        for dy in range(-10, 11):
            for dx in range(-8, 9):
                yy, xx = Y0 + y + dy, X0 + x + dx
                if yy < 0 or xx < 0 or yy + T.shape[0] > 152 or xx + 10 > 256: continue
                e = int((B[yy:yy + T.shape[0], xx:xx + T.shape[1]] != T)[m].sum()); k = (e, abs(dx) + abs(dy))
                if best is None or k < best[0]: best = (k, dx, dy)
        if best[0][0] > .25 * m.sum(): res.append(None); continue
        w = (int(r['sx'][b] - r['sx'][a]), int(r['sy'][b] - r['sy'][a])); res.append(w == best[1:]); 
        if w != best[1:]: bad.append((b, w, best[1:], best[0][0], int(m.sum())))
    n = sum(x is not None for x in res); print(f"{os.path.basename(d)}: {len(res)} pairs of fields, {n} with the same image; the pixels' move is the logs' in {sum(x is True for x in res)} ({100 * sum(x is True for x in res) / max(n, 1):.1f}%); not:", bad[:6])
if __name__ == '__main__':
    for d in sys.argv[1:]: check(d.rstrip('/'))
