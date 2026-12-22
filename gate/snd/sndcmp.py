"""sndcmp.py A B: two elkx sndlogs (field, line, h, register, value): the sequences of &FE06 values and &FE07 sound changes
compared write by write, and each write's time difference (B - A, in microseconds; a field is 312.5 x 64 us)"""
import sys, collections
def load(p):
    r = []
    for l in open(p):
        f, v, h, g, x = map(int, l.split()[:5]); r.append((g, x, (f * 312.5 + v) * 64 + h / 16))
    return r
a, b = load(sys.argv[1]), load(sys.argv[2])
print(f'writes: A {len(a)}, B {len(b)}')
same = len(a) == len(b) and all(p[0] == q[0] and p[1] == q[1] for p, q in zip(a, b))
print('register and value sequences identical' if same else 'sequences DIFFER')
if not same:
    for i, (p, q) in enumerate(zip(a, b)):
        if p[:2] != q[:2]: print('first difference at write', i, p, q); break
d = collections.Counter(round(q[2] - p[2]) for p, q in zip(a, b) if p[0] == 6)
print('time B - A (us) of the &FE06 writes:', sorted(d.items())[:12], '...' if len(d) > 12 else '')
