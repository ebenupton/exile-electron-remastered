#!/usr/bin/env python3
"""jdblog.py TREE OUTDIR: loggers for bench/judder.py (BLOG=jdblog.py bench/posrun.sh): at every window's exit the window just shown (pf_x, pf_y) and its target; every publish (whose; the object's place); ops' begin and end; the loop"""
import sys, re
T, O = sys.argv[1:3]
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
P = sy(T + '/build/pf/symbols.txt'); G = sy(T + '/build/min/e/symbols.txt'); S = sy(T + '/build/sp/symbols.txt')
AFT = int(re.search(r'^PF_AFT\s*=\s*&(\w+)', open(__file__.rsplit('/', 2)[0] + '/common/ipc.6502', encoding='latin-1').read(), re.M)[1], 16)
if open(T + '/build/min/e/PF.bin', 'rb').read()[AFT - 0x8000:AFT - 0x7FFF] == b'\0': AFT = G['lw_de'] + 9; TB = 99      # (a build before AF: the stub's own next instruction, main memory)
else: TB = 6
for k, (n, b, pc, it) in enumerate([('sh', TB, AFT, ','.join(f"6:{P[v]:x}:2" for v in ('pf_x', 'pf_y', 'pf_tgx', 'pf_tgy'))), ('po', 5, S['dw_mark'], 'r:aa:1,r:4f:1,r:53:1,r:51:1,r:55:1'),
        ('s', 5, S['xe_slot'], f"5:{S['xe_k']:x}:1,r:2f02:1,r:fb:1"), ('e', 5, S['xr_7'], f"5:{S['xe_k']:x}:1,r:2f02:1"), ('g', 4, G['gfx_sync'], 'r:c7:4')]): print(f'blog {k} {O}/{n}.bin {b} {pc:x} {it}')
