#!/usr/bin/env python3
"""kftest.py [N] [FIELDS] [OLD_DIR]: kp_forget (hot/partf.6502) with the particles' keys (kx, ky: kp_keys), on a bare
6502 (py65), against the build before (OLD_DIR: its SP.bin and symbols.txt; default build/min/stage/s22/sp-before,
the kp_forget that works the keys out from kp_s on the fly).
  A. N random cases (default 20,000): the same particle table (kp_s, the kept bits kp_c+2 none or not, kp_n -1 to 31)
     and the same step (a column left or right or none; 0, 1 or 2 vertical steps up or down; so diagonals too), the
     window anywhere in the world (keys wrapping both ways), the particles put at random, on the leaving column, on
     the cells the vertical step takes, next to them, or both; the new build's keys made by kp_keys (every particle),
     then each build's kp_forget: the kept bits of every particle must be the same.  Cycles of each are counted
     (py65: bare 6502 cycles; all of kp_forget's memory is the bank's, 2 MHz on the Electron).
  B. FIELDS fields (default 6,000) of the particles run for real on both builds: requests pushed at random about the
     window, the game's loop counted at random, five units a field (kp_unit, as slots 6, 7 and 8 call it), then
     sp_field with a random move (none, a column either way, one or two vertical steps either way, diagonals); after
     each field's units the new build's keys must be right for every particle with a kept pixel (kp_keys run first),
     and the particle tables, kept pixels and the screen must be the old build's.  (pt, plan section 66: the making changed on
     purpose -- the flags from the request, no step on, the object's velocity by bit 0 -- so for a build with sl_n, B checks the new
     build alone: the keys as above, and every field the screen is the starting screen EOR every kept pixel EOR every pixel
     kp_forget has forgotten: a pixel is only ever put on or taken off through its kept record.)  Exit 0: no difference."""
import sys, os, random, re, ast
from py65.devices.mpu6502 import MPU
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
N = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
NF = int(sys.argv[2]) if len(sys.argv) > 2 else 6000
OLD = sys.argv[3] if len(sys.argv) > 3 else f'{R}/build/min/stage/s22/sp-before'
def syms(f): return ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f).read()))[0]
class PM:                                               # (pa) main memory and paged sideways banks: a write of &FE05 pages (sp_init, the thunks)
    def __init__(s, banks, cur): s.ram = bytearray(65536); s.banks = banks; s.bk = banks[cur]
    def __getitem__(s, a):
        if a.__class__ is slice: assert (a.stop or 0) <= 0x8000; return s.ram[a]
        return s.bk[a - 0x8000] if 0x8000 <= a < 0xC000 else s.ram[a]
    def __setitem__(s, a, v):
        if a.__class__ is slice: assert (a.stop or 0) <= 0x8000; s.ram[a] = v; return
        if 0x8000 <= a < 0xC000: s.bk[a - 0x8000] = v
        else:
            s.ram[a] = v
            if a == 0xFE05: s.bk = s.banks.setdefault(v & 15, bytearray(16384))
    def __len__(s): return 65536
class AV:                                               # (pa) AUX, by its addresses (the harness's view of the particles' state)
    def __init__(s, b): s.b = b
    def __getitem__(s, a): return s.b[slice(a.start - 0x8000, a.stop - 0x8000)] if a.__class__ is slice else s.b[a - 0x8000]
    def __setitem__(s, a, v):
        if a.__class__ is slice: s.b[a.start - 0x8000:a.stop - 0x8000] = v
        else: s.b[a - 0x8000] = v
