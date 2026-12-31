#!/usr/bin/env python3
"""place.py: an order of the timed code's blocks (hot/part.6502's #BLOCK marks: all but the last, the slots' code and the pads) and a
first address (hot/sp.6502's KP_TB) with which no branch of it crosses a page (hot/tcheck.py).  One assembly gives
every branch's place in its block; the orders and addresses are then tried by sum (the latest first address first:
the space before it is the bank's spare); hot/part.6502 and hot/sp.6502 are rewritten with the first that works.
Run when hot/build.sh's tcheck complains (after hot/costs.6502 or the code changes)."""
import os, re, subprocess, itertools, sys, importlib
here = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(here, '..'); T = f'{R}/build/sp/try'; os.makedirs(T, exist_ok=True)
part = open(f'{here}/part.6502').read(); sp = open(f'{here}/sp.6502').read()
bits = re.split(r'(?m)^\\ #BLOCK (\w+)\n', part); head = bits[0]; blocks = {bits[i]: bits[i + 1] for i in range(1, len(bits), 2)}
LAST = 'slot'; names = [n for n in blocks if n != LAST]; GATE6 = 0xBFCF - int(re.search(r'^GATE6\s*=\s*IPC - (\d+)', open(f'{R}/common/ipc.6502').read(), re.M).group(1))
def text(order): return head + ''.join(f'\\ #BLOCK {n}\n' + blocks[n] for n in list(order) + [LAST])
# the sizes and the branches: the timed code assembled low, over the rest
s = re.sub(r'(?m)^KP_TB   = &\w+', 'KP_TB   = &B000', sp).replace('INCLUDE "hot/part.6502"', 'INCLUDE "build/sp/try/part.6502"').replace('SAVE "build/sp/SP.bin"', 'SAVE "build/sp/try/SP.bin"')
assert 'ASSERT P% <= KP_TB\nCLEAR KP_TB, IPC\n' in s; s = s.replace('ASSERT P% <= KP_TB\nCLEAR KP_TB, IPC\n', 'CLEAR &8400, IPC\n')
open(f'{T}/part.6502', 'w').write(text(names));   # (the slots' one-page rule is a constraint below, not an assertion at the trial address)
open(f'{T}/sp.6502', 'w').write(s)
ASM = subprocess.run(['sh', os.path.join(R, 'tools', 'beebasm-path.sh')], capture_output=True, text=True, check=True).stdout.strip()
r = subprocess.run([ASM, '-D', 'BG8=' + os.environ.get('BG8', '1'), '-i', 'build/sp/try/sp.6502', '-d'], cwd=R, capture_output=True, text=True); assert r.returncode == 0, (r.stderr + r.stdout)[-400:]
sym = [l for l in r.stdout.split('\n') if l.startswith('[{')][0]
v = ','.join(f"'{m.group(1)}':{int(m.group(2), 16)}L" for m in re.finditer(r'^(\w+) = &(\w+)', open(f'{R}/build/sp/vars.6502').read(), re.M))
open(f'{T}/symbols.txt', 'w').write(sym.rstrip()[:-2] + ',' + v + '}]\n')
os.environ['TCHECK'] = f'{T}/SP.bin {T}/symbols.txt'; sys.path.insert(0, here); tc = importlib.import_module('tcheck'); Y = tc.Y
start = {n: Y['kb_' + n] for n in blocks}; order0 = names + [LAST]; end = {n: (start[order0[i + 1]] if i + 1 < len(order0) else Y['kp_tend']) for i, n in enumerate(order0)}
size = {n: end[n] - start[n] for n in blocks}; total = sum(size.values()); lo = int(os.environ.get('LO', '0'), 0) or Y['sp_end']; hi = int(re.search(r'^TH_AX\s*=\s*&(\w+)', open(f'{R}/common/ipc.6502').read(), re.M).group(1), 16) - total   # (o5: below the AUX thunks)
which = lambda a: next(n for n in blocks if start[n] <= a < end[n])
cons = []       # (block, offset a, offset b): the two must be in one page
for a, t in tc.branches:
    if not Y['kp_tbeg'] <= a < Y['kp_tend']: continue     # (pa: the thunks' own branch, spr/path.6502, at its fixed place)
    n = which(a); assert start[n] <= t < end[n], f'a branch from block {n} to another: &{a:04X}'
    cons.append((n, a + 2 - start[n], t - start[n]))
if 'kb_tke' in Y: n = which(Y['kb_tk']); cons.append((n, Y['kb_tk'] - start[n], Y['kb_tke'] - 1 - start[n]))   # (kp_kbd's tables, read indexed: in one page)
for a, b in (('uk', 'eu_ste'), ('eu_en', 'eu_ene')):         # (rq: the engine, whose entry branch is written by the code, and its table: each in one page)
    if a in Y: n = which(Y[a]); cons.append((n, Y[a] - start[n], Y[b] - 1 - start[n]))
if 'eu_b' in Y: n = which(Y['eu_b']); cons.append((n, Y['eu_b'] + 2 - start[n], Y['uk'] - start[n]))
print(f'place: the timed code is {total} bytes, {len(cons)} branches; it may start from &{lo:04X} to &{hi:04X}')
for tb in range(hi, lo - 1, -1):
    for order in itertools.permutations(names):
        at = tb; ok = True
        for n in list(order) + [LAST]:
            if any(((at + a) >> 8) != ((at + b) >> 8) for m, a, b in cons if m == n): ok = False; break
            at += size[n]
        if ok:
            open(f'{here}/part.6502', 'w').write(text(order)); open(f'{here}/sp.6502', 'w').write(re.sub(r'(?m)^KP_TB   = &\w+', f'KP_TB   = &{tb:04X}', sp))
            print(f'place: KP_TB = &{tb:04X}, order {" ".join(order)}'); sys.exit(0)
print('place: no order and address found'); sys.exit(1)
