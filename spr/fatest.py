#!/usr/bin/env python3
"""fatest.py [N]: the plot logic's fast accept (spr/pl.6502 plot_sprite, C1) against the calculations it skips, on a bare 6502 (py65),
two machines with build/sp/PAX.bin: one as built (ev_mv 0: the view did not move), one with ev_mv forced to 1 (every plot by the
loop).  N random plots (default 20000) entered at spr_po with the views set for a view that did not move (the old view the new one),
objects mostly inside the view, some at its edges and outside, old and new places near each other, any sprites, a few teleporting,
any skip flags among 0, &A0, &50 ...  After each: the game's zero page the same on both (but the plotter's scratch the trace leaves
out: &57-&5A, &61-&66, &8F, &90, &9B, &9C; &4C-&4E are compared here: the logic reads them), SH_FLIP when an act follows, and the
same way out: RTS, or the act (TH_ACT with X = 0 show, 1 ensure)."""
import sys, os, random, re, ast, json
from py65.devices.mpu6502 import MPU
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
N = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
S = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{R}/build/sp/symbols.txt').read()))[0]
Z = {m[1]: int(m[2], 16) for m in re.finditer(r'^(\w+)=&(\w+)', open(f'{R}/build/sp/gzp.6502').read(), re.M)}
ipc = open(f'{R}/common/ipc.6502').read(); eq = lambda n: int(re.search(rf'^{n}\s*=\s*&(\w+)', ipc, re.M).group(1), 16)
E_GEN = eq('E_GEN'); EVG = eq('ev_g'); SHF = eq('SH_FLIP'); VW_DV = eq('VW_DV')
IGN = {0x4c, 0x4d, 0x4e, 0x26, 0x6a, 0x6b, 0x67, 0x68, 0x8f, 0x90, 0x9b, 0x9c, 0x57, 0x58, 0x59, 0x5a, 0x5b, 0x5c, 0x5d, 0x5e, 0x5f, 0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x66}
sprs = json.load(open(f'{R}/hot/sprites/sprite-combos.json'))['sprites']
class M:
    def __init__(s, mv):
        s.mem = bytearray(65536); s.mem[0x9800:0xB000] = open(f'{R}/build/sp/PAX.bin', 'rb').read(); s.mpu = MPU(memory=s.mem); s.mv = mv
    def call(s, x):
        STOP = 0x0300; m = s.mpu; m.sp = 0xFD; s.mem[0x1FF] = (STOP - 1) >> 8; s.mem[0x1FE] = (STOP - 1) & 255
        m.pc = S['spr_po']; m.x = x; n = 0; s.act = None; s.fast = False; s.part = ''; s.last = ''
        while m.pc != STOP:
            if m.pc == S['th_act']: s.act = m.x; break
            if m.pc == S['consider_whether_object_has_changed'] and s.last == 'fa': s.fast = True
            s.last = 'fa' if m.pc == S['ps_xf'] - 3 else ''   # (WT8: the whole accept's JMP consider_whether_object_has_changed)
            if m.pc == S['ps_xf']: s.part = 'x'
            if m.pc == S['psy_l'] and m.x == 3: s.part = 'y'
            m.step(); n += 1
            assert n < 100000, f'no end: {m.pc:04X}'
