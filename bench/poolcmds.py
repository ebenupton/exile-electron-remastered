#!/usr/bin/env python3
"""poolcmds.py NAME: the pool's loggers (hot/bf.6502: asked, filled, found) for tree-NAME -> build/stage/fc-NAME.cmds, for bench/pool.sh"""
import re, sys
import os
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))   # the repository
R = ROOT + '/build/stage/'; T = sys.argv[1]
g = lambda p: {m[1]: int(m[2]) for m in re.finditer(r"'(\w+)':(\d+)L?", open(f'{R}bench/tree-{T}/build/{p}/symbols.txt').read())}
S, G = g('sp'), g('min/e'); h = lambda n: '%x' % S[n]; k = ','.join(f"5:{h(n)}:1" for n in ('q_ks', 'q_kp', 'q_ka', 'q_odd'))
open(f'{R}fc-{T}.cmds', 'w').write('\n'.join([f"blog 0 @/g.bin 4 {G['gfx_sync']:x} r:2f02:1", f"blog 1 @/a.bin 5 {h('bf_get')} {k}", f"blog 2 @/f.bin 5 {h('bf_fill')} {k}", f"blog 3 @/h.bin 5 {h('bg_hit')} 5:{h('q_ks')}:1"]))
