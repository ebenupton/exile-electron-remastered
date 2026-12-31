#!/usr/bin/env python3
"""camera.py list | make SCENE TREE OUT | judge NAME: gate/camera.sh's scenes.  Each: where the man starts (bench/pos-b2), the keys, the game's bytes set by hand, what is asked at the end.  A build passes a scene if the window is at rest, not far from
the game's own camera, the man as whole in it as he is in that (where the player has moved the view, he may be cut: only the distance counts), and (a far move) there no later than fin24's by 12 loops"""
import sys, os, re, numpy as np; D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D + '/../bench'); B = D + '/../build/stage/bench/'
sy = lambda p: {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
LEFT, RIGHT, STORE, TELE, TURN, VL, VR, VU, VD = 0x21, 0x22, 0x1b, 0x1a, 0x17, 0x0f, 0x10, 0x11, 0x12
tap = lambda k, *at: [(k, a, a + 1) for a in at]; hold = lambda k, a, b: [(k, a, b)]
def far(at, to): x, y = where(to); return [(at, 'teleports_used', '01'), (at, 'teleport_last', '01'), (at, 'teleports_x', x), (at, 'teleports_y', y)]
def where(l):
    S = sy(B + 'tree-fin24/build/min/e/symbols.txt'); p = open(f'{D}/../bench/pos-b2/{l}.pos', 'rb').read(); a = S['background_strip_cache_sprite']; return tuple('%02x' % p[S[k] - a] for k in ('object_stack_x', 'object_stack_y'))
# name: (start, loops, keys, pokes, the loop of the event, is it a far move, what)
SC = dict(
 near=('45000', 420, tap(STORE, 40) + hold(RIGHT, 60, 130) + tap(TELE, 170), [], 170, 0, 'teleport to a place just remembered'),
 far=('45000', 420, tap(TELE, 80), lambda: far(60, '43000'), 80, 1, 'teleport to a remembered place far away'),
 farback=('43000', 420, tap(TELE, 80), lambda: far(60, '49000'), 80, 1, 'the same, elsewhere'),
 farview=('45000', 480, tap(VU, 40, 48) + tap(VR, 56) + tap(TELE, 140), lambda: far(60, '1000'), 140, 1, 'far, the view moved up two and right one'),
 fardown=('1000', 480, tap(VD, 40, 48, 56, 64) + tap(TELE, 160), lambda: far(60, '43000'), 160, 1, 'far, the view moved down four'),
 viewtele=('45000', 480, tap(TELE, 80) + tap(VU, 84, 92, 100), lambda: far(60, '1000'), 80, 1, 'the view keys while he is between two places'),
 death=('45000', 480, [], lambda: far(60, '1000') + [(l, 'this_object_energy', '00') for l in range(80, 101)], 80, 1, 'death: he comes back at the place remembered'),
 deathview=('45000', 480, tap(VU, 40, 48, 56), lambda: far(60, '1000') + [(l, 'this_object_energy', '00') for l in range(100, 121)], 100, 1, 'death with the view moved up three'),
 turn=('45000', 420, tap(TURN, 40, 90, 140, 190, 240), [], 240, 0, 'turning round, standing'),
 walk=('45000', 420, hold(RIGHT, 40, 120) + hold(LEFT, 130, 230), [], 230, 0, 'walking there and back'),
 walkview=('45000', 480, tap(VU, 40, 48) + hold(RIGHT, 80, 160) + hold(LEFT, 170, 270), [], 270, 0, 'the same, the view moved up two'),
 quake=('45000', 520, [], [(60, 'earthquake_triggered', '80')], 60, 0, 'the earthquake'),
 quakeview=('45000', 520, tap(VD, 40, 48), [(80, 'earthquake_triggered', '80')], 80, 0, 'the earthquake, the view moved down two'),
 pushed=('45000', 420, [], [(l, 'this_object_vel_x', '30') for l in range(60, 110, 2)], 110, 0, 'pushed along by something else, no key down'),
 lifted=('45000', 420, [], [(l, 'this_object_vel_y', 'e0') for l in range(60, 110, 2)], 110, 0, 'lifted, no key down, and let fall'))
def zp(n):          # (the zero page's names are not in the symbols: from the source)
    m = re.search(rf'^{n}\s*=\s*&([0-9A-F]+)', open(D + '/../game/exile.6502', encoding='latin-1').read(), re.M); return '&' + m[1] if m else n
def make(s, T, O):
    pos, n, keys, pk, ev, fr, why = SC[s]; b = bytearray(39 * (n + 20)); pk = pk() if callable(pk) else pk
    for k, a, z in keys:
        for l in range(a, z): b[39 * l + k] |= 0x80; b[39 * (l + 1) + k] |= 0x40
    open(O + '/keys.bin', 'wb').write(b); print(f'POS={pos}; LOOPS={n}; POKE="' + ';'.join(f'{l} {zp(a)} {v}' for l, a, v in pk) + '"')
def series(n, s):
    """the window shown last in each loop, the game's camera, his place (columns of half a byte, lines), loop by loop: his place and the camera from the run's own trace, so that a man who stands, and is not drawn, is seen too"""
    from flick import bl; d = f'{B}cs-{n}/{s}'; L = SC[s][1]; S = sy(open(d + '/tree').read().strip() + '/build/min/e/symbols.txt') if os.path.exists(d + '/tree') else sy(f'{B}tree-{n}/build/min/e/symbols.txt'); t = np.fromfile(d + '/trace', 'u1'); m = t.size // 0x459
    sh, g = bl(d + '/sh.bin', 8), bl(d + '/g.bin', 4)
    if m < L or sh is None or g is None: return None
    t = t[:m * 0x459].reshape(m, 0x459).astype(int); b = S['game_time'] + 1; v = lambda k: t[:L, 0xE0 + S['object_stack_' + k] - b]; o = len(g[0]) - os.path.getsize(d + '/fields.bin') // 2; G = g[0].astype(np.int64)[np.clip(np.arange(L) + o + 1, 0, len(g[0]) - 1)]
    w = sh[1].astype(int); w = (w[:, 0::2] + 256 * w[:, 1::2])[:, :2]; q = np.clip(np.searchsorted(sh[0].astype(np.int64), G) - 1, 0, len(w) - 1); gg = g[1].astype(int)[np.clip(np.arange(L) + o + 1, 0, len(g[0]) - 1)]
    return w[q], np.stack([(gg[:, 0] + 256 * gg[:, 1]) >> 5, ((gg[:, 2] + 256 * gg[:, 3]) >> 3) & ~1], 1), np.stack([(v('x') * 256 + v('x_low')) >> 4, (v('y') * 256 + v('y_low')) >> 3], 1), 0, L
def share(m, w): x, y = m[:, 0] - 2 * w[:, 0], m[:, 1] - w[:, 1]; return np.clip(np.minimum(x + 10, 112) - np.maximum(x, 0), 0, 10) / 10 * np.clip(np.minimum(y + 24, 128) - np.maximum(y, 0), 0, 24) / 24
def settle(w, t, ev, tol):          # a far move: loops from the one in which the game's own camera jumped until the window has come to it
    j = ev + int(np.abs(np.diff(t[ev - 1:], axis=0)).max(1).argmax()); z = np.flatnonzero((np.abs(w - t) <= tol).all(1) & (np.arange(len(w)) >= j)); return int(z[0]) - j if len(z) else 999
def judge(N):
    bad = 0
    for s, (pos, n, keys, pk, ev, fr, why) in SC.items():
        a, r = series(N, s), series('fin24', s)
        if a is None or r is None or a[4] - a[3] < n: print(f'{s:10s} NOT WHOLE'); bad += 1; continue
        w, t, m = a[:3]; rw, rt, rm = r[:3]; d = w[-1] - t[-1]; sh, st = share(m[-20:], w[-20:]).min(), share(m[-20:], t[-20:]).min(); still = np.abs(np.diff(w[-20:], axis=0)).sum() and not np.abs(np.diff(rw[-20:], axis=0)).sum(); e, re_ = settle(w, t, ev, (8, 32)), settle(rw, rt, ev, (8, 32))
        mv = any(k in (VL, VR, VU, VD) for k, _, _ in keys); lim = ((8, 32) if mv else (4, 24)) if fr else (16, 48)      # (a view the player has moved: within a square)
        why_ = []
        if abs(d[0]) > lim[0] or abs(d[1]) > lim[1]: why_.append(f'far from the game\'s camera (allowed {lim})')
        if sh < min(st, .98) - .02 and not any(k in (VL, VR, VU, VD) for k, _, _ in keys): why_.append('less of the man than the game\'s camera shows')
        if still and not np.abs(np.diff(t[-20:], axis=0)).sum(): why_.append('still moving')
        if fr and e > re_ + 12: why_.append('late')
        moved = np.abs(rm[-1] - rm[ev]).max()
        if s in ('pushed', 'lifted') and np.abs(rm - rm[50]).max() < 16: why_.append('he was not moved: the scene shows nothing')
        if fr and np.abs(rm[-1] - rm[ev - 1]).max() < 64: why_.append('fin24\'s man did not go anywhere: the scene shows nothing')
        bad += bool(why_)
        print(f'{s:10s} {why}: the man moved {(m[-1] - m[ev - 1]).tolist()} (fin24 {(rm[-1] - rm[ev - 1]).tolist()}); window less game\'s camera {d.tolist()} at rest; he is {sh:.2f} in it ({st:.2f}); ' + (f'there in {e} loops (fin24 {re_})' if fr else '') + f'{"   WRONG: " + ", ".join(why_) if why_ else ""}')
    print('CAMERA PASS' if not bad else f'CAMERA FAIL: {bad} of {len(SC)}'); return bool(bad)
def rec(N):
    """bench/camrec.sh's log: the whole recording (the measuring build: 61 teleports, 78 view keys, deaths, the last flight in the ship): where the window rests, against the game's own camera, and every stretch in which it is far from it"""
    from flick import bl; d = f'{B}cam-{N}'; S = sy(open(d + '/tree').read().strip() + '/build/min/e/symbols.txt'); t = np.memmap(d + '/trace', 'u1', 'r'); m = t.size // 0x459; t = t[:m * 0x459].reshape(m, 0x459); b = S['game_time'] + 1; v = lambda k: np.array(t[:, 0xE0 + S['object_stack_' + k] - b]).astype(int)
    M = np.stack([(v('x') * 256 + v('x_low')) >> 4, (v('y') * 256 + v('y_low')) >> 3], 1); sh, g = bl(d + '/sh.bin', 8), bl(d + '/g.bin', 4); z = bl(d + '/k.bin', 4); K = z[0].astype(np.int64); al = max(range(0, min(40, len(K) - m + 1)), key=lambda q: (z[1][q:q + 3000] == np.array(t[:3000, 0xC7:0xCB])).all(1).sum()); assert (z[1][al:al + m][-3000:] == np.array(t[-3000:, 0xC7:0xCB])[-len(z[1][al:al + m][-3000:]):]).all(1).mean() > .9, 'the log and the trace do not go together'; w = sh[1].astype(int); w = (w[:, 0::2] + 256 * w[:, 1::2])[:, :2]
    W = w[np.clip(np.searchsorted(sh[0].astype(np.int64), K[np.clip(np.arange(m) + al + 1, 0, len(K) - 1)]) - 1, 0, len(w) - 1)]; gg = np.array(t[:, 0xC7:0xCB]).astype(int); T = np.stack([(gg[:, 0] + 256 * gg[:, 1]) >> 5, ((gg[:, 2] + 256 * gg[:, 3]) >> 3) & ~1], 1)
    D = W - T; q = lambda a: np.convolve(np.r_[0, np.abs(np.diff(a, axis=0)).sum(1) > 0], np.ones(20), 'full')[:len(a)] == 0; still = q(T) & q(W); vs, vt = share(M, W), share(M, T)
    print(f'{N}: {m} loops; the camera and the window both still for 20 loops in {still.sum()}: window less camera, across: 1% {np.percentile(D[still, 0], 1):.0f}, half {np.median(D[still, 0]):.0f}, 99% {np.percentile(D[still, 0], 99):.0f}; down: {np.percentile(D[still, 1], 1):.0f}, {np.median(D[still, 1]):.0f}, {np.percentile(D[still, 1], 99):.0f}')
    print(f'  he is not whole in the window in {100 * (vs < .98).mean():.1f}% of loops ({100 * (vt < .98).mean():.1f}% by the camera), gone in {100 * (vs < .02).mean():.1f}% ({100 * (vt < .02).mean():.1f}%)')
    far = (np.abs(D[:, 0]) > 24) | (np.abs(D[:, 1]) > 80); f = np.flatnonzero(far); runs = [] if not len(f) else [(int(r[0]), len(r)) for r in np.split(f, np.flatnonzero(np.diff(f) > 5) + 1)]; long_ = [r for r in runs if r[1] >= 20]
    print(f'  far from it (over 24 columns or 80 lines): {len(f)} loops in {len(runs)} stretches; of 20 loops or more: {len(long_)}'); [print('   ', a, n, 'loops: man', M[a].tolist(), 'camera', T[a].tolist(), 'window', W[a].tolist(), '; at its end', T[a + n - 1].tolist(), W[a + n - 1].tolist()) for a, n in long_[:14]]
    return D, still, vs, vt, W, T, M
if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'list': print(' '.join(SC))
    elif c == 'make': make(*sys.argv[2:5])
    elif c == 'klog': print(f"blog 5 {sys.argv[3]}/k.bin 4 {sy(sys.argv[2] + '/build/min/e/symbols.txt')['process_keys']:x} r:c7:4")
    elif c == 'rec': [rec(n) for n in sys.argv[2:]]
    elif c == 'judge': sys.exit(judge(sys.argv[2]))
