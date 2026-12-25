import sys,re
T,O=sys.argv[1:3]
sy=lambda p:{m.group(1):int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?",open(p).read())}
G=sy(T+'/build/min/e/symbols.txt'); P=sy(T+'/build/pf/symbols.txt'); b=dict((a,int(v,16)) for a,v in re.findall(r'^(\w+) = &(\w+)',open(T+'/build/min/e/banks.6502').read(),re.M))
it=','.join([f"6:{b['TL_JOB']:x}:1",f"6:{b['TL_PA0']:x}:2",f"6:{b['TL_LKO']:x}:1",f"r:{G['lk_a']:x}:2",f"6:{P['pf_x']:x}:2",f"6:{P['pf_y']:x}:2",f"6:{b['TL_EOL']:x}:2",f"6:{b['TL_EOH']:x}:2",f"6:{P['pf_t']:x}:4"])
print(f"blog 0 {O}/lk.bin 6 {G['lk_x']:x} {it}")
AFT=int(re.search(r'^PF_AFT\s*=\s*&(\w+)',open('common/ipc.6502').read(),re.M)[1],16)
print(f"blog 1 {O}/sh.bin 6 {AFT:x} 6:{P['pf_x']:x}:2,6:{P['pf_y']:x}:2,6:{b['TL_PA0']:x}:2,r:7e07:1")
