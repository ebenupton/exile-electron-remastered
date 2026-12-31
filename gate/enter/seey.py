"""gate/enter/seey.py DIR... (gate/enter.sh): as see.py, for the rows of squares that entered S down and up (4 high)"""
import sys, os, numpy as np; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'bench')); from flick import bl
tot = {}
for d in sys.argv[1:]:
    r = bl(d + '/r.bin', 15); s = bl(d + '/s.bin', 5)
    if r is None: continue      # (S never moved: nothing entered)
    R = lambda p: (p + 4 * 256 - 1) // 256; L = lambda p: p // 256
    st = (s[0].astype(np.int64), s[1].astype(int)) if s is not None else (np.zeros(0, np.int64), np.zeros((0, 5), int))
    for i in range(len(r[0])):
        a = r[1][i].astype(int); S = a[6] * 256 + a[2]; dy = (a[11] if a[11] < 128 else a[11] - 256) * 256 + a[10]; P = S - dy; fz = a[12] >> 7; dx = a[8] | a[9]
        t0 = r[0][i]; t1 = r[0][i + 1] if i + 1 < len(r[0]) else 1 << 62; k = (st[0] >= t0) & (st[0] < t1); rows = set()
        for x, y, ax, Y, f in st[1][k]:
            if f & 0x80: rows |= {int(y)} if ax == 0x95 else {int(y + j) & 255 for j in range(max(1, int(Y)))}
        for c in list(range(R(P) + 1, R(S) + 1)) + list(range(L(S), L(P))):
            key = ('down' if dy > 0 else 'up', 'original rule' if fz else 'every square', 'it moved across too' if dx else 'down alone'); tot.setdefault(key, [0, 0]); tot[key][0] += 1; tot[key][1] += (c & 255) in rows
print('rows that entered S: entered, of them with the handlers', 'MISSED', sum(v[0] - v[1] for v in tot.values()), 'OF', sum(v[0] for v in tot.values())); [print(' ', k, tot[k]) for k in sorted(tot)]