PANAMES = set(re.findall(r'(?m)^\.(\w+)', open(f'{R}/spr/pa.6502').read()))
class M:
    def __init__(s, d):
        s.S = syms(f'{d}/symbols.txt'); s.pa = 'pa_lo' in s.S
        if s.pa:                                        # (pa: the particles in AUX, bank 7: AUX.bin beside the build's images)
            ax = bytearray(open(os.environ.get('AUXBIN', f'{R}/build/min/e/AUX.bin'), 'rb').read()); ax += bytes(16384 - len(ax))
            s.mem = PM({5: bytearray(open(f'{d}/SP.bin', 'rb').read()), 7: ax}, 5); s.mem.ram[0x2F00] = 7; s.pm = AV(ax)
        else:
            s.mem = bytearray(65536); s.mem[0x8000:0xC000] = open(f'{d}/SP.bin', 'rb').read(); s.pm = s.mem
        s.mpu = MPU(memory=s.mem)
        if os.path.exists(f'{d}/SPLOW.bin'): b = open(f'{d}/SPLOW.bin', 'rb').read(); s.mem[0x2800:0x2800 + len(b)] = b   # (s47: sp_init in main memory)
        if os.path.exists(f'{d}/SPLOW2.bin'): b = open(f'{d}/SPLOW2.bin', 'rb').read(); s.mem[s.S['splow2']:s.S['splow2'] + len(b)] = b   # (s48: more of it)
        if s.pa: s.call(s.S['sp_init'], a=5, x=6)     # (pa: the thunks' immediates, the banks' numbers, are sp_init's)
    def call(s, pc, a=0, x=0, y=0):
        STOP = 0x0300; m = s.mpu; m.sp = 0xFD; s.mem[0x1FF] = (STOP - 1) >> 8; s.mem[0x1FE] = (STOP - 1) & 255
        m.pc = pc; m.a, m.x, m.y = a, x, y; c0 = m.processorCycles; n = 0
        while m.pc != STOP:
            m.step(); n += 1
            assert n < 400000, f'no end: {m.pc:04X}'
        return m.processorCycles - c0
    def at(s, n, k):
        if s.pa and n in ('kx', 'ky'): return s.pm, s.S['kp_c'] + 8 * k + (3 if n == 'kx' else 4)   # (pa: the keys in the kept record)
        return (s.pm if s.pa and n in PANAMES else s.mem), s.S[n] + k
    def r(s, n, k=0): m, a = s.at(n, k); return m[a]
    def w(s, n, v, k=0):
        if n in s.S or (s.pa and n in ('kx', 'ky')): m, a = s.at(n, k); m[a] = v & 255     # (kp_n8: none after section 23)
    def forget(s): return s.call(s.S['sp_fgt'] if s.pa else s.S['kp_forget'])   # (pa: staged, AUX's pa_forget by its thunk)
    def unit(s): return s.call(s.S['pa_in'] if s.pa else s.S['kp_unit'])         # (pa: AUX's unit by the thunk's second half)
def kx(p): return (p[4] & 0x1F) | (p[2] & 0xE0)
def ky(p): return ((((p[5] << 1) | (p[3] >> 7)) << 3) | (p[4] & 7)) & 255
rng = random.Random(int(os.environ.get('SEED', 1)))
new = M(os.environ.get('NEW', f'{R}/build/sp')); old = M(OLD)
HASKK = 'kp_keys' in new.S                              # (the build of section 22: kp_keys; after section 23 the step stores the keys)
bad = 0
def say(m):
    global bad
    bad += 1
    if bad <= 12: print(m)
