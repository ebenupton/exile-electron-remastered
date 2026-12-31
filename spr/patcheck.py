#!/usr/bin/env python3
"""patcheck.py [PAX.bin [symbols]] (pa): AUX's timed particles' unit (pa_tbeg to pa_tend, spr/pa.6502), followed from kp_unit, as
hot/tcheck.py follows the sprite bank's: no branch may cross a page, no indexed access may reach across a page from its base, no
zero-page access; the way out is JMP TH_PO (spr/path.6502).  Exit 0: none does.  As a module (spr/paplace.py): Y, branches."""
import sys, re, ast, os
here = os.path.dirname(os.path.abspath(__file__)); B = f'{here}/../build/sp'
ARGS = sys.argv[1:] if __name__ == '__main__' else os.environ.get('PACHECK', '').split()
img = open(ARGS[0] if len(ARGS) > 0 else f'{B}/PAX.bin', 'rb').read(); BASE = 0x9800
Y = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(ARGS[1] if len(ARGS) > 1 else f'{B}/symbols.txt').read()))[0]
N = {v: k for k, v in Y.items()}
ipc = open(f'{here}/../common/ipc.6502').read(); TH_PA = int(re.search(r'^TH_PA\s*=\s*&(\w+)', ipc, re.M).group(1), 16); TH_PO = TH_PA
LEN = {}
def op(codes, n):
    for c in codes: LEN[c] = n
op([0x00,0x08,0x18,0x28,0x38,0x48,0x58,0x68,0x78,0x88,0x98,0xA8,0xB8,0xC8,0xD8,0xE8,0xF8,0x0A,0x2A,0x4A,0x6A,0x8A,0x9A,0xAA,0xBA,0xCA,0xEA,0x40,0x60], 1)
op([0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0], 2)
op([c for c in range(256) if (c & 0x1F) in (0x09,) or c in (0xA0,0xA2,0xC0,0xE0)], 2)
op([c for c in range(256) if (c & 0x0F) in (0x05, 0x06) or (c & 0x1F) in (0x01, 0x11) or c in (0x24,0x84,0x94,0xA4,0xB4,0xC4,0xE4)], 2)
op([c for c in range(256) if (c & 0x0F) in (0x0D, 0x0E) or (c & 0x1F) == 0x19 or c in (0x2C,0x8C,0xAC,0xBC,0xCC,0xEC,0x4C,0x6C,0x20,0xBE)], 3)
BR = {0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0}
ABSX = {c for c in range(256) if (c & 0x1F) in (0x1D, 0x1E)} | {0xBC}
ABSY = {c for c in range(256) if (c & 0x1F) == 0x19} | {0xBE}
lo, hi = Y['pa_tbeg'], Y['pa_tend']
OKBASE = {}
for k in range(8): OKBASE[Y['kp_s'] + k] = 0xF8; OKBASE[Y['kp_c'] + k] = 0xF8
for k in range(11): OKBASE[Y['kp_tab'] + k] = 110
OKBASE[Y['kp_gadd']] = 25; OKBASE[Y['kp_gadd'] + 2] = 25; OKBASE[Y['kp_gadd'] + 4] = 25; OKBASE[Y['kp_ptx']] = 23; OKBASE[Y['kc_amod']] = 7
OKBASE[Y['x8']] = 31; OKBASE[Y['pa_r5l'] + 6] = 16; OKBASE[Y['pa_r5h'] + 6] = 16
for k in ('pa_rol3', 'pa_rol2', 'pa_fa', 'pa_fb'): OKBASE[Y[k]] = 255
for k in range(16): OKBASE[0x2F80 + k] = 0x70
OKBASE[0x2F74] = 1; OKBASE[0x2F76] = 1
for k, v in OKBASE.items(): assert ((k + v) >> 8) == (k >> 8) or k in (0x2F80 + j for j in range(16)), f'&{k:04X} + {v} crosses a page'
branches = []; seen = set(); todo = [Y['kp_unit']]; bad = []; nbr = 0; nidx = 0
def at(a): return img[a - BASE]
while todo:
    a = todo.pop()
    while a not in seen:
        if not lo <= a < hi:
            if a != TH_PO: bad.append(f'&{a:04X}: the timed code leaves its region')
            break
        seen.add(a); c = at(a)
        if c not in LEN: bad.append(f'&{a:04X}: opcode &{c:02X}'); break
        n = LEN[c]; w = at(a + 1) | (at(a + 2) << 8 if n == 3 else 0)
        if n == 2 and c not in BR and (c & 0x1F) != 0x09 and c not in (0xA0, 0xA2, 0xC0, 0xE0): bad.append(f'&{a:04X}: a zero-page access (opcode &{c:02X})')
        if c in BR:
            t = a + 2 + (w - 256 if w >= 128 else w); nbr += 1; branches.append((a, t))
            if (t >> 8) != ((a + 2) >> 8): bad.append(f'&{a:04X}: branch to &{t:04X} ({N.get(t, "")}) crosses a page')
            todo.append(t)
        elif c == 0x4C: a = w; continue
        elif c == 0x20: todo.append(w)
        elif c in (0x60, 0x40): break
        elif c == 0x6C: bad.append(f'&{a:04X}: JMP ()'); break
        elif c == 0x8D and w == 0xFE05: bad.append(f'&{a:04X}: a paging write in the unit')
        elif c in ABSX or c in ABSY:
            nidx += 1; m = OKBASE.get(w)
            if m is None or ((w + m) >> 8) != (w >> 8): bad.append(f'&{a:04X}: indexed access from &{w:04X} ({N.get(w, "")}) may cross a page')
        a += n
if __name__ == '__main__':
    print(f'patcheck: {len(seen)} instructions from &{lo:04X} to &{hi:04X}, {nbr} branches, {nidx} indexed accesses: {len(bad)} wrong')
    for b in bad[:40]: print('  ' + b)
    sys.exit(1 if bad else 0)
