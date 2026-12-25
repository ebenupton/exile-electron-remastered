import sys,os,numpy as np; sys.path.insert(0,'bench'); from flick import bl
print('scene build loops | requests taken a loop, particles asked for a loop, made a loop, made of asked | view (square) in the middle')
for l in (2172,85059,22489,74664,54960,72209,8720):
    for n in ('fin24','fin31'):
        d=f'build/stage/bench/rqp-{n}/{l}/'
        if not os.path.exists(d+'g.bin') : continue
        q,g=bl(d+'q.bin',129),bl(d+'g.bin',3)
        if g is None: continue
        mk=sum(len(x[0]) for x in (bl(d+f'm{b}.bin',1) for b in (5,7)) if x is not None); r=q[1] if q is not None else np.zeros((0,129),'u1'); h=r[:,128].astype(int); how=r[np.arange(len(r)),(h+1)].astype(int) if len(r) else np.zeros(1,int); k=len(g[0]); v=g[1].astype(int)
        print(l,n,k,'|',round(len(r)/k,3),round(how.sum()/k,2),round(mk/k,2),round(mk/max(1,how.sum()),2),'|',v[len(v)//2][[0,2]].tolist())
