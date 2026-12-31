#!/bin/bash
# bt.sh NAME: the boulder's scenes (B2's four) on tree-NAME with bench/boulder.py's loggers -> build/stage/bench/bt-NAME, and its report
cd /Users/ebenupton/exile/port4; . bench/env.sh
for e in 52718 53000 53205 75317; do lim; BT=1 bench/posrun.sh $BS/bt-$1/$e $BS/tree-$1 bench/pos-b2 $e 300 rt 1 & done; wait; python3 bench/boulder.py $1
