#!/usr/bin/env python3
"""crossings.py PROFILE -- from a profile of the port (harness/loopsoak.mjs with PROF=file: executions
per (paged bank, PC)), the crossings between the banks: how often each stub ran, the object handler
dispatch, and the instructions run in each bank and area."""
import ast, re, sys, struct, collections
prof = struct.unpack('<%dI' % (8 * 65536), open(sys.argv[1], 'rb').read())
S = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open('build/symbols.txt').read()))[0]
cnt = lambda bank, a: prof[(bank << 16) | a]
stubs = re.findall(r'^\.(\S+)', open('build/exile-stubs.6502').read(), re.M)
rows = []
for nm in stubs:
    a = S[nm]
    n = sum(cnt(b, a) for b in range(8))
    rows.append((n, nm))
rows.sort(reverse=True)
tot_into = sum(n for n, nm in rows if not nm.startswith('xh_'))
tot_out = sum(n for n, nm in rows if nm.startswith('xh_'))
disp = sum(cnt(b, S['dispatch_cold']) for b in range(8))
loops = sum(cnt(b, S['main_loop']) for b in range(8))
print(f'main loops {loops}; handler dispatches {disp} ({disp / max(loops, 1):.1f} a loop)')
print(f'stub crossings: {tot_into} into cold ({tot_into / max(loops, 1):.1f} a loop), {tot_out} out of cold ({tot_out / max(loops, 1):.1f} a loop)')
ins = collections.Counter()
for b in range(8):
    for pc in range(65536):
        n = prof[(b << 16) | pc]
        if n:
            ins['main RAM' if pc < 0x8000 else ('bank %d' % b) if pc < 0xC000 else 'OS'] += n
print('instructions:', dict(ins))
print('busiest stubs:')
for n, nm in rows[:int(sys.argv[2]) if len(sys.argv) > 2 else 30]:
    print(f'  {n:10d} {n / max(loops, 1):8.2f}/loop  {nm}')
