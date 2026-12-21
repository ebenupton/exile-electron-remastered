#!/usr/bin/env python3
"""inlfix.py COMPILE.TXT INLINED.6502 LONGFILE: after a "Branch out of range" in a build of the
inlined source, add the branch to LONGFILE (as LABEL+N, the Nth line after the label's:
tools/inline.py then makes it the opposite branch over a JMP).  The per-area copies keep the
inlined source's line numbers.  Exit 0 if one was added."""
import re, sys
log = open(sys.argv[1]).read()
m = re.search(r'exile-\w+\.6502:(\d+): error: Branch out of range', log)
if not m: sys.exit(1)
bl = int(m.group(1)) - 1
L = open(sys.argv[2]).read().split('\n')
last, cnt = None, 0
for k in range(bl + 1):
    lab = re.match(r'^\.([A-Za-z_][A-Za-z_0-9]*)', L[k])
    if lab and not lab.group(1).startswith('p_long'): last, cnt = lab.group(1), -1
    cnt += 1
key = f'{last}+{cnt}'
have = open(sys.argv[3]).read().split() if __import__('os').path.exists(sys.argv[3]) else []
if key in have: sys.exit(1)
open(sys.argv[3], 'a').write(key + '\n'); print('inlfix: long branch', key, ':', L[bl].strip())
