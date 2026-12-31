"""gate/enter/see.py DIR... (gate/enter.sh): every column of squares that entered the spawning view S (7 across) at a refocus, and whether a strip with the handlers was run for it"""
import sys, os, numpy as np; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'bench')); from flick import bl
tot = {}
for d in sys.argv[1:]:
    r = bl(d + '/r.bin', 15); s = bl(d + '/s.bin', 5)
    if r is None: continue      # (S never moved: nothing entered)
    R = lambda p: (p + 7 * 256 - 1) // 256; L = lambda p: p // 256; ev = []
    st = (s[0].astype(np.int64), s[1].astype(int)) if s is not None else (np.zeros(0, np.int64), np.zeros((0, 5), int))
    for i in range(len(r[0])):
        a = r[1][i].astype(int); S = a[4] * 256 + a[0]; dx = (a[9] if a[9] < 128 else a[9] - 256) * 256 + a[8]; P = S - dx; fz = a[12] >> 7; pan = a[14] if a[14] < 128 else a[14] - 256
        t0 = r[0][i]; t1 = r[0][i + 1] if i + 1 < len(r[0]) else 1 << 62; k = (st[0] >= t0) & (st[0] < t1); cols = set()
        for x, y, ax, Y, f in st[1][k]:
            if f & 0x80: cols |= {int(x)} if ax == 0x97 else {int(x + j) & 255 for j in range(max(1, int(Y)))}
        ent = list(range(R(P) + 1, R(S) + 1)) + list(range(L(S), L(P)))
        for c in ent:
            key = ('right' if dx > 0 else 'left', 'original rule' if fz else 'every square', 'low byte 0 before' if P % 256 == 0 else 'low byte not 0'); hit = (c & 255) in cols
            tot.setdefault(key, [0, 0]); tot[key][0] += 1; tot[key][1] += hit
            if not hit: ev.append((i, c & 255, int(P % 256), int(dx), int(fz), key))
    print(os.path.basename(d), 'missed:', ev[:8])
print('columns that entered S: (direction, path, low byte before): entered, of them with the handlers', 'MISSED', sum(v[0] - v[1] for v in tot.values()), 'OF', sum(v[0] for v in tot.values()))
for k in sorted(tot): print(' ', k, tot[k])
