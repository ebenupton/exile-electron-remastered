#!/usr/bin/env python3
# mkblog.py TREE OUTDIR: elkx-w blog commands (ELKCMDS) for the o4 study: publishes, ops' start/end, loop boundaries, waits
import sys, re
T, O = sys.argv[1], sys.argv[2]
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
S = sy(T + '/build/sp/symbols.txt'); G = sy(T + '/build/min/e/symbols.txt'); h = lambda n: '%x' % n
import os
L = [("p", 5, S['dw_mark'], f"r:aa:1,5:{h(S['D_c'])}:10" if not os.environ.get("MANSPR") else "r:aa:1,r:71:1,r:73:1,r:75:1,r:79:1,r:2f02:1"),
     ("s", 5, S['xe_slot'], f"5:{h(S['xe_k'])}:1,r:2f02:1,r:fb:1"),
     ("e", 5, S['xr_7'], f"5:{h(S['xe_k'])}:1,r:2f02:1"),
     ("g", 4, G['gfx_sync'], "r:2f02:1"),
     ("m", 5, S['pm_dc'] if 'pm_dc' in S else S['xr_hd'], f"r:fb:1,5:{h(S['xr_lc'])}:1,5:{h(S['pm_n'])}:1,r:e2:1,r:2f02:1" if 'pm_dc' in S else f"r:fb:1,5:{h(S['xe_k'])}:1,5:{h(S['R_cs'])}:2,5:{h(S['jq_g'])}:1"),
     ("i", 5, S['sp_init'] if S['sp_init'] >= 0x8000 else S['si_d'], "r:2f02:1")]
if 'dw_bw' in S and 'sd_wt' not in S: L += [("w", 5, S['dw_bw'], "r:aa:1"), ("v", 5, S['dw_bx'], "r:aa:1"), ("d", 5, S['sp_dr'], "r:2f02:1"), ("x", 5, S['sd_x'], "r:2f02:1")]
if 'sd_wt' in S: L += [("w", 5, S['sd_wt'], "r:aa:1"), ("v", 5, S['sw_x'], "r:aa:1"), ("d", 5, S['sp_dr'], "r:2f02:1"), ("x", 5, S['sd_x'], "r:2f02:1")]
B = []
if 'bx_go' in S:      # (E41) an op done in parts does not pass xe_slot: its start (t, as s; mkblog's user bench/posrun.sh merges t into s, u into q), its waits for a display (y to z)
    B = [("t", 5, S['bx_go'], L[1][3]), ("y", 5, S['bx_w'], "r:2f02:1"), ("z", 5, S['bx_w2'], "r:2f02:1")]
if 'xv_go' in S:      # (E73) an op whose visible lines are drawn first: its start (t, merged into s), and when all that is seen is right (k): a display after that shows nothing of it
    B = [("t", 5, S['xv_go'], L[1][3]), ("k", 5, S['xv_vis'], "r:2f02:1")]
if 'df_tk' in S and not os.environ.get('RP') and not os.environ.get('BT'): L.append(("h", 5, S['df_tk'], "r:2f02:1"))      # (E45) an op that is a difference image: bench/flick.py counts a display in it as a shear
if 'gs_mx' in G and not os.environ.get('RP') and not os.environ.get('BT'): L.append(("j", 4, G['gs_mx'], "r:2f02:1"))      # every loop's start, its drain done or skipped: lateness's boundary (o4an.py bounds)
if 'rm_de' in S and not os.environ.get('RP') and not os.environ.get('BT'): L += [('ms', 5, S['rm_dd'], 'r:2f02:1'), ('me', 5, S['rm_de'], 'r:2f02:1')]      # (the trial, hot/rm.6502: the man moved between two places, which is no op: bench/flick.py counts a display in it)
for k, (n, sl, pc, it) in enumerate(L): print(f"blog {k} {O}/{n}.bin {sl} {h(pc)} {it}")
# (repick: RP=1) the hot set's study: every op with its two records (q: at xe_slot), its end with the jobs' room (f: at xr_7), every
# record built (b: at dw_bs, a show's start; c: at q_all, the image found) -> bench/rpan.py
if os.environ.get("RP"):
    arr = ",".join(f"5:{h(S[n])}:20" for n in ("R_n", "R_f", "R_hc", "R_cpl", "R_cph", "R_h", "R_ct", "R_k"))
    X = [("q", 5, S['xe_slot'], f"5:{h(S['xe_k'])}:1,5:{h(S['xe_d'])}:1,5:{h(S['xr_lc'])}:1,r:fb:1,r:2f02:1,5:{h(S['mx_in'])}:1,5:{h(S['jq_g'])}:1,5:{h(S['jq_n'])}:1,5:{h(S['ct_p'])}:10,5:{h(S['ct_a'])}:10,{arr}" + (f",5:{h(S['bk_s'])}:{6 if 'bg_fd' in S else 4},5:{h(S['bk_p'])}:{6 if 'bg_fd' in S else 4},5:{h(S['bk_a'])}:{6 if 'bg_fd' in S else 4}" if 'bk_s' in S else '')),
         ("f", 5, S['xr_7'], f"5:{h(S['xe_k'])}:1,r:2f02:1,5:{h(S['jq_g'])}:1,5:{h(S['jq_n'])}:1,r:fb:1"),
         ("b", 5, S['dw_bs'], "r:aa:1"),
         ("c", 5, S['q_all'], f"r:aa:1,5:{h(S['q_ks'])}:1,5:{h(S['q_kp'])}:1,5:{h(S['q_ka'])}:1,5:{h(S['q_hot'])}:1")]
    for k, (n, sl, pc, it) in enumerate(X): print(f"blog {10 + k} {O}/{n}.bin {sl} {h(pc)} {it}")
    if B: B = [B[0], ("u", 5, S['bx_go'], X[0][3])]      # (the emulator has 16 loggers: no y, z here)
# (E43: BT=1: bench/boulder.py's: the tail's time left (xb) at its start, after the tick, after the L job, and every op with its two records and their places)
if os.environ.get("BT"):
    rec = ",".join(f"5:{h(S[n])}:20" for n in ("R_n", "R_cl", "R_wl", "R_wh", "R_hc", "R_r0", "R_f", "R_k", "R_cpl", "R_cph", "R_h", "R_cs"))
    for k, (n, pc, it) in enumerate((("ta", 'sp_exec', ""), ("tb", 'xe_run', f",5:{h(S['xl_f'])}:1"), ("tc", 'xr_0', f",5:{h(S['jq_g'])}:1"),
                                     ("bq", 'xe_slot', f",5:{h(S['xe_k'])}:1,5:{h(S['xe_d'])}:1,5:{h(S['jq_g'])}:1,5:{h(S['bk_s'])}:4,{rec}" + (f",5:{h(S['df_o'])}:1" if 'df_o' in S else '')), ("bf", 'xr_7', f",5:{h(S['xe_k'])}:1,5:{h(S['jq_g'])}:1"))):
        print(f"blog {10 + k} {O}/{n}.bin 5 {h(S[pc])} r:fb:1,r:2f02:1{it}")
at = 14 if os.environ.get("RP") else len(L); assert at + len(B) <= 16
for k, (n, sl, pc, it) in enumerate(B): print(f"blog {at + k} {O}/{n}.bin {sl} {h(pc)} {it}")
