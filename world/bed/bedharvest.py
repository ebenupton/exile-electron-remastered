#!/usr/bin/env python3
"""bedharvest.py [REGION...]: the exact map bytes of the bed's regions (bedscen.REGIONS), for the frame oracle
(build/min/stage/w1/bed/mapcache.npz).  As min/edgetest/harvest.py: the real banks and the driver with NO objects and no
particles; the camera sweeps each region (rows of targets 96 lines apart, a column a loop along each) and at every field
after the start the ring's held cells of every window column (the 20 rows a column holds by its class) are taken as the
map.  Every byte is checked against world.bin's colours (0 shown as 4 under water allowed) and against every other sighting
of it.  BED_TAG picks the build (default fg: the map does not depend on the drawing)."""
import sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bedlib as L
from bedlib import Rec
from bedscen import REGIONS

def area(reg):
    c0, c1, l0, l1 = reg
    return c0 - 40, l0 - 56, (c1 + 56 + 40) - (c0 - 40), (l1 + 160 + 56) - (l0 - 56)     # first column, first line, columns, lines

def path(reg):
    c0, c1, l0, l1 = reg
    rows = list(range(l0 - 32, l1 + 33, 96))
    if rows[-1] < l1 + 24: rows.append(l1 + 24)
    col, line = c0 - 24, rows[0]
    def rec():
        r = Rec(); r.cam = (col & 2047, line & 8191); r.kbreq = 1; r.dly = 1000; r.objs = []; return r
    for k in range(30): yield rec()
    for i, ln in enumerate(rows):
        while line != ln:
            line += 4 if ln > line else -4
            if abs(line - ln) < 4: line = ln
            yield rec()
        for k in range(20): yield rec()
        tgt = c1 + 24 if i % 2 == 0 else c0 - 24
        while col != tgt:
            col += 1 if tgt > col else -1
            yield rec()
        for k in range(40): yield rec()
    for k in range(60): yield rec()

def harvest(ri):
    reg = REGIONS[ri]; C0, L0, CW, LH = area(reg)
    recs = list(path(reg)); em = L.Emu(f'harvest{ri}', iter(recs), len(recs) * 2 + 300, stlog=False, pic=False); px = None
    ring = np.zeros(0x5000, np.uint8); b = np.zeros((CW, LH), np.uint8); ok = np.zeros((CW, LH), bool); conflict = np.zeros((CW, LH), bool)
    synced = None; nf = 0; bad_world = 0
    dc = np.arange(56); rr = np.arange(20); ll = np.arange(8)
    for r in em.fields():
        if isinstance(r, L.Pic): continue
        ring[r.delta['a'].astype(np.int64) - 0x3000] = r.delta['v']
        for e in r.ev:
            if e['type'] == L.EV['SYNCED'] and synced is None: synced = r.field
            if e['type'] == L.EV['JUMP']: synced = None
        if synced is None or r.field < synced + 3: continue
        v = L.fvars(r); x, y, pa = v['pf_x'], v['pf_y'], v['pa0']
        top = y >> 3; H = y >> 4; k = (y & 15) >> 1
        c = (x + dc) & 2047; cls = (c >> 3) & 7; rb = np.where(cls < k, 2 * H, 2 * H - 2)
        R = rb[:, None] + rr[None, :]
        addr = ((pa - 0x3000 + 8 * dc[:, None] + 576 * (R - top)) % 0x5000)[:, :, None] + ll[None, None, :]
        lines = ((8 * R)[:, :, None] + ll[None, None, :]) % 8192
        cols = np.broadcast_to(c[:, None, None], lines.shape)
        val = ring[addr]
        keep = (0x3000 + addr) != L.LEAK
        vis = (lines - y) % 8192 < 128
        if px is not None and x != px: ent = 55 if (x - px) % 2048 == 1 else 0; keep[ent] &= vis[ent]
        px = x
        ci = (cols - C0) % 2048; li = (lines - L0) % 8192; inb = (ci < CW) & (li < LH) & keep
        ci, li, val2 = ci[inb], li[inb], val[inb]
        wl, wr = L.world_cols(cols[inb], lines[inb]); pl, pr = L.phys2(val2)
        okc = ((pl == wl) | ((wl == 4) & (pl == 0))) & ((pr == wr) | ((wr == 4) & (pr == 0)))
        bad_world += int((~okc).sum())
        seen = ok[ci, li]; diff = seen & (b[ci, li] != val2)
        conflict[ci[diff], li[diff]] = True
        b[ci, li] = val2; ok[ci, li] = True; nf += 1
    res = em.finish()
    ok &= ~conflict
    c0, c1, l0, l1 = reg
    sub = ok[c0 - C0:c1 + 56 - C0, l0 - 16 - L0:l1 + 160 - L0]
    print(f'harvest region {ri} {reg}: {res}; {nf} fields; {int(ok.sum())} bytes known of {CW * LH}; {int(conflict.sum())} in conflict; {bad_world} sightings not world.bin\'s colours; '
          f'coverage of the region\'s windows and held rows {100 * sub.mean():.2f}%', flush=True)
    return C0, L0, b, ok

def main():
    which = [int(a) for a in sys.argv[1:]] or list(range(len(REGIONS)))
    path_ = f'{L.W1}/mapcache.npz'; have = {}
    if os.path.exists(path_):
        z = np.load(path_)
        for k in range(int(z['n'])): have[k] = (int(z[f'c0_{k}']), int(z[f'l0_{k}']), z[f'b_{k}'], z[f'ok_{k}'])
    for ri in which: have[ri] = harvest(ri)
    n = max(have) + 1; d = {'n': n}
    for k in range(n):
        c0_, l0_, b_, ok_ = have.get(k, (0, 0, np.zeros((1, 1), np.uint8), np.zeros((1, 1), bool)))
        d[f'c0_{k}'] = c0_; d[f'l0_{k}'] = l0_; d[f'b_{k}'] = b_; d[f'ok_{k}'] = ok_
    np.savez_compressed(path_, **d); print('wrote', path_)

if __name__ == '__main__': main()
