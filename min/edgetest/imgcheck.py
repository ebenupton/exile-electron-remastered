#!/usr/bin/env python3
"""imgcheck.py: the oracle's sprite images against the real plotter's, case by case (the oracle's validation, part 1).
The window held still in open sky; first loops with no objects (the map there is taken from the ring); then batches of
objects laid out apart inside the window, each held unchanged for 6 loops; at the last field of each batch the ring
less the map must be exactly the oracle's images.  Cases: every sprite the game draws (the sprite bank has images of
these only), each three times: twice in a palette the game uses with it, once in any palette; flipping (none, across,
up-down, both) and pixel alignment at random."""
import sys, os, itertools, random, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etlib as L
from etlib import Rec
CAM = (1184, 1536)     # byte column, line: open sky (squares 148, 48)

def cases(seed=5):
    r = random.Random(seed); out = []
    import etscen as SC
    for s in SC.SPRITES:
        cp = [p for q, p in SC.COMBOS if q == s] or SC.PALS
        for k in range(3): out.append((s, r.choice(cp) if k < 2 else r.randrange(128), r.choice([0, 0x40, 0x80, 0xC0]), r.randint(0, 1)))
    return out

def batches(cs):
    # 4 x 2 places in the window, 28 bytes x 64 lines each
    for i in range(0, len(cs), 8):
        yield cs[i:i + 8]

def scen(bs):
    def rec(objs):
        r = Rec(); r.cam = CAM; r.kbreq = 1; r.dly = 200; r.objs = objs; return r
    for k in range(40): yield rec([])
    for b in bs:
        objs = []
        for j, (s, p, fl, odd) in enumerate(b):
            px = (CAM[0] + 2 + 14 * (j % 4)) * 2 + odd; ln = CAM[1] + 8 + 60 * (j // 4)
            objs.append(dict(ctl=fl, xl=(px & 15) << 4, x=px >> 4, yl=(ln & 31) << 3, y=ln >> 5, s=s, p=p, dly=20))
        objs += [dict(ctl=1, xl=0, x=0, yl=0, y=0, s=0, p=0, dly=0)] * (8 - len(objs))
        for k in range(6): yield rec(objs)
        for k in range(3): yield rec([dict(o, ctl=o['ctl'] | 1) for o in objs])     # (all invisible: taken off)
    while True: yield rec([])

def main():
    cs = cases(); bs = list(batches(cs))
    em = L.Emu('imgcheck', scen(bs), 200 + 40 * len(bs) + 1000, stlog=False)
    ring = np.zeros(0x5000, np.uint8); mapb = {}; loop = -1; nb = 0; bad = 0; badcases = []; checked = 0
    dc = np.arange(56); ll = np.arange(8)
    for r in em.fields():
        ring[r.delta['a'].astype(np.int64) - 0x3000] = r.delta['v']
        for e in r.ev:
            if e['type'] == L.EV['LOOP']: loop = int(e['d'][0]) | int(e['d'][1]) << 8
        v = L.fvars(r); x, y, pa = v['pf_x'], v['pf_y'], v['pa0']
        if (x, y) != CAM: continue
        top = y >> 3
        addr = lambda c, ln: ((pa - 0x3000 + 8 * (c - x) + 576 * ((ln >> 3) - top)) % 0x5000) + (ln & 7)
        if 30 <= loop < 40:   # the map, from the ring with nothing on it
            for c in range(x, x + 56):
                for ln in range(y, y + 128): mapb[(c, ln)] = ring[addr(c, ln)]
            continue
        if loop < 40: continue
        bi = (loop - 41) // 9; ph = (loop - 41) % 9
        if ph != 5 or bi >= len(bs) or bi == nb - 1: continue
        nb = bi + 1; checked += 1
        exp = dict(mapb)
        for j, (s, p, fl, odd) in enumerate(bs[bi]):
            px = (CAM[0] + 2 + 14 * (j % 4)) * 2 + odd; ln0 = CAM[1] + 8 + 60 * (j // 4)
            b = L.obj_bytes(s, p, px >> 4, (px & 15) << 4, ln0 >> 5, (ln0 & 31) << 3, fl)
            a, c0, l0 = b
            for i in range(a.shape[0]):
                for jj in range(a.shape[1]):
                    k = (c0 + jj, l0 + i)
                    if k in exp and a[i, jj] and not (exp[k] & 0x80): exp[k] ^= int(a[i, jj])
        nbad = 0; ex = []
        for k, ev in exp.items():
            if ring[addr(*k)] != ev:
                nbad += 1
                if len(ex) < 4: ex.append((k[0] - CAM[0], k[1] - CAM[1], hex(0x3000 + addr(*k)), '%02x' % ring[addr(*k)], '%02x' % ev, '%02x' % mapb[k]))
        if nbad: bad += 1; badcases.append((bi, nbad, bs[bi], ex))
    em.finish()
    print(f'imgcheck: {len(cs)} cases in {len(bs)} batches, {checked} batches checked, {bad} with wrong bytes')
    for q in badcases[:20]: print('  batch', q[0], q[1], 'bytes wrong; cases (sprite, palette, flip, odd):', q[2], '; first (dcol, dline, addr, act, exp, map):', q[3])

if __name__ == '__main__': main()
