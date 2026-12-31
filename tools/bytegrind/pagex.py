#!/usr/bin/env python3
"""pagex.py [TREE]: page-crossing audit of the current build (or build/stage/bench/tree-TREE) against by0, weighted by the profile (rand, worst windows):
 indexed reads (abs,X / abs,Y) whose table can straddle a page now and could not in by0 (or the reverse), and taken branches that cross a page now / then."""
import re,sys,os,pickle,numpy as np
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
sys.path.insert(0,ROOT + '/build/stage/an')
import comb
R=comb.R; C=comb.C
B1=R+'build/min/e/' if len(sys.argv)<2 else R+'build/stage/bench/tree-%s/build/min/e/'%sys.argv[1]
B0=R+'build/stage/bench/tree-by0/build/min/e/'
L0=comb.listing(B0+'compile.txt'); K0=comb.keyed(L0)
L1=comb.listing(B1+'compile.txt'); K1=comb.keyed(L1)
PR=pickle.load(open(C+'ex-rand.pkl','rb')); PW=pickle.load(open(C+'ex-worst.pkl','rb'))   # keyed (label, idx) -> (exec, cyc16) a loop
def first(L,K):
    d={}
    for r,k in zip(L,K):
        if k not in d: d[k]=r
    return d
D0=first(L0,K0); D1=first(L1,K1)
S0=comb.sy(B0+'symbols.txt'); S1=comb.sy(B1+'symbols.txt')
# table extents: region from the greatest symbol <= operand to the next symbol (by0), mapped by symbol name to the new build
import bisect
names0=sorted((v,k) for k,v in S0.items() if 0x400<=v<0xC000 and not re.match(r'^(o_|p_|L[0-9A-F]{4}|M[0-9A-F]{4})',k))
addr0=[v for v,k in names0]
BR={0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0}
ABX={0x1D,0x3D,0x5D,0x7D,0xBD,0xDD,0xFD,0xBC,0x19,0x39,0x59,0x79,0xB9,0xD9,0xF9,0xBE}   # reads that pay a cycle for a crossing
tot=[0.0,0.0]; rows=[]
for k,r0 in D0.items():
    if k not in D1: continue
    r1=D1[k]; a0,n0,t0,_,b0=r0; a1,n1,t1,_,b1=r1
    if not b0 or b0[0]!=b1[0]: continue
    er=PR.get(k,(0,0)); ew=PW.get(k,(0,0))
    if er[0]==0 and ew[0]==0: continue
    op=b0[0]; sp0=2 if a0<0x8000 else 1; sp1=2 if a1<0x8000 else 1     # 2 MHz cycles a crossing costs (1 MHz code: 2)
    if op in BR:
        t_0=a0+2+(b0[1]-256 if b0[1]>127 else b0[1]); t_1=a1+2+(b1[1]-256 if b1[1]>127 else b1[1])
        x0=((a0+2)>>8)!=(t_0>>8); x1=((a1+2)>>8)!=(t_1>>8)
        if x0==x1: continue
        # taken a loop, from by0-profile cycles: cyc = 2 e + taken (1 + x)   [the windows' profile is of e17b: its own layout; use e as an upper bound when unknown]
        def taken(e):
            cyc=e[1]/8.0/ (2 if a0<0x8000 else 1); return max(0.0,min(e[0],(cyc-2*e[0])))
        tr,tw=taken(er),taken(ew)
        d=(sp1 if x1 else 0)-(sp0 if x0 else 0)
        rows.append((d*tw,d*tr,'branch %s %04X->%04X %s (taken<=%.2f/%.2f)'%(k[0]+'+%d'%k[1],a0,a1,'now crosses' if x1 else 'no longer crosses',tr,tw)))
    elif op in ABX and len(b0)==3:
        o0=b0[1]|b0[2]<<8; o1=b1[1]|b1[2]<<8
        i=bisect.bisect_right(addr0,o0)-1
        if i<0: continue
        base0,nm=names0[i]; end0=addr0[i+1] if i+1<len(addr0) else base0+1
        ln=min(end0-o0,256)                       # bytes the index can reach (to the table's end)
        if nm in ('object_handler_lo','object_handler_hi','object_gravity_flags','object_sprite_lookup','object_palette_lookup') and o0==base0: ln=0x65     # (types 0..&64; strays are rare)
        x0=(o0&255)+ln-1>255; x1=(o1&255)+ln-1>255
        if not x0 and not x1: continue
        f0=(256-(o0&255))/ln if x0 else 1.0; f1=(256-(o1&255))/ln if x1 else 1.0     # fraction of the table below the edge
        if abs(f0-f1)<1e-9 and sp0==sp1: continue
        d_r=er[0]*((1-f1)*sp1-(1-f0)*sp0); d_w=ew[0]*((1-f1)*sp1-(1-f0)*sp0)
        rows.append((d_w,d_r,'read %s %s (%s, %d bytes) %04X->%04X e=%.2f/%.2f uncrossed part %.2f->%.2f'%(k[0]+'+%d'%k[1],t1[:22],nm,ln,o0,o1,er[0],ew[0],f0,f1)))
rows.sort(key=lambda r:-abs(r[0]))
for dw,dr,t in rows[:int(os.environ.get('TOP','40'))]: print('%+7.2f %+7.2f  %s'%(dr,dw,t))
print('estimated cycles a loop (uniform index guess for tables): rand %+.1f, worst %+.1f'%(sum(r[1] for r in rows),sum(r[0] for r in rows)))
