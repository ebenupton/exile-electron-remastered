#!/usr/bin/env python3
"""viewkeys.py DIR: gate/viewkeys.sh's runs (bench/jdblog.py's logs): the window's place before the keys, after each run of them, and after they are undone.  A view key is a square: 32 lines, 8 columns; the game's own camera comes to rest within some 16 lines and a few columns of that: 24 and 4 allowed, from what the keys ask in all or since the last ones, or from that camera.  VIEWKEYS PASS, exit 0"""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + '/../bench'); import judder as J
D = sys.argv[1]; bad = n = still = 0; WANT = [(350, 0, -128), (470, 0, 0), (590, 0, 128), (710, 0, 0), (830, -16, 0), (950, 0, 0), (1070, 8, 0), (1190, 0, 0)]      # (loop, columns, lines from the start)
for l in sorted(os.listdir(D)):
    if not os.path.isdir(f'{D}/{l}') or (len(sys.argv) > 2 and l not in sys.argv[2:]): continue      # (the places of this run only: an older run's are left in DIR)
    r = J.load(f'{D}/{l}'); f = lambda i: r['W'][min(len(r['T']) - 1, np.searchsorted(r['T'], r['G'][min(i + o + 1, len(r['G']) - 1)]) - 1)].astype(int)
    o = 0 if r is None else len(r['G']) - os.path.getsize(f'{D}/{l}/fields.bin') // 2      # (the logs begin before the first loop that is given keys)
    if r is None or o < 0 or len(r['G']) - o < 1192: print(l, 'the run is not whole'); bad += 1; continue
    a = f(255); k = lambda i: min(len(r['PT']) - 1, max(0, np.searchsorted(r['PT'], r['G'][min(i + o + 1, len(r['G']) - 1)]) - 1)); T = lambda i: (int(r['TX'][i + o]), int(r['TY'][i + o])); t = T(255); m = [(int(r['MX'][k(i)]), int(r['MY'][k(i)])) for i in range(250, 1190, 10)]
    if max(abs(p - q) for z in m for p, q in zip(z, m[0])) > 4: print(l, 'he does not stand still: not counted'); continue
    still += 1
    p = (np.zeros(2), 0, 0)
    for i, x, y in WANT:
        w = f(i) - a; g = (T(i)[0] - t[0], T(i)[1] - t[1]); c = f(i) - np.array(T(i)); ok = all(min(abs(w[j] - z), abs(c[j]), abs(w[j] - p[0][j] - (z - p[1 + j]))) <= q for j, z, q in ((0, x, 4), (1, y, 24))); p = (w, x, y); n += 1; bad += not ok; print(f'{l} loop {i}: the window moved {w.tolist()}, the game\'s camera {list(g)}, the keys ask for [{x}, {y}]{"" if ok else "   WRONG"}')
print('VIEWKEYS PASS' if still > 1 and not bad else f'VIEWKEYS FAIL: {bad} of {n}, {still} positions where he stands (two at the least)'); sys.exit(bool(bad or still < 2))
