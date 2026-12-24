#!/usr/bin/env python3
"""rqtest.py [N] (rq): the long slot's queue of images on a bus-exact 6502 (hot/bus6502.py: main memory on the 1 MHz edge, 2 or 3 cycles, dummy accesses made), the built hot and spr banks as they are, sound driver's
write included.  Exit 0: all of it so.
 burn   the ledger entered with every number of quanta left, 0 to RQ0, both phases, with 0, 1, 5 sound items: 20 cycles a quantum exactly
 image  one image each way up, every number of lines and of columns, every first line of a cell, at random places (the ring's end, pages' ends) and data: its cost formula exact; its picture the model's; no page crossed
 slot   random mixes of images filling the room, sound items, particles: ss_lf and ss_lq to SND_W1 and to ipc_back: one length each phase, the same as with nothing queued
 tail   random ops by the built tail (xe_img) with room and without: the same picture once the slot has run; its room never over the slot's; one length"""
import re, sys, os, random, collections
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); from bus6502 import C
R = H + '/..'; BR = os.environ.get('TREE', R); rd = lambda f: open(f'{BR}/build/{f}', 'rb').read()      # (TREE: another tree's build)
Y = {m[1]: int(m[2]) for m in re.finditer(r"'([\w.]+)':(\d+)L?", open(f'{BR}/build/sp/symbols.txt').read())}
K = {m[1]: int(m[2]) for m in re.finditer(r'^(\w+)\s*=\s*(\d+)', open(f'{R}/hot/costs.6502').read(), re.M)}
ipc = {m[1]: int(m[2], 16) for m in re.finditer(r'^(\w+)\s*=\s*&(\w+)', open(f'{R}/common/ipc.6502').read(), re.M)}
SP, AX, LOW = rd('min/e/SP.bin'), rd('min/e/AUX.bin'), rd('min/e/LOW.bin'); Z = {m[1]: int(m[2]) for m in re.finditer(r"'([\w.]+)':(\d+)L?", open(f'{BR}/build/min/e/symbols.txt').read())}
RQ0, PGQ, JQN = K['RQ0'], K['PGQ'], 8; SQ_N, SND_W1 = ipc['SQ_N'], ipc['SND_W1']; N = int(sys.argv[1]) if len(sys.argv) > 1 else 1500; PAGE = 0x9A00
class Mem:
    def __init__(s, rng):
        s.ram = bytearray(0x8000); s.ram[Z['low_start']:Z['low_start'] + len(LOW)] = LOW; s.b = {5: bytearray(SP), 7: bytearray(AX)}; s.cur = 5; s.hi = bytearray(0x4000); b = s.b[5]
        for t in ('pa_in', 'sq_in', 'th_pfg', 'th_pcl'): b[Y[t] + 1 - 0x8000] = 7
        for q in (5, 7): s.b[q][Y['th_po'] + 1 - 0x8000] = 5
        s.b[7][Y['kp_n'] - 0x8000] = 255          # (no particle: units with nothing due)
        s.ram[0x3000:0x8000] = bytes(rng.choices((0xC0, 0x85, 0x05, 0x90, 0x40), k=0x5000))
        if __name__ == '__main__':      # (its own images; the other tests use the bank's)
          for a in range(PAGE, PAGE + 0x300): b[a - 0x8000] = 0 if rng.random() < .3 else rng.randrange(1, 64)
        assert s.ram[SND_W1] in (0xA5, 0xAD) and s.ram[SND_W1 + 28] != 0
    def __getitem__(s, a): return s.ram[a] if a < 0x8000 else s.b[s.cur][a - 0x8000] if a < 0xC000 else s.hi[a - 0xC000]
    def __setitem__(s, a, v):
        if a < 0x8000: s.ram[a] = v
        elif a < 0xC000: s.b[s.cur][a - 0x8000] = v
        else:
            s.hi[a - 0xC000] = v
            if a == 0xFE05: s.cur = v & 15
