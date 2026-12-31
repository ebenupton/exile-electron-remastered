#!/usr/bin/env python3
"""deldata.py LABEL...: remove each label's data (the label line and the equb/comment/blank lines after it up to the next label, Area tag or code) from game/exile.6502"""
import re,sys
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
p=ROOT + '/game/exile.6502'
L=open(p,encoding='latin-1').read().split('\n')
for lab in sys.argv[1:]:
    keep=None
    if ':' in lab: lab,keep=lab.split(':'); keep=int(keep)   # LABEL:N keeps the label and its first N bytes?? (not used)
    i=[k for k,l in enumerate(L) if re.match(r'^\.%s\b'%re.escape(lab),l)]
    assert len(i)==1,(lab,i); i=i[0]; j=i+1; n=0
    while j<len(L) and re.match(r'^\s*(equb\b.*|EQUB\b.*|;.*|)$',L[j]) and not L[j].startswith('; Area:'):
        m=re.match(r'^\s*equb\s+([^;]*)',L[j],re.I)
        if m: n+=len([x for x in m.group(1).split(',') if x.strip()])
        j+=1
    # leave trailing blank/comment lines that precede the next label? simple: remove all
    print(lab,'lines',i+1,'-',j,'bytes',n)
    del L[i:j]
open(p,'w',encoding='latin-1').write('\n'.join(L))
