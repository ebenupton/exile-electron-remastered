#!/usr/bin/env python3
"""oprep.py TREE DIR SLOT LOOP0 LOOP1: the ops of a slot over some loops (bench/ablog_mem.py's log) run again on the bus-exact model (hot/bus6502.py): units by routine, and each span's lines and columns"""
import sys,re,collections,bisect,numpy as np
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))   # the repository
R=ROOT; sys.path.insert(0,R+'/hot'); from bus6502 import C
T,D=sys.argv[1:3]; SL,L0,L1=map(int,sys.argv[3:6]); Y={m[1]:int(m[2]) for m in re.finditer(r"'([\w.]+)':(\d+)L?",open(T+'/build/sp/symbols.txt').read())}
r=np.fromfile(D+'/s.bin',np.uint8); rs=20+1+0xC000; r=r[:len(r)//rs*rs].reshape(-1,rs); g=np.fromfile(D+'/g.bin',np.uint8); g=g[:len(g)//21*21].reshape(-1,21)
tm=lambda q:q[:,4:12].copy().view('<u8')[:,0].astype(np.int64); L=np.searchsorted(tm(g),tm(r))
class M:
    def __init__(s,b): s.m=bytearray(b[:0xC000])+bytearray(0x4000); s.aux=0
    def __getitem__(s,a): return s.m[a]
    def __setitem__(s,a,v):
        if a==0xFE05: s.aux=1
        s.m[a]=v
src=set(re.findall(r'^\.(\w+)',''.join(open(f'{R}/hot/{f}.6502').read() for f in ('dx','ln','loops','plot','sp','bf','po')),re.M)); lab=sorted((v,k) for k,v in Y.items() if 0x8000<=v<0xC000 and k in src); A=[a for a,_ in lab]
for i in range(len(r)):
    if r[i,20]!=SL or not L0<=L[i]<=L1: continue
    m=M(bytes(r[i,21:])); c=C(m); c.pc=Y['xe_slot']; c.s=0xE0; c.t=1; c.x=c.y=0; x=lambda n:m[Y[n]]; pr=collections.Counter(); sp=[]; n0=x('jq_n'); d=x('xe_d')
    rec={n:(x(n+'') if 0 else (hex(m[Y[n]+d]),hex(m[Y[n]+(d^1)]))) for n in ('R_n','R_cl','R_wl','R_hc','R_f','R_k','R_h','R_q')}
    while c.pc!=Y['xr_7'] and c.t<60000 and not m.aux:
        if c.pc==Y['x_span']: sp.append('%.0f: wc %d sk %d nc %d l0 %d cnt %d r %d ud %d'%(c.t/64,x('x_wc'),x('x_sk'),x('x_nc'),x('x_l0'),x('x_cnt'),x('x_r'),x('x_ud')))
        t=c.t; q=lab[bisect.bisect_right(A,c.pc)-1][1]; c.step(); pr[q]+=c.t-t
    print('loop',L[i],'units %.1f'%(c.t/64),'(stopped at a sheet image: not in the model)' if m.aux else '','queued',x('jq_n')-n0,'room left',x('jq_g'),'bands',x('x_as'),x('x_ae'),'xl_m',x('xl_m'),rec); print('   ',sp); print('   ',[(k,round(v/64,1)) for k,v in pr.most_common(14)])