# ---- A: kp_forget, old against new, on random tables and steps
SPW = 56
cyc = {'old': [], 'new': [], 'keys': []}; nhit = 0; kinds = {}
for case in range(N):
    wx = rng.randrange(2048) if rng.random() < 0.8 else rng.choice([0, 1, 2047, 2046, 2047 - 55, 255, 256])
    wy = rng.randrange(8192) if rng.random() < 0.8 else rng.choice([0, 2, 8190, 8188, 510, 512, 4094])
    iqx = rng.choice([0, 1, -1]); iqy = rng.choice([0, 2, 4, -2, -4])
    if rng.random() < 0.05: iqx, iqy = 0, 0
    kind = ('none' if not iqx and not iqy else 'diag' if iqx and iqy else 'col' if iqx else 'vert') + (f'{iqy:+d}' if iqy else '') + (('R' if iqx > 0 else 'L') if iqx else '')
    kinds[kind] = kinds.get(kind, 0) + 1
    n = rng.choice([-1, 0, 31, rng.randrange(32), rng.randrange(32)])
    colk = (wx if iqx >= 0 else wx + SPW - 1) & 255; colk = ((colk << 5) | (colk >> 3)) & 255
    s = (iqy >> 1) if iqy else 0
    vk = (((wy >> 1) + (s + 72 if s < 0 else -8)) & 255); vn = abs(s)
    tab = []
    for i in range(32):
        p = [rng.randrange(256) for _ in range(8)]
        how = rng.random()
        if how < 0.3:                                   # on (or next to) the leaving column
            k = (colk + rng.choice([0, 0, 0, 1, -1])) & 255; p[4] = (p[4] & 0xE0) | (k & 0x1F); p[2] = (p[2] & 0x1F) | (k & 0xE0)
        if 0.2 < how < 0.6:                             # in (or next to) the cells the vertical step takes (on the column too, sometimes)
            k = (vk + rng.choice([0, 1, 1, -1, 2, vn, vn - 1])) & 255
            p[5] = (p[5] & 0xF0) | (k >> 4); p[3] = (p[3] & 0x7F) | ((k << 4) & 0x80); p[4] = (p[4] & 0xF8) | (k & 7)
        tab.append(p)
    kc = [rng.choice([0, rng.randrange(1, 256)]) for _ in range(32)]
    for m in (old, new):
        for i in range(32):
            m.pm[m.S['kp_s'] + 8 * i: m.S['kp_s'] + 8 * i + 8] = bytes(tab[i]); m.pm[m.S['kp_c'] + 8 * i + 2] = kc[i]
        m.w('kp_n', n); m.w('kp_n8', 8 * n)
        m.w('w_x', wx); m.w('w_x', wx >> 8, 1); m.w('w_y', wy); m.w('w_y', wy >> 8, 1); m.w('iq', iqx); m.w('iq', iqy, 1)
    if HASKK: new.w('kf_np', 2); new.w('kf_ll', 0); new.w('kp_left', 0); cyc['keys'].append(new.call(new.S['kp_keys']))
    else:                                               # (section 23: the keys are the step's; here, as it stores them)
        for i in range(32): new.w('kx', kx(tab[i]), i); new.w('ky', ky(tab[i]), i)
        cyc['keys'].append(0)
    for i in range(32):
        if i <= n and (new.r('kx', i) != kx(tab[i]) or new.r('ky', i) != ky(tab[i])): say(f'A{case}: particle {i}: keys {new.r("kx", i):02X} {new.r("ky", i):02X}, want {kx(tab[i]):02X} {ky(tab[i]):02X}')
    cyc['old'].append(old.forget()); cyc['new'].append(new.forget())
    for i in range(32):
        a, b = old.pm[old.S['kp_c'] + 8 * i + 2], new.pm[new.S['kp_c'] + 8 * i + 2]
        if a != b: say(f'A{case} ({kind}, w {wx},{wy}, n {n}): particle {i}: old {a:02X} new {b:02X} (was {kc[i]:02X})')
        if kc[i] and not a: nhit += 1
