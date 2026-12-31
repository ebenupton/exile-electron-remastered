#!/usr/bin/env python3
"""pairprof.py CLASS N SEED [K]: the K longest pairs of a class of hot/pairs.py, their time by routine (units)"""
import sys, re, os; AA = sys.argv[1:]; sys.argv = ['pairs.py']; import pairs as Q, collections, bisect
from pairs import *
S.rng = Q.rng = Q.S.rng = rng = random.Random(int(AA[2])); K_ = int(AA[3]) if len(AA) > 3 else 2; WH = len(AA) > 4; import re; BK5 = open(R + '/build/sp/compile.txt', errors='replace').read()
labs = sorted((v, k) for k, v in Y.items() if v >= 0x8000 and v < 0xC000 and not k.startswith('.')); aux = set(re.findall(r'^\.(\w+)', ''.join(open(R + '/spr/' + f, encoding='latin-1').read() for f in os.listdir(R + '/spr') if f.endswith('.6502')), re.M)); own = set(re.findall(r'^\.(\w+)', ''.join(open(R + '/hot/' + f, encoding='latin-1').read() for f in os.listdir(R + '/hot') if f.endswith('.6502') and f != 'part.6502' and f != 'partf.6502'), re.M)); labs = [q for q in labs if q[1] in own and q[1] not in aux]; av = [a for a, _ in labs]
import singles; o = C.step; acc = collections.Counter(); on = [0]
def step(s, *a):
    p = s.pc; t = s.t; r = o(s, *a)
    if on[0]: acc[labs[bisect.bisect_right(av, p) - 1][1] if 0x8000 <= p < 0xC000 else hex(p)] += s.t - t; cnt[p] += 1
    return r
C.step = step; cnt = collections.Counter(); m = fresh(); B = m.b[5]; m.ram[0x3000:0x8000] = bytes(rng.choices((0x80, 0x90, 0x05), weights=(8, 1, 1), k=0x5000)); sh = bytes(B[Y['sp_sh'] - 0x8000:Y['sp_sh'] - 0x8000 + 128])
a, b, same = next(v for k, v in CL.items() if AA[0] in k); res = []; bd = S.bands
def bands(*z):
    on[0] = 0; r = bd(*z); acc.clear(); cnt.clear(); on[0] = 1; return r
S.bands = bands
for t in range(int(AA[1])):
    on[0] = 0; q = one(m, sh, a, b, same); on[0] = 0
    if q and WH:
        l, d, as_, ae = map(int, re.match(r'line (-?\d+)([+-]\d+) of (\d+)\.\.(\d+)', q[1]).groups())
        if not (min(l, l + d) >= as_ and max(l, l + d) + 32 < ae): continue
    if q: res.append((q[0], q[1], dict(acc), cnt[Y['x_span']], cnt[Y['ln_go']], cnt[Y['ln_r']], cnt[Y['sj_w']]))
res.sort(key=lambda r: -r[0])
for r in res[:K_]:
    print(round(r[0], 1), r[1], 'spans', r[3], 'by lines', r[4], 'rows', r[5], 'queued', r[6]); print('   ', ' '.join('%s %.1f' % (k, v / 64) for k, v in sorted(r[2].items(), key=lambda q: -q[1])[:34]))
