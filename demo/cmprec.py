#!/usr/bin/env python3
# cmprec.py A B [N]: two records (record5.mjs: ten bytes a loop) loop by loop: fields, reads, core hash, whole hash
import sys
a = open(sys.argv[1], 'rb').read(); b = open(sys.argv[2], 'rb').read(); n = min(len(a), len(b)) // 10
if len(sys.argv) > 3: n = min(n, int(sys.argv[3]))
d = [i for i in range(n) if a[10 * i:10 * i + 10] != b[10 * i:10 * i + 10]]
fl = sum(1 for i in d if a[10 * i:10 * i + 2] != b[10 * i:10 * i + 2])
print('%d loops compared: %d differ (%d in fields or reads)%s' % (n, len(d), fl, '; the first at loop %d' % d[0] if d else ': IDENTICAL'))
sys.exit(1 if d else 0)
