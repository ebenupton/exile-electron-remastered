#!/bin/bash
# lp.sh NAME PREV: a logic patch's routine: build everything, the VWM=1 tree, the 112 positions timing-neutral against base (posab: 0 not
# identical), the 108 windows against PREV and base -> build/stage/bench/lp-NAME.txt
. "$(dirname "$0")/env.sh"; cd $R; N=$1; P=${2:-base}; O=$BS/lp-$N.txt
{ ./build.sh > $O.b 2>&1 || { cat $O.b; echo "LP ABORT: build failed"; exit 1; }; grep "^bank\|cold free" $O.b; bench/snap.sh $N > /dev/null; bench/vbuild.sh $N > /dev/null; echo "trees made" > $O.ready; gate/posab.sh $N | tail -1; NOSNAP=1 bench/wm.sh $N $P; } > $O 2>&1
cat $O
