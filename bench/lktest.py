#!/usr/bin/env python3
"""lktest.py TREE: main/page3.6502 lk_t, its own bytes on the bus-exact 6502, for every place of the window's first cell in the ring and both ways a column can enter: the byte to clear against what it has to be (the row r, 0 to 16, in which the entering cell is &7E00: 8 r + 7; else &FF).  "LKTEST PASS" """
import sys, os, re; R = os.path.dirname(os.path.abspath(__file__)) + '/..'; sys.path.insert(0, R + '/hot'); import bus6502 as B
T = sys.argv[1]; b = {a: int(v, 16) for a, v in re.findall(r'^(\w+) = &(\w+)', open(T + '/build/min/e/banks.6502').read(), re.M)}; S = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(T + '/build/min/e/symbols.txt').read())}
m = bytearray(65536); p = open(T + '/build/min/e/P3.bin', 'rb').read(); m[0x300:0x300 + len(p)] = p; g = open(T + '/build/min/e/PF.bin', 'rb').read(); m[0x8000:0xC000] = g[:0x4000]; bad = n = hit = 0; first = []
for pa in range(0x3000, 0x8000, 8):
    for mv in (1, 2):
        c = B.C(m); m[b['TL_PA0']], m[b['TL_PA0'] + 1] = pa & 255, pa >> 8; m[b['TL_LKO']] = 0x55; eo = m[b['TL_EOL'] + mv - 1] | m[b['TL_EOH'] + mv - 1] << 8; cell = (pa + eo) & 0xFFFF
        c.a = mv; c.pc = S['lk_t']; c.s = 0xF0; m[0x1F1], m[0x1F2] = 0xFF, 0x0F
        for _ in range(400):
            if c.pc == 0x1000: break
            c.step()
        w = 0xFF
        for r in range(17):
            a = cell + 576 * r; a -= 0x5000 * (a >= 0x8000); a -= 0x5000 * (a >= 0x8000)
            if a == 0x7E00: w = 8 * r + 7
        n += 1; hit += w != 0xFF; k = m[b['TL_LKO']]
        if k != w: bad += 1; first.append((hex(pa), mv, hex(cell), hex(k), hex(w)))
print(n, 'cases,', hit, 'with the byte in the column;', bad, 'wrong', first[:12]); print('LKTEST PASS' if not bad else 'LKTEST FAIL'); sys.exit(bad > 0)
