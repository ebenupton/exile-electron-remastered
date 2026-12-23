#!/usr/bin/env python3
"""boulder.py NAME [SPRITE]: the time round's figures for a large sprite (default &39, the boulder), from runs of tree-NAME on its scenes with BT=1
(bench/mkblog.py; build/stage/bench/bt-NAME/L): the tail's time when its op comes up, what had taken the rest, how far it moves between draws, how many screen bytes
an erase + draw touches and how many really change.  Units are the executor's: 64 cycles of 2 MHz."""
import sys, os, re, numpy as np, collections
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); NM = sys.argv[1]; SPR = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0x39; LG = 0x88 if "'df_tk'" in open(R + '/build/stage/bench/tree-' + NM + '/build/sp/symbols.txt').read() and "'bg_fd'" in open(R + '/build/stage/bench/tree-' + NM + '/build/sp/symbols.txt').read() else 0x84      # (a large image's mark: hot/bf.6502)
sys.argv = ['x', 'none']; sys.path.insert(0, R + '/hot'); import mksp as K
D = f'{R}/build/stage/bench/bt-{NM}'
def bl(f, n):
    rs = 20 + n; r = np.fromfile(f, np.uint8); r = r[:len(r) // rs * rs].reshape(-1, rs); G = r[:, 4:12].copy().view('<u8')[:, 0].astype(np.int64); F = r[:, :4].copy().view('<u4')[:, 0].astype(np.int64)
    k = np.ones(len(G), bool); k[1:] = G[1:] != G[:-1]; return F[k], G[k], r[k][:, 20:].astype(int)
N = ("n", "cl", "wl", "wh", "hc", "r0", "f", "k", "cpl", "cph", "h", "cs")
pct = lambda v: ' '.join(f'{x:6.0f}' for x in np.percentile(v, [0, 10, 25, 50, 75, 90, 100])) if len(v) else '-'
import functools
@functools.lru_cache(None)
def img(odd, pal): r = K.hotrect(SPR, pal, 0, odd); H = len(K.full(SPR)); return [r[i:i + H] for i in range(0, len(r), H)]
PAL = [q[1] for q in K.U if q[0] == SPR][0]
def pix(a, e, odd):
    if not a['n'][e]: return {}
    y = (a['wl'][e] | a['wh'][e] << 8) & 0x1FFF; ud = a['f'][e] & 0x40; I = img(odd, PAL); o = {}
    for c in range(a['n'][e]):
        for l in range(a['hc'][e]):
            r = a['r0'][e] + (-l if ud else l)
            if c < len(I) and 0 <= r < len(I[0]): o[((a['cl'][e] + c) & 255, (y + l) & 0x1FFF)] = I[c][r]
    return o
O = []; per = {}
for l in sorted(os.listdir(D), key=lambda x: int(x) if x.isdigit() else 0):
    d = f'{D}/{l}'
    if not l.isdigit(): continue
    ta, tb, tc = bl(d + '/ta.bin', 2), bl(d + '/tb.bin', 3), bl(d + '/tc.bin', 3); q, f = bl(d + '/bq.bin', sum(int(i.split(':')[2], 16) for i in [x for x in open(d + '/cmds.txt') if '/bq.bin ' in x][0].split()[-1].split(','))), bl(d + '/bf.bin', 4); g = bl(d + '/g.bin', 1); pb = bl(d + '/p.bin', 17)
    m = min(len(q[0]), len(f[0])); cnt = collections.Counter()
    for i in range(m):
        v = q[2][i]; a = {n: v[9 + 32 * j:41 + 32 * j] for j, n in enumerate(N)}; bs = v[5:9]; e = v[3]; hit = []
        for r in (e, e ^ 1):
            lg = a['n'][r] and a['f'][r] & 0x80 and (a['k'][r] & 0xFC) == LG and bs[a['k'][r] & 3] == SPR; co = a['n'][r] and not a['f'][r] & 0x80 and a['h'][r] == 32 and a['n'][r] >= 7
            hit.append('hot' if lg else 'sheet' if co else 'none' if not a['n'][r] else 'other')
        if not ({'hot', 'sheet'} & set(hit)) or 'other' in hit: continue
        G = q[1][i]; t = np.searchsorted(ta[1], G, 'right') - 1; u = np.searchsorted(tb[1], G, 'right') - 1; w = np.searchsorted(tc[1], G, 'right') - 1
        pp = pb[1][(pb[2][:, 0] == v[2]) & (pb[1] < G)]; df = len(v) > 9 + 32 * 12 and v[9 + 32 * 12] == e; x = dict(df=df, wait=(f[1][i] - pp[-1]) / 512 / 624 if len(pp) else 0, tails=int(np.sum((ta[1] > pp[-1]) & (ta[1] <= G))) if len(pp) else 0, real=int(ta[2][t][0]) - (G - ta[1][t]) / 512, scene=l, xb=v[0], start=ta[2][t][0], tick=tb[2][u][0], ljob=tc[2][w][0], late=v[1] != tc[2][w][1], torn=(f[2][i][1] - v[1]) & 255, dur=(f[1][i] - G) / 8, jobs=v[4] - f[2][i][3], room=v[4], kind=tuple(hit), prev=[(int(q[2][z][2]), (f[1][z] - q[1][z]) / 512, int(q[2][z][0])) for z in range(max(0, i - 4), i) if q[1][z] >= tc[1][w]], before=int(np.sum((q[1][:m] >= tc[1][w]) & (q[1][:m] < G))))
        if set(hit) <= {'hot', 'none'}:
            od = [1 if a['k'][r] == LG + 2 else 0 for r in (e, e ^ 1)]; A, B = pix(a, e, od[0]), pix(a, e ^ 1, od[1]); al = set(A) | set(B)
            x.update(touch=len(A) + len(B), wr=sum(b != 0 for b in A.values()) + sum(b != 0 for b in B.values()), union=len(al), diff=sum(A.get(z, 0) != B.get(z, 0) for z in al), both=hit.count('hot') == 2)
            if x['both']:
                s8 = lambda z: (z + 128) % 256 - 128; x['dx'] = 2 * s8(a['cl'][e ^ 1] - a['cl'][e]) + od[1] - od[0]; y = [(a['wl'][r] | a['wh'][r] << 8) & 0x1FFF for r in (e, e ^ 1)]; x['dy'] = (y[1] - y[0] + 4096) % 8192 - 4096
        O.append(x)
P = [x for x in O if x.get('both')]; print(f"{NM}, sprite &{SPR:02X}: {len(O)} ops in {len(set(x['scene'] for x in O))} scenes; images:", collections.Counter(x['kind'] for x in O).most_common()); print('drawn as a difference image:', sum(x['df'] for x in O), 'ops, with a display in them (shears):', sum(x['df'] and x['torn'] > 0 for x in O), '| as a pair or alone:', sum(not x['df'] for x in O), 'ops, with a display in them (gaps):', sum(not x['df'] and x['torn'] > 0 for x in O))
print('scenes:', dict(collections.Counter(x['scene'] for x in O)))
print(f"ops with a display in them: {sum(x['torn'] > 0 for x in O)} (fields {sum(x['torn'] for x in O)}); of the {len(P)} with both images hot: {sum(x['torn'] > 0 for x in P)}")
print('\nunits                                                least    10%    25%    50%    75%    90%   most')
for nm, v in (("the tail's time at its start", [x['start'] for x in O]), ('after the sound tick', [x['tick'] for x in O]), ('after the scroll (L) job', [x['ljob'] for x in O]), ('left in the budget (xb) when its op starts', [x['xb'] for x in O])): print(f'  {nm:48s}', pct(v))
print(f"  {'left by the clock (its tail still under way: ' + str(sum(not x['late'] for x in O)) + ' ops)':48s}", pct([x['real'] for x in O if not x['late']]))
z = [x for x in O if x['xb'] == 0]; print(f"  of the {len(z)} ops started with 0 in the budget: a display had come {sum(bool(x['late']) for x in z)}; else left by the clock", pct([x['real'] for x in z if not x['late']]))
print(f"  shown so many fields after it is published (to the op's end): median {np.median([x['wait'] for x in O]):.2f}, mean {np.mean([x['wait'] for x in O]):.2f}, 90% {np.percentile([x['wait'] for x in O], 90):.2f}; in which tail after it:", dict(sorted(collections.Counter(x['tails'] for x in O).items())))
c = [x for x in P if not x['torn']]
print(f"  {'a hot pair takes (untorn ops: ' + str(len(c)) + ')':48s}", pct([x['dur'] / 64 for x in c])); print(f"  {'line jobs it could still queue at its start':48s}", pct([x['room'] for x in P])); print(f"  {'ops drawn before it in its tail':48s}", pct([x['before'] for x in O]))
print('\nwhere the time went, mean units of 189: the playfield\'s tail %.0f, the tick %.0f, the L job %.0f, ops before it %.0f, left %.0f' % (np.mean([189 - x['start'] for x in O]), np.mean([x['start'] - x['tick'] for x in O]), np.mean([x['tick'] - x['ljob'] for x in O]), np.mean([x['ljob'] - x['xb'] for x in O]), np.mean([x['xb'] for x in O])))
print("kind of tail it falls in (time at the start):", collections.Counter({189: 'no step, no playfield tail', 168: 'nothing prepared', 154: 'step prepared', 124: 'map square made', 0: 'a display had come'}.get(int(x['start']), f"{int(x['start'])}") for x in O).most_common())
print('  ops that would fit if a pair took so many units, by the budget / by the clock:', ', '.join(f'{k}: {100 * np.mean([x["xb"] > k for x in O]):.0f}% / {100 * np.mean([not x["late"] and x["real"] > k for x in O]):.0f}%' for k in (60, 80, 100, 120, 140, 160, 180)))
c = collections.defaultdict(list)
for x in O:
    for sl, du, xb0 in x['prev']: c[sl].append((du, xb0))
print('the ops before it in its tail, by slot (0 is the man):', {k: f'{len(v)} ops, {np.median([z[0] for z in v]):.0f} units median, {np.max([z[0] for z in v]):.0f} most' for k, v in sorted(c.items())})
for lo, hi in ((0, 1), (1, 150), (150, 170), (170, 180), (180, 184), (184, 187), (187, 190)):
    v = [x for x in P if lo <= x['xb'] < hi]
    if v: print(f'  time left {lo}-{hi - 1}: {len(v)} pairs, {sum(x["torn"] > 0 for x in v)} with a display in them; jobs room {np.median([x["room"] for x in v]):.0f}; op length median {np.median([x["dur"] / 64 for x in v]):.0f}; jobs queued {np.median([x["jobs"] for x in v]):.0f}')
print('\nmoves between draws (pixels across, lines down):', collections.Counter((int(x['dx']), int(x['dy'])) for x in P).most_common(24))
print('\nscreen bytes, a pair                                 least    10%    25%    50%    75%    90%   most')
for nm, k in (('read and written over now (both rectangles)', 'touch'), ('of them not empty (written now)', 'wr'), ('in the union of the two', 'union'), ('that really differ', 'diff')): print(f'  {nm:48s}', pct([x[k] for x in P]))
print('  by move:'); mv = collections.defaultdict(list)
for x in P: mv[(abs(int(x['dx'])), abs(int(x['dy'])))].append(x)
for k, v in sorted(mv.items(), key=lambda z: -len(z[1]))[:16]: print(f"    {k[0]} across, {k[1]} down: {len(v):3d} ops, union {np.mean([x['union'] for x in v]):.0f}, differ {np.mean([x['diff'] for x in v]):.0f}, written now {np.mean([x['wr'] for x in v]):.0f}; torn {sum(x['torn'] > 0 for x in v)}")
