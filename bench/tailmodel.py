#!/usr/bin/env python3
"""tailmodel.py TREE FIELDS SEED STATE...: the least time a tail leaves the drawing, by what it did.  The real tile, hot and particles' banks of tree TREE run on from the machine's own states (bench/fieldmem.py's f.bin), field after field, on the bus-exact model in C (hot/fast.py): the slot's step (pf_slot), then
the way in to the tail as the interrupt takes it (PF_AFT) to the hot bank's door (sp_exec), the target wandering, resting and jumping as the game's may, with and without an earthquake, few particles or all 31, any request (PF_YF).  A field with no playfield tail leaves 193.4 (bench/tlblog.py, real): the rest from that"""
import sys, re, os, random, collections, numpy as np
R = os.path.dirname(os.path.abspath(__file__)) + '/..'; sys.path.insert(0, R + '/hot'); from fast import F
T, N, SEED = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); rng = random.Random(SEED); sy = lambda p: {m[1]: int(m[2]) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
S, G, P = sy(T + '/build/sp/symbols.txt'), sy(T + '/build/min/e/symbols.txt'), sy(T + '/build/pf/symbols.txt'); I = {m[1]: int(m[2], 16) for m in re.finditer(r'^(\w+)\s*=\s*&(\w+)', open(R + '/common/ipc.6502').read(), re.M)}
class M: pass
def load(b): m = M(); m.ram = bytearray(b[:0x8000]); m.b = {k: bytearray(b[0x8000 + 0x4000 * i:0xC000 + 0x4000 * i]) for i, k in enumerate((4, 5, 6, 7))}; m.cur = 6; return m
st = []
for f in sys.argv[4:]: r = np.fromfile(f, np.uint8); n = 20 + 0x18000; r = r[:len(r) // n * n].reshape(-1, n); st += [r[i, 20:].tobytes() for i in range(0, len(r), 5)]
PR = os.environ.get('PROF'); PROF = {}; MID = {}; A = collections.defaultdict(list); K = None; UN = [1e9]; f = None; stop = (S['sp_exec'], G['lw_nxi'], G['lw_nst']); W = {}
for n in range(N):
    if not n % 400:
        m = load(rng.choice(st)); f = F(m); q = f.q; b6, b5, b7, ram = m.b[6], m.b[5], m.b[7], m.ram; p = lambda k, i=0: P[k] + i - 0x8000; g16 = lambda k: b6[p(k)] | b6[p(k, 1)] << 8; quake = rng.random() < .3; full = rng.random() < .5; hold = 0; way = (0, 0); b6[p('pf_hold')] = 0; tx, ty = g16('pf_tgx'), g16('pf_tgy')
    if full: b7[S['kp_n'] - 0x8000] = 30
    if hold == 0: hold = rng.choice((1, 3, 8, 20, 60)); way = (rng.choice((0, 0, 1, -1, 2, -3)), rng.choice((0, 0, 2, -2, 4, -4, 6, -8, 12))); burst = rng.choice((1, 2, 3, 3, 4))
    hold -= 1
    if not n % burst: tx = (tx + way[0]) & 2047; ty = (ty + way[1]) & 8191; tg = I['TH_TG']; ram[tg:tg + 4] = bytes((tx & 255, tx >> 8, ty & 255, ty >> 8)); q.cur = 6; f.call(P['pf_target'])
    ram[I['QK_EQ']] = rng.choice((0x80, 0x40, 0x10)) if quake else 0; yf = rng.choice((0, 0, 0, 0, 1, 5, ram[I['PF_YF']], ram[I['PF_YF']])); ram[I['PF_YF']] = yf; ram[I['LW_WW']] = 1; b5[S['xl_f'] - 0x8000] = 0
    b6[p('pf_hold')] = 0; q.cur = 6; job0 = b6[p('pf_job')]; f.call(P['pf_slot']); q.cur = 6; q.pc = G['pfa']; q.s = 0xE0; q.t = n & 1; k = -1
    if PR: keep = (bytes(ram), {i: bytes(m.b[i]) for i in m.b})
    while True:
        k = f.go(stop, 40000 * 4)
        if stop[k] >= 0x8000 and q.cur != 5: f.go((q.pc + 1, q.pc + 2, q.pc + 3), 50); continue
        break
    t = q.t / 64
    if k: continue
    xb = ram[0xFB]; job, busy, tv = (b6[p(z)] for z in ('pf_job', 'pf_busy', 'pf_tv')); tail = xb != 192
    if not tail: UN[0] = min(UN[0], t); W['nt'] = max(W.get('nt', 0), t); continue
    if PR:
        c = (xb, job > 0); H = PROF.setdefault(c, []); H.append((t, keep, n & 1)) if len(H) < 3 or t > H[-1][0] else None; H.sort(key=lambda h: -h[0]); del H[3:]; MID.setdefault(c, (t, keep, n & 1))
    A[xb, 'step ' + ('across' if job in (1, 2) else 'down' if job == 3 else 'up' if job == 4 else 'none'), busy & 0xC0, 'own' if tv else '', 'quake' if quake else '', '31' if full else 'few', ram[I['PF_CT']] if 'PF_CT' in I and not os.environ.get('NOCT') else 0].append(t)
base = 193.4 + UN[0]; g = min((base - max(v) - k[0], k) for k, v in A.items()); print('TAILS: %d; the least left over what is given: %.1f %s' % (sum(map(len, A.values())), *g)); print('a field with no tail: %.1f to %.1f units to the door' % (UN[0], W['nt']))
for k in sorted(A, key=lambda k: (-k[0], k[1:])): v = np.array(A[k]); print('given %3d %-12s squares %02x %-3s %-5s %-3s ct %d %7d tails: left at the least %6.1f, 1%% %6.1f, median %6.1f' % (*k, len(v), base - v.max(), base - np.percentile(v, 99), base - np.median(v)))
if PR:      # (PROF=1) the longest tails of each kind, and one for comparison, by routine
    from bus6502 import C; import bisect; LP = sorted((v, k) for k, v in P.items() if 0x8000 <= v < 0xC000); LS = sorted((v, k) for k, v in S.items() if 0x8000 <= v < 0xC000); LG = sorted((v, k) for k, v in G.items() if v < 0x8000)
    class MM:
        def __init__(s, k): s.r = bytearray(k[0]); s.b = {i: bytearray(b) for i, b in k[1].items()}; s.cur = 6
        def __getitem__(s, a): return s.r[a] if a < 0x8000 else s.b[s.cur][a - 0x8000] if a < 0xC000 else 0
        def __setitem__(s, a, v):
            if a < 0x8000: s.r[a] = v
            elif a < 0xC000: s.b[s.cur][a - 0x8000] = v
            elif a == 0xFE05 and not v & 0xF0: s.cur = v
    def prof(h):
        mm = MM(h[1]); c = C(mm); c.t = h[2]; c.s = 0xE0; c.pc = G['pfa']; W = collections.Counter(); N_ = collections.Counter(); last = None
        while not (c.pc == S['sp_exec'] and mm.cur == 5) and c.t < 90000:
            L = LG if c.pc < 0x8000 else {5: LS, 6: LP}.get(mm.cur, LS); g = {5: 'h:', 6: '', 7: 'a:', 4: 'g:'}[mm.cur] * (c.pc >= 0x8000) + L[max(0, bisect.bisect_right([a for a, _ in L], c.pc) - 1)][1]; t = c.t; c.step(); W[g] += c.t - t; N_[g] += g != last; last = g
        return ' '.join('%s %.1f/%d' % (g, v / 64, N_[g]) for g, v in W.most_common(22))
    for c in sorted(PROF): print(c); [print('   %.1f:' % h[0], prof(h)) for h in PROF[c][:2]]; print('   an ordinary one %.1f:' % MID[c][0], prof(MID[c]))
