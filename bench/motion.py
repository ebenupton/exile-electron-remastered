#!/usr/bin/env python3
"""motion.py list | make SCENE OUT: bench/motion.sh's scenes: every kind of steady motion by the keys, from three open places"""
import sys
L, R, U, D = 0x21, 0x22, 0x23, 0x25; h = lambda k, a, b: [(k, a, b)]; p = lambda k, a, b, on, off: [(k, x, min(x + on, b)) for x in range(a, b, on + off)]
SC = dict(walkr=h(R, 30, 230), walkl=h(L, 30, 230), creepr=p(R, 30, 260, 1, 5), creepl=p(L, 30, 260, 1, 5), flyr=h(U, 20, 45) + p(U, 45, 260, 2, 2) + h(R, 40, 260), flyl=h(U, 20, 45) + p(U, 45, 260, 2, 2) + h(L, 40, 260), driftr=h(U, 20, 45) + p(U, 45, 260, 2, 2) + p(R, 40, 260, 1, 7), driftl=h(U, 20, 45) + p(U, 45, 260, 2, 2) + p(L, 40, 260, 1, 7),
 climb=h(U, 30, 260), climbslow=h(U, 20, 34) + p(U, 34, 260, 3, 2), fall=h(U, 20, 110), fallslow=h(U, 20, 90) + p(U, 100, 260, 1, 2), diagup=h(U, 20, 260) + h(R, 40, 260), diagdown=h(U, 20, 110) + h(L, 60, 260), startstop=sum((h(R, a, a + 25) for a in range(30, 260, 55)), []), reverse=sum((h(R, a, a + 30) + h(L, a + 30, a + 60) for a in range(30, 260, 60)), []), updown=sum((h(U, a, a + 22) for a in range(20, 260, 48)), []))
POS = ('43000', '1000', '25000')
if sys.argv[1] == 'list': print(' '.join(f'{s}:{q}' for s in SC for q in POS))
else:
    b = bytearray(39 * 300)
    for k, a, z in SC[sys.argv[2]]:
        for l in range(a, z):
            for q in ([0x23, 0x24] if k == U else [k]): b[39 * l + q] |= 0x80; b[39 * (l + 1) + q] |= 0x40
    open(sys.argv[3], 'wb').write(b)
