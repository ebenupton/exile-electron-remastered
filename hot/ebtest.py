#!/usr/bin/env python3
"""ebtest.py [N]: sp_po's dry plot (hot/po.6502 sp_eb, docs/minimal-port-plan.md section 40) against the real plotter, on a bare
6502 (py65), two machines with build/sp/SP.bin: one as built, one with p_po_body's BEQ sp_eb made to fall through.  N random
plots (default 20000) of an object with no old image (the skip flags &A0) that is far along one axis at least (its square
clear of the view: dy = y - the view's y in 6..&FE, or dx in 8..&FE) and anywhere along the other, most of them at the view's
edges; any sprite, any low bytes, any view (the screen S, VW_XL .. VW_Y, and any motion dS, VW_DV: plan section 76), a third of them teleporting with any timer.  After
each the game's zero page must be the same on both machines, but for the bytes gate/h/tracecmp.mjs leaves out (the plotter's
own, written before they are read in every plot), and nothing may have been stored on the screen."""
import sys, os, random, re, ast, json
from py65.devices.mpu6502 import MPU
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
N = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
S = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{R}/build/sp/symbols.txt').read()))[0]
Z = {m[1]: int(m[2], 16) for m in re.finditer(r'^(\w+)=&(\w+)', open(f'{R}/build/sp/gzp.6502').read(), re.M)}
ipc = open(f'{R}/common/ipc.6502').read(); eq = lambda n: int(re.search(rf'^{n}\s*=\s*&(\w+)', ipc, re.M).group(1), 16)
E_GEN = eq('E_GEN'); VW_DV = eq('VW_DV')
IGN = {0x26, 0x6a, 0x6b, 0x67, 0x68, 0x8f, 0x90, 0x9b, 0x9c, 0x4c, 0x4d, 0x4e, 0x57, 0x5e, 0x58, 0x59, 0x5a, 0x5b, 0x5c, 0x5d, 0x5f, 0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x66}
sprs = json.load(open(f'{R}/hot/sprites/sprite-combos.json'))['sprites']
class M:
    def __init__(s, real):
        s.mem = bytearray(65536); s.mem[0x9800:0xB000] = open(f'{R}/build/sp/PAX.bin', 'rb').read(); s.mpu = MPU(memory=s.mem); s.eb = 0   # (port4: the plot logic is the spr bank's, spr/pl.6502: AUX &9800-&AFFF)
        for n, a in (('SPLOW', S['sp_init']), ('SPLOW2', S.get('splow2'))):        # (s47, s48: the sprite bank's code in main memory)
            if a is not None and os.path.exists(f'{R}/build/sp/{n}.bin'): b = open(f'{R}/build/sp/{n}.bin', 'rb').read(); s.mem[a:a + len(b)] = b
        if real:
            a = S['spr_po']
            a = S['plot_sprite'] - 6; assert s.mem[a] == 0xA6 and s.mem[a + 2] == 0xE0 and s.mem[a + 3] == 0xA0 and s.mem[a + 4] == 0xF0, 'spr_po has no LDX zp : CPX #&A0 : BEQ before plot_sprite'
            s.mem[a + 5] = 0
    def call(s, pc, x):
        STOP = 0x0300; s.mem[STOP] = 0; m = s.mpu; m.sp = 0xFD; s.mem[0x1FF] = (STOP - 1) >> 8; s.mem[0x1FE] = (STOP - 1) & 255
        m.pc = pc; m.x = x; n = 0; s.dry = False
        while m.pc != STOP:
            if m.pc == S['eb_go']: s.dry = True
            if m.pc == S.get('th_act'):         # (port4: the act is the hot bank's (show, ensure): as an RTS here; the bytes it is given, &5B-&5F, are left out)
                m.pc = (s.mem[0x101 + m.sp] | s.mem[0x102 + m.sp] << 8) + 1; m.sp += 2; continue
            m.step(); n += 1
            assert n < 100000, f'no end: {m.pc:04X}'
        return n
