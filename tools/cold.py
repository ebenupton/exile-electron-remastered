#!/usr/bin/env python3
"""cold.py add|del NAME...: move blocks (by their first label) to the cold area (main memory) or back to the hot one: game/exile.6502's
Area tags rewritten by tools/retag.py from the last build's block list (build/min/e/streams.txt) with the names added to or taken
from its cold blocks.  Build afterwards: tools/streams.py refuses a block that falls through into one of another area."""
import sys, re, subprocess, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); op, names = sys.argv[1], set(sys.argv[2:])
cold = set(); allb = set()
for l in open(R + '/build/min/e/streams.txt'):
    m = re.match(r'\s*(\d+)\s+(\d+)-\s*(\d+)\s+(\w+)\s+(code|data)\s+(falls)?\s*(.*)$', l)
    if m and m.group(7).split():
        allb.add(m.group(7).split()[0])
        if m.group(4) == 'lowhot': cold.add(m.group(7).split()[0])
miss = names - allb
if miss: print('not blocks\' first labels:', miss); sys.exit(1)
cold = cold | names if op == 'add' else cold - names
open(R + '/build/min/e/coldlist.txt', 'w').write('\n'.join(sorted(cold)) + '\n')
print(subprocess.run(['python3', R + '/tools/retag.py', R + '/game/exile.6502', R + '/build/min/e/streams.txt', R + '/game/exile.6502', R + '/build/min/e/coldlist.txt'], capture_output=True, text=True).stdout.strip())
