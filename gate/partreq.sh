#!/bin/bash
# gate/partreq.sh NAME: the particles the game asks for over the whole recording, timing-neutral (bench/tn.sh NAME v's own summary): made and dropped together must be 68,123, as in every build from the baseline's on.  They are no part of the state that
# tracecmp compares: P96's first form asked for 1,115 more, 38% more in the thrust scene, with every loop's state identical (2026-12-24).  "PARTREQ PASS"
R=/Users/ebenupton/exile/port4; L=$R/build/stage/bench/tn-${1}v/tn.log; s=$(grep -oE 'requests [0-9]+, dropped \(ring full\) [0-9]+' "$L" | head -1); m=$(echo "$s" | grep -oE '[0-9]+' | head -1); d=$(echo "$s" | grep -oE '[0-9]+' | tail -1); m=${m:-0}; d=${d:-0}
# (2026-12-25: it was made + dropped = 68,123.  "requests" counts those on the screen, taken; the ring is found full before the place is looked at (game/part.6502), so one off the screen, which would have made nothing, counts as dropped too: fin30: 68,123 taken,
# every one there is, and 1 dropped.  So: never more than there are, and none missing that was not dropped)
[ "$m" -le 68123 ] && [ $((m + d)) -ge 68123 ] && [ "$d" -le 68 ] && echo "PARTREQ PASS: $s" || { echo "PARTREQ FAIL: $s: of 68123"; exit 1; }