rng = random.Random(int(os.environ.get('SEED', 1))); A, B = M(False), M(True)
bad = dry = tele = 0; kinds = {}
for case in range(N):
    slot = rng.randrange(16); vx = rng.randrange(256); vy = rng.randrange(256); vf = 0
    far = rng.choice('xy' if rng.random() < 0.9 else ['xy'])           # (far along which; 'xy': both, which the game's own dry plot takes)
    near = lambda v, hi: (v + rng.choice([0xFF, 0, 1, hi - 2, hi - 1, hi, hi + 1, rng.randrange(-1, hi + 2) & 255])) & 255
    x = (vx + rng.randrange(8, 0xFF)) & 255 if 'x' in far else near(vx, 6)
    y = (vy + rng.randrange(6, 0xFF)) & 255 if 'y' in far else near(vy, 4)
    spr = rng.choice(sprs); tp = rng.random() < 0.33
    zp = bytearray(rng.randrange(256) for _ in range(256))
    zp[Z['current_object']] = slot; zp[Z['this_object_x']] = x; zp[Z['this_object_y']] = y
    zp[Z['this_object_x_low']] = rng.choice([0, 0xF0, 0xFF, rng.randrange(256)]); zp[Z['this_object_y_low']] = rng.choice([0, 0xF8, 0xFF, rng.randrange(256)])
    zp[Z['this_object_sprite']] = spr; zp[Z['this_object_flags']] = (rng.randrange(256) & 0xEF) | (0x10 if tp else 0)
    zp[Z['skip_sprite_calculation_flags']] = 0xA0
    zp[0x58] = vx; zp[0x5A] = vy   # (cam, plan section 76: the screen S, VW_XL .. VW_Y, and its motion dS, VW_DV: the plotter's views)
    zp[0x57] = rng.choice([0, 0x10, 0xF0, rng.randrange(16) * 0x10]); zp[0x59] = rng.choice([0, 0x80, 0xC0, rng.randrange(256)])
    main = {E_GEN: rng.randrange(256)}
    for o in (0, 2): main[VW_DV + o] = rng.choice([0, 0x10, 0xF0, 0x40, 0xC0, 0x80, rng.randrange(256)]); main[VW_DV + o + 1] = rng.choice([0, 0xFF])
    scr = bytes(rng.randrange(256) for _ in range(64))
    for m in (A, B):
        m.mem[0:256] = zp
        for a, v in main.items(): m.mem[a] = v
        m.mem[eq('ev_g')] = main[E_GEN] ^ 1     # (the views are worked out afresh)
        for a in range(0x3000, 0x8000, 0x140): m.mem[a:a + 64] = scr
        m.call(S['spr_po'], slot)
    if not A.dry: kinds['real'] = kinds.get('real', 0) + 1
    else: dry += 1; tele += tp; k = f"{far} &{A.mem[Z['skip_sprite_calculation_flags']]:02X}"; kinds[k] = kinds.get(k, 0) + 1
    d = [a for a in range(256) if a not in IGN and A.mem[a] != B.mem[a]]
    if d or A.mem[0x3000:0x8000] != B.mem[0x3000:0x8000] or any(A.mem[a:a + 64] != scr for a in range(0x3000, 0x8000, 0x140)):
        bad += 1
        if bad <= 6: print(f'case {case}: far {far} x {x:02X} y {y:02X} view {vx:02X} {vy:02X} flags {vf:02X} sprite {spr:02X} teleporting {tp}: differ at ' + ', '.join(f'&{a:02X} {A.mem[a]:02X}/{B.mem[a]:02X}' for a in d[:8]))
print(f'ebtest: {N} plots, {dry} dry ({tele} of them teleporting; by which axis is far and the skip flags left: {dict(sorted(kinds.items()))}); zero page as the real plotter leaves it, nothing stored on the screen: {bad} wrong')
sys.exit(1 if bad else 0)
