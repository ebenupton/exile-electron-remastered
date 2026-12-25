import sys,re,subprocess,os
T,O=sys.argv[1:3]; print(subprocess.run(['python3',os.path.dirname(os.path.abspath(__file__))+'/lkblog.py',T,O],capture_output=True,text=True).stdout.strip())
G={m.group(1):int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?",open(T+'/build/min/e/symbols.txt').read())}
for k,n in enumerate(('lk_t','lk_1','lk_2','lk_n','lk_f')): print(f"blog {k+2} {O}/{n}.bin 6 {G[n]:x} r:3f9:2,r:1c0:40")
