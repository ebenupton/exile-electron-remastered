#!/bin/bash
# survey.sh NAME J KIND...: the survey behind PICK.md: tree-NAME in real time on elkx-w10 with mkfeat.py's loggers, from every position of
# KIND: w (the 108 windows), b2, b4, pt (the playthrough's 99 pieces: 1000 loops from the position at every 1000th loop: bench/pos-b2's and
# build/stage/an-worst/pos's) -> build/stage/an-worst/sv-NAME/KIND/L/{fields.bin,trace,cb.bin,st.bin,s.bin,e.bin,p.bin}
R=$(cd "$(dirname "$0")/../.." && pwd); A=$R/build/stage/an-worst; W=$R/bench/worst10; NAME=$1; J=$2; shift 2; T=$R/build/stage/bench/tree-$NAME; SV=$A/sv-$NAME
mkdir -p $SV/cbm; [ -f $SV/dump.bin ] || { echo "no $SV/dump.bin (an mdump of this tree)"; exit 1; }
one() { O=$SV/$1/$2; mkdir -p $O; python3 $W/mkfeat.py $T $SV/dump.bin $O $SV/cbm && $W/prun.sh $O $T $3 $2 $4 rt $O/cmds.txt; }
python3 $W/mkfeat.py $T $SV/dump.bin $SV/cbm $SV/cbm
for K in "$@"; do
  case $K in w) LIST=$(tr ' ' '\n' < $R/bench/win-all.txt | grep :); PD=$R/bench/pos-win;; b2) LIST=$(tr ' ' '\n' < $R/bench/gate-list.txt | grep :); PD=$R/bench/pos-b2;; b4) LIST=$(tr ' ' '\n' < $R/bench/b4-list.txt | grep :); PD=$R/bench/pos-b4;;
    pt) LIST=$(for L in $(seq 1000 1000 99000); do echo $L:1000; done); PD=;; esac
  for e in $LIST; do L=${e%%:*}; n=${e##*:}; P=$PD/$L.pos
    if [ $K = pt ]; then P=$R/bench/pos-b2/$L.pos; [ -f $P ] || P=$A/pos/$L.pos; fi
    [ -f $P ] || { echo "no position $L"; continue; }
    [ -f $SV/$K/$L/log ] && grep -q done $SV/$K/$L/log && continue
    . $(cd "$(dirname "$0")/../.." && pwd)/bench/limit.sh; while [ $(jobs -rp | wc -l) -ge $(emu) ]; do sleep 0.5; done
    one $K $L $P $n &
  done
done; wait; echo "survey $NAME $* done"
