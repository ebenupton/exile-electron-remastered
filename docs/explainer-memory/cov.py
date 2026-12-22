import re
def listing(path, lo=0, hi=10**9):
    """-> (cover:set of addresses emitted, labels: list of (addr,name,line)) for listing lines lo..hi"""
    cov=set(); labs=[]; pend=[]
    for i,l in enumerate(open(path,encoding='latin-1')):
        if i<lo or i>=hi: continue
        m=re.match(r'^\.(\w+)\s*$',l)
        if m: pend.append(m.group(1)); continue
        m=re.match(r'^\s{5}([0-9A-F]{4})\s{3}((?:[0-9A-F]{2} )*[0-9A-F]{2})',l)
        if m:
            a=int(m.group(1),16); n=len(m.group(2).split())
            for k in range(n): cov.add(a+k)
            for p in pend: labs.append((a,p,i))
            pend=[]
    return cov,labs
def runs(s, lo, hi):
    out=[];a=lo
    while a<hi:
        if a not in s:
            b=a
            while b<hi and b not in s: b+=1
            out.append((a,b-1)); a=b
        else: a+=1
    return out
