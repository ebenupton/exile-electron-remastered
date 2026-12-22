#!/usr/bin/env python3
"""audit01.py [TAG]: every instruction in the listing TAG-compile.txt (default 01: the game bank and main memory assembled from 01-new.6502) that can write
one of the five zero-page bytes or a row of the five stack tables, each with the mark that covers it (found by walking the listing forward in a straight line)."""
import sys,re
tag=sys.argv[1] if len(sys.argv)>1 else '01'
sym={m.group(1):int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?",open(tag+'-symbols.txt').read())}
ZP={0x41:'this_object_type',0x3D:'this_object_data_pointer',0x14:'this_object_tx',0x16:'this_object_ty',0x75:'this_object_sprite'}
SRC=open('01-new.6502',encoding='latin-1').read()
for a,n in ZP.items(): assert re.search(r'^%s=&%02X\s*(;.*)?$'%(n,a),SRC,re.M),n     # (the source's own equates)
TB={sym['object_stack_'+f]:f for f in ('sprite','type','data_pointer','tx','ty')}
WR={'STA','STX','STY','INC','DEC','ASL','LSR','ROL','ROR'}
L=[]; lab=None; seen=set()
for l in open(tag+'-compile.txt',encoding='latin-1'):
    m=re.match(r'^\.(\w+)',l)
    if m: lab=m.group(1); continue
    m=re.match(r'^\s+([0-9A-F]{4})\s+((?:[0-9A-F]{2} )+)\s+([A-Z]{3})\s*(.*)$',l)
    if m:
        pc=int(m.group(1),16)
        if pc in seen: continue
        seen.add(pc); L.append((pc,lab,m.group(3),m.group(4).strip()))
J=sym['p_wb_j']+1; MK={sym[k]:k for k in sym if k.startswith('p_wb_mark') or k=='p_wb_mk'}; STUB={sym[k]:k for k in sym if k.startswith('p_wbs_') or k.startswith('p_wbd_')}
inv={}
for k,v in sym.items(): inv.setdefault(v,k)
def cover(i):
    """walk forward from instruction i: the first mark met in straight-line code"""
    for j in range(i,min(i+14,len(L))):
        pc,lab,op,arg=L[j]
        m=re.match(r'^&([0-9A-F]{4})$',arg)
        t=int(m.group(1),16) if m else None
        if op in('STA','STY','STX') and t==J: return 'in-line mark at &%04X (%s p_wb_j+1)'%(pc,op)
        if op in('JSR','JMP') and t in MK: return '%s %s at &%04X'%(op,MK[t],pc)
        if j>i and (op in('RTS','JMP','RTI') or op.startswith('B') and op not in('BIT',) and False): return None
        if j>i and op in('RTS','JMP'): return None
    return None
rows=[]
for i,(pc,lab,op,arg) in enumerate(L):
    if op not in WR: continue
    kind=None
    m=re.match(r'^&(?:00)?([0-9A-F]{2})$',arg)
    if m and int(m.group(1),16) in ZP: kind='zp '+ZP[int(m.group(1),16)]
    m=re.match(r'^&([0-9A-F]{2}),([XY])$',arg)
    if m: kind_i=('zpidx',int(m.group(1),16),m.group(2))
    else: kind_i=None
    m=re.match(r'^&([0-9A-F]{4}),([XY])$',arg)
    if m:
        b=int(m.group(1),16)
        for t,f in TB.items():
            if b==t: kind='row object_stack_%s,%s'%(f,m.group(2))
            elif b<t<=b+255 or b<=t+15<=b+255 and b>t: kind=kind or 'near object_stack_%s (base &%04X,%s)'%(f,b,m.group(2))
    if arg.startswith('('): kind='indirect '+arg
    if kind: rows.append((pc,lab,op,arg,kind,cover(i)))
    elif kind_i: rows.append((pc,lab,op,arg,'zp indexed',None))
if __name__=='__main__':
    for pc,lab,op,arg,kind,c in rows:
        where='stub' if any(s<=pc<s+3 for s in STUB) else ''
        print('%04X|%s|%s %s|%s|%s%s'%(pc,lab,op,arg,kind,c or '-',' (in stub %s)'%inv.get(pc,'') if where else ''))
