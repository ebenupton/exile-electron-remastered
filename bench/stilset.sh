#!/bin/bash
# stilset.sh NAME: the scenes of build/stage/bench/lag-NAME in which the window stood still while behind, again with bench/stilblog.py's log -> build/stage/bench/stil-NAME; then bench/stilwhy.py
. "$(dirname "$0")/env.sh"; cd $R; S=$(python3 - $1 <<'P'
import sys, os, numpy as np; sys.path.insert(0, 'bench'); from flick import bl
S = 'build/stage/bench/lag-' + sys.argv[1]; o = []
for l in sorted(os.listdir(S)):
    r = bl(f'{S}/{l}/la.bin', 8)
    if r is None or len(r[0]) < 3: continue
    w = r[1].astype(int); w = w[:, 0::2] + 256 * w[:, 1::2]; dx = abs((w[:, 2] - w[:, 0] + 1024) % 2048 - 1024); dy = abs((w[:, 3] - w[:, 1] + 4096) % 8192 - 4096); b = ((dx + dy) > 0)[:-1] & ((dx < 60) & (dy < 120))[:-1] & ~np.any(np.diff(w[:, :2], axis=0) != 0, axis=1)
    if b.sum(): o.append(l)
print(' '.join(o))
P
); BLOG=stilblog.py bench/lagsome.sh $1 stil-$1 $S; python3 bench/stilwhy.py build/stage/bench/stil-$1
