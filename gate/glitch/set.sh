#!/bin/bash
# set.sh NAME [SCENE:LOOPS...]: gate/glitch/run.sh over scenes of B2 (default: sixteen of them) on tree-NAME -> build/stage/glitch/s-NAME/L
R=/Users/ebenupton/exile/port4; . $R/bench/env.sh; cd $R; N=$1; shift; S="$@"; [ -n "$S" ] || S="3000:900 9000:900 15000:900 21477:900 31000:900 40099:900 47437:900 53000:900 58304:900 65000:900 68541:900 72209:900 75000:900 81000:900 86211:900 93000:900"
for e in $S; do L=${e%:*}; [ -f bench/pos-b2/$L.pos ] || continue; while [ $(jobs -rp | wc -l) -ge $(emu 4) ]; do sleep 0.3; done; gate/glitch/run.sh $R/build/stage/glitch/${OUTP:-s}-$N/$L $BS/tree-$N $R/bench/pos-b2 $L ${e#*:} & done; wait; rm -f $R/build/stage/glitch/${OUTP:-s}-$N/*/trace
