#!/usr/bin/env python3
"""lksee.py DIR (BLOG=lkblog.py bench/posrun.sh): the fields shown with &7E07 not zero, and the engine's choices of a column step about them (main/page3.6502 lk_t)"""
import sys,os,numpy as np; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from flick import bl
d=sys.argv[1]+'/'; r=bl(d+'lk.bin',18); s=bl(d+'sh.bin',7); T=s[0].astype(np.int64); w=lambda a,i:int(a[i])|int(a[i+1])<<8
n=np.flatnonzero(s[1][:,6]); print('fields shown',len(T),'with &7E07 not zero at the exit',len(n),n[:10],[hex(int(s[1][i,6])) for i in n[:5]],'choices',len(r[0]))
lt=r[0].astype(np.int64)
for i in n[:3]:
    for j in range(i-3,i+2):
        x=s[1][j].astype(int); q=np.flatnonzero((lt>=T[j-1])&(lt<T[j])); print('  exit',j,'x',w(x,0),'y',w(x,2),'PA0',hex(w(x,4)),'7e07',hex(int(x[6])))
        for k in q: a=r[1][k].astype(int); eo=(int(a[10+a[0]-1])|int(a[12+a[0]-1])<<8) if a[0] in (1,2) else 0; print('       choice at',round(float((lt[k]-T[j-1])/319500),2),'move',a[0],'PA0',hex(w(a,1)),'its cell',hex((w(a,1)+eo)&0xffff),'offset kept',hex(a[3]),'576 r',hex(w(a,4)),'x',w(a,6),'y',w(a,8),'to go',a[14:18].tolist())