rng = random.Random(int(os.environ.get('SEED', 1))); A, B = M(0), M(1)
bad = fast = 0; acts = {}; parts = {'x': 0, 'y': 0}
for case in range(N):
    slot = rng.randrange(16); vx = rng.randrange(256); vy = rng.randrange(256); vxl = rng.choice([0, 0x10, 0xF0, rng.randrange(16) * 16]); vyl = rng.choice([0, 0x80, 0xC0, rng.randrange(256)])
    def near(v, hi): return (v + rng.choice([rng.randrange(1, hi - 1)] * 6 + [0xFF, 0, hi - 1, hi, hi + 1, rng.randrange(-2, hi + 3)])) & 255
    x = near(vx, 7); y = near(vy, 4); xo = (x + rng.choice([0, 0, 0, 1, 0xFF])) & 255 if rng.random() < 0.9 else near(vx, 7); yo = (y + rng.choice([0, 0, 0, 1, 0xFF])) & 255 if rng.random() < 0.9 else near(vy, 4)
    zp = bytearray(rng.randrange(256) for _ in range(256))
    zp[Z['current_object']] = slot
    for n, v in (('this_object_x', x), ('this_object_y', y), ('this_object_x_old', xo), ('this_object_y_old', yo)): zp[Z[n]] = v
    for n in ('this_object_x_low', 'this_object_x_low_old'): zp[Z[n]] = rng.choice([0, 0xF0, 0xFF, rng.randrange(256)])
    for n in ('this_object_y_low', 'this_object_y_low_old'): zp[Z[n]] = rng.choice([0, 0xF8, 0xFF, rng.randrange(256)])
    sp = rng.choice(sprs); zp[Z['this_object_sprite']] = sp; zp[Z['this_object_sprite_old']] = sp if rng.random() < 0.7 else rng.choice(sprs)
    if rng.random() < 0.5: zp[Z['this_object_palette_old']] = zp[Z['this_object_palette']]; zp[Z['this_object_flipping_flags_old']] = zp[Z['this_object_flipping_flags']]
    tp = rng.random() < 0.05; zp[Z['this_object_flags']] = (rng.randrange(256) & 0xEF) | (0x10 if tp else 0); zp[Z['this_object_flags_old']] = (rng.randrange(256) & 0xEF) | (0x10 if rng.random() < 0.05 else 0)
    zp[Z['skip_sprite_calculation_flags']] = rng.choice([0] * 12 + [0xA0, 0x50, 0x80, 0x20, 0xF0, 0x40, 0x10])
    g = rng.randrange(256)
    dv = [0, 0, 0, 0] if rng.random() < 0.4 else [rng.choice([0, 0x10, 0xF0, 0x40, 0xC0, 0x80, rng.randrange(256)]), rng.choice([0, 0, 0xFF, 0xFF, 1, 0xFE]), rng.choice([0, 0x20, 0xE0, 0x80, rng.randrange(256)]), rng.choice([0, 0, 0xFF, 0xFF, 1, 0xFE])]
    zp[0x57] = vxl; zp[0x58] = vx; zp[0x59] = vyl; zp[0x5A] = vy
    for m in (A, B):
        m.mem[0:256] = zp; m.mem[E_GEN] = g; m.mem[EVG] = g ^ 1        # (the views are worked out afresh by e_view, from the zero page's view and its motion)
        for k, v in enumerate(dv): m.mem[VW_DV + k] = v
        if m.mv: a = S['plot_sprite']; m.mem[a:a + 3] = bytes([0x4C, S['ps_slow'] & 255, S['ps_slow'] >> 8])   # (this machine: every plot by the loop)
        m.call(slot)
    fast += A.fast; parts[A.part] = parts.get(A.part, 0) + 1; acts[A.act] = acts.get(A.act, 0) + 1
    d = [a for a in range(256) if a not in IGN and A.mem[a] != B.mem[a]]
    if d or A.act != B.act or (A.act is not None and A.mem[SHF] != B.mem[SHF]) or B.fast or B.part:
        bad += 1
        if bad <= 8: print(f'case {case}: x {x:02X}/{xo:02X} y {y:02X}/{yo:02X} view {vx:02X} {vy:02X} flags {zp[Z["skip_sprite_calculation_flags"]]:02X} sprites {sp:02X}/{zp[Z["this_object_sprite_old"]]:02X}: act {A.act}/{B.act}, SH_FLIP {A.mem[SHF]:02X}/{B.mem[SHF]:02X}, differ at ' + ', '.join(f'&{a:02X} {A.mem[a]:02X}/{B.mem[a]:02X}' for a in d[:8]))
print(f'fatest: {N} plots, {fast} by the fast accept, {parts['x']} by the passes across only (clear down), {parts['y']} by the passes down only (clear across); ways out {dict(sorted((str(k), v) for k, v in acts.items()))}; zero page, the act and SH_FLIP as the calculations leave them: {bad} wrong')
sys.exit(1 if bad else 0)
