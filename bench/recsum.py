#!/usr/bin/env python3
"""recsum.py NAME...: bench/recset.sh's results added up by kind"""
import sys, os, re, json, collections
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/rec-'
for n in sys.argv[1:]:
    C = collections.defaultdict(collections.Counter); none = []; bad = []
    for l in sorted(os.listdir(B + n)):
        t = open(f'{B}{n}/{l}/log').read() if os.path.exists(f'{B}{n}/{l}/log') else ''; m = re.search(r'RECCNT (\{.*\})', t)
        if not m: none.append(l); continue
        c = json.loads(m[1]); C[l[0]].update(c); C['all'].update(c)
        if c['wrong']: bad.append((l, c['wrong'], c['movedwrong'], (re.search(r'loop \d+: RECCHK.*', t) or [''])[0][:170]))
    print(f'== {n}: {len(none)} scenes without a result {none[:4]}'); [print('  ', {'w': 'windows', 'b': 'positions', 'm': 'motions', 'q': 'motions in water', 'all': 'all'}[k], dict(v)) for k, v in C.items()]; [print('   wrong:', *b) for b in bad[:6]]
