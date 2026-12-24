#!/usr/bin/env python3
"""mkcmd.py BUILD_E LOG [ADDR,...]: the elkx `taint` command for a build: the bytes of gate/dead-scratch.txt (or those given) watched from
process_keys (where the trace is sampled), in the game bank (slot 4)."""
import re, sys, os
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
s = {m[1]: int(m[2]) for m in re.finditer(r"'(\w+)':(\d+)L?", open(sys.argv[1] + '/symbols.txt').read())}
if len(sys.argv) > 3: a = sys.argv[3].split(',')
else:
    LST = os.path.join(sys.argv[1], '../../../dead-scratch.txt'); LST = LST if os.path.exists(LST) else R + '/gate/dead-scratch.txt'      # (the list frozen with the build, bench/snap.sh: the live tree's may have moved on)
    a = [l.split()[0] for l in open(LST) if l.strip() and not l.startswith('#') and l[2] == ' ']      # (not the masked ones, "31:7f": the byte is read, its dead bits proved otherwise)
if a: print(f"taint {sys.argv[2]} 4 {s['process_keys']:x} {','.join(a)}")
