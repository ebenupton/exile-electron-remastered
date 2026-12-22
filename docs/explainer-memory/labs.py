import re,sys
def labels(path):
    pend=[];seen={}
    for l in open(path,encoding='latin-1'):
        m=re.match(r'^\.(\w+)\s*$',l)
        if m: pend.append(m.group(1)); continue
        m=re.match(r'^\s{5}([0-9A-F]{4})\s',l)
        if m and pend:
            a=int(m.group(1),16)
            for p in pend: seen[p]=a
            pend=[]
    return seen
if __name__=='__main__':
    L=labels(sys.argv[1]); lo=int(sys.argv[2],16); hi=int(sys.argv[3],16)
    s=''
    for p,a in sorted(L.items(),key=lambda x:(x[1],x[0])):
        if lo<=a<hi: s+=f"{a:04X}:{p} "
    print(s)