def st(v): return f'worst {max(v)}, mean {sum(v) / len(v):.0f}'
print(f'A: {N} cases {dict(sorted(kinds.items()))}; {nhit} kept pixels forgotten; differences so far {bad}')
print(f'   kp_forget cycles: old {st(cyc["old"])}; new {st(cyc["new"])}; kp_keys (every particle) {st(cyc["keys"])}')
# the worst cases: 32 particles, every one hit, column and two vertical steps (diagonal); and none hit
for allhit in (1, 0):
    for m in (old, new):
        wy = 4000; vk = ((wy >> 1) - 8) & 255
        wx = next(x for x in range(1000, 1100) if (((x & 255) << 5 | (x & 255) >> 3) & 7) == (vk & 7)); colk = (wx & 255); colk = ((colk << 5) | (colk >> 3)) & 255
        for i in range(32):
            p = [0] * 8; k = colk if allhit else colk ^ 0x10; p[4] = k & 0x1F; p[2] = k & 0xE0
            kk = vk if allhit else (vk + 4) & 255; p[5] = (kk >> 4) & 15; p[3] = (kk << 4) & 0x80
            assert (kk & 7) == (p[4] & 7) or not allhit
            if not allhit: p[4] = (p[4] & 0xF8) | (kk & 7)
            m.pm[m.S['kp_s'] + 8 * i: m.S['kp_s'] + 8 * i + 8] = bytes(p); m.pm[m.S['kp_c'] + 8 * i + 2] = 0x55
        m.w('kp_n', 31); m.w('kp_n8', 248); m.w('w_x', wx); m.w('w_x', wx >> 8, 1); m.w('w_y', wy); m.w('w_y', wy >> 8, 1); m.w('iq', 1); m.w('iq', 4, 1)
    if HASKK: new.w('kf_np', 2); new.call(new.S['kp_keys'])
    else:
        for i in range(32): p = new.pm[new.S['kp_s'] + 8 * i: new.S['kp_s'] + 8 * i + 8]; new.w('kx', kx(p), i); new.w('ky', ky(p), i)
    co, cn = old.forget(), new.forget()
    print(f'   32 particles, diagonal (a column and two vertical steps), {"every one hit" if allhit else "none hit"}: old {co}, new {cn} cycles')
# ---- B: the particles for real, both builds, field by field
SP_P = 0x2F60
for m in (old, new):
    for a in range(0x3000, 0x8000): m.mem[a] = 0
BG8 = 'sp_bg8' in new.S   # (section 50: the new build's background is colour 8, every pixel's bit 3 flipped: its screen is the old's EOR &C0)
for a in range(0x3000, 0x8000):
    if rng.random() < 0.05: v = 0x80 | rng.randrange(0x80); old.mem[a] = v; new.mem[a] = v ^ (0xC0 if BG8 else 0)
    elif BG8: new.mem[a] = old.mem[a] ^ 0xC0
for m in (old, new):
    m.mem[SP_P + 1] = 40; m.mem[SP_P + 2] = 100
    m.mem[0x2F70] = m.mem[0x2F71] = 0; m.mem[0x2F72] = 0; m.mem[0x2F73] = 0
    m.mem[0x2F74] = m.mem[0x2F75] = 0xFF; m.mem[0x2F76] = m.mem[0x2F77] = 0xFF
    m.call(m.S['sp_init'], a=5, x=6)
    for k in range(4): m.w('cr_rng', [0x13, 0x57, 0x9B, 0xDF][k], k)
