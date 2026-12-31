import sys,re
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
sys.argv=[sys.argv[0]]
sys.path.insert(0,ROOT + '/build/stage/an')
import os
os.environ.setdefault('PROF','worst')
import lst
L=[];seen=set()
for i,x in enumerate(lst.L):
    if 0x518<=x[0]<0x2500 and x[0] not in seen and re.match(r'^[A-Z]{3}\b',x[2]) and not x[2].startswith('EQU'): seen.add(x[0]); L.append((x,lst.ex(i)[0]))
# identical instruction sequences (by bytes, relative branches compared by target) of >= N bytes
def key(x):
    a,n,t,lab,b=x
    if b[0] in (0x10,0x30,0x50,0x70,0x90,0xB0,0xD0,0xF0): return (b[0],'T',t.split()[-1])
    return bytes(b)
keys=[key(x) for x,e in L]
N=len(L); MIN=int(os.environ.get('MIN','7'))
from collections import defaultdict
idx=defaultdict(list)
W=3
for i in range(N-W): idx[tuple(keys[i:i+W])].append(i)
found=[]; used=set()
for k,v in idx.items():
    if len(v)<2: continue
    for ai in range(len(v)):
        for bi in range(ai+1,len(v)):
            i,j=v[ai],v[bi]
            if (i-1,j-1) in used: used.add((i,j)); continue
            used.add((i,j))
            n=0
            while j+n<N and i+n<j and keys[i+n]==keys[j+n] and L[i+n][0][0]+L[i+n][0][1]==L[i+n+1][0][0]: n+=1
            by=sum(L[i+m][0][1] for m in range(n))
            if by>=MIN: found.append((by,n,i,j))
found.sort(reverse=True)
def lab(i):
    k=i
    while k>=0 and not L[k][0][3]: k-=1
    return L[k][0][3][-1]+'+%d'%(i-k)
for by,n,i,j in found[:int(os.environ.get('TOP','80'))]:
    ei=max((L[i+m][1] or 0) for m in range(n)); ej=max((L[j+m][1] or 0) for m in range(n))
    print('%3d bytes %2d ins  %04X %-28s e=%.3f | %04X %-28s e=%.3f | ends %s'%(by,n,L[i][0][0],lab(i),ei,L[j][0][0],lab(j),ej,L[i+n-1][0][2]))
