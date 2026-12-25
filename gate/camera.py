#!/usr/bin/env python3
"""camera.py list | make SCENE TREE OUT | judge NAME: gate/camera.sh's scenes.  Each: where the man starts (bench/pos-b2), the keys, the game's bytes set by hand, what is asked at the end.  A build passes a scene if the window is at rest, not far from
the game's own camera, the man as whole in it as he is in that, and (a far move) there no later than fin24's by 12 loops"""
import sys, os, re, numpy as np; D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D + '/../bench'); B = D + '/../build/stage/bench/'
sy = lambda p: {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
LEFT, RIGHT, STORE, TELE, TURN, VL, VR, VU, VD = 0x21, 0x22, 0x1b, 0x1a, 0x17, 0x0f, 0x10, 0x11, 0x12
tap = lambda k, *at: [(k, a, a + 1) for a in at]; hold = lambda k, a, b: [(k, a, b)]
def far(at, to): x, y = where(to); return [(at, 'teleports_used', '01'), (at, 'teleport_last', '01'), (at, 'teleports_x', x), (at, 'teleports_y', y)]
def where(l):
    S = sy(B + 'tree-fin24/build/min/e/symbols.txt'); p = open(f'{D}/../bench/pos-b2/{l}.pos', 'rb').read(); a = S['background_strip_cache_sprite']; return tuple('%02x' % p[S[k] - a] for k in ('object_stack_x', 'object_stack_y'))
# name: (start, loops, keys, pokes, the loop of the event, is it a far move, what)
SC = dict(
 near=('27000', 420, tap(STORE, 40) + hold(RIGHT, 60, 130) + tap(TELE, 170), [], 170, 0, 'teleport to a place just remembered'),
 far=('27000', 420, tap(TELE, 80), lambda: far(60, '45000'), 80, 1, 'teleport to a remembered place far away'),
 farback=('45000', 420, tap(TELE, 80), lambda: far(60, '1000'), 80, 1, 'the same, elsewhere'),
 farview=('27000', 480, tap(VU, 40, 48) + tap(VR, 56) + tap(TELE, 140), lambda: far(60, '45000'), 140, 1, 'far, the view moved up two and right one'),
 fardown=('45000', 480, tap(VD, 40, 48, 56, 64) + tap(TELE, 160), lambda: far(60, '27000'), 160, 1, 'far, the view moved down four'),
 viewtele=('27000', 480, tap(TELE, 80) + tap(VU, 84, 92, 100), lambda: far(60, '45000'), 100, 1, 'the view keys while he is between two places'),
 death=('27000', 480, [], lambda: far(60, '45000') + [(80, 'object_stack_energy', '00')], 80, 1, 'death: he comes back at the place remembered'),
 deathview=('27000', 480, tap(VU, 40, 48, 56), lambda: far(60, '45000') + [(100, 'object_stack_energy', '00')], 100, 1, 'death with the view moved up three'),
 turn=('27000', 420, tap(TURN, 40, 90, 140, 190, 240), [], 240, 0, 'turning round, standing'),
 walk=('27000', 420, hold(RIGHT, 40, 120) + hold(LEFT, 130, 230), [], 230, 0, 'walking there and back'),
 walkview=('27000', 480, tap(VU, 40, 48) + hold(RIGHT, 80, 160) + hold(LEFT, 170, 270), [], 270, 0, 'the same, the view moved up two'),
 quake=('27000', 520, [], [(60, 'earthquake_triggered', '80')], 60, 0, 'the earthquake'),
 quakeview=('27000', 520, tap(VD, 40, 48), [(80, 'earthquake_triggered', '80')], 80, 0, 'the earthquake, the view moved down two'),
 pushed=('27000', 420, [], [(l, 'object_stack_vel_x', '30') for l in range(60, 110, 2)], 110, 0, 'pushed along by something else, no key down'),
 lifted=('27000', 420, [], [(l, 'object_stack_vel_y', 'e0') for l in range(60, 110, 2)], 110, 0, 'lifted, no key down, and let fall'))
def make(s, T, O):
    pos, n, keys, pk, ev, fr, why = SC[s]; b = bytearray(39 * (n + 20)); pk = pk() if callable(pk) else pk
    for k, a, z in keys:
        for l in range(a, z): b[39 * l + k] |= 0x80; b[39 * (l + 1) + k] |= 0x40
    open(O + '/keys.bin', 'wb').write(b); print(f'POS={pos}; LOOPS={n}; POKE="' + ';'.join(f'{l} {a} {v}' for l, a, v in pk) + '"')
def series(n, s):
    import judder as J; d = f'{B}cs-{n}/{s}'; r = J.load(d); L = SC[s][1]
    if r is None: return None
    o = len(r['G']) - os.path.getsize(d + '/fields.bin') // 2; G = r['G'][np.clip(np.arange(L) + o + 1, 0, len(r['G']) - 1)]; q = np.clip(np.searchsorted(r['T'], G) - 1, 0, len(r['T']) - 1); k = np.clip(np.searchsorted(r['PT'], G) - 1, 0, len(r['PT']) - 1); t = np.clip(np.arange(L) + o, 0, len(r['TX']) - 1)
    return r['W'][q].astype(int), np.stack([r['TX'][t], r['TY'][t]], 1).astype(int), np.stack([r['MX'][k], r['MY'][k]], 1).astype(int), o, len(r['G'])
def share(m, w): x, y = m[:, 0] - 2 * w[:, 0], m[:, 1] - w[:, 1]; return np.clip(np.minimum(x + 10, 112) - np.maximum(x, 0), 0, 10) / 10 * np.clip(np.minimum(y + 24, 128) - np.maximum(y, 0), 0, 24) / 24
def settle(w, t, ev, tol):          # loops from the event until the window stays within tol of where it ends
    far = np.abs(w - w[-1]).max(1) > tol; z = np.flatnonzero(far); return max(0, int(z[-1]) + 1 - ev) if len(z) else 0
def judge(N):
    bad = 0
    for s, (pos, n, keys, pk, ev, fr, why) in SC.items():
        a, r = series(N, s), series('fin24', s)
        if a is None or r is None or a[4] - a[3] < n: print(f'{s:10s} NOT WHOLE'); bad += 1; continue
        w, t, m = a[:3]; rw, rt, rm = r[:3]; d = w[-1] - t[-1]; sh, st = share(m[-20:], w[-20:]).min(), share(m[-20:], t[-20:]).min(); still = np.abs(np.diff(w[-20:], axis=0)).sum(); e, re_ = settle(w, t, ev, 8), settle(rw, rt, ev, 8)
        lim = (4, 24) if fr else (16, 48); why_ = []
        if abs(d[0]) > lim[0] or abs(d[1]) > lim[1]: why_.append(f'far from the game\'s camera (allowed {lim})')
        if sh < min(st, .98) - .02: why_.append('less of the man than the game\'s camera shows')
        if still and not np.abs(np.diff(t[-20:], axis=0)).sum(): why_.append('still moving')
        if fr and e > re_ + 12: why_.append('late')
        moved = np.abs(rm[-1] - rm[ev]).max(); bad += bool(why_)
        print(f'{s:10s} {why}: the man moved {(m[-1] - m[ev]).tolist()} (fin24 {(rm[-1] - rm[ev]).tolist()}); window less game\'s camera {d.tolist()} at rest; he is {sh:.2f} in it ({st:.2f}); there in {e} loops (fin24 {re_}){"   WRONG: " + ", ".join(why_) if why_ else ""}')
    print('CAMERA PASS' if not bad else f'CAMERA FAIL: {bad} of {len(SC)}'); return bool(bad)
if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'list': print(' '.join(SC))
    elif c == 'make': make(*sys.argv[2:5])
    elif c == 'judge': sys.exit(judge(sys.argv[2]))
