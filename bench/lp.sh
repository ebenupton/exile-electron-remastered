#!/bin/bash
# lp.sh NAME PREV: a logic patch's routine: build everything, the VWM=1 tree, the 112 positions timing-neutral against base (posab: 0 not
# identical), the 108 windows against PREV and base -> build/stage/bench/lp-NAME.txt
. "$(dirname "$0")/env.sh"; cd $R; N=$1; P=${2:-base}; O=$BS/lp-$N.txt
{ ./build.sh | grep "^bank\|FAILED\|cold free" ; bench/vbuild.sh $N > /dev/null; gate/posab.sh $N | tail -1; bench/wm.sh $N $P; } > $O 2>&1
cat $O
