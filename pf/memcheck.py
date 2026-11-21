#!/usr/bin/env python3
"""memcheck.py [FIELDS]: every memory access the bank makes outside itself, on a bare 6502 (py65): start-up, a
random walk's slots and tails, and a sample of map squares.  It may touch the screen (&3000-&7FFF), the stack
its JSRs use (page 1), and the ULA's registers at start-up (&FE00-&FE0F); anything else is listed."""
import ast, os, random, re, sys
from py65.devices.mpu6502 import MPU
from py65.memory import ObservableMemory
here = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(here, '..', 'build', 'pf')
Y = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{B}/symbols.txt').read()))[0]
for m in re.finditer(r'^(\w+) = pfm_v \+ (\d+)', open(f'{B}/pfmap.6502').read(), re.M): Y[m.group(1)] = Y['pfm_v'] + int(m.group(2))
E = {m.group(1): int(m.group(2), 16) for m in re.finditer(r'^(\w+) = &([0-9A-F]+)', open(f'{B}/engine.6502').read(), re.M)}
bank = open(f'{B}/PF.bin', 'rb').read(); N = int(sys.argv[1]) if len(sys.argv) > 1 else 600; rng = random.Random(3)
omem = ObservableMemory(); mpu = MPU(memory=omem); acc = {}
for i, b in enumerate(bank): omem[0x8000 + i] = b
for n in ('ENG_BUILD', 'ENG_SETUP_FRAME', 'ENG_ULA_APPLY', 'ENG_BOOT_SYNC'): omem[E[n]] = 0x60
STOP = 0xFFF0; phase = ['?']
def note(kind):
    def f(addr, *v):
        if 0x8000 <= addr < 0xC000 or 0x3000 <= addr < 0x8000: return None
        region = 'stack' if 0x100 <= addr < 0x200 else 'ULA' if 0xFE00 <= addr < 0xFE10 else 'zero page' if addr < 0x100 else f'&{addr:04X}'
        acc[(phase[0], kind, region)] = acc.get((phase[0], kind, region), 0) + 1
        return None
    return f
omem.subscribe_to_read(range(0x0000, 0x3000), note('read')); omem.subscribe_to_write(range(0x0000, 0x3000), note('write'))
omem.subscribe_to_read(range(0xC000, 0xFFF0), note('read')); omem.subscribe_to_write(range(0xC000, 0xFFF0), note('write'))
def call(addr, a=0, x=0, y=0):
    mpu.a, mpu.x, mpu.y = a, x, y; mpu.sp = 0xFD; omem._subject[0x1FF] = (STOP - 1) >> 8; omem._subject[0x1FE] = (STOP - 1) & 255; mpu.pc = addr
    while mpu.pc != STOP: mpu.step()
phase[0] = 'start-up'; call(Y['pf_init'], 6, 150, 78)
req = 0; hold = 0
for f in range(N):
    if hold == 0: req = rng.choice([0, 1, 2, 4, 8, 5, 6, 9, 10]); hold = rng.choice([1, 3, 8, 20, 40])
    hold -= 1; omem._subject[Y['pf_req']] = req
    phase[0] = 'slot'; call(Y['pf_slot']); phase[0] = 'tail'; call(Y['pf_tail'])
phase[0] = 'squares'
for sy in range(0, 256, 5):
    for sx in range(0, 256, 3):
        omem._subject[Y['square_x']] = sx; omem._subject[Y['square_y']] = sy; call(Y['pf_sq'])
for k in sorted(acc): print(f'  {k[0]:9s} {k[1]:5s} {k[2]:10s} x{acc[k]}')
bad = [k for k in acc if k[2] not in ('stack', 'ULA') or (k[2] == 'ULA' and k[0] != 'start-up')]
print('memcheck:', 'only the stack and (at start-up) the ULA outside the bank and the screen' if not bad else f'OTHER ACCESSES: {bad}')
