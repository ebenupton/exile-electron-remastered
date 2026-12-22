#!/bin/sh
# targeted.sh [MINUTES]: the shorter runs aimed at each hole (the report's section 3), in parallel, MINUTES each (default 12).
cd "$(dirname "$0")/../.."
M=${1:-12}; L=build/min/edgetest/logs; mkdir -p $L
R="python3 -u gate/edgetest/etrun.py --fields 100000000 --minutes $M"
$R --seed 301 --tag t-h1 --modes osc --objmodes edge,edge,static --edges L,R > $L/t-h1.log 2>&1 &
$R --seed 302 --tag t-h2 --modes osc --objmodes static,static,edge,mover --edges L,R > $L/t-h2.log 2>&1 &
$R --seed 303 --tag t-h3 --modes hfast,walk --pool bigsheet --edges L,R > $L/t-h3.log 2>&1 &
$R --seed 304 --tag t-h4 --modes vfast,vosc,diag --edges T,B,TL,TR,BL,BR > $L/t-h4.log 2>&1 &
$R --seed 305 --tag t-h5 --particles 0.5 --modes osc,walk,vfast --objmodes edge,blink,static > $L/t-h5.log 2>&1 &
wait
