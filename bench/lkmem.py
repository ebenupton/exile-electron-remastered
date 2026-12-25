import sys,re
T,O=sys.argv[1:3]; G={m.group(1):int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?",open(T+'/build/min/e/symbols.txt').read())}
print(f"blog 0 {O}/a.bin 6 {G['lk_t']:x} r:300:80"); print(f"blog 1 {O}/b.bin 6 {G['lk_t']:x} r:380:80")
