#!/usr/bin/env python3
# rppick.py RANKDIR [ENV=V ...]: each ranking's hot set (hot/mksp.py pick with RANKDIR/hotuse-*.json) against the current one (hot/hotuse.json.orig0, plain budget): what enters and leaves, and the model's gain
import json, subprocess, os, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); RD = (sys.argv + [''])[1]; EXTRA = dict(a.split('=') for a in sys.argv[2:] if '=' in a)
OLD = dict(SP_CAP='0', SP_DEDUP='0', SP_ROOMS='0', SP_LAM='0')      # (hot/mksp.py as it was before the re-pick: HOTBYTES)
def pick(use=None, env={}):
    e = dict(os.environ); e.update(env)
    if use: e['SP_HOTUSE'] = use
    r = subprocess.run(['python3', f'{R}/hot/mksp.py', 'pick'], env=e, capture_output=True, text=True); assert r.returncode == 0, r.stderr[-300:]; return json.loads(r.stdout)
if __name__ == '__main__':
    cur = pick(f'{R}/hot/hotuse.json.orig0', OLD); cs = {tuple(x) for x in cur['hot']}; print(f"current: {len(cs)} images, data {cur['data']}")
    J = json.load(open(f'{RD}/rank.json')); V = {(r['sprite'], r['palette'], r['across']): r for r in J['rows']}
    val = lambda S, w: sum(V[k][w] for k in S if k in V)
    for nm in ('a', 'b', 'bx', 'c', 'd', 'e'):
        p = pick(f'{RD}/hotuse-{nm}.json', EXTRA); ps = {tuple(x) for x in p['hot']}; i = ps - cs; o = cs - ps
        print(f"{nm}: {len(ps)} images, data {p['data']} (+{p['rooms']} in rooms); in {len(i)}, out {len(o)}; the model's gain, cycles a loop, by a / b / c1 / c2 / w1: " + ' '.join(f"{val(i, w) - val(o, w):+.0f}" for w in ('a', 'b', 'c1', 'c2', 'w1')))
        print('   in :', ' '.join(f"{s:02X}.{q:02X}.{a}" for s, q, a in sorted(i))); print('   out:', ' '.join(f"{s:02X}.{q:02X}.{a}" for s, q, a in sorted(o)))
