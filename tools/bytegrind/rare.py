#!/usr/bin/env python3
"""rare.py [TH=0.03] [MININS=4]: groups of consecutive hot-area instruction lines of game/exile.6502 whose executions a loop are <= TH in all three profiles"""
import re,sys,pickle
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
C=ROOT + '/build/stage/an/'
import os
PRO=[pickle.load(open(C+k,'rb')) for k in ('ex-tn.pkl','ex-rand.pkl','ex-worst.pkl','exx-b4.pkl','exx-b2.pkl') if os.path.exists(C+k)]
L=open(ROOT + '/game/exile.6502',encoding='latin-1').read().split('\n')
th=float(sys.argv[1]) if len(sys.argv)>1 else 0.03; mn=int(sys.argv[2]) if len(sys.argv)>2 else 4
area='hot'; cur=None; idx=0; ok=False; rows=[]   # (line, kind, e)
for k,l in enumerate(L):
    m=re.match(r'^; Area: (\w+)',l)
    if m: area=m.group(1); rows.append((k,'tag',None)); continue
    m=re.match(r'^\.(\w+)',l); code=l.split(';')[0].strip()
    if m: cur=m.group(1); idx=-1; ok=True; rows.append((k,'lab',None)); continue
    if not code or code in('{','}'): rows.append((k,'non',None)); continue
    if re.match(r'^(equ[bwsd]|EQU[BWSD]|ASSERT|IF|ELSE|ENDIF|ELIF|PRINT|ERROR|\w+\s*=)',code): ok=False; rows.append((k,'dat',None)); continue
    if ok:
        idx+=1; e=[p.get((cur,idx)) for p in PRO]
        rows.append((k,'ins' if area=='hot' else 'oth', None if any(x is None for x in e) else max(x[0] for x in e)))
    else: rows.append((k,'ins?' if area=='hot' else 'oth',None))
g=[]; out=[]
def flush():
    global g
    n=sum(1 for r in g if r[1]=='ins')
    if n>=mn: out.append((g[0][0],g[-1][0],n,max(r[2] for r in g if r[1]=='ins')))
    g=[]
for r in rows:
    if r[1]=='ins' and r[2] is not None and r[2]<=th: g.append(r)
    elif r[1] in('lab','non') and g: g.append(r)
    else: flush()
flush()
for a,b,n,e in out:
    while rows[b][1]!='ins': b-=1
    print('%5d-%5d %3d ins maxe %.4f  %s'%(a+1,b+1,n,e,L[a].strip()[:50]))
print(len(out),'groups',sum(o[2] for o in out),'instructions')
