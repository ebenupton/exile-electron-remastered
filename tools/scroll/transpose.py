"""The cold bank's sprite sheet, transposed for elkgame's column renderer (src/coldr.6502): byte
column b's lines at page &8D + b DIV 2, offset 128 (b AND 1) + 15 + line (no read crosses a page).  Only the renderer reads the cold
bank's sheet (the kernel bank keeps its own, as assembled, for the plotter)."""
import re, ast, sys
B = sys.argv[1] if len(sys.argv) > 1 else 'build'
Y = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{B}/elk-symbols.txt').read()))[0]
if 'ex_tsheet_end' not in Y:
    sys.exit(0)                     # (a build without the renderer's sheet)
C = bytearray(open(f'{B}/elk-EXC.bin', 'rb').read())
ce = Y['COMMON_END']
a0, s0, e0 = Y['sprite_data_align_C'] - ce, Y['sprite_data_C'] - ce, Y['cold_sheet_end'] - ce
rows = (e0 - s0) // 32
base = (Y['sprite_data_align_C'] + 255) & 0xFF00
assert Y['ex_tsheet_end'] == base + 4096
sheet = bytes(C[s0:s0 + rows * 32])
for o in range(base - ce, base - ce + 4096):
    C[o] = 0
for b in range(32):
    for r in range(rows):
        C[base - ce + (b >> 1) * 256 + (b & 1) * 128 + 15 + r] = sheet[r * 32 + b]
open(f'{B}/elk-EXC.bin', 'wb').write(C)
