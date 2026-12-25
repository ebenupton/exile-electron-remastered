#!/usr/bin/env python3
"""jankblog.py TREE OUTDIR (BLOG=jankblog.py bench/posrun.sh): bench/jdblog.py's loggers and, for bench/jank.py, tg: every target given to the playfield (pf_target: the moment, the column and line), and k: every loop's process_keys"""
import sys, re, subprocess, os
T, O = sys.argv[1:3]; H = os.path.dirname(os.path.abspath(__file__)); print(subprocess.run(['python3', H + '/jdblog.py', T, O], capture_output=True, text=True).stdout.strip())
sy = lambda p: {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}; P = sy(T + '/build/pf/symbols.txt'); G = sy(T + '/build/min/e/symbols.txt')
print(f"blog 5 {O}/tg.bin 6 {P['pf_target']:x} r:{G['lw_tg']:x}:4"); print(f"blog 6 {O}/k.bin 4 {G['process_keys']:x} r:c7:4")
S = sy(T + '/build/sp/symbols.txt'); print(f"blog 7 {O}/rp.bin 5 {S['xe_slot']:x} 5:{S['xe_k']:x}:1,5:{S['xe_d']:x}:1,5:{S['R_cl']:x}:2,5:{S['R_wl']:x}:2")      # (every draw of his: which record goes on, and both records' places: the place really drawn)
if 'rm_dr' in S: print(f"blog 8 {O}/mv.bin 5 {S.get('rm_dd', S['rm_dr']):x} 5:{S.get('rm_mx', S['D_c']):x}:1,5:{S['rm_my']:x}:1")      # (J7: the moves between two places, which are no op's; D_c: 0 then)
