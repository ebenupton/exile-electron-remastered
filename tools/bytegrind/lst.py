#!/usr/bin/env python3
"""lst.py: listing of the current build with whole-recording executions (tnp-by0/prof.bin, by symbol+offset of the by0 tree)
 lst.py dis START END      disassembly with executions a loop (whole recording)
 lst.py blocks [maxexec]   bank blocks (label runs between streams blocks) with size and max executions a loop
 lst.py zero               runs of never-executed code in the bank (bytes, first label)"""
import re,sys,numpy as np,bisect
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
R=ROOT + '/'
B=R+'build/min/e/'; B0=R+'build/stage/bench/tree-by0/build/min/e/'
NL=115570.0
def sy(p): return {m.group(1):int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?",open(p).read())}
def listing(p):
    out=[]; lab=[]; ok=True; st=[]
    for l in open(p,encoding='latin-1'):
        if l.startswith('Including file'): st.append(l.split()[-1]); ok=not any(x in st[-1] for x in ('uiaux','super','boot','loader','ui.6502')); continue
        if l.startswith('Processed file'):
            if st: st.pop()
            ok=not (st and any(x in st[-1] for x in ('uiaux','super','boot','loader','ui.6502'))); continue
        if not ok: continue
        m=re.match(r'^\.(\w+)\s*$',l)
        if m: lab.append(m.group(1)); continue
        m=re.match(r'^     ([0-9A-F]{4})   ((?:[0-9A-F]{2} )+)\s*(.*)$',l)
        if m:
            a=int(m.group(1),16); b=bytes.fromhex(m.group(2).replace(' ','')); t=m.group(3).strip()
            out.append([a,len(b),t,lab,b]); lab=[]
    return out
import os
PR=os.environ.get('PROF','tn')
if PR=='tn':
    P=np.fromfile(R+'build/stage/bench/tnp-by0/prof.bin','<u8').reshape(-1,2)
else:
    OB=ROOT + '/build/stage/bench/'
    P=np.load(OB+'prof-e17b/sum-%s.npy'%PR); NL=float(np.load(OB+'prof-e17b/meta-%s.npy'%PR)[0]); B0=OB+'tree-e17b/build/min/e/'
L0=listing(B0+'compile.txt')
# key: (label, index after label) for by0; maps to exec
def keyed(L):
    k=[]; cur=('',0)
    for a,n,t,lab,b in L:
        if lab: cur=(lab[-1],0)
        else: cur=(cur[0],cur[1]+1)
        k.append(cur)
    return k
K0=keyed(L0); EX={}
for (a,n,t,lab,b),k in zip(L0,K0):
    if a>=0x8000: e=P[(4<<16)|a]
    else: e=P[a:(16<<16):65536].sum(axis=0)
    if k not in EX: EX[k]=(e[1]/NL,e[0]/NL,t)
L=listing(B+'compile.txt'); K=keyed(L)
def ex(i):
    return EX.get(K[i],(None,None,None))
if __name__=='__main__':
    S=sy(B+'symbols.txt'); c=sys.argv[1]
    if c=='dis':
        a0=S.get(sys.argv[2]) if sys.argv[2] in S else int(sys.argv[2],16)
        a1=S.get(sys.argv[3]) if sys.argv[3] in S else (a0+int(sys.argv[3]) if sys.argv[3].isdigit() else int(sys.argv[3],16))
        seen=set()
        for i,(a,n,t,lab,b) in enumerate(L):
            if a0<=a<a1 and a not in seen:
                seen.add(a)
                for x in lab: print('.'+x)
                e=ex(i); print('  %04X %-28s %s'%(a,t[:28],'       ?' if e[0] is None else '%10.4f'%e[0]))
    elif c=='zero':
        th=float(sys.argv[2]) if len(sys.argv)>2 else 0.0
        run=None; tot=0; seen=set()
        for i,(a,n,t,lab,b) in enumerate(L):
            if a<0x8000 or a in seen: continue
            seen.add(a)
            e=ex(i)[0]; isdata=t.startswith('EQU') or not re.match(r'^[A-Z]{3}\b',t)
            z=(e is not None and e<=th and not isdata)
            if z:
                if run is None: run=[a,0,lab[-1] if lab else '(+%04X)'%a,e]
                run[1]+=n; run[3]=max(run[3],e)
                if lab and run[2].startswith('(+'): run[2]=lab[-1]+' '+run[2]
            else:
                if run and run[1]>=int(sys.argv[3]) if len(sys.argv)>3 else run: print('%04X %4d %-40s %.5f'%tuple(run)); tot+=run[1]
                run=None
        print('total',tot)
