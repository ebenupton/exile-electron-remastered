#!/usr/bin/env python3
"""reqs.py cmds TREE OUT | cmp A B: gate/reqs.sh's lists: the requests the ring took in A and B, record for record, loop for loop; and the dropped ones.  REQS PASS, exit 0: the same list, whole, and nothing dropped that was on the screen"""
import sys, os, re, hashlib; R = os.path.dirname(os.path.abspath(__file__)) + '/..'
sy = lambda T: {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(T + '/build/min/e/symbols.txt').read())}
if sys.argv[1] == 'cmds':
    T, O = sys.argv[2:4]; S = sy(T); print(f"outs {O}/sums.txt 4 {S['process_keys']:x}"); print(f"outp took {S['pqp_nh']:x} 4 - q0.10"); print(f"outp full {S.get('pqp_drop', S['pqp_full']):x} 4 - Y,maa.1,m53.1,m55.1,m8b.1,m8d.1,m58.1,m5a.1")
    print(f"outr took {O}/took.txt"); print(f"outr full {O}/full.txt"); sys.exit()
D = R + '/build/stage/bench/rq-'; L = []; bad = 0; want = int(sys.argv[4]) if len(sys.argv) > 4 else 115570
for n in sys.argv[2:4]:
    S = sy(R + f'/build/stage/bench/tree-{n}v'); g = open(R + f'/build/stage/bench/tree-{n}v/build/min/e/LOWIMG', 'rb').read(); fl = lambda y: g[S['particle_tables'] - S['low_start'] + 6 + y]
    m = re.search(r'^elkrun: (\d+) loops', open(D + n + '/log').read(), re.M); got = int(m[1]) if m else 0; bad += got < want; r = []
    for l in open(D + n + '/took.txt'):
        a, b = l.split(); b = bytearray.fromhex(b)
        if not b[15] & 0x40: b[7] = b[8] = 0        # (the acceleration is written for the kinds with bit 6 alone (game/part.6502): else what the place held before)
        r.append((int(a), bytes(b)))
    L.append(r); print(f"{n}: {got} loops{'' if got >= want else ' NOT WHOLE'}, {len(r)} requests taken, sha256 of loops and records {hashlib.sha256(b''.join(a.to_bytes(4, 'little') + b for a, b in r)).hexdigest()[:32]}")
    for l in open(D + n + '/full.txt'):
        a, b = l.split(); y, ob, x, w, cx, cy, vx, vy = bytes.fromhex(b); f = fl(y); X, Y, t = (x, w, "the object's place") if f & 0x20 else (cx, cy, 'its centre, or where the caller said'); on = (X - vx + 1) & 255 < 9 and (Y - vy + 1) & 255 < 6; bad += on
        print(f'  dropped at a full ring: loop {a}, object {ob}, kind &{y:02X} (flags &{f:02X}), square {X}, {Y} ({t}); the view from square {vx}, {vy}, 7 by 4 and one round it: {"ON THE SCREEN" if on else "OFF THE SCREEN"}')
a, b = L; same = a == b; print('the same requests, in the same order, in the same loops' if same else f'NOT THE SAME, from the {next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))}th on')
print('REQS PASS' if same and not bad else 'REQS FAIL'); sys.exit(not same or bool(bad))
