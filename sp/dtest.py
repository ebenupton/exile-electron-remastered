#!/usr/bin/env python3
"""dtest.py: sp_draw and the kernels on a bare 6502 (py65): each sprite, each way round, at an even and an odd
pixel, drawn on an empty screen and compared with the game's own image of it (tools/sprites/spdata.py); then
drawn again: the screen must be empty."""
import sys, os, json
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'tools', 'sprites'))
from twobank import Machine; import spdata as D
M = Machine(); S = M.S; b = M.m.bank[1]; lo = M.m.lo
X0, Y0 = 150, 76; b[S['sp_p'] + 1 - 0x8000] = X0; b[S['sp_p'] + 2 - 0x8000] = Y0; M.call(1, 0x8000, 1, 0)
WX, WY, PA = X0 * 8, Y0 * 32, 0x5800
def slots():
    if os.environ.get('FG'):                # (FG=1: the ring emptied by sp_sync, in the foreground, not by slots)
        M.call(1, 0x8006)
        if b[S['q_h'] - 0x8000] != b[S['q_t'] - 0x8000] or b[S['k_tax'] - 0x8000] != 0xAA or b[S['k_nx'] + 1 - 0x8000] != S['q_t'] & 255: raise SystemExit('sp_sync left the ring unfinished or its patches in')
        return
    for k in range(40):
        if b[S['q_h'] - 0x8000] == b[S['q_t'] - 0x8000]: return
        M.call(1, S['sp_slot'], 0, 3291 & 255, (3291 >> 8) | 0x10)
    raise SystemExit('the ring does not empty')
def draw(s, pal, fl, px, py):
    o = S['sp_p'] - 0x8000; b[o:o + 7] = [s, px & 255, px >> 8, py & 255, py >> 8, pal, fl]
    # sp_draw may wait for room: run it a piece at a time, a slot whenever it is waiting
    mpu = M.mpu; M.m.cur = 1; mpu.sp = 0xFD; lo[0x1FF] = (M.STOP - 1) >> 8; lo[0x1FE] = (M.STOP - 1) & 255; mpu.pc = 0x8003; n = 0
    while mpu.pc != M.STOP:
        mpu.step(); n += 1
        if n % 3000 == 0:
            keep = (mpu.pc, mpu.a, mpu.x, mpu.y, mpu.sp, mpu.p, lo[0x100:0x200]); M.call(1, S['sp_slot'], 0, 3291 & 255, (3291 >> 8) | 0x10)
            mpu.pc, mpu.a, mpu.x, mpu.y, mpu.sp, mpu.p = keep[:6]; lo[0x100:0x200] = keep[6]; M.m.cur = 1
        if n > 3000000: raise SystemExit(f'sp_draw does not end: at {mpu.pc:04X}')
    slots()
def expect(s, pal, fl, px, py):
    wb, h, d = D.image(s, pal, fl & 1, px & 1); out = {}
    for r in range(h):
        src = (h - 1 - r) if fl & 2 else r
        for c in range(wb):
            v = d[src * wb + c]
            if not v: continue
            line = py + r; col = (px >> 1) + c; dc = col - WX; dr = (line >> 3) - (WY >> 3)
            if 0 <= dc < 56 and 0 <= dr < 16: out[0x3000 + (PA - 0x3000 + 8 * dc + 576 * dr + (line & 7)) % 0x5000] = v
    return out
sprs = json.load(open(os.path.join(here, '..', 'build', 'sprite-combos.json')))['sprites']; hot = json.load(open(os.path.join(here, '..', 'tools', 'sprites', 'hotset.json')))['pairs']
tests = [(p['sprite'], p['palette']) for p in hot[:int(os.environ.get('NH', '6'))]] + [(s, (37 * s + 11) & 127) for s in sprs[::int(os.environ.get('STEP', '5'))]]
bad = n = 0
for s, pal in tests:
    for fl in range(4):
        for odd in (0, 1):
            for (cx, ly) in ((20, 37), (-2, 60), (53, 121), (30, -9)):
                px = 2 * (WX + cx) + odd; py = WY + ly
                for a in range(0x3000, 0x8000): lo[a] = 0
                draw(s, pal, fl, px, py); ex = expect(s, pal, fl, px, py); got = {a: lo[a] for a in range(0x3000, 0x8000) if lo[a]}; n += 1
                if got != ex:
                    bad += 1
                    if bad <= 8: w = sorted(set(got) ^ set(ex) | {a for a in got if a in ex and got[a] != ex[a]}); print(f'sprite &{s:02X} palette &{pal:02X} mirrors {fl} odd {odd} at {cx},{ly}: {len(w)} bytes differ (drawn {len(got)}, wanted {len(ex)}); first', [(hex(a), got.get(a, 0), ex.get(a, 0)) for a in w[:4]])
                    continue
                draw(s, pal, fl, px, py)
                if any(lo[a] for a in range(0x3000, 0x8000)): bad += 1; print(f'sprite &{s:02X} palette &{pal:02X} mirrors {fl} odd {odd}: drawn twice, not gone')
print(f'{n} drawings, {bad} wrong')
