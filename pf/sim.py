#!/usr/bin/env python3
"""sim.py [FIELDS] [SEED]: the playfield bank on a bare 6502 (py65), the engine's display code stood in for by
a model of its strip: every field the window's cells, the invariant region and the gap cells are checked
against the map (map/world.bin), and the slot's length in cycles is counted (no 1 MHz stretching here).
Env: KMASK (allowed request bits), DET=1 (trace), X0, Y0 (start square)."""
import ast, os, random, re, sys
from py65.devices.mpu6502 import MPU
here = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(here, '..', 'build', 'pf')
Y = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{B}/symbols.txt').read()))[0]
E = {m.group(1): int(m.group(2), 16) for m in re.finditer(r'^(\w+) = &([0-9A-F]+)', open(f'{B}/engine.6502').read(), re.M)}
bank = open(f'{B}/PF.bin', 'rb').read()
W = open('/Users/ebenupton/exile/map/world.bin', 'rb').read(); MW, MH = 4096, 8192
N = int(sys.argv[1]) if len(sys.argv) > 1 else 2000; rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
KMASK = int(os.environ.get('KMASK', '15')); DET = os.environ.get('DET')
mpu = MPU(); mem = mpu.memory; mpu.cycletime = list(mpu.cycletime); mpu.cycletime[0xCE] = 6   # (py65 has DEC abs at 3 cycles)
for i, b in enumerate(bank): mem[0x8000 + i] = b
for n in ('ENG_BUILD', 'ENG_SETUP_FRAME', 'ENG_ULA_APPLY', 'ENG_BOOT_SYNC'): mem[E[n]] = 0x60
STOP = 0xFFF0
def call(addr, a=0, x=0, y=0, limit=4000000):
    mpu.a, mpu.x, mpu.y = a, x, y; mpu.sp = 0xFD; mem[0x1FF] = (STOP - 1) >> 8; mem[0x1FE] = (STOP - 1) & 255
    mpu.pc = addr; c0 = mpu.processorCycles; n = 0
    while mpu.pc != STOP:
        mpu.step(); n += 1
        if n > limit: raise SystemExit(f'runaway at {mpu.pc:04X}')
    return mpu.processorCycles - c0
w16 = lambda a: mem[a] | mem[a + 1] << 8
def state():
    return w16(Y['pf_x']), w16(Y['pf_y']), w16(E['ENG_PA0'])
def addr(pa0, dc, dr): return 0x3000 + ((pa0 - 0x3000) + 8 * dc + 576 * dr) % 0x5000
def expect(c, line):          # the byte of map byte column c, map line: two pixels' physical colours
    y = line % MH; x = (2 * c) % MW
    return (W[y * MW + x], W[y * MW + x + 1])
def phys(b):                   # a MODE 2 byte's two pixels as physical colours (8 + c shows as c)
    l = ((b >> 7) & 1) << 3 | ((b >> 5) & 1) << 2 | ((b >> 3) & 1) << 1 | ((b >> 1) & 1)
    r = ((b >> 6) & 1) << 3 | ((b >> 4) & 1) << 2 | ((b >> 2) & 1) << 1 | (b & 1)
    return (l & 7, r & 7)
HB = E['ENG_HBUF0']
def strip():
    """The engine's strip for the field about to be shown: 128 stores down the entering and leaving cells."""
    cin, cout, y, wy = w16(E['ENG_CIN0']), w16(E['ENG_COUT0']), mem[E['ENG_HROW']], mem[E['ENG_WY']]
    P = (wy >> 3) & 1; k = (wy + 1) & 7
    off = lambda P, k: (9 + k) if (P == 1 and k < 6) else (1 + k)
    a = mem[HB + off(P, k - 1) + y]; row = 0
    for w in range(1, 129):
        mem[0x3000 + (cin - 0x3000 + 576 * row) % 0x5000 + k] = a
        mem[0x3000 + (cout - 0x3000 + 576 * row) % 0x5000 + k] = 0
        if (P, k) in ((0, 0), (1, 6)): y += 8
        a = mem[HB + off(P, k) + y]
        k += 1
        if k == 8: k = 0; P ^= 1; row += 1
