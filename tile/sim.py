#!/usr/bin/env python3
"""sim.py [FIELDS] [SEED]: the playfield bank on a bare 6502 (py65), the engine's display code stood in for by
a model of its strip: every field the window's cells, the invariant region and the gap cells are checked
against the map (map/world.bin), and the slot's length in cycles is counted (no 1 MHz stretching here).
(The strip's non-zero stores to the leak byte, &7E07, are counted: reported only.)  The blank paths: each
slot's blank cells and other units saved are read from the bank's counters and summed; the slot's cycle count
must be one number a move whatever they were (the bank burns what it would have given a sprite bank).
Env: KMASK (allowed request bits), DET=1 (trace), X0, Y0 (start square), NEAR=1 (the target always one step
ahead, as before double-rate vertical steps: otherwise each held request's target is 1, 2, 3 or 32 steps ahead)."""
import re, ast, os, random, re, sys
from py65.devices.mpu6502 import MPU
here = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(here, '..', 'build', 'pf')
Y = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{B}/symbols.txt').read()))[0]
E = {m.group(1): int(m.group(2), 16) for m in re.finditer(r'^(\w+) = &([0-9A-F]+)', open(f'{B}/engine.6502').read(), re.M)}
bank = open(f'{B}/PF.bin', 'rb').read()
W = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'data', 'world.bin'), 'rb').read(); MW, MH = 4096, 8192
N = int(sys.argv[1]) if len(sys.argv) > 1 else 2000; rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
KMASK = int(os.environ.get('KMASK', '15')); DET = os.environ.get('DET')
class Mem(list):   # (jump: the ULA's status reads as the RTC and display end, always: pj_sync)
    def __setitem__(s, a, v):
        if type(a) is int and 0xFE00 <= a < 0xFF00: return
        list.__setitem__(s, a, v)
mpu = MPU(); mpu.memory = Mem(mpu.memory); mem = mpu.memory; list.__setitem__(mem, 0xFE00, 0x0C); mpu.cycletime = list(mpu.cycletime); mpu.cycletime[0xCE] = 6   # (py65 has DEC abs at 3 cycles)
for i, b in enumerate(bank): mem[0x8000 + i] = b
TH = int(re.search(r'TH_MAP\s*=\s*&(\w+)', open(f'{here}/../common/ipc.6502').read()).group(1), 16)   # (wa) the map lookup is the fourth bank's: its tools' copy at &C000 (AUXT.bin), the thunk's JSR pointed at it
for i, b in enumerate(open(f'{B}/AUXT.bin', 'rb').read()): mem[0xC000 + i] = b
mem[TH + 6] = 0x00; mem[TH + 7] = 0xC0
for n in ('ENG_BUILD', 'ENG_SETUP_FRAME', 'ENG_FRAME_TOP'): mem[E[n]] = 0x60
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
HB = E['ENG_HBUF0']; LEAK = 0x7E07; leaks = [0]
def strip():
    """The engine's strip for the field about to be shown: 128 stores down the entering and leaving cells."""
    cin, cout, y, wy = w16(E['ENG_CIN0']), w16(E['ENG_COUT0']), mem[E['ENG_HROW']], mem[E['ENG_WY']]
    P = (wy >> 3) & 1; k = (wy + 1) & 7
    off = lambda P, k: (9 + k) if (P == 1 and k < 6) else (1 + k)
    a = mem[HB + off(P, k - 1) + y]; row = 0
    for w in range(1, 129):
        if a and 0x3000 + (cin - 0x3000 + 576 * row) % 0x5000 + k == LEAK: leaks[0] += 1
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
NEAR = os.environ.get('NEAR'); dist = 1; dbl = 0
bl = {}; snaps = []; det = []; tailv = 0; grp = {}; cyc = {}; tails = []; moves = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0}; wrong = 0; req = 0; hold = 0
for f in range(N):
    if hold == 0:
        req = rng.choice([0, 1, 2, 4, 8, 5, 6, 9, 10, 1, 2, 4, 8]) & KMASK; hold = rng.choice([1, 3, 8, 20, 40, 90]); dist = 1 if NEAR else rng.choice([1, 2, 2, 3, 32])
    hold -= 1
    # the request as a target: a step ahead of where the window is, each way wanted
    x0, y0, _ = state(); tx = (x0 + (1 if req & 2 else -1 if req & 1 else 0)) % 2048; ty = (y0 + (2 * dist if req & 8 else -2 * dist if req & 4 else 0)) % 8192
    if (req & 3) == 3: tx = x0
    if (req & 12) == 12: ty = y0
    mem[Y['pf_tgx']] = tx & 255; mem[Y['pf_tgx'] + 1] = tx >> 8; mem[Y['pf_tgy']] = ty & 255; mem[Y['pf_tgy'] + 1] = ty >> 8
    job = mem[Y['pf_job']]
    snap = list(mem) + [job]
    n = call(Y['pf_slot']); cyc.setdefault(job, {}); cyc[job][n] = cyc[job].get(n, 0) + 1; moves[job] += 1
    if job: bl.setdefault(job, []).append((mem[Y['pf_bn']], mem[Y['pf_bu']]))        # (the blank cells met, and the other units saved: blank tiles' set-ups, the aligned column's)
    if job in (1, 2):
        cc = (x0 + (56 if job == 1 else -1)) % 2048; up = ((cc >> 3) & 7) >= ((y0 >> 1) & 7); vv = (y0 - 16 * up) % 8192   # (the entering column, its rows' first line)
        key = (job, 'aligned' if ((vv >> 4) & 1) == 0 else 'unaligned', 2 * up + ((y0 >> 3) & 1)); snaps.append((n, snap)); snaps.sort(key=lambda t: t[0]); snaps[1:-1] = []; grp.setdefault(key, []).append(n); det.append((n, key, cc & 7, cc >> 3, vv, w16(E['ENG_CIN0']), w16(E['ENG_COUT0'])))
    strip()
    tails.append(call(Y['pf_tail']))
    if mem[Y['pf_tv']]: tailv += 1
    if mem[Y['pf_done']] & 0x10: dbl += 1
    if DET and f >= int(os.environ.get('DETFROM', '0')): print(f, 'req', req, 'job', job, 'tail', tails[-1], state()[:2], 'y&31', state()[1] & 31, 'V', [mem[Y[n]] for n in ('pf_vx', 'pf_vw', 'pf_vy', 'pf_vh')], 'T', mem[Y['pf_tx']], mem[Y['pf_ty']], 'fill', [mem[Y[n]] for n in ('pf_fm', 'pf_fx', 'pf_fy', 'pf_fn', 'pf_fi')], 'next', mem[Y['pf_job']])
    if not check(f, f' (move {job})'):
        wrong += 1
        if wrong >= int(os.environ.get('MAXBAD', '3')): break