NEWSEM = 'sl_n' in new.S; KT = new.S['kp_tab']
bg0 = int.from_bytes(bytes(new.mem[0x3000:0x8000]), 'big'); ledger = bytearray(0x5000); nscr = 0
def kept(m): return [(m.pm[m.S['kp_c'] + 8 * i] | m.pm[m.S['kp_c'] + 8 * i + 1] << 8, m.pm[m.S['kp_c'] + 8 * i + 2]) for i in range(32)]
MV = [0, 1, 2, 3, 4]; nchk = 0; nlive = 0; nfgt = 0; moves = {}
def wxy(m): return m.r('w_x') | m.r('w_x', 1) << 8, m.r('w_y') | m.r('w_y', 1) << 8
for f in range(NF):
    if rng.random() < 0.35:                             # the game: a request about the window
        wx, wy = wxy(old); hd = old.mem[0x2F70]
        if ((hd + 16) & 0x7F) != old.mem[0x2F71]:
            x = (wx * 32 + rng.randrange(-200, 56 * 32 + 200)) & 0xFFFF; y = (wy * 8 + rng.randrange(-300, 128 * 8 + 300)) & 0xFFFF
            q = [11 * rng.choice([0, 1, 2, 2, 2, 3, 4, 5, 6, 7, 8, 9, 10]), 1 + rng.randrange(4), x & 255, y & 255, x >> 8, y >> 8] + [rng.randrange(256) for _ in range(7)] + [rng.randrange(64), rng.randrange(64), 0]
            if NEWSEM: q[15] = new.pm[KT + q[0] + 6]   # (the kind's flags in the request's sixteenth byte, as pq_push gives them)
            for m in (old, new): m.mem[0x2F80 + hd: 0x2F80 + hd + 16] = bytes(q); m.mem[0x2F70] = (hd + 16) & 0x7F
    if rng.random() < 0.3:
        for m in (old, new): m.mem[0x2F72] = (m.mem[0x2F72] + 1) & 255
    for u in range(rng.choice([5, 5, 5, 4, 0, 1, 9, 10, 10, 20])):    # (five a field; the keyboard's slot one less; ten or more when a playfield frame takes two fields or more and sp_field is not called; none)
        for m in (old, new): m.unit()
    if HASKK: new.call(new.S['kp_keys'])
    kn = new.r('kp_n'); kn = -1 if kn == 0xFF else kn
    for i in range(kn + 1):
        if new.pm[new.S['kp_c'] + 8 * i + 2]:
            p = new.pm[new.S['kp_s'] + 8 * i: new.S['kp_s'] + 8 * i + 8]; nlive += 1
            if new.r('kx', i) != kx(p) or new.r('ky', i) != ky(p): say(f'B{f}: particle {i} (of {kn + 1}): keys {new.r("kx", i):02X} {new.r("ky", i):02X}, want {kx(p):02X} {ky(p):02X}')
    nchk += 1
    x = rng.choice([0, 0, 1, 1, 2, 2, 3, 4]); y = rng.choice([0, 0, 0, 3, 4])
    if x in (3, 4) and y: y = x                         # (the playfield's double-rate move is the same way as the slot's)
    moves[(x, y)] = moves.get((x, y), 0) + 1
    before = sum(1 for i in range(32) if old.pm[old.S['kp_c'] + 8 * i + 2])
    k0 = kept(new)
    for m in (old, new): m.call(m.S['sp_field'], x=x, y=y)
    nfgt += before - sum(1 for i in range(32) if old.pm[old.S['kp_c'] + 8 * i + 2])
    if NEWSEM:
        for (a0, b0), (a1, b1) in zip(k0, kept(new)):
            if b0 and not b1: ledger[a0 - 0x3000] ^= b0
        exp = bytearray(ledger)
        for a1, b1 in kept(new):
            if b1: exp[a1 - 0x3000] ^= b1
        nscr += 1
        if int.from_bytes(bytes(new.mem[0x3000:0x8000]), 'big') ^ bg0 != int.from_bytes(bytes(exp), 'big'): say(f'B{f}: the screen is not the start EOR the kept and forgotten pixels')
        continue
    for nm in ('kp_n', 'kp_left', 'cr_n', 'w_x', 'w_y', 'cl_x', 'cl_w', 'cl_r', 'cl_n'):
        if old.r(nm) != new.r(nm): say(f'B{f}: {nm} old {old.r(nm):02X} new {new.r(nm):02X}')
    for i in range(32):
        a = old.pm[old.S['kp_c'] + 8 * i: old.S['kp_c'] + 8 * i + 3]; b = new.pm[new.S['kp_c'] + 8 * i: new.S['kp_c'] + 8 * i + 3]
        if a != b: say(f'B{f}: particle {i} kept pixel old {a.hex()} new {b.hex()}')
    if old.pm[old.S['kp_s']:old.S['kp_s'] + 256] != new.pm[new.S['kp_s']:new.S['kp_s'] + 256]: say(f'B{f}: particle table differs')
    if f % 50 == 0 and old.mem[0x3000:0x8000] != (bytes(b ^ 0xC0 for b in new.mem[0x3000:0x8000]) if BG8 else new.mem[0x3000:0x8000]): say(f'B{f}: screen differs')
if NEWSEM: print(f'B (section 66: the new build alone): {nscr} screens checked against the kept and forgotten pixels')
print(f'B: {NF} fields, moves {dict(sorted(moves.items()))}; {nlive} live kept pixels checked; {nfgt} forgotten; units: steps etc. as run')
print(f'kftest: {bad} differences')
sys.exit(1 if bad else 0)
