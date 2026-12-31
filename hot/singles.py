#!/usr/bin/env python3
"""singles.py [N] [SEED]: the time of every image the game's objects have, one alone (xe_img, 64-cycle units, the bus-exact model with the hot and spr banks): published by the game's own code (dw_show), ready-made (hot set or pool) and from the sheet, both ways round and up,
both alignments, at every phase and step of the bands and every line, the ring's end and page ends among the places.  For hot/pairs' question: which pairs can pass a clean tail (192 less an op's own 9).  Prints the most by image and way; writes build/stage/singles.json"""
import sys, json, collections; N = int(sys.argv[1]) if len(sys.argv) > 1 else 40; SEED = int(sys.argv[2]) if len(sys.argv) > 2 else 1
from rqtest import *; sys.argv = ['mksp.py', 'none']; import mksp as K
rng = random.Random(SEED); XD = ipc['LW_XD']; ZP = {m[1]: int(m[2], 16) for m in re.finditer(r'^(\w+)=&(\w+)', open(R + '/build/sp/gzp.6502').read(), re.M)}
low = LOW; f = lambda n, i: low[Z[n] + i - Z['low_start']]; OBJ = sorted({(f('object_sprite_lookup', o), f('object_palette_lookup', o)) for o in range(0x65)}); OBJ = [(s, p) for s, p in OBJ if s in K.sprs]
def fresh():
    m = Mem(rng); b = m.b[5]; b[PAGE - 0x8000:PAGE - 0x7D00] = SP[PAGE - 0x8000:PAGE - 0x7D00]; m.ram[ipc['AX_BANK'] if 'AX_BANK' in ipc else 0x2F00] = 7
    for n, v in (('TH_SPB', 5), ('TH_CUR', 5), ('TH_HOME', 4)):
        if n in ipc: m.ram[ipc[n]] = v
    for i in range(20): P(m, 'q_ks', 0xFF); b[Y['ct_a'] + i - 0x8000] = 0xFF
    P(m, 'W_own', 0xFF); return m
def bands(m, wy, xd):
    b = m.b[5]; cb = rng.choice((0x3000 + 8 * rng.randrange(0xA00), 0x7C00 + 8 * rng.randrange(128))); P(m, 'w_pa', cb); b[Y['w_pa'] + 1 - 0x8000] = cb >> 8; P(m, 'w_x', 0); P(m, 'cl_x', 0); P(m, 'cl_w', 56); P(m, 'w_y', wy); b[Y['w_y'] + 1 - 0x8000] = wy >> 8; m.ram[XD] = xd & 255; P(m, 'xr_nw', 1); P(m, 'xl_f', 0); P(m, 'xl_m', 0); m.ram[ipc['LW_WW']] = 1; P(m, 'q_rd', 0); P(m, 'q_wr', 0); b[Y['D_c'] - 0x8000] = 0
    c = C(m); c.t = 1; c.s = 0xE0; c.pc = Y['xr_q']
    while c.pc != Y['xr_0c']: c.step()
def publish(m, s, p, ac, ud, x, y, db=0):      # x: pixels across (16ths of a square, 0-4095), y: lines down (0-8191); -> the record
    b = m.b[5]; z = lambda n, v: m.ram.__setitem__(ZP[n], v & 255); z('current_object', 4); z('this_object_sprite', s); z('this_object_palette', p); z('this_object_flags', 0); z('skip_sprite_calculation_flags', 0)
    z('this_object_x', x >> 4); z('this_object_x_low', (x & 15) << 4); z('this_object_y', y >> 5); z('this_object_y_low', (y & 31) << 3); m.ram[ipc.get('SH_FLIP', 0x5B)] = ac << 7 | ud << 6; P(m, 'jq_n', 0); P(m, 'q_rd', 0); P(m, 'q_wr', 0)
    for i in range(16): b[Y['D_c'] + i - 0x8000] = 0; b[Y['D_b'] + i - 0x8000] = db
    c = C(m); c.run(Y['dw_show']); return 9 - db
def main():
    out = {}; m = fresh(); b = m.b[5]; m.ram[0x3000:0x8000] = bytes(rng.choices((0x80, 0x90, 0x05), weights=(8, 1, 1), k=0x5000)); sh = bytes(b[Y['sp_sh'] - 0x8000:Y['sp_sh'] - 0x8000 + 128])
    for s, p in OBJ:
        for mode in ('ready', 'sheet'):
            if mode == 'ready' and not (K.bfok(s) or K.bflarge(s) or any(q[0] == s for q in K.hot)): continue
            b[Y['sp_sh'] - 0x8000:Y['sp_sh'] - 0x8000 + 128] = sh
            if mode == 'sheet': b[Y['sp_sh'] + s - 0x8000] &= 0xBF
            v = {}
            for t in range(N):
                ac, ud, odd = t & 1, (t >> 1) & 1 and not K.bflarge(s), (t >> 2) & 1; wy = rng.randrange(0x100, 0x200, 2); xd = rng.choice((0, 0, 2, -2)); h = len(K.full(s)); l0 = rng.randrange(48 - h, 206) if t & 8 else rng.choice((48, 40, 194, 186)) - rng.randrange(-3, h + 3) ; y = (wy & ~7) - 48 + l0; x = 2 * rng.randrange(8, 44) + odd
                if t % 4 == 0 or 'e' not in dir(): pass
                P(m, 'q_ks', 0xFF); [b.__setitem__(Y['R_n'] + i - 0x8000, 0) for i in range(32)]; [b.__setitem__(Y['bk_s'] + i - 0x8000, 0xFF) for i in range(4)]
                e = publish(m, s, p, ac, ud, x, y & 0x1FFF); hotnow = b[Y['R_f'] + e - 0x8000] >> 7
                if mode == 'sheet' and hotnow: break      # (in the hot set: never from the sheet)
                bands(m, wy, xd); cut = not (G(m, 'x_as') <= l0 and l0 + h < G(m, 'x_ae'))
                for room in (145, 0):
                    P(m, 'jq_n', 0); P(m, 'jq_rd', 0); P(m, 'jq_wr', 0); P(m, 'jq_g', room); c = C(m); c.x = e; c.t = 1; c.s = 0xE0; c.run(Y['xe_img']); u = c.t / 64; k = f"{'cut' if cut else 'whole'} room {room}"
                    if u > v.get(k, (0,))[0]: v[k] = (round(u, 1), 'line %d of %d..%d, step %d, column %d, odd %d, up-down %d' % (l0, G(m, 'x_as'), G(m, 'x_ae'), xd, x // 2 & 7, odd, ud))
            if v: out[f'{s:02x} {p:02x} {mode}'] = v
    json.dump(out, open(R + '/build/stage/singles.json', 'w'))
    for k, v in sorted(out.items(), key=lambda q: -max(z[0] for z in q[1].values()))[:24]: print(k, {n: v[n][0] for n in sorted(v)}, v[max(v, key=lambda n: v[n][0])][1])
if __name__ == '__main__': main()
