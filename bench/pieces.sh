#!/bin/bash
# pieces.sh NAME [J]: the whole playthrough on the PRODUCT build (tree-NAME) in real time, in pieces: from every position of B2 that is a whole thousand (and B4's first) to the next, with
# the loggers -> build/stage/bench/pc-NAME/L/ (bench/flick.py, gate/flick.sh).  A real-time run leaves the recording's course by and by: it is play like the recording's, from 60 places
. "$(dirname "$0")/env.sh"; N=$1; J=${2:-$EMU}; T=$BS/tree-$N; SET=$BS/pc-$N; mkdir -p $SET; echo $T > $SET/tree
LS=$(tr ' ' '\n' < $R/bench/gate-list.txt | grep : | cut -d: -f1 | grep -E '000$' | sort -n); set -- $LS
while [ $# -gt 0 ]; do L=$1; shift; E=${1:-95071}; n=$((E - L)); [ $n -gt 4000 ] && n=4000
  while [ $(jobs -rp | wc -l) -ge $(emu $J) ]; do sleep 0.5; done
  [ -f $SET/$L/ok ] || { $R/bench/posrun.sh $SET/$L $T $R/bench/pos-b2 $L $n rt 1; rm -f $SET/$L/trace; touch $SET/$L/ok; } &
done; wait; echo "pieces $N done"; touch $SET/done
