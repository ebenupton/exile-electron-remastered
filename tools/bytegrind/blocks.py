#!/usr/bin/env python3
"""blocks.py [kind]: game-bank blocks (streams.txt) with address and size in the current build"""
import re,sys
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
B=ROOT + '/build/min/e/'
sym={m.group(1):int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?",open(B+'symbols.txt').read())}
rows=[]
for l in open(B+'streams.txt'):
    m=re.match(r'\s*(\d+)\s+(\d+)-\s*(\d+)\s+(\w+)\s+(code|data)\s+(falls)?\s*(.*)$',l)
    if not m: continue
    names=m.group(7).split()
    n=[x for x in names if x in sym]
    if not n: continue
    rows.append((sym[n[0]],n[0],m.group(4),m.group(5),int(m.group(2)),int(m.group(3))))
bank=sorted(r for r in rows if r[0]>=0x8000)
bank.append((sym['gfx_sync'] if 0 else sym['game_end'],'END','','',0,0))
out=[]
for i in range(len(bank)-1):
    a,n,ar,k,l0,l1=bank[i]; out.append((bank[i+1][0]-a,a,n,ar,k,l0,l1))
if __name__=='__main__':
    kind=sys.argv[1] if len(sys.argv)>1 else None
    for sz,a,n,ar,k,l0,l1 in out:
        if kind and k!=kind and ar!=kind: continue
        print(f'{a:04X} {sz:5d} {ar:6s} {k} {n} ({l0}-{l1})')
