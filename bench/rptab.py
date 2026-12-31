#!/usr/bin/env python3
# rptab.py RANKDIR NAME=use-file-letter[:SP_X=V,...] ...: the re-rank's tables in markdown (for docs/history/repick.md): the model, each ranking's set against the current one, the images' table
import json, sys, os, re
sys.argv, args = sys.argv[:1] + ['none'], sys.argv[1:]; here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here); import rppick as P
sys.path.insert(0, f'{here}/../hot'); import mksp as M
RD = args[0]; J = json.load(open(f'{RD}/rank.json')); V = {(r['sprite'], r['palette'], r['across']): r for r in J['rows']}
# the sprites' names: the object types whose first sprite it is (game/orig.6502's table and object_sprite_lookup); else the type before, "+n"
src = open(f'{here}/../game/orig.6502').read(); types = {}
for m in re.finditer(r'^;;\s+(?:\d+:)?&([0-9a-f]{2})\s+&[0-9a-f]{2} &[0-9a-f]{2}\s+&[0-9a-f]{4} \S+(?: \S+)?\s{2,}(.+?)\s*$', src[src.index('stack objects:'):src.index('.object_sprite_lookup')], re.M): types[int(m.group(1), 16)] = m.group(2).strip()
osl = [int(x, 16) for l in src[src.index('.object_sprite_lookup'):src.index('.object_palette_lookup')].split('\n') if l.strip().startswith('equb') for x in re.findall(r'\$([0-9A-Fa-f]{2})', l.split(';')[0])]
first = {}
for t, s in enumerate(osl): first.setdefault(s, []).append(types.get(t, f'type &{t:02X}'))
def name(s):
    if s < 8: return f'the man, image {s}'
    if s in first: return ' / '.join(dict.fromkeys(first[s]))[:44]
    b = max((x for x in first if x < s), default=None); return '' if b is None else f"{' / '.join(dict.fromkeys(first[b]))[:36]} +{s - b}"
sets = {'now': {tuple(x) for x in P.pick(f'{P.R}/hot/hotuse.json.orig0', P.OLD)['hot']}}; info = {}
for a in args[1:]:
    nm, spec = a.split('=', 1); u, _, env = spec.partition(':'); e = dict(x.split('=') for x in env.split(',') if x); p = P.pick(f'{RD}/hotuse-{u}.json', e); sets[nm] = {tuple(x) for x in p['hot']}; info[nm] = (u, e, p)
val = lambda S, w: sum(V[k][w] for k in S if k in V); cs = sets['now']
print('| set | ranking | images | data bytes | enter | leave | a: mean loop | b: field-weighted | c1: pieces\' worst 1% | c2: worst windows | w1: windows\' worst 1% |\n|---|---|---|---|---|---|---|---|---|---|---|')
for nm, (u, e, p) in info.items():
    S = sets[nm]; i = S - cs; o = cs - S
    print(f"| {nm} | {u} {' '.join(f'{k}={v}' for k, v in e.items())} | {len(S)} | {p['data']}{' + ' + str(p['rooms']) if p['rooms'] else ''} | {len(i)} | {len(o)} | " + ' | '.join(f"{val(i, w) - val(o, w):+.0f}" for w in ('a', 'b', 'c1', 'c2', 'w1')) + ' |')
print()
for nm in info:
    S = sets[nm]; f = lambda L: ', '.join(f"&{s:02X} &{q:02X}{' m' if a else ''}" for s, q, a in sorted(L)) or 'none'
    print(f"**{nm}** enter: {f(S - cs)}.  \n**{nm}** leave: {f(cs - S)}.\n")
keys = sorted(set().union(*sets.values()), key=lambda k: -(V[k]['d'] if k in V else 0) / (M.hotsize(k[0]) + 6))
print('| image | name | bytes | draws: pieces (hot / sheet) | windows (hot / sheet) | a | b | c | d | d a byte | ' + ' | '.join(sets) + ' |\n|---|---|---|---|---|---|---|---|---|---|' + '---|' * len(sets))
for k in keys:
    r = V.get(k, {}); g = lambda n: r.get(n, 0)
    print(f"| &{k[0]:02X} &{k[1]:02X}{' m' if k[2] else ''} | {name(k[0])} | {M.hotsize(k[0]) + 6} | {g('b1_hot')} / {g('b1_sheet')} | {g('win_hot')} / {g('win_sheet')} | {g('a'):.1f} | {g('b'):.1f} | {g('c'):.2f} | {g('d'):.2f} | {g('d') / (M.hotsize(k[0]) + 6):.4f} | " + ' | '.join('in' if k in S else '-' for S in sets.values()) + ' |')
rest = sorted((k for k in V if k not in set().union(*sets.values())), key=lambda k: -V[k]['d'])[:25]
print('\nThe best images in no set (by d):\n\n| image | name | bytes | pieces sheet draws | windows sheet draws | a | b | c | d | d a byte |\n|---|---|---|---|---|---|---|---|---|---|')
for k in rest:
    r = V[k]; g = lambda n: r.get(n, 0); print(f"| &{k[0]:02X} &{k[1]:02X}{' m' if k[2] else ''} | {name(k[0])} | {M.hotsize(k[0]) + 6} | {g('b1_sheet')} | {g('win_sheet')} | {g('a'):.1f} | {g('b'):.1f} | {g('c'):.2f} | {g('d'):.2f} | {g('d') / (M.hotsize(k[0]) + 6):.4f} |")
