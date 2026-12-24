"""bus-exact NMOS 6502 for the Electron: an access under &8000 waits for the 1 MHz edge (2 cycles, 3 out of phase: elkgame/emu Video.cpp run_until_io_slot);
&8000-&BFFF 1 cycle; &FExx as main memory.  Dummy accesses are made as the chip makes them."""
M={}
def d(s):
    for w in s.split('\n'):
        w=w.split()
        if w:
            for x in w[1:]:
                o,m=x.split(':'); M[int(o,16)]=(w[0],m)
d("""LDA A9:im A5:zp B5:zx AD:ab BD:ax B9:ay A1:ix B1:iy
LDX A2:im A6:zp B6:zy AE:ab BE:ay
LDY A0:im A4:zp B4:zx AC:ab BC:ax
STA 85:zp 95:zx 8D:ab 9D:ax 99:ay 81:ix 91:iy
STX 86:zp 96:zy 8E:ab
STY 84:zp 94:zx 8C:ab
ADC 69:im 65:zp 75:zx 6D:ab 7D:ax 79:ay 61:ix 71:iy
SBC E9:im E5:zp F5:zx ED:ab FD:ax F9:ay E1:ix F1:iy
AND 29:im 25:zp 35:zx 2D:ab 3D:ax 39:ay 21:ix 31:iy
ORA 09:im 05:zp 15:zx 0D:ab 1D:ax 19:ay 01:ix 11:iy
EOR 49:im 45:zp 55:zx 4D:ab 5D:ax 59:ay 41:ix 51:iy
CMP C9:im C5:zp D5:zx CD:ab DD:ax D9:ay C1:ix D1:iy
CPX E0:im E4:zp EC:ab
CPY C0:im C4:zp CC:ab
BIT 24:zp 2C:ab
ASL 0A:ac 06:zp 16:zx 0E:ab 1E:ax
LSR 4A:ac 46:zp 56:zx 4E:ab 5E:ax
ROL 2A:ac 26:zp 36:zx 2E:ab 3E:ax
ROR 6A:ac 66:zp 76:zx 6E:ab 7E:ax
INC E6:zp F6:zx EE:ab FE:ax
DEC C6:zp D6:zx CE:ab DE:ax
BPL 10:re
BMI 30:re
BVC 50:re
BVS 70:re
BCC 90:re
BCS B0:re
BNE D0:re
BEQ F0:re
JMP 4C:ab 6C:in
JSR 20:ab
RTS 60:no
RTI 40:no
PHA 48:no
PHP 08:no
PLA 68:no
PLP 28:no
CLC 18:no
SEC 38:no
CLI 58:no
SEI 78:no
CLV B8:no
CLD D8:no
NOP EA:no
TAX AA:no
TXA 8A:no
TAY A8:no
TYA 98:no
TSX BA:no
TXS 9A:no
INX E8:no
INY C8:no
DEX CA:no
DEY 88:no""")
RMW={'ASL','LSR','ROL','ROR','INC','DEC'}; STO={'STA','STX','STY'}
class C:
    def __init__(s,m): s.m=m; s.a=s.x=s.y=0; s.s=0xF0; s.n=s.z=s.c=s.v=0; s.t=0; s.pc=0; s.wlog=None; s.cross=[]
    def bus(s,a):
        if a<0x8000 or a>=0xFC00: s.t+=2 if (s.t&1)==0 else 3; 
        else: s.t+=1
    # phase: t even = just after a main-memory access's end (in phase)... an access from even t costs 2
    def r(s,a): s.bus(a); return s.m[a]
    def w(s,a,v):
        s.bus(a); s.m[a]=v&255
        if s.wlog is not None: s.wlog.append((a,s.t))
    def nz(s,v): s.n=v>>7&1; s.z=int(v==0); return v
    def step(s):
        p=s.pc; o=s.r(p); mn,md=M[o]; 
        if md in('no','ac'):
            s.bus(p+1)
            if mn=='PHA': s.w(0x100+s.s,s.a); s.s=(s.s-1)&255
            elif mn=='PHP': s.w(0x100+s.s,s.n<<7|s.v<<6|0x30|s.z<<1|s.c); s.s=(s.s-1)&255
            elif mn in('PLA','PLP'):
                s.bus(0x100+s.s); s.s=(s.s+1)&255; v=s.r(0x100+s.s)
                if mn=='PLA': s.a=s.nz(v)
                else: s.n=v>>7;s.v=v>>6&1;s.z=v>>1&1;s.c=v&1
            elif mn=='RTS':
                s.bus(0x100+s.s); s.s=(s.s+1)&255; l=s.r(0x100+s.s); s.s=(s.s+1)&255; h=s.r(0x100+s.s); q=(h<<8|l); s.bus(q); s.pc=q+1&0xFFFF; return
            elif md=='ac': s.a=s.rmw(mn,s.a)
            else:
                if mn=='CLC': s.c=0
                elif mn=='SEC': s.c=1
                elif mn in('CLI','SEI','NOP','CLD'): pass
                elif mn=='CLV': s.v=0
                elif mn=='TAX': s.x=s.nz(s.a)
                elif mn=='TXA': s.a=s.nz(s.x)
                elif mn=='TAY': s.y=s.nz(s.a)
                elif mn=='TYA': s.a=s.nz(s.y)
                elif mn=='TSX': s.x=s.nz(s.s)
                elif mn=='TXS': s.s=s.x
                elif mn=='INX': s.x=s.nz(s.x+1&255)
                elif mn=='INY': s.y=s.nz(s.y+1&255)
                elif mn=='DEX': s.x=s.nz(s.x-1&255)
                elif mn=='DEY': s.y=s.nz(s.y-1&255)
                else: raise Exception(mn)
            s.pc=p+1; return
        if md=='re':
            v=s.r(p+1); q=p+2; t={'BPL':not s.n,'BMI':s.n,'BVC':not s.v,'BVS':s.v,'BCC':not s.c,'BCS':s.c,'BNE':not s.z,'BEQ':s.z}[mn]
            if t:
                s.bus(q); e=q+(v-256 if v>127 else v)
                if e>>8!=q>>8: s.bus(e&255|q&0xFF00); s.cross.append(p)
                q=e
            s.pc=q; return
        if md=='im': s.al(mn,s.r(p+1)); s.pc=p+2; return
        if mn=='JSR':
            l=s.r(p+1); s.bus(0x100+s.s); q=p+2; s.w(0x100+s.s,q>>8); s.s=(s.s-1)&255; s.w(0x100+s.s,q&255); s.s=(s.s-1)&255; s.pc=l|s.r(p+2)<<8; return
        if md=='in':
            a=s.r(p+1)|s.r(p+2)<<8; s.pc=s.r(a)|s.r((a&0xFF00)|(a+1&255))<<8; return
        n=2
        if md in('zp','zx','zy'):
            a=s.r(p+1)
            if md!='zp': s.bus(a); a=(a+(s.x if md=='zx' else s.y))&255
        elif md=='ab':
            a=s.r(p+1); a|=s.r(p+2)<<8; n=3
            if mn=='JMP': s.pc=a; return
        elif md in('ax','ay'):
            a=s.r(p+1); a|=s.r(p+2)<<8; n=3; b=a+(s.x if md=='ax' else s.y); w=(a&0xFF00)|(b&255)
            if (b>>8)!=(a>>8): s.cross.append(p)
            if w!=b or mn in STO or mn in RMW: s.bus(w)
            a=b&0xFFFF
        elif md=='iy':
            z=s.r(p+1); a=s.r(z); a|=s.r(z+1&255)<<8; b=a+s.y; w=(a&0xFF00)|(b&255)
            if w!=b or mn in STO: s.bus(w)
            a=b&0xFFFF
        else: raise Exception(md)
        s.pc=p+n
        if mn in STO: s.w(a,{'STA':s.a,'STX':s.x,'STY':s.y}[mn])
        elif mn in RMW: v=s.r(a); s.bus(a); s.w(a,s.rmw(mn,v))
        else: s.al(mn,s.r(a))
    def rmw(s,mn,v):
        if mn=='ASL': s.c=v>>7; v=v<<1&255
        elif mn=='LSR': s.c=v&1; v>>=1
        elif mn=='ROL': c=s.c; s.c=v>>7; v=v<<1&255|c
        elif mn=='ROR': c=s.c; s.c=v&1; v=v>>1|c<<7
        elif mn=='INC': v=v+1&255
        else: v=v-1&255
        return s.nz(v)
    def al(s,mn,v):
        if mn=='LDA': s.a=s.nz(v)
        elif mn=='LDX': s.x=s.nz(v)
        elif mn=='LDY': s.y=s.nz(v)
        elif mn=='EOR': s.a=s.nz(s.a^v)
        elif mn=='AND': s.a=s.nz(s.a&v)
        elif mn=='ORA': s.a=s.nz(s.a|v)
        elif mn in('ADC','SBC'):
            if mn=='SBC': v^=255
            q=s.a+v+s.c; s.v=int(bool(~(s.a^v)&(s.a^q)&128)); s.c=q>>8; s.a=s.nz(q&255)
        elif mn in('CMP','CPX','CPY'):
            q={'CMP':s.a,'CPX':s.x,'CPY':s.y}[mn]-v; s.c=int(q>=0); s.nz(q&255)
        elif mn=='BIT': s.n=v>>7;s.v=v>>6&1;s.z=int(s.a&v==0)
        else: raise Exception(mn)
    def run(s,pc,stop=0xBFF0,mx=10**6):
        s.s=0xF0; s.m[0x1F1]=(stop-1)&255; s.m[0x1F2]=(stop-1)>>8; s.pc=pc; t0=s.t
        k=0
        while s.pc!=stop:
            s.step(); k+=1
            if k>mx: raise Exception('runaway')
        return s.t-t0