rows = lambda s: (s['ph'] + s['cnt'] + 7) >> 3; cost = lambda s: s['n'] * (s['cnt'] + rows(s)) + 9 * rows(s) + 9
def cross(s): return sum(((s['cell'] + 576 * r) & 255) + 8 * s['n'] > 256 for r in range(rows(s)))
def pick(rng, n=None, cnt=None, ph=None, ud=None):
    while 1:
        q = dict(n=n or rng.randrange(1, 10), cnt=cnt or rng.randrange(1, 33), ph=rng.randrange(8) if ph is None else ph, ud=rng.randrange(2) if ud is None else ud); ex = rng.choice((0, 0, 1, 5)); q['H'] = min(32, q['cnt'] + ex)
        if q['n'] * q['H'] > 256 :
            if n and cnt and n * cnt > 256 : return None
            continue
        last = q['cnt'] if q['ph'] + q['cnt'] <= 8 else (q['ph'] + q['cnt'] - 1 & 7) + 1; lo = 0                       # (up-down: the last cell row's operand not under the image's page: hot/plot.6502 dc_q, sj_u)
        q['r0'] = rng.randrange(q['H'] - q['cnt'] + 1); lo = max(0, 8 - last - q['r0']) if q['ud'] else 0
        if lo > 256 - q['n'] * q['H']:
            if n and cnt: return None
            continue
        q['off'] = rng.choice((lo, rng.randrange(lo, 257 - q['n'] * q['H']))); q['page'] = PAGE + 256 * rng.randrange(3); q['cell'] = rng.choice((0x3000 + 8 * rng.randrange(0xA00), 0x7C00 + 8 * rng.randrange(128)))
        if rows(q) > 4 or cost(q) > 255: 
            if n and cnt: return None
            continue
        return q
def entry(m, k, s):
    w = lambda a, v: m.b[5].__setitem__(Y[a] + k - 0x8000, v & 255); il = s['off'] + s['r0'] + (s['cnt'] - 8 if s['ud'] else 0)
    for a, v in (('jq_sl', s['cell'] | s['ph']), ('jq_sh', s['cell'] >> 8), ('jq_il', il), ('jq_ih', s['page'] >> 8), ('jq_h', s['H']), ('jq_w', 8 * s['n']), ('jq_l', s['cnt'] - 1 | (1 - s['ud']) << 7), ('jq_q', cost(s))): w(a, v)
def model(scr, m, s):
    for c in range(s['n']):
        for y in range(s['cnt']):
            l = s['ph'] + y; a = (s['cell'] - 0x3000 + 576 * (l >> 3) + 8 * c) % 0x5000 + (l & 7); x = scr[a] ^ m.b[5][s['page'] + s['off'] + c * s['H'] + s['r0'] + (s['cnt'] - 1 - y if s['ud'] else y) - 0x8000]
            if x & 0x80: scr[a] = x
def run(m, pc, stop, ph, x=0):
    c = C(m); c.t = ph; c.s = 0xE0; c.pc = pc; c.x = c.y = x; at = None; k = 0
    while c.pc != stop or not k:
        if c.pc == SND_W1: at = c.t - ph
        if c.pc == Y['sr_1'] and not c.t & 1: fail('the ledger at the other phase')
        if c.pc == Y['sr_u'] and G(m, 'jq_rd') is not None: LEFT.add(G(m, 'lq_r') | G(m, 'lq_h') << 8)
        c.step(); k += 1; assert k < 90000
    assert m.cur == 5; return c.t - ph, at, c.cross
bad = 0; LEFT = set()
def fail(*a):
    global bad; bad += 1
    if bad < 20: print('WRONG', *a)