print(f'{f + 1} fields, {wrong} wrong; moves {moves}; vertical steps made in the tail {tailv} (with the slot making one too: {dbl}); non-zero stores to the leak byte by the strip {leaks[0]}')
for j in sorted(cyc): print(f'  slot, move {j}: cycles ' + ', '.join(f'{k} x{v}' for k, v in sorted(cyc[j].items())))
# the blank paths: a blank cell is 7 units of 6 microseconds given back, pf_bu the rest; the slot's cycles above have them burnt (no sprite bank)
for nm, js in (('column', (1, 2)), ('vertical', (3, 4))):
    v = [b for j in js for b in bl.get(j, [])]
    if v: print(f'  {nm} steps: {len(v)}; blank cells a step {sum(b[0] for b in v) / len(v):.2f} (of {20 if nm == "column" else 16}); other units {sum(b[1] for b in v) / len(v):.2f}; given back {6 * sum(7 * b[0] + b[1] for b in v) / len(v):.0f} us a step (least {6 * min(7 * b[0] + b[1] for b in v)}, most {6 * max(7 * b[0] + b[1] for b in v)})')
if os.environ.get('GRP'):
    for k in sorted(grp): print('   ', k, min(grp[k]), max(grp[k]), len(grp[k]))
print(f'  tail: {min(tails)} to {max(tails)} cycles, mean {sum(tails) // len(tails)}')
if os.environ.get('DUMP'):
    for n in ('vj_d', 'vj_e', 'vj_k', 'vj_v', 'vj_sq', 'vj_dc', 'vj_f', 'vj_tr', 'vj_blk', 'vj_a', 'vj_dh', 'vj_g', 'cj_t', 'cj_gi', 'cj_j'): print(n, hex(w16(Y[n])))
    print('vl', [hex(mem[Y['vl'] + i]) for i in range(8)], 'vh', [hex(mem[Y['vh'] + i]) for i in range(8)])
    gi = (mem[Y['vj_sq']] & 15) | ((w16(Y['vj_v']) >> 1) & 0x70); print('grid', gi, [hex(mem[Y[n] + gi]) for n in ('gr_t', 'gr_pl', 'gr_ph')])
    D = open(os.path.join(here, 'data', 'squares.bin'), 'rb').read(); sq = mem[Y['vj_sq']]; sy = (w16(Y['vj_v']) >> 5) & 255; o = (sy * 256 + sq) * 5; print('square', sq, sy, list(D[o:o + 5]))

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
