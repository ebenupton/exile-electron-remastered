#!/bin/bash
# rppt.sh NAME POSDIR N J L...: the playthrough in pieces, for the hot set study: tree-NAME started from POSDIR/L.pos for each L and run N loops of the p20 keys in real time with the study's loggers (RP=1) -> build/stage/bench/pt-NAME/L
. "$(dirname "$0")/env.sh"; NAME=$1; PD=$2; N=$3; J=$4; [ $J -gt $EMU ] && J=$EMU; shift 4; T=$BS/tree-$NAME; SET=$BS/pt-$NAME; mkdir -p $SET; echo $T > $SET/tree
for L in "$@"; do
  while [ $(jobs -rp | wc -l) -ge $(emu $J) ]; do sleep 0.5; done
  RP=1 $R/bench/posrun.sh $SET/$L $T $PD $L $N rt 1 &
done; wait; echo "pt-$NAME done"
