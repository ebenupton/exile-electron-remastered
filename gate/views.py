#!/usr/bin/env python3
"""views.py TREE: main/vwe.6502's vw_make, the long way (vm_go), as the product has it, on the 6502 model with the build's own bytes: from random windows, aims and views before, near and far: the visibility view (the window led towards the aim by at most VWMX columns, VWMY lines), the spawning view (VWSX, VWSY), their motions
since the last refocus, and whether the spawning view moved; and no store outside its own variables.  The measuring build has none of this.  "VIEWS PASS" """
import sys, os, re, random; R = os.path.dirname(os.path.abspath(__file__)) + '/..'; sys.path.insert(0, R + '/hot'); import bus6502 as B
T = sys.argv[1] + '/build/min/e/'; S = {a: int(b) for a, b in re.findall(r"'(\w+)':(\d+)L?", open(T + 'symbols.txt').read())}; ip = open(R + '/common/ipc.6502', encoding='latin-1').read(); gf = open(R + '/game/gfx.6502', encoding='latin-1').read()
Q = lambda n: S[n] if n in S else int(re.search(rf'^{n}\s*=\s*&(\w+)', ip, re.M)[1], 16); base = bytearray(65536); lo = open(T + 'LOW.bin', 'rb').read(); base[S['low_start']:S['low_start'] + len(lo)] = lo; g = open(T + 'GAME.rom', 'rb').read(); base[0x8000:0xC000] = g[:0x4000]
for f, a in (('SND.bin', 'snd_a_start'),): d = open(T + f, 'rb').read(); base[S[a]:S[a] + len(d)] = d
d = open(T + 'P3.bin', 'rb').read(); base[0x300:0x300 + len(d)] = d; CMP = 0x330 + 4; sx, sl = S['screen_offset_x'], S['screen_offset_x_low']; ml = [base[S['vm_ml'] + k] | base[S['vm_ml'] + k + 1] << 8 for k in range(0, 16, 2)]; M1, M2 = (ml[0], ml[1]), (ml[4], ml[5])
NM = [Q('VM_N'), Q('VM_M'), Q('VM_B')]; rnd = random.Random(7); bad = n = 0; first = []; stray = set(); s16 = lambda v: v - 65536 if v & 0x8000 else v; own = set(range(S['vm_e'], S['vm_e'] + 40)) | set(range(S['vm_ml'], S['VW_F'] + 1)) | set(range(Q('VW_XL'), Q('VW_XL') + 4)) | set(range(Q('E_GEN'), Q('E_GEN') + 1)) | {Q('E_VL')} | set(range(Q('VW_DV'), Q('VW_DV') + 4)) | {sl, sl + 2, sx, sx + 2} | set(range(0x100, 0x200)) | set(range(S['vm_ds'], S['vm_ds'] + 4))
own |= {a + i for a in NM for i in range(4)} | {S[k] + i for k in S if re.match(r'vm_[a-z]{1,2}$', k) for i in range(4)} | {S['p_po_g'] + 1 if 'p_po_g' in S else 0}
for case in range(6000):
    m = bytearray(base); col, line = rnd.randrange(300, 1700), rnd.randrange(200, 7800) & ~1; W = (col * 32, line * 8); far = rnd.choice((4, 40, 200, 600, 3000)); aim = [max(0, w + rnd.randrange(-far, far + 1)) for w in W]; old = [max(0, w + rnd.randrange(-far, far + 1)) & ~7 for w in W]; olds = [max(0, w + rnd.randrange(-far, far + 1)) & ~7 for w in W]
    put = lambda a, b, v: (m.__setitem__(a, v & 255), m.__setitem__(b, v >> 8 & 255)); put(Q('WP_X'), Q('WP_X') + 1, col); put(Q('WP_Y'), Q('WP_Y') + 1, line); m[Q('WP_SEQ')] = rnd.randrange(256); m[S['VW_F']] = 0
    for k in (0, 1): put(CMP + 2 * k, CMP + 2 * k + 1, aim[k]); put(Q('VW_XL') + 2 * k, Q('VW_XL') + 2 * k + 1, old[k]); put(sl + 2 * k, sx + 2 * k, olds[k])
    c = B.C(m); c.pc = S['vm_go']; c.s = 0xF0; m[0x1F1], m[0x1F2] = 0xFF, 0x0F; c.x, c.y, c.a = (rnd.randrange(256) for _ in range(3)); c.wlog = []
    for _ in range(5000):
        if c.pc == 0x1000: break
        c.step()
    cl = lambda k, L: W[k] + max(-L[k], min(L[k], s16(((aim[k] & 0xFFE0) - W[k]) & 0xFFFF))); v, s = [cl(k, M1) & 0xFFFF for k in (0, 1)], [cl(k, M2) & 0xFFFF for k in (0, 1)]; gt = lambda a, b: m[a] | m[b] << 8
    got = ([gt(Q('VW_XL') + 2 * k, Q('VW_XL') + 2 * k + 1) for k in (0, 1)], [gt(sl + 2 * k, sx + 2 * k) for k in (0, 1)], [gt(Q('VW_DV') + 2 * k, Q('VW_DV') + 2 * k + 1) for k in (0, 1)], [gt(S['vm_ds'] + 2 * k, S['vm_ds'] + 2 * k + 1) for k in (0, 1)], m[S['vm_sm']] != 0)
    want = (v, s, [(v[k] - old[k]) & 0xFFFF for k in (0, 1)], [(s[k] - olds[k]) & 0xFFFF for k in (0, 1)], any(s[k] != olds[k] for k in (0, 1))); w = {a for a, t in c.wlog} - own; stray |= w; n += 1
    if got != want or w or c.pc != 0x1000: bad += 1; len(first) < 4 and first.append((W, aim, got, want))
print(f'{os.path.basename(sys.argv[1])}: {n} cases, leads {M1} and {M2} (256ths of a square); {bad} wrong' + (f'; stores outside its own {[hex(a) for a in sorted(stray)][:8]}' if stray else '')); [print('  ', f) for f in first]; print('VIEWS PASS' if not bad else 'VIEWS FAIL'); sys.exit(bad > 0)
