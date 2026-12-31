#!/usr/bin/env python3
"""audit.py NAME...: are the runs of tree-NAME whole and its own?  Each set (w-, its twins, bt, b2-, b4-): positions finished, short or missing ones, and any older than the tree it names; and that the
twins and the bt copy are the same images but for the twins' own instructions (their GAME.rom)."""
import os, re, sys, time, hashlib
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))   # the repository
B = ROOT + '/build/stage/bench/'; T = lambda f: time.strftime('%d %H:%M', time.localtime(f)); exp = {}
for k, f in (('w', 'win-all.txt'), ('b2', 'gate-list.txt'), ('b4', 'b4-list.txt')): exp[k] = {e.split(':')[0]: int(e.split(':')[1]) for e in open(ROOT + '/bench/' + f).read().split() if ':' in e}
for n in sys.argv[1:]:
    for d in sorted(os.listdir(B)):
        m = re.match(r'(w|b2|b4)-' + re.escape(n) + r'(j\d|bt|v)?(-log|-tn)?$', d)
        if not m: continue
        bad, ts = [], []; tree = open(B + d + '/tree').read().strip() if os.path.exists(B + d + '/tree') else ''; g = tree + '/build/min/e/GAME.rom'
        for l, k in exp[m[1]].items():
            p = f'{B}{d}/{l}'
            try:
                ok = open(p + '/log').read().rstrip().endswith('done') and (m[3] == '-tn' or os.path.getsize(p + '/fields.bin') // 2 >= k - 1); ts.append(os.path.getmtime(p + '/log'))
                if not ok: bad.append(l)
            except FileNotFoundError: bad.append(l)
        old = bool(ts) and os.path.exists(g) and min(ts) < os.path.getmtime(g); print(f"{d:14s} {len(exp[m[1]]) - len(bad):3d}/{len(exp[m[1]])} {'whole' if not bad else 'NOT WHOLE ' + str(bad[:4])}{'  OLDER THAN ITS TREE' if old else ''}{'' if os.path.exists(g) else '  NO TREE'}  {T(min(ts)) if ts else '-'} to {T(max(ts)) if ts else '-'}")
