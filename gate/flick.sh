#!/bin/bash
# gate/flick.sh NAME: ZERO FLICKER (round eight, part A), a standing gate: no display may fall inside a sprite op, on the windows, B2, B4 (gate/late.sh's sets), the whole of B1 and the
# playthrough in pieces.  Makes the last two if they are not there.  MAXF: fields allowed (0).  "FLICK PASS"
R=/Users/ebenupton/exile/port4; . $R/bench/env.sh; N=$1; cd $R
[ -f $BS/w-$N/tree ] && [ -d $BS/b2-$N-log ] || gate/late.sh $N
[ -f $BS/fb1-$N/done ] || bench/flb1.sh $N & 
[ -f $BS/pc-$N/done ] || bench/pieces.sh $N $((EMU - 1)) > /dev/null
wait; python3 gate/complete.py $N --need w,b2log,b4log,pieces,b1log || { echo "FLICK FAIL: not every run is whole"; exit 1; }      # (what did not run cannot flicker)
O=$(python3 bench/flick.py $N); echo "$O"
echo "$O" | awk -v m=${MAXF:-0} 'NR > 1 { n++; f += $5; s += $8 } END { if (n == 5 && f + s <= m) print "FLICK PASS"; else { print "FLICK FAIL: " n " sets of 5, " f " fields, " s " sheared"; exit 1 } }'
