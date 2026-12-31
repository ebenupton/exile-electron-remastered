#!/usr/bin/env python3
"""capbase.py SRC DST: a snapshot (bench/snap.sh's, of a build without P59) with the original's two-vsync minimum put into its images, for the speed tables "with the cap": the same
code in the same two places as patch P59 (game/exile.6502 vs_wait, main/lwaft.6502), in main memory the build leaves empty.  Its GAME.rom and LOWIMG only: the harness starts from them
(bench/mkpos.py, b1.sh), not from the disc."""
import re, sys, os, shutil
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))   # the repository
B = ROOT + '/build/stage/bench/tree-'; S, D = B + sys.argv[1], B + sys.argv[2]
if not os.path.isdir(D): shutil.copytree(S, D, symlinks=True)
E = D + '/build/min/e/'; t = {m[1]: int(m[2]) for m in re.finditer(r"'(\w+)':(\d+)L?", open(E + 'symbols.txt').read())}
g = bytearray(open(E + 'GAME.rom', 'rb').read()); l = bytearray(open(E + 'LOWIMG', 'rb').read()); A = 0x2950; VS = 0x2F06; w = lambda a: bytes((a & 255, a >> 8)); o = t['low_start']
wait = b'\xce' + w(t['can_we_scroll_screen']) + b'\xad' + w(VS) + b'\xc9\x02\x90\xf9\xa9\x00\x8d' + w(VS) + b'\x60'; cnt = b'\xee' + w(VS) + b'\x4c'
p = t['pp_nss'] - 3 - 0x8000; assert g[p:p + 3] == b'\xce' + w(t['can_we_scroll_screen']); g[p:p + 3] = b'\x20' + w(A)
q = t['lw_de'] + 9 - o; assert l[q] == 0x20 and l[q - 3] == 0x20; C = A + len(wait); cnt += bytes(l[q + 1:q + 3]); assert not any(l[A - o:C - o + len(cnt)]); l[A - o:C - o] = wait; l[C - o:C - o + len(cnt)] = cnt; l[q + 1:q + 3] = w(C)
s = open(E + 'symbols.txt').read(); i = s.rindex('}'); s = s[:i] + f", 'vs_wait':{A + 3}L" + s[i:]
open(E + 'GAME.rom', 'wb').write(g); open(E + 'LOWIMG', 'wb').write(l); open(E + 'symbols.txt', 'w').write(s); print(f'{sys.argv[2]}: the wait at &{A:04X}, the count at &{C:04X}')
