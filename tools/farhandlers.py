#!/usr/bin/env python3
"""farhandlers.py SRC NAME... : make object handlers far (the kern area: the kernel bank on the
Electron, the cold bank on the BBC Micro), reached through dispatch_cold (src/glue-common.6502).
Retags each handler's block (tools/retag.py's way: needs build/xrefs0.json of SRC as it is),
then: object_handler_table's entry becomes the handler's index in far_handler_lo/hi, its
object_handler_hi entry $80 (the dispatch's BMI), its object_handler_table_h entry keeps only
its flag bits (the address part is used by background handlers alone, which never go far)."""
import re, sys, subprocess
src, names = sys.argv[1], sys.argv[2:]
subprocess.run([sys.executable, 'tools/retag.py', src] + [f'{n}=kern' for n in names], check=True)
L = open(src).read().split('\n')
start = next(i for i, l in enumerate(L) if l.startswith('.object_handler_table'))
far = []
k0 = next(i for i, l in enumerate(L) if l.startswith('.far_handler_lo'))
k1 = next(i for i, l in enumerate(L) if l.startswith('.process_objects'))
far = [re.search(r'LO\((\w+)\)', l).group(1) for l in L[k0 + 1:k1] if 'LO(' in l]
def idx(n):
    if n not in far: far.append(n)
    return far.index(n)
sec = None
for i, l in enumerate(L):
    if l.startswith('.object_handler_table_h'): sec = 'h'; continue
    if l.startswith('.object_handler_table'): sec = 'lo'; continue
    if l.startswith('.object_handler_hi'): sec = 'hi'; continue
    if l.startswith('.') and sec: sec = None
    if not sec: continue
    for n in names:
        if sec == 'lo' and re.search(rf'LO\({n}-handlers_start\)', l):
            L[i] = f'    equb {idx(n)}  ; far: {n} (far_handler_lo/hi index)'
        elif sec == 'hi' and re.search(rf'HI\({n}-handlers_start\)', l):
            L[i] = f'    equb $80  ; far: {n}'
        elif sec == 'h' and re.search(rf'HI\({n}-handlers_start\)', l):
            L[i] = re.sub(rf'HI\({n}-handlers_start\)', '0', l).replace('; port: direct', '; far: ' + n)
k0 = next(i for i, l in enumerate(L) if l.startswith('.far_handler_lo'))
k1 = next(i for i, l in enumerate(L) if l.startswith('.process_objects'))
old = [re.search(r'LO\((\w+)\)', l).group(1) for l in L[k0 + 1:k1] if 'LO(' in l]
far = old + [n for n in far if n not in old]
L[k0:k1] = ['.far_handler_lo'] + [f'    equb LO({n})  ; port: direct' for n in far] + \
           ['.far_handler_hi'] + [f'    equb HI({n})  ; port: direct' for n in far]
open(src, 'w').write('\n'.join(L))
print(f'{len(far)} far handlers')
