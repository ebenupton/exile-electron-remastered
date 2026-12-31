#!/usr/bin/env python3
"""pvis.py PVIS.txt [FROM [TO]]: the player against the window, from elkrun.mjs's PVIS record (a line a loop, at process_keys:
loop, player x in pixels (16 a square), y in lines (32 a square), width in pixels, height in lines, the window's byte column and
line as it is, the target's (the view the game wants: its screen_start_square), pan x, y (scroll_offset_x, _y), the player's
velocity x, y, the lead (L161C x, y: the smoothed velocity the camera looks ahead by, >> 3 squares), flags, sprite).
The window is 112 pixels (56 byte columns) by 128 lines.  For each loop: is the player's sprite wholly inside the window as it
is, partly, or not at all; and inside the target view; and why not."""
import sys, collections
f = sys.argv[1]; lo = int(sys.argv[2]) if len(sys.argv) > 2 else 0; hi = int(sys.argv[3]) if len(sys.argv) > 3 else 1 << 30
WW, WH = 112, 128
def sgn(v, m): v %= m; return v - m if v >= m // 2 else v
def place(px, py, w, h, wx, wy):
    dx = sgn(px - 2 * wx, 4096); dy = sgn(py - wy, 8192)
    ox = max(0, min(dx + w, WW) - max(dx, 0)); oy = max(0, min(dy + h, WH) - max(dy, 0))
    cls = 'whole' if ox == w and oy == h else 'none' if ox == 0 or oy == 0 else 'partly'
    return cls, dx, dy, WW - dx - w, WH - dy - h
n = 0; C = collections.Counter(); pan = collections.Counter(); still = collections.Counter(); why = collections.Counter(); mt = collections.Counter(); ex = {}
leads = collections.Counter(); dims = collections.Counter(); mtop = []; mbot = []; mleft = []; mright = []
for line in open(f):
    v = list(map(int, line.split()))
    if len(v) < 17 or not lo <= v[0] < hi: continue
    loop, px, py, w, h, wx, wy, tx, ty, ox, oy, vx, vy, lx, ly, fl, spr = v[:17]
    n += 1; pan[(ox, oy)] += 1; dims[(w, h, spr)] += 1; leads[(lx >> 3, ly >> 3)] += 1
    a = place(px, py, w, h, wx, wy); t = place(px, py, w, h, tx, ty)
    st = vx == 0 and vy == 0
    C[('window', a[0])] += 1; C[('target', t[0])] += 1
    if st: still[('window', a[0])] += 1; still[('target', t[0])] += 1
    if ox == 0 and oy == 0 and lx >> 3 == 0 and ly >> 3 == 0: mtop.append(t[2]); mbot.append(t[4]); mleft.append(t[1]); mright.append(t[3])
    if a[0] != 'whole':
        if t[0] == 'whole': k = 'the window behind its target (the target view has it whole)'
        elif ox or oy: k = f'the target view itself (pan {ox},{oy})'
        else: k = f'the target view itself (no pan; lead {lx >> 3},{ly >> 3})'
        why[k] += 1
        if st: why['  of them, the player still'] += 1
        ex.setdefault(k, (loop, a, t, (ox, oy), (lx, ly), (vx, vy)))
    if t[0] != 'whole':
        side = []
        if t[1] < 0: side.append('left')
        if t[3] < 0: side.append('right')
        if t[2] < 0: side.append('top')
        if t[4] < 0: side.append('bottom')
        mt[(tuple(side), (ox, oy), (lx >> 3, ly >> 3))] += 1
print(f'{n} loops ({lo} to {min(hi, loop + 1)}); the player sprite (width px, height lines, sprite): {dims.most_common(4)}')
for k in ('window', 'target'): print(f'  against the {"window as it is" if k == "window" else "target view"}: ' + ', '.join(f'{c} {C[(k, c)]} ({100 * C[(k, c)] / max(n, 1):.2f}%)' for c in ('whole', 'partly', 'none')))
ns = sum(still[('window', c)] for c in ('whole', 'partly', 'none'))
print(f'  the player still (velocity 0, 0): {ns} loops; window: ' + ', '.join(f'{c} {still[("window", c)]}' for c in ('whole', 'partly', 'none')) + '; target: ' + ', '.join(f'{c} {still[("target", c)]}' for c in ('whole', 'partly', 'none')))
print('  not whole on the screen, by cause:'); [print(f'    {k}: {v}') for k, v in sorted(why.items(), key=lambda kv: -kv[1])]
print('  pan offsets (x, y): loops: ' + ', '.join(f'{k}: {v}' for k, v in sorted(pan.items())))
print('  lead (squares x, y): loops: ' + ', '.join(f'{k}: {v}' for k, v in sorted(leads.items())))
if mtop:
    q = lambda a, p: sorted(a)[int(p * (len(a) - 1))]
    print(f'  no pan, no lead ({len(mtop)} loops): the target view\'s margins round the player (least / 5% / median / most): top {min(mtop)} {q(mtop, .05)} {q(mtop, .5)} {max(mtop)}; bottom {min(mbot)} {q(mbot, .05)} {q(mbot, .5)} {max(mbot)}; left {min(mleft)} {q(mleft, .05)} {q(mleft, .5)} {max(mleft)}; right {min(mright)} {q(mright, .05)} {q(mright, .5)} {max(mright)} (pixels across, lines down)')
print('  the target view not whole: by the side(s) it is cut at, pan, lead: ' + '; '.join(f'{k}: {v}' for k, v in mt.most_common(12)))
for k, e in ex.items(): print(f'    first of "{k}": loop {e[0]}: window {e[1]}, target {e[2]}, pan {e[3]}, lead {e[4]}, velocity {e[5]}')
