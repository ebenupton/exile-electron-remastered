#!/usr/bin/env python3
"""reqs.py cmds TREE OUT | cmp A B: gate/reqs.sh's logs: the ordered list of the requests taken in A and B, record for record, loop for loop; and the dropped ones.  REQS PASS, exit 0: the same list, and nothing dropped that was on the screen"""
import sys, os, re, hashlib, numpy as np; R = os.path.dirname(os.path.abspath(__file__)) + '/..'; sys.path.insert(0, R + '/bench'); from flick import bl
sy = lambda T: {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(T + '/build/min/e/symbols.txt').read())}
if sys.argv[1] == 'cmds':
    T, O = sys.argv[2:4]; S = sy(T); print(f"blog 0 {O}/q.bin 4 {S['pqp_nh']:x} r:2f80:80,r:2f70:1"); print(f"blog 1 {O}/k.bin 4 {S['process_keys']:x} r:c7:4"); print(f"blog 2 {O}/d.bin 4 {S['pqp_full']:x} r:0:100,r:2f70:2"); print(f"mdump {O}/dump.bin 4 {S['pqp_full']:x} 1"); sys.exit()
D = R + '/build/stage/bench/rq-'; L = []; bad = 0
for n in sys.argv[2:4]:
    q, k, d = bl(D + n + '/q.bin', 129), bl(D + n + '/k.bin', 4), bl(D + n + '/d.bin', 258); K = k[0].astype(np.int64); r = q[1]; i = np.arange(len(r)); h = r[:, 128].astype(int); rec = np.stack([r[i, h + j] for j in range(16)], 1).copy(); lp = np.searchsorted(K, q[0].astype(np.int64)) - 1
    fl = sy(open(D + n + '/cmds.txt').read().split('blog 0 ')[1] and next(R + f'/build/stage/bench/tree-{n}v' for _ in (0,))); a = fl['particle_tables']; g = open(R + f'/build/stage/bench/tree-{n}v/build/min/e/GAME.rom', 'rb').read(); flag = np.array([g[a - 0x8000 + 6 + int(y)] if a >= 0x8000 else 0xFF for y in rec[:, 0]])
    rec[(flag & 0x40) == 0, 7:9] = 0        # (the acceleration is written for the kinds with bit 6 alone: else what the place held before)
    own = (flag & 0x20) == 0; L.append((lp, rec)); print(f'{n}: {len(K)} loops, {len(rec)} requests taken, sha256 of loop and record {hashlib.sha256(np.c_[lp.astype("<u4").view("u1").reshape(-1, 4), rec].tobytes()).hexdigest()[:24]}')
    for t, z in zip(*(d if d is not None else ([], []))):
        z = z.astype(int); l = int(np.searchsorted(K, int(t)) - 1); b = open(D + n + '/dump.bin', 'rb').read(); reg = b[0x8000 + 0x10000:0x8000 + 0x10000 + 7]; vx, vy = z[0x58], z[0x5A]; f = g[a - 0x8000 + 6 + reg[2]] if a >= 0x8000 else 0
        x, y, w = ((z[0x53], z[0x55], "the object's own place") if f & 0x20 else (z[0x8B], z[0x8D], 'its centre, or the place the caller gave')); on = ((x - vx + 1) & 255) < 9 and ((y - vy + 1) & 255) < 6
        print(f'  dropped at a full ring: loop {l}, object {z[0xAA]}, kind (Y) &{reg[2]:02X} flags &{f:02X}, at square {x}, {y} ({w}); the view\'s first square {vx}, {vy}, 7 by 4: {"ON THE SCREEN, or within a square of it" if on else "off the screen by more than a square"}'); bad += on
(la, a), (lb, b) = L; same = len(a) == len(b) and (la == lb).all() and (a == b).all(); print('the same requests, in the same order, in the same loops' if same else f'NOT THE SAME: the first at {next((i for i in range(min(len(a), len(b))) if la[i] != lb[i] or (a[i] != b[i]).any()), min(len(a), len(b)))}')
print('REQS PASS' if same and not bad else 'REQS FAIL'); sys.exit(not same or bool(bad))
