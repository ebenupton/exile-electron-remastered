#!/usr/bin/env python3
"""waitlog.py TREE OUTDIR (BLOG=waitlog.py): every tail as it comes to its first op: the time left, the request to the playfield (PF_YF), the game's wait (dw_wf), the slot's step, the playfield's flags and place; with g, w, v as mkblog's -> build/stage/night/me/wl.py"""
import sys,re
T,O=sys.argv[1:3]
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
S=sy(T+'/build/sp/symbols.txt'); G=sy(T+'/build/min/e/symbols.txt'); P=sy(T+'/build/pf/symbols.txt'); h=lambda n:'%x'%n
L=[('t',5,S['xr_0'],f"r:fb:1,r:2f07:1,5:{h(S['dw_wf'])}:1,5:{h(S['D_c'])}:1,6:{h(P['pf_job'])}:1,6:{h(P['pf_busy'])}:1,6:{h(P['pf_tv'])}:1,6:{h(P['pf_req'])}:1,6:{h(P['pf_x'])}:4,6:{h(P['pf_tgx'])}:4,5:{h(S['jq_g'])}:1,5:{h(S['xl_f'])}:1,r:2f02:1"),
   ('s',5,S['xe_slot'],f"5:{h(S['xe_k'])}:1,r:2f02:1,r:fb:1"),('e',5,S['xr_7'],f"5:{h(S['xe_k'])}:1,r:2f02:1"),('g',4,G['gfx_sync'],'r:2f02:1'),('w',5,S['sd_wt'],'r:aa:1'),('v',5,S['sw_x'],'r:aa:1'),('c',5,S['xr_w'],'r:e2:1')]
if 'xr_hy' in S: L.append(('y',5,S['xr_hd'],'r:fb:1,'+','.join(f"5:{h(S[n])}:2" for n in ('R_n','R_cl','R_wl','R_hc','R_cs','R_f','R_k','R_q'))+f",5:{h(S['xe_t'])}:1,5:{h(S['xe_k'])}:1,5:{h(S['x_as'])}:1,5:{h(S['x_ae'])}:1,5:{h(S['x_ph1'])}:1,5:{h(S['x_ph2'])}:1,5:{h(S['x_ol'])}:1,5:{h(S['D_b'])}:1"))   # (the man's two records, by place; D_b which is drawn)
for k,(n,b,pc,it) in enumerate(L): print(f'blog {k} {O}/{n}.bin {b} {h(pc)} {it}')
