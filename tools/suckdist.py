# exhaustive model of is_object_close_enough's distance (game/exile.6502: calculate_object_centre_deltas, calculate_angle's swap,
# closeness_loop) for the far-object reject.  D(dy16, dx16) as the routine makes it; Dmin over dx; then the square test.
import numpy as np
def absb(h):          # SEC: BPL: else EOR FF: ADC 0  (8-bit)
    return np.where(h<128,h,((h^255)+1)&255)
def D_of(dy,dx):      # dy, dx: uint16 raw deltas (as stored &7E:&7D, &7C:&7B); returns the A compared at L35CC (0..255)
    dyh=dy>>8; dxh=dx>>8
    a=((absb(dyh)|absb(dxh))<<1)&255
    n=np.zeros_like(a); t=a.copy()
    # do-while: shift, INY, LSR A, BNE
    n+=1; t>>=1
    for _ in range(8):
        m=t!=0; n+=m; t=np.where(m,t>>1,t)
    ylo=(dy>>n)&255; xlo=(dx>>n)&255
    vy=np.where(ylo<128,ylo,((ylo^255)+1)&255); vx=np.where(xlo<128,xlo,((xlo^255)+1)&255)
    v=np.maximum(vx,vy)
    k=n+3; A=np.zeros_like(v); lo=v.copy(); C=np.zeros_like(v)
    for i in range(11):
        act=i<k
        c1=(lo>>7)&1; lo2=(lo<<1)&255
        A2=(A<<1)|c1; c2=(A2>>8)&1; A2&=255
        A2=np.where(c2==1,0xFD,A2)
        A=np.where(act,A2,A); lo=np.where(act,lo2,lo); C=np.where(act,c2,C)
    return (A+1+C)&255, (A+1+C)>>8
dy=np.arange(65536,dtype=np.int64)
Dmin=np.full(65536,999)
import itertools
lows=[0,1,0x3F,0x40,0x7F,0x80,0x81,0xC0,0xFE,0xFF]
for hi in range(256):
    for lo in lows:
        dx=np.full(65536,hi*256+lo,dtype=np.int64)
        d,carry=D_of(dy,dx)
        d=np.where(carry==1,0,d)   # a wrapped sum compares as small: treat as in range (0)
        Dmin=np.minimum(Dmin,d)
np.save('dmin.npy',Dmin)
# the square test: a = |osq - tsq| as the patch makes it: d8=(osq-tsq)&255 with carry; C set (no borrow, osq>=tsq): a=d8; else a=d8^255
# centre delta16 = (osq-tsq)*256 + e - b, e in [-(255+0x7C), 255+0x80], b in {0,1}
res={}
for a in range(256):
    m=999
    for s in (a, -(a+1)):           # osq-tsq as an integer in -255..255 giving this a
        for wrap in (0,):
            base=s*256
            e=np.arange(-(255+0x7C)-1,255+0x80+1)
            v=(base+e)&0xFFFF
            m=min(m,int(Dmin[v].min()))
    res[a]=m
print('a: min distance over everything, for the square difference a')
print(' '.join('%d:%d'%(a,res[a]) for a in range(0,256)))