P = lambda m, n, v: m.b[5].__setitem__(Y[n] - 0x8000, v & 255); G = lambda m, n: m.b[5][Y[n] - 0x8000]
def main():
    rng = random.Random(1); m = Mem(rng); nb = 0; base = {}
    for ph in (1,):                                            # ---- burn (the ledger is only ever entered at this phase: rq_go's read of main memory; asserted in every slot below)
        for sq in (0, 1, 5):
            for q in range(28 * sq, RQ0 + 1):
                P(m, 'jq_n', 0); P(m, 'lq_r', q); P(m, 'lq_h', q >> 8); m.ram[SQ_N] = sq; m.b[7][Y['kp_n'] - 0x8000] = 255; t, _, x = run(m, Y['sr_1'], Y['ipc_back'], ph); base.setdefault(ph, t - 20 * q); nb += 1
                if t - 20 * q != base[ph] or x or m.ram[SQ_N]: fail('burn', q, sq, ph, t - 20 * q, base[ph], x)
    print(f'burn: {nb} runs of the ledger, 0 to {RQ0} quanta: 20 cycles each and {base}'); ni = 0; D = {}
    for ud in (0, 1):                                          # ---- image
        for n in range(1, 10):
            for cnt in range(1, 33):
                for ph in range(8):
                    s = pick(rng, n, cnt, ph, ud)
                    if s is None: continue
                    m = Mem(rng) if not ni % 40 else m; entry(m, 3, s); P(m, 'jq_n', 1); P(m, 'jq_rd', 3); P(m, 'lq_r', RQ0); P(m, 'lq_h', RQ0 >> 8); scr = bytearray(m.ram[0x3000:0x8000]); model(scr, m, s)
                    p = 1; c = C(m); c.t = p; c.s = 0xE0; c.pc = Y['sr_1']; c.step()
                    while c.pc != Y['sr_1']: c.step()
                    left = G(m, 'lq_r') | G(m, 'lq_h') << 8; q = cost(s) + PGQ * cross(s); D.setdefault(p, c.t - p - 20 * q); ni += 1
                    if c.t - p - 20 * q != D[p] or RQ0 - left != q or c.cross or scr != m.ram[0x3000:0x8000] or G(m, 'jq_n') or G(m, 'jq_rd') != 4: fail('image', s, c.t - p - 20 * q, D, RQ0 - left, q, c.cross)
    print(f'image: {ni} (columns, lines, first line, way up), {D} cycles from the formula'); L = collections.Counter(); most = 0; ng = 0
    def slot(m, ph, pc): return run(m, Y[pc], Y['ipc_back'], ph)
    for t in range(N):                                         # ---- slot
        if not t % 20: m = Mem(rng)
        sq = rng.choice((0, 0, 1, 5)); g = RQ0 - 28 * sq; e = []; r = rng.randrange(8)
        for _ in range(rng.randrange(0, 40)):
            s = pick(rng); q = cost(s) + PGQ * cross(s)
            if len(e) < JQN and q <= g: g -= q; e.append(s)
        for k, s in enumerate(e): entry(m, (r + k) % 8, s)
        P(m, 'jq_n', len(e)); P(m, 'jq_rd', r); m.ram[SQ_N] = sq; scr = bytearray(m.ram[0x3000:0x8000]); most = max(most, len(e)); ng += len(e)
        for s in e: model(scr, m, s)
        ph = rng.randrange(2); pc = rng.choice(('ss_lf', 'ss_lq')); T, at, x = slot(m, ph, pc); L[(pc, ph, bool(e), T, at)] += 1
        if x or scr != m.ram[0x3000:0x8000] or G(m, 'jq_n') or m.ram[SQ_N]: fail('slot', len(e), sq, x)
    for (pc, ph, q, T, at), k in sorted(L.items()): print(f'slot: {pc} phase {ph} {"images " if q else "nothing"}: {T} cycles, the divider written at {at}: x{k}')
    REF = {('ss_lf', 0): 5966, ('ss_lf', 1): 5965, ('ss_lq', 0): 6016, ('ss_lq', 1): 6015}       # (the frame enters at phase 1: 6,821 on elkx, gate/h/jcal.mjs; 5,965 is that slot's length before the queue of images (commit 4a94c24) on this model.  Phase 0 does not occur)
    if len(L) != 8 or len({w for (a, b, c, T, w) in L if (a, b) == ('ss_lf', 0)}) != 1 or any(T != REF[a, b] for (a, b, c, T, w) in L) or any(len({(T) for (a, b, c, T, w) in L if (a, b) == z}) != 1 for z in {(a, b) for a, b, *_ in L}): fail('slot lengths')
    print(f'      {ng} images, {most} at the most in one; quanta left at a unit or the burn: {len(LEFT)} different values'); tail(rng)
