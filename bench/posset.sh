#!/bin/bash
# posset.sh KIND NAME MODE [J]: KIND w (the 108 windows, with the loggers), b2 (112 underground positions), b4 (30 endgame positions)
# on tree-NAME -> build/stage/bench/KIND-NAME[-tn]/L
. "$(dirname "$0")/env.sh"; K=$1; N=$2; M=${3:-rt}; J=${4:-4}; [ $J -gt $EMU ] && J=$EMU; T=$BS/tree-$N
case $K in w) LIST=$R/bench/win-all.txt; PD=$R/bench/pos-win; C=1;; b2) LIST=$R/bench/gate-list.txt; PD=$R/bench/pos-b2; C=;; b4) LIST=$R/bench/b4-list.txt; PD=$R/bench/pos-b4; C=;; esac
[ -n "$LOG" ] && C=1   # (LOG=1: the loggers on b2 / b4 too: bench/late.sh)
[ $M = tn ] && C=
[ -f $T/build/min/e/symbols.txt ] || { echo "no tree-$N"; exit 1; }
SET=$BS/$K-$N${LOG:+-log}; [ $M = tn ] && SET=$SET-tn; mkdir -p $SET; echo $T > $SET/tree
for e in $(tr ' ' '\n' < $LIST | grep :); do L=${e%%:*}; n=${e##*:}
  while [ $(jobs -rp | wc -l) -ge $(emu $J) ]; do sleep 0.5; done
  $R/bench/posrun.sh $SET/$L $T $PD $L $n $M $C &
done; wait; echo "set $K-$N $M done"
