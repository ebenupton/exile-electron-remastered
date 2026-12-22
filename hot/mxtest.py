#!/usr/bin/env python3
"""mxtest.py: mx_turn (hot/pot.6502, E39) on a bare 6502 (py65): every byte of the man's hot block becomes the other palette's (the involution of his
colours' sixteen pairs, from the sprites' own colour tables), nothing but the block and the routine's own operands is written, and a second
turn gives the block back."""
import sys, os, re, ast
from py65.devices.mpu6502 import MPU
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/hot/sprites'); import spdata as D
S = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{R}/build/sp/symbols.txt').read()))[0]
m = bytearray(65536); m[0x8000:0xC000] = open(f'{R}/build/sp/SP.bin', 'rb').read(); b = open(f'{R}/build/sp/SPLOW.bin', 'rb').read(); m[S['sp_init']:S['sp_init'] + len(b)] = b
ca, cb = D.colours(0x3E), D.colours(0x33); T = {}
for p in range(4):
    for q in range(4): x, y = (ca[p] << 1) | ca[q], (cb[p] << 1) | cb[q]; T[x] = y
X = open(f'{R}/build/sp/data.6502').read(); lo, hi = (int(re.search(rf'^{n} = (\d+)', X, re.M)[1]) for n in ('MX_LO', 'MX_HI')); own = range(S['mx_turn'], S['mx_e'] + 20)
def turn():
    u = MPU(memory=m); u.sp = 0xF0; m[0x1F1:0x1F3] = b'\xff\xff'; u.pc = S['mx_turn']; n = 0
    while u.pc != 0: u.step(); n += 1; assert n < 400000, 'mx_turn does not return'
    return u.processorCycles
a = bytes(m); c = turn(); d = bytes(m); bad = sum(d[k] != T.get(a[k], -1) for k in range(lo, hi)); out = [k for k in range(65536) if a[k] != d[k] and not lo <= k < hi and k not in own and k >= 0x200]
turn(); back = sum(m[k] != a[k] for k in range(lo, hi)); print(f'mxtest: {hi - lo} bytes turned in {c} cycles: {bad} wrong, {len(out)} written outside the block, {back} not back after a second turn: {"PASS" if not (bad or out or back) else "FAIL"}'); sys.exit(bool(bad or out or back))
