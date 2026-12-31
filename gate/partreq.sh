#!/bin/bash
# gate/partreq.sh NAME: the particles the game asks for over the whole recording, timing-neutral (bench/tn.sh NAME v's own summary): all 68,123 on the screen must be taken.  They are no part of the state that
# tracecmp compares: P96's first form asked for 1,115 more, 38% more in the thrust scene, with every loop's state identical (2026-12-24).  "PARTREQ PASS"
R=$(cd "$(dirname "$0")/.." && pwd); L=$R/build/stage/bench/tn-${1}v/tn.log; s=$(grep -oE 'requests [0-9]+, dropped \(ring full\) [0-9]+' "$L" | head -1); m=$(echo "$s" | grep -oE '[0-9]+' | head -1); d=$(echo "$s" | grep -oE '[0-9]+' | tail -1); m=${m:-0}; d=${d:-0}
# (2026-12-25: it was made + dropped = 68,123.  "requests" counts those on the screen, taken (pqp_n); the ring is found full before the place is looked at (game/part.6502), so that one off the screen, which would have made nothing, can count as dropped too.  So: every
# one of the 68,123 on the screen taken, that is none of those dropped, and of the others 3 at the most (the coordinator).  gate/reqs.sh shows which they are)
[ "$m" = 68123 ] && [ "$d" -le 3 ] && echo "PARTREQ PASS: $s" || { echo "PARTREQ FAIL: $s: of 68123 on the screen; 3 others dropped at the most"; exit 1; }
