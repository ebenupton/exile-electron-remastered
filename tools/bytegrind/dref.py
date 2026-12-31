#!/usr/bin/env python3
"""dref.py LO HI: data regions (label to label) in [LO,HI) of the current build, with the instructions whose absolute operand lies in each"""
import re,sys
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
sys.path.insert(0,ROOT + '/build/stage/an')
R=ROOT + '/'
import comb
lo,hi=int(sys.argv[1],16),int(sys.argv[2],16)
ops=[]  # (operand, addr, text)
allL=[]
lab=[]
for l in open(R+'build/min/e/compile.txt',encoding='latin-1'):
    m=re.match(r'^     ([0-9A-F]{4})   ((?:[0-9A-F]{2} )+)\s*(.*)$',l)
    if m:
        a=int(m.group(1),16); b=bytes.fromhex(m.group(2).replace(' ','')); t=m.group(3).strip()
        if len(b)==3 and re.match(r'^[A-Z]{3} ',t) and not t.startswith('EQU'): ops.append((b[1]|b[2]<<8,a,t))
import subprocess
# other banks' listings
for p in ('build/sp/compile.txt','build/pf/compile.txt'):
    try:
        for l in open(R+p,encoding='latin-1'):
            m=re.match(r'^     ([0-9A-F]{4})   ((?:[0-9A-F]{2} )+)\s*(.*)$',l)
            if m:
                a=int(m.group(1),16); b=bytes.fromhex(m.group(2).replace(' ','')); t=m.group(3).strip()
                if len(b)==3 and re.match(r'^[A-Z]{3} ',t) and (b[1]|b[2]<<8)<0x8000: ops.append((b[1]|b[2]<<8,a,p[6:8]+':'+t))
    except FileNotFoundError: pass
regs=[]; seen=set(); DAT={}
for a,n,t,lab,b in comb.L:
    if a not in seen: DAT[a]=(t=='')
    if lo<=a<hi and lab and a not in seen: regs.append((a,lab))
    seen.add(a)
regs.append((hi,['END']))
for i in range(len(regs)-1):
    a,lab=regs[i]; e=regs[i+1][0]
    r=sorted(set((o,x,t) for o,x,t in ops if a<=o<e))
    if len(sys.argv)>3 and (r or not DAT[a]): continue
    print('%04X %4d %-44s refs %d: %s'%(a,e-a,','.join(lab)[:44],len(r),' | '.join('%04X %s'%(x,t) for o,x,t in r[:4])))
