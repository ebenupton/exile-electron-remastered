#!/usr/bin/env python3
"""tkpage.py [BUILD]: the sound tick's fixed-time items (spr/sndk.6502) as assembled in AUX.bin: every instruction of the four pieces'
code decoded in line: no branch may cross a page (a taken branch to another page is a cycle more), no indexed access may reach across a
page from its base (the greatest index each base is given is listed here), and no JMP () or BRK.  Exit 0: none does.
(The lengths themselves are measured: gate/h/tkcal.mjs.)"""
import sys, re, os
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); B = sys.argv[1] if len(sys.argv) > 1 else R + '/build/min/e'
Y = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(B + '/symbols.txt').read())}; img = open(B + '/AUX.bin', 'rb').read()
LEN = {}
def op(codes, n):
    for c in codes: LEN[c] = n
op([0x08,0x18,0x28,0x38,0x48,0x58,0x68,0x78,0x88,0x98,0xA8,0xB8,0xC8,0xD8,0xE8,0xF8,0x0A,0x2A,0x4A,0x6A,0x8A,0x9A,0xAA,0xBA,0xCA,0xEA,0x60], 1)
op([0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0], 2)
op([c for c in range(256) if (c & 0x1F) == 0x09 or c in (0xA0,0xA2,0xC0,0xE0)], 2)
op([c for c in range(256) if (c & 0x0F) in (0x05, 0x06) or c in (0x24,0x84,0x94,0xA4,0xB4,0xC4,0xE4)], 2)
op([c for c in range(256) if (c & 0x0F) in (0x0D, 0x0E) or (c & 0x1F) == 0x19 or c in (0x2C,0x8C,0xAC,0xBC,0xCC,0xEC,0x4C,0x20,0xBE)], 3)
BR = {0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0}; IDX = {c for c in range(256) if (c & 0x1F) in (0x1D, 0x1E, 0x19)} | {0xBC, 0xBE}
MAXI = {}
for n in ('sound_duration', 'sound_channel_table_indexes', 'sound_channel_counters', 'sound_data_11c4', 'sound_duration_low', 'sound_data_11d4'): MAXI[Y[n]] = 3; MAXI[Y[n] + 4] = 3
MAXI[Y['sound_channel_distances']] = 3; MAXI[Y['sound_data_big_lookup_table']] = 207; MAXI[Y['sk_lv']] = 3; MAXI[Y['sk_sc']] = 5; MAXI[Y['sk_v']] = 1
for n in ('sk_t2', 'sk_bo', 'sk_m1', 'sk_m2'): MAXI[Y[n]] = 3
bad = []; ni = nb = nx = 0
for lo, hi in ((Y['sk1_lo'], Y['sk1_hi']), (Y['sk2_lo'], Y['sk2_ce']), (Y['sk3_lo'], Y['sk3_hi']), (Y['sk4_lo'], Y['sk4_ce'])):
    a = lo
    while a < hi:
        c = img[a - 0x8000]
        if c not in LEN: bad.append(f'&{a:04X}: opcode &{c:02X}'); break
        n = LEN[c]; w = img[a - 0x7FFF] | (img[a - 0x7FFE] << 8 if n == 3 else 0); ni += 1
        if c in BR:
            t = a + 2 + (w - 256 if w >= 128 else w); nb += 1
            if a == Y['kd_b']: ts = [Y['kd_y0'], Y['kd_y1'], Y['kd_y2'], Y['kd_y3']]     # (the band's way: its offset is written from sk_bo)
            else: ts = [t]
            for t in ts:
                if (t >> 8) != ((a + 2) >> 8): bad.append(f'&{a:04X}: branch to &{t:04X} crosses a page')
        elif c in IDX:
            nx += 1; m = MAXI.get(w)
            if m is None or ((w + m) >> 8) != (w >> 8): bad.append(f'&{a:04X}: indexed access from &{w:04X} may cross a page')
        a += n
    if a != hi and not bad: bad.append(f'the code from &{lo:04X} does not end at &{hi:04X}')
print(f'tkpage: {ni} instructions, {nb} branches, {nx} indexed accesses: {len(bad)} wrong')
for b in bad[:20]: print('  ' + b)
sys.exit(1 if bad else 0)
