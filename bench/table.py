#!/usr/bin/env python3
"""table.py NAME BASE [PREV]: the measurement table of set NAME against BASE (and PREV): the 108 windows (mean random, mean worst, own worst
1% and 0.1%, like for like), B2, B4, and NAME's display figures (never shown, half drawn, lateness)."""
import sys, subprocess, re
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))   # the repository
R = ROOT; BS = R + '/build/stage/bench'
N = sys.argv[1]; refs = [x for x in sys.argv[2:] if x]
def run(*a): return subprocess.run(['python3'] + list(a), capture_output=True, text=True).stdout
for ref in refs:
    o = run(R + '/bench/o4an.py', ref, N)
    g = lambda pat: re.search(pat, o)
    print(f"== {N} against {ref}")
    for nm, pat in (('W mean random', r'mean, random windows: (.*)'), ('W mean worst windows', r'mean, worst windows:  (.*)'), ('W own worst 1%', r'own worst 1%:\s+(.*)'), ('W own worst 0.1%', r'own worst 0.1%:\s+(.*)'), ('W most fields', r'most fields in a loop: (.*)'), ('W loops compared', r'loops compared[^:]*: (.*)')):
        m = g(pat); print(f"  {nm:22s} {m.group(1) if m else '?'}")
    for k, lst in (('b2', 'gate-list.txt'), ('b4', 'b4-list.txt')):
        p = run(R + '/bench/posan.py', f'{R}/bench/{lst}', f'{BS}/{k}-{ref}', f'{BS}/{k}-{N}', 'x', 'x')
        m = re.search(r'like for like \((\d+) loops[^:]*: mean (.*)', p); w1 = re.search(r'own worst 1% \(\d+ loops\): (.*)', p); w01 = re.search(r'own worst 0.1% \(\d+ loops\): (.*)', p)
        print(f"  {k.upper()} mean / own 1% / 0.1%  {m.group(2) if m else '?'} | {w1.group(1) if w1 else '?'} | {w01.group(1) if w01 else '?'}  ({m.group(1) if m else '?'} loops)")
o = run(R + '/bench/o4an.py', N)
for l in o.split('\n'):
    if re.match(r'(positions never shown|ops half drawn|lateness|   fields|waits)', l): print('  ' + l[:230])
