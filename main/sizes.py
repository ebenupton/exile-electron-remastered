#!/usr/bin/env python3
"""sizes.py BUILD: the Electron build's areas: bytes of the bank, of low, and of cold by block (largest first)."""
import re, sys
B = sys.argv[1]
sym = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(B + '/symbols.txt').read())}
TOP = sym.get('TH_SPDRAW', 0xBFDB)   # (the foreground thunks begin here: the bank's code and data end below them)
print(f"bank &8000-&{sym['game_end']:04X}: {sym['game_end'] - 0x8000} bytes of {TOP - 0x8000} ({TOP - sym['game_end']} free); "
      f"low &{sym['low_start']:04X}-&{sym['low_end']:04X}: {sym['low_end'] - sym['low_start']} bytes; "
      f"cold &{sym['cold_start']:04X}-&{sym['cold_end']:04X}: {sym['cold_end'] - sym['cold_start']} bytes")
rows = []
for l in open(B + '/streams.txt'):
    m = re.match(r'\s*\d+\s+\d+-\s*\d+\s+(\w+)\s+(code|data)\s+(falls)?\s*(.*)$', l)
    if m and m.group(1) == 'lowhot' and m.group(4).split() and m.group(4).split()[0] in sym: rows.append((sym[m.group(4).split()[0]], m.group(4).split()[0]))
rows.sort(); out = [(rows[i + 1][0] if i + 1 < len(rows) else sym.get('cold_x_end', sym['cold_end'])) - a for i, (a, n) in enumerate(rows)]
if '-v' in sys.argv:
    for sz, (a, n) in sorted(zip(out, rows), reverse=True): print(f'  {sz:5d}  &{a:04X}  {n}')
else:
    print('cold blocks: ' + ', '.join(f'{n} {sz}' for sz, (a, n) in sorted(zip(out, rows), reverse=True)[:12]) + f' ... ({len(rows)} blocks; -v lists all)')
