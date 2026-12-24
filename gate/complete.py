#!/usr/bin/env python3
"""complete.py NAME [BENCH] [--need SET,SET..]: a standing gate (2026-12-24: the edge test's driver had hung and the test had "passed"; the real-time gates judge whatever logs they find): is every set of runs that the gates judge NAME by whole?  Every scene of the list there, played to its full number of loops,
not stopped, its event logs there and not empty.  A line a set with how much it holds; a set not there at all is said, and is a fault if --need has it (default: the gates' own).  "COMPLETE PASS" """
import sys, os, re
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); a = sys.argv[1:]; need = None
if '--need' in a: i = a.index('--need'); need = a[i + 1].split(','); del a[i:i + 2]
N = a[0]; B = a[1] if len(a) > 1 else R + '/build/stage/bench'
ls = lambda f: {int(x.split(':')[0]): int(x.split(':')[1]) for x in open(f'{R}/bench/{f}.txt').read().split() if ':' in x}
win, b2, b4 = ls('win-all'), ls('gate-list'), ls('b4-list'); th = sorted(l for l in b2 if str(l).endswith('000')); pc = {l: min(4000, e - l) for l, e in zip(th, th[1:] + [95071])}
P = lambda d, p='': {p + str(l): n for l, n in d.items()}; ops = ('s', 'e', 'g', 'p')
SETS = {'w': (f'w-{N}', P(win), ops), 'b2log': (f'b2-{N}-log', P(b2), ops), 'b4log': (f'b4-{N}-log', P(b4), ops), 'pieces': (f'pc-{N}', P(pc), ops), 'b1log': (f'fb1-{N}', {'1': 115570}, ops), 'b1': (f'b1-{N}', {'': 115570}, ()), 'b2tn': (f'b2-{N}v-tn', P(b2), ()),
        'tn': (f'tn-{N}v', {'': 115570}, ()), 'lag': (f'lag-{N}', {**P(win, 'pos-win-'), **P(b2, 'pos-b2-')}, ('la',)), 'like': (f'lk-{N}', P(b2), ('sh', 'po', 's', 'e')), 'part': (f'part-{N}', P(win), ())}
need = need or ['w', 'b2log', 'b4log', 'pieces', 'b1log', 'b1', 'b2tn', 'tn', 'lag']; bad = 0
for k, (d, L, ev) in SETS.items():
    D = f'{B}/{d}'
    if not os.path.isdir(D): bad += k in need; print(f'  {k:7s} {d}: NOT THERE' + ('' if k in need else ' (not asked for)')); continue
    f = []; tot = 0
    for l, n in L.items():
        q = f'{D}/{l}'.rstrip('/'); t = ''
        for g in ('log', 'tn.log'):
            if os.path.exists(f'{q}/{g}'): t = open(f'{q}/{g}', errors='replace').read(); break
        m = re.search(r'^elkrun: (\d+) loops( AND THE GAME STOPPED)?', t, re.M); got = int(m[1]) if m else 0; tot += got
        if not m: f.append(f'{l}: no run')
        elif m[2] or got < n: f.append(f'{l}: {got} of {n} loops' + (', STOPPED' if m[2] else ''))
        else:
            e = [x for x in ev if not os.path.exists(f'{q}/{x}.bin') or not os.path.getsize(f'{q}/{x}.bin')]
            if e and re.search(r'images plotted or unplotted 0\b', t) and all(os.path.exists(f'{q}/{x}.bin') for x in ev): e = []      # (83192: the window over nothing: the harness counted no image either)
            if e: f.append(f'{l}: no {e[0]}.bin')
    bad += bool(f) and k in need; print(f'  {k:7s} {d}: {len(L) - len(f)} of {len(L)} scenes whole, {tot} of {sum(L.values())} loops' + (f'; NOT: {"; ".join(f[:5])}' + (f' and {len(f) - 5} more' if len(f) > 5 else '') if f else ''))
print(f'COMPLETE {"PASS" if not bad else f"FAIL: {bad} sets"} ({N})'); sys.exit(bad > 0)
