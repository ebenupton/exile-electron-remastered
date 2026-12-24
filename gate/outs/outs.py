#!/usr/bin/env python3
"""outs.py cmds TREE FILE: the commands for elkx-outs (gate/outs/mkouts.sh) on a tree.   outs.py cmp A B: two builds' files, channel by channel.  Exit 0: every channel alike.
What a state compare (gate/h/tracecmp.mjs: zero page &00-&DF, the state block) does not see, and the player sees or hears:
  snd     (reported only: a faster build differs) every sound started: its four bytes of data, the channel it got, its distance        sndall  every call, started or not
  plot    every object shown anew, slot by slot, when anything of it changed: sprite, palette, place, way round
  target  the scroll's target, when it changed                water  the eight published bytes of the water levels, when changed
  flash   the screen's flash asked for                        quake  the earthquake flag, when changed
  ask     every particle request (before the screen's edge and a full ring reject any): kind, how many, whose place"""
import sys, re
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
if sys.argv[1] == 'cmds':
    T, F = sys.argv[2:4]; G, S = sy(T + '/build/min/e/symbols.txt'), sy(T + '/build/sp/symbols.txt'); z = lambda n: G[n] if n in G else ZP[n]
    ZP = dict(re.findall(r'^(\w+)\s*=\s*&([0-9A-Fa-f]{2})\b', open(__file__.rsplit('/', 3)[0] + '/game/exile.6502' if '/' in __file__ else 'game/exile.6502', encoding='latin-1').read(), re.M)); ZP = {k: int(v, 16) for k, v in ZP.items()}
    print(f"outs {F} 4 {G['process_keys']:x}"); print(f"outp snd {G['sound_slot_found']:x} 4 - X,Y,i9b.4"); print(f"outp sndall {G['play_sound_out2']:x} 4 - i9b.4")
    print(f"outp plot {S['dw_mark']:x} 5 aa maa.1," + ','.join(f"m{z(n):x}.1{m}" for n, m in (('this_object_sprite', ''), ('this_object_palette', ''), ('this_object_x_low', ''), ('this_object_x', ''), ('this_object_y_low', ''), ('this_object_y', ''), ('this_object_flags', '.c0'))))
    print("outp target 8bf7 6 0 m407.4"); print("outw water 2f08 2f0f 1"); print("outw flash 2f11 2f11 0"); print("outw quake 2f12 2f12 1"); print(f"outp ask {G['pq_push']:x} {4 if G['pq_push'] >= 0x8000 else 0} - A,Y,m{z('this_object_x'):x}.1,m{z('this_object_y'):x}.1")
else:
    rd = lambda f: {l.split()[0]: l.split()[1:] for l in open(f)}; A, B = rd(sys.argv[2]), rd(sys.argv[3]); bad = 0; print(f"{A['loops'][0]} and {B['loops'][0]} loops"); bad += A['loops'] != B['loops']
    for k in A:
        if k == 'loops': continue
        a, b = A[k], B.get(k, ['0', '-']); ok = a[:2] == b[:2]; bad += not ok and k != 'snd'; w = ''
        if not ok:
            p, q = (a + [''])[2].split(','), (b + [''])[2].split(','); w = next((f'first apart in loops {1000 * i} to {1000 * i + 1000}: {x} against {y}' for i, (x, y) in enumerate(zip(p, q)) if x != y), 'apart after the last thousand')
        print(f"  {k:7s} {a[0]:>9s} events {'the same' if ok else ('(a report: channels free up in real time) ' if k == 'snd' else '') + 'NOT THE SAME, against ' + b[0] + '; ' + w}")
    print('OUTS PASS' if not bad else f'OUTS FAIL: {bad}'); sys.exit(bad > 0)
