#!/usr/bin/env python3
"""blmerge.py DIR: (E41) the split ops' starts (t.bin, u.bin: bench/mkblog.py) merged by time into the ops' starts (s.bin, q.bin)"""
import sys, os, numpy as np
d = sys.argv[1]; c = open(d + '/cmds.txt').read().split('\n')
def size(n):
    l = [x for x in c if f'/{n}.bin ' in x][0].split(' ', 5)[5]; return 20 + sum(int(i.split(':')[2], 16) for i in l.split(','))
for a, b in (('s', 't'), ('q', 'u')):
    A, B = f'{d}/{a}.bin', f'{d}/{b}.bin'
    if not (os.path.exists(A) and os.path.exists(B)): continue
    n = size(a); r = [np.fromfile(f, np.uint8) for f in (A, B)]; r = np.concatenate([x[:len(x) // n * n].reshape(-1, n) for x in r])
    r[np.argsort(r[:, 4:12].copy().view('<u8')[:, 0], kind='stable')].tofile(A); os.remove(B)
