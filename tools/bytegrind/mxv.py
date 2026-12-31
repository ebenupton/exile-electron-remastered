import sys,re,os,numpy as np
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
sys.path.insert(0,ROOT + '/build/stage/an')
import comb
BS=comb.R+'build/stage/bench/'
for t in sys.argv[1:]:
    tot=np.load(BS+'lc-%s/sum.npy'%t)
    L=comb.listing(BS+'tree-%s/build/min/e/compile.txt'%t); K=comb.keyed(L); seen=set(); out=[]
    for (a,n,tx,lab,b),k in zip(L,K):
        if k[0]=='mx_sync' and k not in seen and k[1] in (6,7):
            seen.add(k); e=tot[a:(16<<16):65536].sum(axis=0); out.append('%s e=%.0f'%(tx[:14],e[1]))
    print(t,' | '.join(out))
