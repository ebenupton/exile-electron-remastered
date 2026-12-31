import re,sys
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
R=ROOT + '/'
def listing(p):
    out=[]; lab=[]
    for l in open(p,encoding='latin-1'):
        m=re.match(r'^\.(\w+)\s*$',l)
        if m: lab.append(m.group(1)); continue
        m=re.match(r'^     ([0-9A-F]{4})   ((?:[0-9A-F]{2} )+)\s*(.*)$',l)
        if m:
            out.append([int(m.group(1),16),bytes.fromhex(m.group(2).replace(' ','')),m.group(3).strip(),lab]); lab=[]
    return out
L=[x for x in listing(R+'build/min/e/compile.txt') if x[0]>=0x8000]
seen=set(); M=[]
for x in L:
    if x[0] not in seen: seen.add(x[0]); M.append(x)
ZPOK={0x0D,0x0E,0x2C,0x2D,0x2E,0x4D,0x4E,0x6D,0x6E,0x8C,0x8D,0x8E,0xAC,0xAD,0xAE,0xCC,0xCD,0xCE,0xEC,0xED,0xEE,0x1D,0x1E,0x3D,0x3E,0x5D,0x5E,0x7D,0x7E,0x9D,0xBC,0xBD,0xDD,0xDE,0xFD,0xFE,0xBE}
def lab_before(i):
    j=i
    while j>=0 and not M[j][3]: j-=1
    return M[j][3][-1] if j>=0 else '?'
print('== abs with zero-page operand')
for i,(a,b,t,lab) in enumerate(M):
    if len(b)==3 and b[2]==0 and b[0] in ZPOK and re.match(r'^[A-Z]{3} ',t): print('  %04X %s  (%s)'%(a,t,lab_before(i)))
print('== JSR then RTS (unlabelled RTS)')
for i,(a,b,t,lab) in enumerate(M[:-1]):
    if b[0]==0x20 and len(b)==3 and M[i+1][1]==b'\x60': print('  %04X %s ; RTS %s (%s)'%(a,t,'LABELLED '+M[i+1][3][-1] if M[i+1][3] else '',lab_before(i)))
print('== JMP within branch range')
for i,(a,b,t,lab) in enumerate(M):
    if b[0]==0x4C and len(b)==3:
        tg=b[1]|b[2]<<8; d=tg-(a+2)
        if -128<=d<=127: print('  %04X %s d=%d prev: %s | %s (%s)'%(a,t,d,M[i-2][2],M[i-1][2],lab_before(i)))