def check(f, why=''):
    x, y, pa0 = state(); top = y >> 3; H = y >> 4; k = (y & 15) >> 1; bad = []
    for dc in range(56):
        c = x + dc; cls = (c >> 3) & 7
        rb = 2 * H if cls < k else 2 * H - 2
        for r in range(rb, rb + 20):
            a = addr(pa0, dc, r - top); vis = (y <= 8 * r + 7 and 8 * r <= y + 127)
            for l in range(8):
                if any(p != e and not (e == 4 and p == 0) for p, e in zip(phys(mem[a + l]), expect(c, 8 * r + l))):   # (the map's render shows colour 0 as 4 under water)
                    bad.append((('WINDOW ' if vis and y <= 8 * r + l <= y + 127 else 'region '), dc, r - top, l, mem[a + l], expect(c, 8 * r + l)))
    bot = (y + 127) >> 3
    for r in range(top - 1, bot + 1):
        for g in range(16):
            a = addr(pa0, 56 + g, r - top)
            if any(mem[a + l] for l in range(8)): bad.append(('gap    ', 56 + g, r - top, 0, mem[a], 0))
    # the gap cells the vertical steps have made due beyond the window's rows
    for r, lo, hi in ((2 * H + 18, 0, min(k, 4)), (2 * H + 19, 0, max(k - 4, 0)), (2 * H - 1, max(k - 4, 0), 4), (2 * H - 2, k if k < 4 else 4, 4)):
        for g in range(16):
            c = x + 56 + g
            if lo <= ((c >> 2) & 3) < hi:
                a = addr(pa0, 56 + g, r - top)
                if any(mem[a + l] for l in range(8)): bad.append(('gapdue ', 56 + g, r - top, 0, mem[a], 0))
    if bad:
        print(f'field {f}{why}: x {x} y {y} (H {H} k {k}) pa0 {pa0:04X}: {len(bad)} wrong; first: ' + '; '.join(f'{b[0]}col {b[1]} row {b[2]} line {b[3]} has {b[4]:02X} want {b[5]}' for b in bad[:6]))
    return not bad
X0 = int(os.environ.get('X0', '150')); Y0 = int(os.environ.get('Y0', '78'))
c = call(Y['pf_init'], 6, X0, Y0, limit=40000000); print(f'init: {c} cycles; window at {state()[:2]}; grid {[mem[Y[n]] for n in ("pf_vx", "pf_vw", "pf_vy", "pf_vh")]}')
ok = check(-1, ' (after init)')
snaps = []; det = []; tailv = 0; grp = {}; cyc = {}; tails = []; moves = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0}; wrong = 0; req = 0; hold = 0
for f in range(N):
    if hold == 0:
        req = rng.choice([0, 1, 2, 4, 8, 5, 6, 9, 10, 1, 2, 4, 8]) & KMASK; hold = rng.choice([1, 3, 8, 20, 40, 90])
    hold -= 1
    mem[Y['pf_req']] = req
    job = mem[Y['pf_job']]
    y0 = w16(Y['pf_y']); snap = list(mem) + [job]
    n = call(Y['pf_slot']); cyc.setdefault(job, {}); cyc[job][n] = cyc[job].get(n, 0) + 1; moves[job] += 1
    if job in (1, 2):
        key = (job, 'aligned' if ((w16(Y['cj_v']) >> 4) & 1) == 0 else 'unaligned', mem[Y['cj_t']]); snaps.append((n, snap)); snaps.sort(key=lambda t: t[0]); snaps[1:-1] = []; grp.setdefault(key, []).append(n); det.append((n, key, mem[Y['cj_cl']], mem[Y['cj_sx']], w16(Y['cj_v']), w16(Y['cj_ae']), w16(Y['cj_al'])))
    strip()
    tails.append(call(Y['pf_tail']))
    if mem[Y['pf_tv']]: tailv += 1
    if DET and f >= int(os.environ.get('DETFROM', '0')): print(f, 'req', req, 'job', job, 'tail', tails[-1], state()[:2], 'y&31', state()[1] & 31, 'V', [mem[Y[n]] for n in ('pf_vx', 'pf_vw', 'pf_vy', 'pf_vh')], 'T', mem[Y['pf_tx']], mem[Y['pf_ty']], 'fill', [mem[Y[n]] for n in ('pf_fm', 'pf_fx', 'pf_fy', 'pf_fn', 'pf_fi')], 'next', mem[Y['pf_job']])
    if not check(f, f' (move {job})'):
        wrong += 1
        if wrong >= int(os.environ.get('MAXBAD', '3')): break
