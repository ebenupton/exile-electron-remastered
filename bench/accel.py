import sys,re,random; sys.path.insert(0,'hot'); import bus6502 as B
def L(n):
    T=f'build/stage/bench/tree-{n}/build/min/e/'; S={a:int(b) for a,b in re.findall(r"'(\w+)':(\d+)L?",open(T+'symbols.txt').read())}; m=bytearray(65536); lo=open(T+'LOW.bin','rb').read(); m[S['low_start']:S['low_start']+len(lo)]=lo; g=open(T+'GAME.rom','rb').read(); m[0x8000:0xC000]=g[:0x4000]; return S,m
Z=lambda n:int(re.search(rf'^{n}\s*=\s*&(\w+)',open('game/exile.6502',encoding='latin-1').read(),re.M)[1],16)
ac,ve,l10=Z('acceleration_x'),Z('this_object_vel_x'),Z('loop_counter_every_10'); A=L('fin13'); C=L('fin31'); bad=n=0
def run(S,m,x,y,vx,vy,t):
    m[ac],m[ac+2],m[ve],m[ve+2],m[l10]=x,y,vx,vy,t; c=B.C(m); c.s=0xF0; m[0x1F1],m[0x1F2]=0xFF,0x0F; c.pc=S['accelerate_object']; c.x=5; c.y=7
    for _ in range(3000):
        if c.pc==0x1000: return m[ve],m[ve+2],m[ac],m[ac+2]
        c.step()
    return 'no end'
V=[0,1,2,7,0x10,0x3E,0x3F,0x40,0x41,0x7E,0x7F,0x80,0x81,0x88,0xBF,0xC0,0xC1,0xF0,0xFE,0xFF]; R=random.Random(1); cases=[(a,b,v,w,t) for a in V for v in V for b,w in ((R.choice(V),R.choice(V)),) for t in (0,255)]+[(a,3,v,9,t) for a in range(0,256,5) for v in range(0,256,3) for t in (0,255)]+[(3,a,9,v,t) for a in range(0,256,5) for v in range(0,256,3) for t in (0,255)]
for q in cases:
    a,b=run(*A,*q),run(*C,*q); n+=1
    if a!=b: bad+=1; bad<5 and print(q,a,b)
print('accelerate_object, fin13 against fin31:',n,'cases,',bad,'differ')
