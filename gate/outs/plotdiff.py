#!/usr/bin/env python3
"""plotdiff.py A B: two builds' placements (outs' plot channel written out: outr plot; build/stage/bench/pl-A, pl-B: with the run's trace) laid side by side: every one that only one of them has, and where it lies in the game's own view: a build whose window stands elsewhere may differ where an object crosses the view's edge, and nowhere else.  "PLOTDIFF PASS" """
import sys, re, difflib, numpy as np
B = 'build/stage/bench/'; rd = lambda n: [(int(l), x) for l, x in (z.split() for z in open(f'{B}pl-{n}/plot.txt')) if len(x) == 16]; A, N = sys.argv[1:3]; a, b = rd(A), rd(N)
t = np.memmap(f'{B}pl-{N}/trace', 'u1', 'r'); t = t[:t.size // 0x459 * 0x459].reshape(-1, 0x459); cam = np.array(t[:, 0xC7:0xCB]).astype(int); cx, cy = cam[:, 0] + 256 * cam[:, 1], cam[:, 2] + 256 * cam[:, 3]
def key(q): d = {}; [d.setdefault((x[:2]), []).append((l, x)) for l, x in q]; return d
KA, KB = key(a), key(b); out = []
for s in sorted(set(KA) | set(KB)):
    p, q = KA.get(s, []), KB.get(s, []); i = j = 0
    sm = difflib.SequenceMatcher(None, [f'{l // 3}{x}' for l, x in p], [f'{l // 3}{x}' for l, x in q], autojunk=False)
    for g, i0, i1, j0, j1 in sm.get_opcodes():
        if g != 'equal': out += [(l, x, A) for l, x in p[i0:i1]] + [(l, x, N) for l, x in q[j0:j1]]
bad = 0; far = []
for l, x, w in sorted(out):
    ox, oy = int(x[8:10], 16) * 256 + int(x[6:8], 16), int(x[12:14], 16) * 256 + int(x[10:12], 16); r = range(max(0, l - 12), min(len(t), l + 12)); d = min(min(abs(ox - cx[i]), abs(ox - cx[i] - 7 * 256), abs(oy - cy[i]), abs(oy - cy[i] - 4 * 256)) for i in r) / 256; inside = all(0 <= ox - cx[i] < 7 * 256 and 0 <= oy - cy[i] < 4 * 256 for i in r)
    if inside and d > 1.25: bad += 1; far.append((l, w, x, round(d, 2)))
print(f'{len(a)} and {len(b)} placements; {len(out)} in one list only, over {len({l for l, _, _ in out})} loops; well inside the game\'s view (over 1.25 squares from its edge) {bad}', far[:8]); print('PLOTDIFF PASS' if not bad else 'PLOTDIFF FAIL'); sys.exit(bad > 0)
