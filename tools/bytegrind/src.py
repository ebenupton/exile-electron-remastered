#!/usr/bin/env python3
"""src.py LABEL|LINE [N=40] [BEFORE=0]: game/exile.6502 from LABEL with line numbers and executions a loop (TN whole, rand, worst)"""
import re,sys,os,pickle
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
C=ROOT + '/build/stage/an/'
import os
PRO=[pickle.load(open(C+k,'rb')) for k in ('ex-tn.pkl','ex-rand.pkl','ex-worst.pkl','exx-b4.pkl','exx-b2.pkl') if os.path.exists(C+k)]
L=open(ROOT + '/game/exile.6502',encoding='latin-1').read().split('\n')
a=sys.argv[1]; n=int(sys.argv[2]) if len(sys.argv)>2 else 40; bf=int(sys.argv[3]) if len(sys.argv)>3 else 0
if a.isdigit(): i0=int(a)-1
else: i0=[k for k,l in enumerate(L) if re.match(r'^\.%s\b'%re.escape(a),l)][0]
i0=max(0,i0-bf)
# annotate: need key state from before i0: scan from the previous label
cur=None; idx=0; ok=False
j=i0
while j>0 and not re.match(r'^\.\w+',L[j]): j-=1
for k in range(j,min(len(L),i0+n)):
    l=L[k]; m=re.match(r'^\.(\w+)',l); ann=''
    code=l.split(';')[0].strip()
    if m: cur=m.group(1); idx=-1; ok=True
    elif code and not code.startswith(('{','}')) :
        if re.match(r'^(equ[bwsd]|EQU[BWSD]|ASSERT|IF|ELSE|ENDIF|ELIF|PRINT|ERROR|\w+\s*=)',code): ok=False
        elif ok:
            idx+=1
            e=[p.get((cur,idx)) for p in PRO]
            ann=' '.join('   ?  ' if x is None else '%6.3f'%x[0] for x in e)
    if k>=i0: print('%5d %-20s %s'%(k+1,ann,l[:110]))
