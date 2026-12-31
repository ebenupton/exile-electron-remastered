#!/usr/bin/env python3
"""reach.py: code of the game source (bank and cold) that no root reaches: roots = labels named in data (equb LO/HI...), in the glue files, SMC targets;
edges = fall-through, branches, JMP, JSR"""
import re,sys,glob
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
sys.path.insert(0,ROOT + '/build/stage/an')
import comb
R=ROOT + '/'
S=comb.sy(R+'build/min/e/symbols.txt')
src=open(R+'game/exile.6502',encoding='latin-1').read().split('\n')
labels=set(m.group(1) for l in src for m in [re.match(r'^\.(\w+)',l)] if m)
roots=set()
INS=re.compile(r'^\s*(J(MP|SR)|B(CC|CS|EQ|NE|MI|PL|VC|VS))\s+(\w+)\s*$',re.I)
for l in src:
    c=l.split(';')[0]
    if re.match(r'^\.\w+',c): c=re.sub(r'^\.\w+','',c)
    if not c.strip(): continue
    if INS.match(c): continue                      # control flow: an edge, not a root
    for w in re.findall(r'[A-Za-z_]\w*',c):
        if w in labels: roots.add(w)               # data refs, operand refs (LDA label / STA label+1: SMC or data), ASSERTs
glue=''
for f in glob.glob(R+'min/*.6502')+[R+'common/ipc.6502',R+'build/min/e/banks.6502']:
    if f.endswith('gate/oracle/exile.6502'): continue
    glue+='\n'.join(re.split(r'[\\]',l)[0] for l in open(f,encoding='latin-1').read().split('\n'))
for w in set(re.findall(r'[A-Za-z_]\w*',glue)):
    if w in labels: roots.add(w)
# CFG on the listing (game source's part only: exile-common/low/hot/lowhot includes)
recs=[]; ok=False
for l in open(R+'build/min/e/compile.txt',encoding='latin-1'):
    if l.startswith('Including file'): ok='exile-' in l and 'config' not in l; continue
    if l.startswith('Processed file'): ok=False; continue
    if not ok: continue
    m=re.match(r'^     ([0-9A-F]{4})   ((?:[0-9A-F]{2} )+)\s*(.*)$',l.rstrip('\n')+' ')
    if m: recs.append((int(m.group(1),16),bytes.fromhex(m.group(2).replace(' ','')),m.group(3).strip()))
seen={}; 
for a,b,t in recs: seen[a]=(b,t)          # last pass wins
addrs=sorted(seen); nxt={a:addrs[i+1] if i+1<len(addrs) else None for i,a in enumerate(addrs)}
def iscode(a): return a in seen and re.match(r'^[A-Z]{3}\b',seen[a][1]) is not None
live=set(); work=[S[r] for r in roots if r in S and S[r] in seen]
while work:
    a=work.pop()
    while a is not None and a not in live and a in seen:
        if not iscode(a): break
        live.add(a); b,t=seen[a]; op=b[0]
        if op in (0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0): work.append(a+2+(b[1]-256 if b[1]>127 else b[1]))
        if op==0x20:
            work.append(b[1]|b[2]<<8)
            n=nxt[a]
            while n is not None and not iscode(n): n=nxt[n]      # inline data after the call
            # (only if the data is directly after; else plain next)
            a=n if (nxt[a] is not None and not iscode(nxt[a])) else nxt[a]; continue
        if op==0x4C: work.append(b[1]|b[2]<<8); break
        if op in (0x60,0x40,0x6C,0x00): break
        a=nxt[a]
inv={}
for k,v in S.items(): inv.setdefault(v,[]).append(k)
run=None; tot=0
for a in addrs:
    if iscode(a) and a not in live:
        if run is None: run=[a,0]
        run[1]+=len(seen[a][0])
    else:
        if run: print('%04X %3d %s'%(run[0],run[1],','.join(inv.get(run[0],['?'])[:3]))); tot+=run[1]
        run=None
print('unreached code bytes',tot)
