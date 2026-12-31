#!/usr/bin/env python3
"""startprove.py NAME make|see: that gate/glitch/start.py's exception holds only where it should, on tree-NAME.  (a) JUMP: real jumps held back by a stall at tile/jsync.6502's pj_go, so that their writes fall in the band, at places each side of the taking and across it: every one must be allowed, or the build is at fault.  (b) LIT: a start written beside the taking in fields that are shown: every one must fail.  Each event is judged by start.py itself, with its four runs"""
import sys, os, re, subprocess, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
R = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../..'); N = sys.argv[1]; Z = f'{R}/build/stage/glitch/pr-{N}'; T = f'{R}/build/stage/bench/tree-{N}'; OFF = (-14, -9, -7, -5, -4, -3, -2, -1, 0, 1, 2, 3, 5, 7, 9); C0 = 155      # (us: the first byte's place from the line's end, 1023; the second follows 5 us after)
PJ = int(re.search(r"'pj_go':(\d+)", open(T + '/build/pf/symbols.txt').read())[1])
def jumps(l):
    W = [tuple(map(int, x.split()[1:])) for x in open(f'{R}/build/stage/glitch/st-{N}/{l}/w.txt') if x[0] == 'W']; o = []; pre = {}
    for i, w in enumerate(W):
        if w[4] == 2 and i + 2 < len(W) and W[i + 2][6] == PJ + 6 and w[2] < 200 and w[0] > C0 + 60 and pre and (pre[2], pre[3]) != (w[5], W[i + 1][5]): o.append(w)
        pre[w[4]] = w[5]
    return o
def runs():
    for l in ('31000', '21477', '72209', '47437', '15000'):
        for w in jumps(l)[-1:]:
            for u in OFF: n = ((312 + w[1]) * 1024 + 16 * u - (w[2] * 1024 + w[3]) + 4) // 8; yield f'jump/{l}-{w[0]}{u:+03d}', l, f'fault {w[0] - 8 - C0} stall 6{PJ:04x} {n}'
    for f, h, a, b in ((400, 40, 'e0', '29'), (700, 100, '40', '22'), (1000, 8, '0', '21')): yield f'lit/31000-{f}', '31000', f'inject {f} {h} {a} {b}'
if sys.argv[2] == 'make':
    P = []
    for d, l, c in runs():
        O = f'{Z}/{d}'
        if os.path.exists(O + '/ok'): continue
        while subprocess.run(['bash', '-c', f'. {R}/bench/env.sh; [ "$(emu 1)" != 0 ]']).returncode: time.sleep(.5)
        P.append(subprocess.Popen(['bash', '-c', f'. {R}/bench/env.sh; EG=elkx-s ELKLATCH=1023 {R}/gate/glitch/run.sh {O} {T} $R/bench/pos-b2 {l} 900 "{c}"; rm -f {O}/trace; touch {O}/ok'])); time.sleep(.4)
    for q in P: q.wait()
    print('made', len(P))
else:
    for k in ('jump', 'lit'): r = subprocess.run(['python3', R + '/gate/glitch/start.py', f'{Z}/{k}'], env={**os.environ, 'TREE': N}, capture_output=True, text=True); open(f'{Z}/{k}.out', 'w').write(r.stdout + r.stderr); print('==', k); print(r.stdout[-6000:], r.stderr[-600:])