print(f'{f + 1} fields, {wrong} wrong; moves {moves}; vertical steps made in the tail {tailv}')
for j in sorted(cyc): print(f'  slot, move {j}: cycles ' + ', '.join(f'{k} x{v}' for k, v in sorted(cyc[j].items())))
if os.environ.get('GRP'):
    for k in sorted(grp): print('   ', k, min(grp[k]), max(grp[k]), len(grp[k]))
print(f'  tail: {min(tails)} to {max(tails)} cycles, mean {sum(tails) // len(tails)}')
if os.environ.get('DUMP'):
    for n in ('vj_d', 'vj_e', 'vj_k', 'vj_v', 'vj_sq', 'vj_dc', 'vj_f', 'vj_tr', 'vj_blk', 'vj_a', 'vj_dh', 'vj_g', 'cj_t', 'cj_gi', 'cj_j'): print(n, hex(w16(Y[n])))
    print('vl', [hex(mem[Y['vl'] + i]) for i in range(8)], 'vh', [hex(mem[Y['vh'] + i]) for i in range(8)])
    gi = (mem[Y['vj_sq']] & 15) | ((w16(Y['vj_v']) >> 1) & 0x70); print('grid', gi, [hex(mem[Y[n] + gi]) for n in ('gr_t', 'gr_pl', 'gr_ph')])
    D = open(os.path.join(here, '..', 'tools', 'scroll', 'squares.bin'), 'rb').read(); sq = mem[Y['vj_sq']]; sy = (w16(Y['vj_v']) >> 5) & 255; o = (sy * 256 + sq) * 5; print('square', sq, sy, list(D[o:o + 5]))

if os.environ.get('DETC'):
    for d in sorted(det)[:12] + sorted(det)[-12:]: print(d[0], d[1], 'cl', d[2], 'sx', d[3], 'v', d[4], 'ae %04X al %04X' % (d[5], d[6]))
if os.environ.get('PROFDIFF'):
    # re-run two column jobs from saved states with a per-PC cycle profile, and show where they differ
    def prof(snapshot):
        for i in range(0x10000): mem[i] = snapshot[i]
        mem[Y['pf_job']] = snapshot[0x10000]; pcs = {}
        mpu.sp = 0xFD; mem[0x1FF] = (STOP - 1) >> 8; mem[0x1FE] = (STOP - 1) & 255; mpu.pc = Y['pf_slot']
        while mpu.pc != STOP:
            pc = mpu.pc; c0 = mpu.processorCycles; mpu.step(); pcs[pc] = pcs.get(pc, 0) + mpu.processorCycles - c0
        return pcs
    a, b = prof(snaps[0][1]), prof(snaps[-1][1]); inv = {v: k for k, v in Y.items()}
    def near(pc):
        q = max((v for v in inv if v <= pc), default=0); return f'{inv.get(q, "?")}+{pc - q}'
    for pc in sorted(set(a) | set(b)):
        if a.get(pc, 0) != b.get(pc, 0): print(f'{pc:04X} {near(pc):20s} {a.get(pc, 0)} vs {b.get(pc, 0)}')
