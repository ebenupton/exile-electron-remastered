#!/usr/bin/env python3
"""w10cmds.py TREE OUTDIR N1 N2: the emulator commands (OUTDIR/cmds.txt) to trace the game loops from the N1-th fetch of main_loop (0: the
restored game's first) to the N2-th: itr -> OUTDIR/trace.txt, mdump at N1 -> OUTDIR/dump.bin, and the marks tan.py reads."""
import sys, re
T, O, N1, N2 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
S = sy(T + '/build/sp/symbols.txt'); G = sy(T + '/build/min/e/symbols.txt'); h = lambda n: '%x' % n
PFX = int(re.search(r'PF_X = &(\w+)', open(T + '/build/min/e/banks.6502').read()).group(1), 16)
ML = h(G['main_loop'])
L = [f"mdump {O}/dump.bin 4 {ML} {N1}", f"itr {O}/trace.txt 4 {ML} {N1} {N2}",
     f"imark xs 5 {h(S['xe_slot'])} 5:{h(S['xe_k'])}:1,5:{h(S['xe_d'])}:1,r:fb:1,5:{h(S['R_n'])}:20,5:{h(S['R_f'])}:20,5:{h(S['R_hc'])}:20,5:{h(S['R_h'])}:20,5:{h(S['D_b'])}:10",
     f"imark xe 5 {h(S['xr_7'])} 5:{h(S['xe_k'])}:1", f"imark pub 5 {h(S['dw_mark'])} r:aa:1", f"imark win 0 {h(G['lw_irq'])} 6:{h(PFX)}:10"]
open(f'{O}/cmds.txt', 'w').write("\n".join(L) + "\n")
