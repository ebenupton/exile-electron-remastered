import sys,re
T,O=sys.argv[1:3]; S={m.group(1):int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?",open(T+'/build/sp/symbols.txt').read())}; h=lambda n:'%x'%n
print(f"blog 0 {O}/i.bin 5 {h(S['rm_2'])} "+','.join(f"5:{h(S[n])}:2" for n in ('R_h','R_hc','R_k','R_n','R_f','R_cpl','R_cph','R_r0','R_cl','R_wl'))+f",5:{h(S['D_b'])}:1,5:{h(S['rm_my'])}:1")
