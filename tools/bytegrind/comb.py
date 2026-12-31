#!/usr/bin/env python3
"""comb.py: the current build's bank listing with executions a loop from three profiles: whole recording (TN, loopkeys), windows rand, windows worst
 comb.py dis START END|N
 comb.py runs THRESH [MINBYTES]   runs of code whose executions a loop are <= THRESH in all three (bytes, label, max e, cycles a loop worst)"""
import re,sys,os,numpy as np
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
R=ROOT + '/'; OB=ROOT + '/build/stage/bench/'
B=R+'build/min/e/'
def sy(p): return {m.group(1):int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?",open(p).read())}
BAD=('sndk','uiaux','super','boot','loader','ui.6502')
def listing(p):
    out=[]; lab=[]; ok=True; st=[]
    for l in open(p,encoding='latin-1'):
        if l.startswith('Including file'): st.append(l.split()[-1]); ok=not any(x in st[-1] for x in BAD); continue
        if l.startswith('Processed file'):
            if st: st.pop()
            ok=not (st and any(x in st[-1] for x in BAD)); continue
        if not ok: continue
        m=re.match(r'^\.(\w+)\s*$',l)
        if m: lab.append(m.group(1)); continue
        m=re.match(r'^     ([0-9A-F]{4})   ((?:[0-9A-F]{2} )+)\s*(.*)$',l.rstrip('\n')+' ')
        if m:
            a=int(m.group(1),16); b=bytes.fromhex(m.group(2).replace(' ','')); out.append([a,len(b),m.group(3).strip(),lab,b]); lab=[]
    return out
def keyed(L):
    k=[]; cur=('',0)
    for a,n,t,lab,b in L:
        cur=(lab[-1],0) if lab else (cur[0],cur[1]+1)
        k.append(cur)
    return k
def load(P,NL,B0,cache):
    if os.path.exists(cache): import pickle; return pickle.load(open(cache,'rb'))
    L0=listing(B0+'compile.txt'); EX={}
    for (a,n,t,lab,b),k in zip(L0,keyed(L0)):
        e=P[(4<<16)|a] if a>=0x8000 else P[a:(16<<16):65536].sum(axis=0)
        if k not in EX: EX[k]=(e[1]/NL,e[0]/NL)
    import pickle; pickle.dump(EX,open(cache,'wb')); return EX
C=R+'build/stage/an/'
def tn(): return np.fromfile(R+'build/stage/bench/tnp-by0/prof.bin','<u8').reshape(-1,2)
PRO=[]
if not os.path.exists(C+'ex-tn.pkl'): PRO.append(load(tn(),115570.0,R+'build/stage/bench/tree-by0/build/min/e/',C+'ex-tn.pkl'))
else: PRO.append(load(None,0,'',C+'ex-tn.pkl'))
for k in ('rand','worst'):
    c=C+'ex-%s.pkl'%k
    if not os.path.exists(c): PRO.append(load(np.load(OB+'prof-e17b/sum-%s.npy'%k),float(np.load(OB+'prof-e17b/meta-%s.npy'%k)[0]),OB+'tree-e17b/build/min/e/',c))
    else: PRO.append(load(None,0,'',c))
for k in ('b4','b2'):
    c=C+'exx-%s.pkl'%k; d=R+'build/stage/bench/pp-%s/'%k
    if os.path.exists(c): PRO.append(load(None,0,'',c))
    elif os.path.exists(d+'sum.npy'): PRO.append(load(np.load(d+'sum.npy'),float(np.load(d+'meta.npy')[0]),R+'build/stage/bench/tree-by0/build/min/e/',c))
L=listing(B+'compile.txt'); K=keyed(L)
def ex(i): return [p.get(K[i]) for p in PRO]
def isdata(t): return t.startswith('EQU') or not re.match(r'^[A-Z]{3}\b',t)
if __name__=='__main__':
    S=sy(B+'symbols.txt'); c=sys.argv[1]
    if c=='dis':
        a0=S[sys.argv[2]] if sys.argv[2] in S else int(sys.argv[2],16)
        a1=S[sys.argv[3]] if sys.argv[3] in S else (a0+int(sys.argv[3]) if sys.argv[3].isdigit() else int(sys.argv[3],16))
        seen=set()
        for i,(a,n,t,lab,b) in enumerate(L):
            if a0<=a<a1 and a not in seen:
                seen.add(a)
                for x in lab: print('.'+x)
                print('  %04X %-26s %s'%(a,t[:26],' '.join('      ?' if e is None else '%8.4f'%e[0] for e in ex(i))))
    elif c=='runs':
        th=float(sys.argv[2]); mn=int(sys.argv[3]) if len(sys.argv)>3 else 1
        lo=int(sys.argv[4],16) if len(sys.argv)>4 else 0x8000; hi=int(sys.argv[5],16) if len(sys.argv)>5 else 0xC000
        run=None; tot=0; seen=set(); rows=[]
        for i,(a,n,t,lab,b) in enumerate(L):
            if a<lo or a>=hi or a in seen: continue
            seen.add(a); e=ex(i)
            z=(not isdata(t)) and all(x is not None for x in e) and max(x[0] for x in e)<=th
            if z:
                if run is None: run=[a,0,'',0.0,0.0]
                if lab and not run[2]: run[2]=lab[-1]+('+' if run[1] else '')
                run[1]+=n; run[3]=max(run[3],max(x[0] for x in e)); run[4]+=e[2][1]
            else:
                if run and run[1]>=mn: rows.append(run); tot+=run[1]
                run=None
        for r in sorted(rows,key=lambda r:-r[1]): print('%04X %4d %-36s maxe %.5f  cyc/loop worst %.3f'%tuple(r))
        print('total',tot)
