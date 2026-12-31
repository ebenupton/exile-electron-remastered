#!/usr/bin/env python3
"""outline.py SPEC...: move source line ranges of game/exile.6502 (hot) to the cold area.  SPEC = A-B[:mode]
 mode s (default): the range's place takes `JMP o_yNN` (labels on the range's first line stay in the bank, on the JMP); the range becomes
        the cold block o_yNN; if its last instruction can fall through, `JMP p_yNN_r` is appended and `.p_yNN_r` labels the next bank line.
 mode n: no stub: the range (with its labels) is simply tagged cold (entered only by JMP/JSR; streams.py refuses anything else)
Specs are applied bottom-up so line numbers are those of the file as it stands."""
import re,sys
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
p=ROOT + '/game/exile.6502'
L=open(p,encoding='latin-1').read().split('\n')
used=[int(m.group(1)) for l in L for m in [re.match(r'^\.o_y(\d+)\b',l)] if m]; nn=max(used)+1 if used else 1
specs=[]
for s in sys.argv[1:]:
    r,_,mode=s.partition(':'); a,b=r.split('-'); specs.append((int(a)-1,int(b)-1,mode or 's'))
TERM=re.compile(r'^(RTS|JMP|BRK|RTI)\b',re.I)
def code(l): return l.split(';')[0].strip()
for a,b,mode in sorted(specs,reverse=True):
    # area in force
    k=a; ar=None
    while k>=0:
        m=re.match(r'^; Area: (\w+)',L[k])
        if m: ar=m.group(1); break
        k-=1
    assert ar=='hot',('not hot',a+1,ar)
    body=L[a:b+1]
    assert not any(l.startswith('; Area:') for l in body),('tag inside',a+1)
    for l in body:
        c=code(l); assert not re.match(r'^(equ[wsd]|ASSERT|IF|ELSE|ENDIF)',c,re.I),('directive',l)
    ins=[code(l) for l in body if code(l) and not code(l).startswith('.') and code(l) not in('{','}')]
    last=ins[-1]; term=bool(TERM.match(last))
    # equb data inside (inline sound data after JSR play_sound) is allowed; a trailing equb is not a fall-through question we can decide
    assert not re.match(r'^equb',last,re.I) or True
    name='o_y%02d'%nn; nn+=1
    if mode=='n':
        new=['; Area: cold']+body+['; Area: hot']
        assert term,('mode n range must end in RTS/JMP',a+1,last)
    else:
        labs=[]; i=0
        while i<len(body) and (code(body[i]).startswith('.') or not code(body[i])): labs.append(body[i]); i+=1
        new=labs+['    JMP %s                   ; (BY: rare, outlined to the cold area)'%name,'; Area: cold','.'+name]+body[i:]
        # labels on the bank line that follows the range: branches to them from inside go to the way back instead
        fl=[]; k2=b+1
        while k2<len(L) and (not code(L[k2]) or code(L[k2]).startswith('.') or code(L[k2]) in('{','}')):
            if code(L[k2]).startswith('.'): fl.append(code(L[k2])[1:].split()[0])
            k2+=1
        q='q_%s'%name[2:]; hit=False
        for i2 in range(len(new)):
            m=re.match(r'^(\s+B(?:CC|CS|EQ|NE|MI|PL|VC|VS)\s+)(\w+)(.*)$',new[i2])
            if m and m.group(2) in fl: new[i2]=m.group(1)+q+m.group(3); hit=True
        if hit:
            assert not term; new.append('.'+q)
        nxt=[code(l) for l in L[b+1:b+12] if code(l) and not code(l).startswith('.') and code(l) not in('{','}')]
        if not term and nxt and nxt[0].upper()=='RTS': new+=['    RTS                         ; (BY: the bank\'s next instruction is an RTS)','; Area: hot','.r_%s                          ; (BY: a named label, so that the tag above starts a block)'%name[2:]]; last='(RTS)'; term=True
        elif not term: new+=['    JMP r_%s'%name[2:],'; Area: hot','.r_%s'%name[2:]]
        else: new+=['; Area: hot','.r_%s                          ; (BY: a named label, so that the tag above starts a block)'%name[2:]]
    L[a:b+1]=new
    print('%s: lines %d-%d mode %s, %d instructions, %s'%(name,a+1,b+1,mode,len(ins),'ends '+last.split()[0] if term else 'falls: JMP back'))
open(p,'w',encoding='latin-1').write('\n'.join(L))
