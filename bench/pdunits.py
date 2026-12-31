#!/usr/bin/env python3
"""pdunits.py NAME...: bench/pdunits.sh's logs: the units of a field by what they did; how many the slots gave; and with six requests or more waiting; how long the particles stood still (eight fields or more without a step while there were any)"""
import sys, os, numpy as np; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from flick import bl
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/pu-'; U = ('kp_step', 'kt_make', 'kp_open1', 'kp_open2', 'kt_new', 'kt_none'); F = 319500; NB = lambda d, u: 3 if u == 'kp_step' and any('kp_step' in x and 'y:0:1' in x for x in open(d + 'cmds.txt')) else 2
for n in sys.argv[1:]:
    T = np.zeros(len(U)); W = np.zeros(len(U)); f = 0; st = al = 0; pst = pal = 0; sl = dict.fromkeys(('ss_mv', 'ss_lf', 'rq_go', 'sq_in', 'ss_6'), 0); sc = {}
    for l in sorted(os.listdir(B + n)):
        d = f'{B}{n}/{l}/'; g = bl(d + 'g.bin', 1); t0, t1 = int(g[0][3]), int(g[0][-1]); fd = (t1 - t0) / F; f += fd; c = []
        for k, u in enumerate(U):
            q = bl(d + u + '.bin', NB(d, u))
            if q is None or not len(q[0]): c.append(0); continue
            t = q[0].astype(np.int64); m = (t > t0) & (t < t1); T[k] += m.sum(); c.append(m.sum() / fd); o = ((q[1][:, 0].astype(int) - q[1][:, 1]) & 127) // 16; W[k] += (m & (o >= 6)).sum()
        for u in sl: q = bl(d + u + '.bin', 2) if os.path.exists(d + u + '.bin') else None; sl[u] += 0 if q is None else int(((q[0].astype(np.int64) > t0) & (q[0].astype(np.int64) < t1)).sum())
        s = bl(d + 'kp_step.bin', NB(d, 'kp_step'))[0].astype(np.int64); s = np.r_[t0, s[(s > t0) & (s < t1)], t1]; q3 = bl(d + 'kp_step.bin', NB(d, 'kp_step'))
        if q3[1].shape[1] == 3:       # each particle by its number: the time in gaps of 12 fields or more between its steps, while its number is in use
            t3, i3 = q3[0].astype(np.int64), q3[1][:, 2].astype(int); GG, kn = g[0].astype(np.int64), g[1][:, 0].astype(int)
            for z in range(1, 33):
                x = t3[i3 == z]; x = x[(x > t0) & (x < t1)]; use = (kn != 0xFF) & (kn + 1 >= z); pal += use.mean() * fd
                for a_, b_ in zip(np.r_[t0, x], np.r_[x, t1]):
                    if b_ - a_ >= 12 * F: k0, k1 = np.searchsorted(GG, a_), np.searchsorted(GG, b_); pst += (b_ - a_) / F if k1 > k0 and use[k0:k1].all() else 0
        gp = np.diff(s); G = g[0].astype(np.int64); alive = g[1][:, 0] != 0xFF; a = np.array([alive[np.searchsorted(G, x):np.searchsorted(G, y) + 1].all() if np.searchsorted(G, y) >= np.searchsorted(G, x) else True for x, y in zip(s, s[1:])]); w = gp[(gp >= 8 * F) & a].sum() / F; st += w; al += fd; sc[l] = 100 * w / fd
    print(f'{n:8s} {f:6.0f} fields; units a field: ' + '  '.join(f'{u[3:]} {T[k] / f:.2f}' for k, u in enumerate(U)) + f'  in all {T.sum() / f:.2f} | with 6 or 7 waiting: ' + '  '.join(f'{u[3:]} {100 * W[k] / max(1, W.sum()):.0f}%' for k, u in enumerate(U)) + f' ({W.sum() / f:.2f} a field)'); print('         slots a field: ' + '  '.join(f'{k} {v / f:.2f}' for k, v in sl.items()) + f' | still for 8 fields or more: {100 * st / al:.1f}% of the time: ' + ' '.join(f'{l} {v:.0f}%' for l, v in sorted(sc.items(), key=lambda q: -q[1]) if v > .5) + (f' | each particle, still for 12 fields or more: {100 * pst / pal:.1f}% of its time' if pal else ''))
