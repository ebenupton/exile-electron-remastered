#!/usr/bin/env python3
"""harvest.py: the exact map bytes of the test's region, for the oracle (build/min/edgetest/mapcache.npz).
The real banks and the driver with NO objects and no particles: the camera sweeps the region (rows of targets,
2 columns a loop, 16 lines a loop between rows) and at every field after the start the ring's held cells of every
window column (the 20 rows a column holds by its class: docs/playfield.md) are taken as the map.  Every byte is
checked against world.bin's colours (0 shown as 4 under water allowed) and against every other sighting of it."""
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etlib as L
from etlib import Rec
C0, L0, CW, LH = 1072, 2248, 400, 800

def path():
    rows = [2336, 2432, 2528, 2624, 2720, 2784]
    col, line = 1120, rows[0]
    def rec():
        r = Rec(); r.cam = (col, line); r.kbreq = 1; r.dly = 1000; r.objs = []; return r
    for k in range(30): yield rec()
    for i, ln in enumerate(rows):
        while line != ln:
            line += 4 if ln > line else -4
            if abs(line - ln) < 4: line = ln
            yield rec()
        for k in range(20): yield rec()
        tgt = 1376 if i % 2 == 0 else 1120
        while col != tgt:
            col += 1 if tgt > col else -1
            yield rec()
        for k in range(40): yield rec()
    while True: yield rec()

def main():
    em = L.Emu('harvest', path(), 9000, stlog=False); px = None
    ring = np.zeros(0x5000, np.uint8); b = np.zeros((CW, LH), np.uint8); ok = np.zeros((CW, LH), bool); conflict = np.zeros((CW, LH), bool)
    synced = None; nf = 0; bad_world = 0
    dc = np.arange(56); rr = np.arange(20); ll = np.arange(8)
    for r in em.fields():
        ring[r.delta['a'].astype(np.int64) - 0x3000] = r.delta['v']
        for e in r.ev:
            if e['type'] == L.EV['SYNCED'] and synced is None: synced = r.field
            if e['type'] == L.EV['JUMP']: synced = None
        if synced is None or r.field < synced + 3: continue
        v = L.fvars(r); x, y, pa = v['pf_x'], v['pf_y'], v['pa0']
        top = y >> 3; H = y >> 4; k = (y & 15) >> 1
        c = (x + dc) & 2047; cls = (c >> 3) & 7; rb = np.where(cls < k, 2 * H, 2 * H - 2)
        R = rb[:, None] + rr[None, :]                                   # 56 x 20 rows
        addr = ((pa - 0x3000 + 8 * dc[:, None] + 576 * (R - top)) % 0x5000)[:, :, None] + ll[None, None, :]
        lines = ((8 * R)[:, :, None] + ll[None, None, :]) % 8192
        cols = np.broadcast_to(c[:, None, None], lines.shape)
        val = ring[addr]
        keep = (0x3000 + addr) != L.LEAK
        # (the column that entered with this window has its three wholly hidden rows copied by the tail, after this snapshot)
        vis = (lines - y) % 8192 < 128
        if px is not None and x != px: ent = 55 if (x - px) % 2048 == 1 else 0; keep[ent] &= vis[ent]
        px = x
        ci = (cols - C0) % 2048; li = (lines - L0) % 8192; inb = (ci < CW) & (li < LH) & keep
        ci, li, val2 = ci[inb], li[inb], val[inb]
        # against world.bin's colours
        wl, wr = L.world_cols(cols[inb], lines[inb]); pl, pr = L.phys2(val2)
        okc = ((pl == wl) | ((wl == 4) & (pl == 0))) & ((pr == wr) | ((wr == 4) & (pr == 0)))
        bad_world += int((~okc).sum())
        seen = ok[ci, li]; diff = seen & (b[ci, li] != val2)
        conflict[ci[diff], li[diff]] = True
        b[ci, li] = val2; ok[ci, li] = True; nf += 1
    res = em.finish()
    ok &= ~conflict
    np.savez_compressed(f'{L.O}/mapcache.npz', c0=C0, l0=L0, b=b, ok=ok)
    print(f'harvest: {res}; {nf} fields used; {int(ok.sum())} bytes known of {CW * LH}; {int(conflict.sum())} in conflict between sightings; {bad_world} sightings not world.bin\'s colours')
    # coverage of the test region's windows (byte columns 1152..1408, lines 2368..2880, with 24 lines either side)
    sub = ok[1152 - C0:1408 - C0, 2368 - 24 - L0:2880 + 24 - L0]
    print(f'  coverage of the test region (+- 24 lines): {100 * sub.mean():.2f}%; bit 7 set in {100 * ((b >> 7) & ok).sum() / max(ok.sum(), 1):.1f}% of known bytes')

if __name__ == '__main__': main()
