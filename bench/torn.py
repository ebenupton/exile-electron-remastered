import sys,numpy as np,collections
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))   # the repository
R=ROOT; sys.path.insert(0,R+'/hot/sprites'); sys.path.insert(0,R+'/hot'); import spdata as D
A=np.load(sys.argv[1])['R']; ops=collections.defaultdict(list)
for r in A: ops[(r[0],r[18])].append(r)
T=[v for v in ops.values() if v[0][13]]
def sz(s): return (D.tab('sprite_width_lookup',s)>>4)+1,(D.tab('sprite_height_lookup',s)>>3)+1
g=collections.Counter(); tot=collections.Counter(); runs=collections.defaultdict(set); clean=collections.defaultdict(list)
for v in ops.values():
    k=tuple(sorted({(int(r[5]),'hot' if r[9] else 'sheet') for r in v})); tot[k]+=1
    if v[0][13]: g[k]+=1; runs[k].add(int(v[0][0]))
    else: clean[k].append((sum(int(r[10])*int(r[11]) for r in v),v[0][12],len(v)))
print(len(T),'torn')
c=0
for k,n in g.most_common(16):
    c+=n; s=k[0][0]; w,h=sz(s); cl=clean[k]; two=[x[1] for x in cl if x[2]==2]
    print(' + '.join(f'{a:02x} {b}' for a,b in k),f'{w}x{h}px both-alignment bytes {((w+1)//2+(w+2)//2)*h}  torn {n}/{tot[k]} cum {c}  scenes {len(runs[k])}  untorn 2-image op cycles med', int(np.median(two)) if two else '-', 'p90', int(np.percentile(two,90)) if two else '-')
pals=collections.defaultdict(set); dr=collections.Counter()
for r in A:
    if r[5] in (0x17,0x39,0x5d,0x4b,0x70): pals[int(r[5])].add((int(r[6]),int(r[7])))
for s in pals: print(f'{s:02x} palettes/ways', len(pals[s]))
