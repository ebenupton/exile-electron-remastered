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
TH = int(re.search(r'TH_MAP\s*=\s*&(\w+)', open(f'{here}/../common/ipc.6502').read()).group(1), 16)   # (wa) the map lookup is the fourth bank's: its tools' copy at &C000 (AUXT.bin), the thunk's JSR pointed at it
for i, b in enumerate(open(f'{B}/AUXT.bin', 'rb').read()): omem[0xC000 + i] = b
omem[TH + 6] = 0x00; omem[TH + 7] = 0xC0
AUXE = 0xC000 + len(open(f'{B}/AUXT.bin', 'rb').read())
for n in ('ENG_BUILD', 'ENG_SETUP_FRAME', 'ENG_FRAME_TOP'): omem[E[n]] = 0x60
omem.subscribe_to_read([0xFE00], lambda a: 0x0C)   # (jump: the ULA's status: the RTC and display end, always: pj_sync)
STOP = 0xFFF0; phase = ['?']
def note(kind):
    def f(addr, *v):
        if 0x8000 <= addr < 0xC000 or 0x3000 <= addr < 0x8000 or 0xC000 <= addr < AUXE: return None   # (wa: the fourth bank's map lookup: its tools' copy)
        region = 'stack' if 0x100 <= addr < 0x200 else 'paging' if addr == 0xFE05 and kind == 'write' else 'shudder' if addr == 0x2F12 else 'count' if addr == 0x2F13 else 'request' if addr == 0x2F07 and phase[0] == 'tail' else 'water' if (kind == 'read' and 0x2F08 <= addr <= 0x2F10) or (kind == 'write' and addr in (0x2F74, 0x2F76)) else 'ULA' if 0xFE00 <= addr < 0xFE10 else 'zero page' if addr < 0x100 else f'&{addr:04X}'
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
    if hold == 0: req = rng.choice([0, 1, 2, 4, 8, 5, 6, 9, 10]); hold = rng.choice([1, 3, 8, 20, 40]); dist = rng.choice([1, 2, 3, 32])
    hold -= 1; m = omem._subject; x0 = m[Y['pf_x']] | m[Y['pf_x'] + 1] << 8; y0 = m[Y['pf_y']] | m[Y['pf_y'] + 1] << 8   # (the target: dist steps ahead each way wanted)
    tx = (x0 + (1 if req & 2 else -1 if req & 1 else 0)) % 2048; ty = (y0 + (2 * dist if req & 8 else -2 * dist if req & 4 else 0)) % 8192
    m[Y['pf_tgx']] = tx & 255; m[Y['pf_tgx'] + 1] = tx >> 8; m[Y['pf_tgy']] = ty & 255; m[Y['pf_tgy'] + 1] = ty >> 8
    phase[0] = 'slot'; call(Y['pf_slw'] if 'pf_slw' in Y else Y['pf_slot']); phase[0] = 'tail'; call(Y['pf_tail'])
phase[0] = 'squares'
for sy in range(0, 256, 5):
    for sx in range(0, 256, 3):
        omem._subject[Y['square_x']] = sx; omem._subject[Y['square_y']] = sy; call(Y['pf_sq'])
for k in sorted(acc): print(f'  {k[0]:9s} {k[1]:5s} {k[2]:10s} x{acc[k]}')
bad = [k for k in acc if k[2] not in ('stack', 'ULA', 'paging', 'water', 'shudder', 'request', 'count') or (k[2] == 'ULA' and k[0] != 'start-up')]   # (wa: 'paging': the map lookup's thunk, TH_MAP)
print('memcheck:', 'only the stack, the paging register (the map lookup\'s thunk), the water\'s levels read and the particles\' waterline written (wa: tile/water.6502), QK_EQ read and taken by the tail (eq: the earthquake flag), PF_YF read and stepped by it (E56, E69: the hot bank\'s request) and (at start-up) the ULA outside the bank and the screen' if not bad else f'OTHER ACCESSES: {bad}')
