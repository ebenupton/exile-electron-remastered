#!/usr/bin/env python3
"""sqcheck.py: every one of the map's 65,536 squares through the bank's pf_sq (py65), against the game's own
(tools/scroll/squares.bin, as the tiles were baked from it): tile, mirrors, palette table.  Also the cycles."""
import ast, json, os, re, sys
from py65.devices.mpu6502 import MPU
here = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(here, '..', 'build', 'pf')
Y = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{B}/symbols.txt').read()))[0]
for m in re.finditer(r'^(\w+) = pfm_v \+ (\d+)', open(f'{B}/pfmap.6502').read(), re.M): Y[m.group(1)] = Y['pfm_v'] + int(m.group(2))
bank = open(f'{B}/PF.bin', 'rb').read(); D = open(f'{here}/../tools/scroll/squares.bin', 'rb').read()
T = json.load(open(f'{here}/../world/tiles.json')); st = {int(k): v for k, v in T['sprite_tile'].items()}; sf = {int(k): v for k, v in T['sprite_flips'].items()}
pals = list(bank[Y['pf_kp'] - 0x8000:Y['pf_kp'] - 0x8000 + 34])
mpu = MPU(); mem = mpu.memory; mpu.cycletime = list(mpu.cycletime); mpu.cycletime[0xCE] = 6   # (py65 has DEC abs at 3 cycles)
for i, b in enumerate(bank): mem[0x8000 + i] = b
TH = int(re.search(r'TH_MAP\s*=\s*&(\w+)', open(f'{here}/ipc.6502').read()).group(1), 16)   # (wa) the map lookup is the fourth bank's: its tools' copy at &C000 (AUXT.bin), the thunk's JSR pointed at it
for i, b in enumerate(open(f'{B}/AUXT.bin', 'rb').read()): mem[0xC000 + i] = b
mem[TH + 6] = 0x00; mem[TH + 7] = 0xC0
STOP = 0xFFF0; bad = 0; cmin, cmax, ctot = 1 << 30, 0, 0
step = int(sys.argv[1]) if len(sys.argv) > 1 else 1
for sy in range(0, 256, step):
    for sx in range(256):
        mem[Y['square_x']] = sx; mem[Y['square_y']] = sy
        mpu.sp = 0xFD; mem[0x1FF] = (STOP - 1) >> 8; mem[0x1FE] = (STOP - 1) & 255; mpu.pc = Y['pf_sq']; c0 = mpu.processorCycles
        while mpu.pc != STOP: mpu.step()
        c = mpu.processorCycles - c0; cmin = min(cmin, c); cmax = max(cmax, c); ctot += c
        gi = (sx & 15) | (sy & 7) << 4; got = (mem[Y['gr_t'] + gi], mem[Y['gr_pl'] + gi], mem[Y['gr_ph'] + gi])
        spr, pal, flp, xl, yl = D[(sy * 256 + sx) * 5:(sy * 256 + sx) * 5 + 5]
        if spr == 0xFF: want = (204, None, None)
        else:
            s = spr & 0x7F; fl = (sf[s] ^ flp) & 0xC0; t = st[s] + ((1 if s in T['two'] else 0) & ((yl >> 7) ^ ((fl >> 6) & 1)))
            idx = 2 * pals.index(pal) + (fl >> 7); want = (4 * t ^ (3 * ((fl >> 6) & 1)), ((idx << 4) & 255) | (fl >> 7) | ((fl >> 6) & 1) << 1, (Y['es_pt'] >> 8) + (idx >> 4))
        if got[0] != want[0] or (want[1] is not None and got[1:] != want[1:]):
            bad += 1
            if bad <= 8: print(f'square ({sx}, {sy}): got {got}, want {want}; the game: sprite {spr:02X} palette {pal:02X} flips {flp:02X} yl {yl:02X}')
n = (256 // step) * 256
print(f'sqcheck: {n} squares, {bad} wrong; pf_sq {cmin} to {cmax} cycles, mean {ctot // n}')
