#!/bin/bash
# sacrifice.sh NAME: what may not be given for speed (round eight), NAME against fin13 (its tree is m4 too): the scroll's lag and judder, the particles scene by scene, the input's latency, lateness, sound
cd /Users/ebenupton/exile/port4; N=$1; B=build/stage/bench
echo "== the scroll (bench/lagset.sh, windows and B2)"; python3 bench/lagcmp.py $B/lag-m4 $B/lag-$N 6 | cut -c1-150; tail -4 build/stage/log/$N.lag | cut -c1-200
echo "== particles (bench/partset.sh, fin13 the mean of its two twins)"; python3 - $N <<'P'
import sys,os; sys.path.insert(0,'bench'); from flick import bl
B='build/stage/bench/part-'; N=sys.argv[1]
def f(n,l,k):
    p,g=bl(f'{B}{n}/{l}/{k}.bin',1),bl(f'{B}{n}/{l}/g.bin',1)
    if p is None or g is None or len(g[0])<5: return None
    return len(p[0])/((int(g[0][-1])-int(g[0][0]))/319500)
for k,w in (('pt','moved'),('pm','made')):
    d=[]
    for l in os.listdir(B+N):
        a,b,c=f('m4',l,k),f('m4j2',l,k),f(N,l,k)
        if a and b and c and a>0.3: d.append((round(100*(2*c/(a+b)-1),1),l,round(a,2),round(c,2)))
    d.sort(); print(f'{w} a field: {len(d)} scenes, mean {sum(x[0] for x in d)/len(d):+.1f}%, below fin13 by over 2%: {sum(x[0]<-2 for x in d)}; the least {d[:5]}')
P
echo "== latency"; python3 bench/latency.py fin13 $N | cut -c1-230
echo "== lateness"; grep "^[wb][24]*: lateness" build/stage/gate/$N/late.out | cut -c1-150; tail -1 build/stage/gate/$N/late.out
echo "== sound (gate/snd.sh)"; grep -v "^time" build/stage/log/$N.snd | tail -2 | cut -c1-160
