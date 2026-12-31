#!/bin/sh
# check/timing.sh N: the playback reader takes exactly the keyboard scan's 248 cycles on every path it takes: the demo's banks
# played for N loops on the harness's start (demo/play.mjs --tlog), every read's time from lw_kbd to lw_ks by its path.
set -eu
cd "$(dirname "$0")/.."
N=${1:-3000}
node demo/play.mjs build/demo/final "$N" build/check/timing.loops.bin --tlog > build/check/timing.txt
python3 - <<'P'
import json
p = json.load(open('build/demo/final/paths.json')); bad = {k: v for k, v in p.items() if not k.endswith(' 248')}
for k, v in sorted(p.items()): print('%-24s %d reads' % (k, v))
print('every path 248 cycles' if not bad else 'NOT 248: %s' % bad); raise SystemExit(1 if bad else 0)
P