def rec(m, X, n, cnt, ud, off, page, cl, ln, k=0x7F):      # (k: what the game writes for a hot image, hot/plot.6502 q_all; from &84 on a large one, E77)
    for a, v in (('R_cl', cl), ('R_wl', ln), ('R_wh', 0), ('R_hc', cnt), ('R_r0', cnt - 1 if ud else 0), ('R_n', n), ('R_cpl', off), ('R_cph', page), ('R_h', cnt), ('R_f', 0x80 | 0x40 * ud), ('R_k', k), ('R_q', 0)): m.b[5][Y[a] + X - 0x8000] = v & 255
def publish(m, X):          # (hot/plot.6502 dc_q: the record's cost in the queue)
    c = C(m); c.x = X; c.run(Y['dc_q'], Y['dw_mark']); return m.b[5][Y['R_q'] + X - 0x8000]
def scene(m, cb, room):
    for a, v in dict(cl_x=0, cl_w=56, x_ol=0, x_oh=0, x_as=0, x_ae=200, xl_m=0, jq_n=0, jq_rd=0, jq_wr=0, jq_g=room).items(): P(m, a, v)
    m.b[5][Y['x_cbb'] - 0x8000] = cb & 255; m.b[5][Y['x_cbb'] + 1 - 0x8000] = cb >> 8
def tail(rng):
    L = collections.Counter(); Q = collections.Counter(); tq = td = 0
    for t in range(N // 2):
        if not t % 10: m = Mem(rng)
        e = []
        for X in range(rng.randrange(1, 9)):
            while 1:
                n = rng.randrange(1, 10); cnt = rng.choice((1, 2, 4, 5, 8, 10, 14, 17, 20, 21, 22, 32))
                if n * cnt <= 256: break
            e.append((X, n, cnt, rng.randrange(2), rng.randrange(257 - n * cnt), (PAGE >> 8) + rng.randrange(3), rng.randrange(-4, 54), 64 + rng.randrange(60)))
        cb = 0x3000 + 8 * rng.randrange(0xA00); sq = rng.choice((0, 1, 5)); room = RQ0 // 2 - (70 if sq else 0); b = m.b[5]; scr0 = bytes(m.ram[0x3000:0x8000]); T = []
        for g in (0, room):
            m.ram[0x3000:0x8000] = scr0; scene(m, cb, g); y = 0
            for a in e:
                rec(m, *a); publish(m, a[0]) if t % 4 else None; c = C(m); c.x = a[0]; y += c.run(Y['xe_img'])
            T.append(y)
            if not g: want = bytes(m.ram[0x3000:0x8000]); assert G(m, 'jq_n') == 0
        nq = G(m, 'jq_n'); Q[nq] += 1; td += T[0]; tq += T[1]; m.ram[SQ_N] = sq; z, at, x = run(m, Y['ss_lf'], Y['ipc_back'], 1); L[(z, at, nq > 0)] += 1
        if bytes(m.ram[0x3000:0x8000]) != want or x or G(m, 'jq_n') or m.ram[SQ_N]: fail('tail', e, nq, sq, x)
    print(f'tail: {N // 2} tails, images queued {dict(sorted(Q.items()))}; slot lengths {dict(L)}; the tail\'s cycles {td // (N // 2)} drawing all, {tq // (N // 2)} queueing')
    if len({z for z, *_ in L}) != 1: fail('tail slot lengths', L)
if __name__ == '__main__': main(); print(f'rqtest: {bad} wrong'); sys.exit(bad > 0)
