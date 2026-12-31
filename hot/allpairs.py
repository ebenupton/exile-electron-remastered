#!/usr/bin/env python3
"""allpairs.py CLASS PART/PARTS [MOVES]: (E73) the time to the last visible byte of an op with two images that no ordinary tail is sure to hold, in every place: every first line from wholly above to wholly below, every phase of the window's bands,
every column of a map square and both pixels, every move of -16 to 16 lines (MOVES: a list instead), with a random move across (up to 4 columns), window edge and place in the ring (a third of them at its end) each.  The hot bank as built, published by the game's
own code, begun by the executor's own rule (xr_g0) in a clean tail; hot/bus6502.c.  Then a bound that needs no pairing: for each state the old image leaves the queue in, the longest any old one took + the longest any new one took after it."""
import sys; AV = sys.argv[1:]; sys.argv = ['x']
from pairs import *; from fast import F; import time, os
TR = os.environ.get('TRACE')      # (upright large images only)
def setv(m, n, v): m.b[5][Y[n] - 0x8000] = v & 255
def main(cl, part, parts, moves):
    rng = random.Random(part * 1000 + 7); (s, p, ma), (s2, p2, mb), same = next(v for k, v in CL.items() if cl in k); name = next(k for k in CL if cl in k); m = fresh(); B = m.b[5]; m.ram[0x3000:0x8000] = b'\x80' * 0x5000; f = F(m); q = f.q
    sh = bytes(B[Y['sp_sh'] - 0x8000:Y['sp_sh'] - 0x7F80]); y_ = lambda n, i=0: Y[n] + i - 0x8000; h, h2 = len(K.full(s)), len(K.full(s2)); big = K.bflarge(s); zp = ZP; ram = m.ram; flip = ipc.get('SH_FLIP', 0x5B); back = Y['xv_go']
    # the return address of the first JSR xv_1
    ret = back + bytes(B[y_('xv_go'):y_('xv_go') + 60]).index(bytes((0x20, Y['xv_1'] & 255, Y['xv_1'] >> 8))) + 3
    T1, T2 = {}, {}; most = (0, ''); n = over = 0; hist = collections.Counter(); t0 = time.time(); states = [(l0, w, c) for l0 in range(-31, 208) for w in range(0, 16, 2) for c in range(16)]; states = states[part::parts]; other = 0; notready = 0
    if same: moves = [0] * len(moves)      # (in one place: as many places in the ring instead)
    def pub(s, p, mode, ac, ud, x, y, db):
        B[y_('sp_sh', s)] = sh[s] & (0xBF if mode == 'sheet' else 0xFF)
        for a, v in (('current_object', 4), ('this_object_sprite', s), ('this_object_palette', p), ('this_object_flags', 0), ('skip_sprite_calculation_flags', 0), ('this_object_x', x >> 4), ('this_object_x_low', (x & 15) << 4), ('this_object_y', y >> 5), ('this_object_y_low', (y & 31) << 3)): ram[zp[a]] = v & 255
        ram[flip] = ac << 7 | ud << 6; B[y_('jq_n')] = B[y_('q_rd')] = B[y_('q_wr')] = 0; B[y_('D_c', 4)] = 0; B[y_('D_b', 4)] = db; q.cur = 5; f.call(Y['dw_show'])
    Z32 = bytes(32); FF20 = b'\xff' * 20; k = 0; import collections as CO
    if not big: states = states * 1
    for l0, w, c in states:
        for dy in moves:
            ac, ud = rng.randrange(2), 0 if big or K.bflarge(s2) else rng.randrange(2); odd = c & 1
            if same == 1: odd = 0
            wy = 0x100 + 16 * rng.randrange(16) + w; clx = c >> 1; col = rng.choice((rng.randrange(9, 40), rng.randrange(9, 40), rng.randrange(1, 9), rng.randrange(40, 64))); x = 2 * (col + 8) + odd; dx = 0 if same else rng.randrange(-8, 9); y = ((wy & ~7) - 48 + l0) & 0x1FFF
            if x + dx < 0: dx = 0
            B[y_('q_ks')] = 0xFF
            if same or ma != mb or not k % 64: B[y_('R_n'):y_('R_n', 32)] = Z32; B[y_('R_k'):y_('R_k', 32)] = Z32; B[y_('bk_s'):y_('bk_s', 4)] = FF20[:4]; B[y_('ct_a'):y_('ct_a', 20)] = FF20
            else: B[y_('R_n'):y_('R_n', 32)] = Z32
            k += 1; B[y_('W_own')] = 0xFF
            pub(s, p, ma, ac, ud, x, y, 0); pub(s2, p2, mb, ac, ud, x + dx, (y + dy) & 0x1FFF, 1)
            if (B[y_('R_f', 9)] >> 7, B[y_('R_f', 8)] >> 7) != (ma == 'ready', mb == 'ready'): notready += 1; continue
            B[y_('D_b', 4)] = 1; B[y_('D_c', 4)] = 1; cb = 0x3000 + 8 * rng.randrange(0xA00) if k % 3 else 0x7000 + 8 * rng.randrange(0x200)
            # the window: its first column clx (+ 8, the images' own offset), its first line wy, its first byte's place cb
            for a, v in (('w_pa', cb), ('w_x', clx + 8), ('cl_x', clx + 8), ('cl_w', 56), ('w_y', wy), ('xr_nw', 1), ('xl_f', 0), ('xl_m', 0), ('jq_n', 0), ('jq_rd', 0), ('jq_wr', 0), ('jq_g', 145), ('D_ln', 0)): B[y_(a)] = v & 255
            B[y_('w_pa') + 1] = cb >> 8; B[y_('w_y') + 1] = wy >> 8; ram[XD] = 0; ram[ipc['LW_WW']] = 1; ram[0xFB] = 192; q.t = 1; q.s = 0xE0; q.x = 4; q.pc = Y['xr_q']; f.go((Y['xr_0c'],)); q.t = 1; q.s = 0xE0; q.x = 4; q.pc = Y['xr_g0']
            if TR: keep = (bytes(ram), {i: bytes(b) for i, b in m.b.items()})
            r = f.go((ret, Y['xr_7'], Y['xr_wt'])); assert r < 2, 'it waits in a clean tail'
            if r: u = q.t / 64 + 3.8; other += 1
            else:
                t1 = q.t; g = (B[y_('jq_g')], B[y_('jq_n')]); f.go((Y['xv_vis'],)); u = q.t / 64 + 3.8; T1[g] = max(T1.get(g, 0), t1); T2[g] = max(T2.get(g, 0), q.t - t1); f.go((Y['xr_7'],))
            n += 1; hist[int(u) // 10 * 10] += 1
            if u > most[0] and TR: worst = keep
            if u > most[0]: most = (round(u, 1), f'line {l0}{dy:+d} phase {w} square column {c >> 1} odd {odd}{dx:+d} column {col} ring {cb:04X} across {ac} ud {ud}')
            over += u > LIM
        if time.time() - t0 > float(os.environ.get('SECS', 1e9)): print('(stopped by time)'); break
    if TR:      # (TRACE=1) the longest one's time by routine, on the Python model
        ram[:] = worst[0]
        for i in m.b: m.b[i][:] = worst[1][i]
        m.cur = 5; c = C(m); c.t = 1; c.s = 0xE0; c.x = 4; c.pc = Y['xr_g0']; own = set(re.findall(r'^\.(\w+)', ''.join(open(R + '/hot/' + g, encoding='latin-1').read() for g in ('dx.6502', 'ln.6502', 'plot.6502', 'loops.6502', 'sp.6502', 'mkvars.py')), re.M)); import bisect; labs = sorted((v, k) for k, v in Y.items() if k in own and 0x8000 <= v < 0xC000); av = [a for a, _ in labs]; A = CO.Counter(); N_ = CO.Counter(); last = None
        while c.pc != Y['xv_vis']:
            if TR == '2' and c.pc in (Y['ln_c1'], Y['ln_w'], Y['ln_r'], Y['ln_go'], Y['ln_g0']): print('     ', hex(c.pc), 'Y', c.y, {v: G(m, v) for v in ('ln_l', 'ln_s', 'x_r', 'x_cnt', 'x_nc', 'x_l0', 'jq_g', 'jq_n', 'x_q')}, 'en', B[y_('ln_c', 1)])
            t = c.t; g = labs[bisect.bisect_right(av, c.pc) - 1][1]; c.step(); A[g] += c.t - t; N_[g] += g != last; last = g
        print('   ' + ' '.join(f'{g} {v / 64:.1f}/{N_[g]}' for g, v in A.most_common(30)))
    b = max((T1[g] + T2[g]) / 64 + 3.8 for g in T1) if T1 else 0
    print(f'{name}: part {part}/{parts}: {n} pairs ({other} whose charge a tail holds, {notready} not of this kind), the most {most[0]} units, over {LIM}: {over}; any old with any new: {b:.1f}; longest: {most[1]}; ' + ' '.join(f'{k}:{hist[k]}' for k in sorted(hist)[-4:]), flush=True); return over
if __name__ == '__main__':
    a, b = map(int, AV[1].split('/')); mv = [int(v) for v in AV[2].split(',')] if len(AV) > 2 else list(range(-16, 17)); sys.exit(main(AV[0], a, b, mv) > 0)
