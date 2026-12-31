#!/usr/bin/env python3
"""flick.py NAME...: what is SEEN of half-drawn sprites, on the 108 windows, B2 and B4 (sets w-NAME, b2-NAME-log, b4-NAME-log: gate/late.sh NAME makes all three), B1 (fb1-NAME: bench/flb1.sh) and the playthrough in pieces
(pc-NAME: bench/pieces.sh).
A display that falls inside an op (the count LW_PRE at its start and its end) shows that sprite with part of it missing: the old image off and the new one not yet on:
FLICKER.  In a build with the split exchange (E41) an op waits at bx_w for the display between its parts: that display shows the new image above
and the old one below, nothing missing: SHEARED, counted apart (bench/mkblog.py logs the waits: y at bx_w, z when it goes on).
Prints ops, ops with a display in them, displayed fields with a flicker, sheared fields, and both as a share of all the fields shown."""
import sys, os, numpy as np
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/build/stage/bench/'
HID = []; MOVES = []
def bl(f, n):
    if not os.path.exists(f): return None
    rs = 20 + n; r = np.fromfile(f, np.uint8); r = r[:len(r) // rs * rs].reshape(-1, rs); G = r[:, 4:12].copy().view('<u8')[:, 0].astype(np.int64); k = np.ones(len(G), bool); k[1:] = G[1:] != G[:-1]; return G[k], r[k][:, 20:]
def seen(d, s, e):      # displays in each op; (E73) in one whose visible lines are drawn first, those before all of them were (k.bin): the hidden lines come after, and no window shows them
    m = min(len(s[0]), len(e[0])); n = (e[1][:m, 1].astype(int) - s[1][:m, 1]) & 255; k = bl(d + '/k.bin', 1); hid = 0
    if k is not None and len(k[0]) and m:
        i = np.searchsorted(s[0][:m], k[0], 'right') - 1; ok = (i >= 0) & (np.asarray(k[0], np.int64) < np.asarray(e[0], np.int64)[i.clip(0)]); i, c = i[ok], k[1][ok, 0].astype(int); v = (c - s[1][i, 1]) & 255; hid = int((n[i] - v).sum()); n[i] = v
    return n, hid
def one(d):
    s, e = bl(d + '/s.bin', 3), bl(d + '/e.bin', 2)
    if s is None or e is None: return None
    m = min(len(s[0]), len(e[0])); n, hid = seen(d, s, e); w = 0; HID.append(hid); per = np.zeros(m, int)
    y, z = bl(d + '/y.bin', 1), bl(d + '/z.bin', 1)
    if y is not None and z is not None and len(y[0]):
        q = min(len(y[0]), len(z[0])); c = (z[1][:q, 0].astype(int) - y[1][:q, 0]) & 255; i = np.searchsorted(s[0][:m], y[0][:q], 'right') - 1; np.add.at(per, i[i >= 0], c[i >= 0])
    H = bl(d + '/h.bin', 1); sh = np.zeros(m, bool)                                          # (E45: an op that is a difference image: a display in it shows the new picture above, the old below)
    if H is not None and len(H[0]): i = np.searchsorted(s[0][:m], H[0], 'right') - 1; sh[i[i >= 0]] = True
    per = np.where(sh, np.maximum(per, n), per)
    ms, me = bl(d + '/ms.bin', 1), bl(d + '/me.bin', 1)      # (the trial's moves of the man, no ops: added at the end as ops of their own)
    if ms is not None and me is not None and len(ms[0]):
        q = min(len(ms[0]), len(me[0])); v = (me[1][:q, 0].astype(int) - ms[1][:q, 0]) & 255; n, per = np.r_[n, v], np.r_[per, np.zeros(q, int)]; m += q; MOVES.append((q, int(v.sum())))
    f = int(np.fromfile(d + '/fields.bin', '<u2').astype(int).clip(0, 60).sum()); return m, int((n > 0).sum()), int((n - per).clip(0).sum()), int(per.sum()), int(((n - per) > 0).sum()), f, len(np.fromfile(d + '/fields.bin', '<u2'))
if __name__ == '__main__':
    print(f"{'set':18s} {'ops':>7s} {'with a display':>15s} {'still flickering':>17s} {'FLICKER fields':>15s} {'of fields shown':>16s} {'a minute':>9s} {'sheared fields':>15s}")
    for nm in sys.argv[1:]:
        for k in ('w-' + nm, 'b2-' + nm + '-log', 'b4-' + nm + '-log', 'fb1-' + nm, 'pc-' + nm):
            if not os.path.isdir(B + k): continue
            T = np.sum([x for x in (one(f'{B}{k}/{l}') for l in os.listdir(B + k) if l.isdigit()) if x], axis=0)
            print(f'{k:18s} {T[0]:7d} {T[1]:15d} {T[4]:17d} {T[2]:15d} {100 * T[2] / T[5]:15.2f}% {3000 * T[2] / T[5]:9.0f} {T[3]:15d}')
    if sum(HID): print(f'(and {sum(HID)} displays while lines the window does not show were being drawn)', file=sys.stderr)
