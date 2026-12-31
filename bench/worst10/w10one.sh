#!/bin/bash
# w10one.sh NAME NN: one of the ten on tree-NAME -> build/stage/an-worst/w10-NAME/NN/{rt/..., trace.txt, dump.bin, tn/..., tn.cb}
#   real time: tree-NAME from the loop's position, THE loop (the N-th main_loop fetch to the next) traced;
#   timing-neutral: tree-NAMEv (the VWM=1 build) from the same position on the TN emulator ("1 30"), the foreground's nominal cycles
#   of every main_loop iteration (cb at main_loop).
R=$(cd "$(dirname "$0")/../.." && pwd); A=$R/build/stage/an-worst; W=$R/bench/worst10; NAME=$1; NN=$2
T=$R/build/stage/bench/tree-$NAME; TV=$R/build/stage/bench/tree-${NAME}v
set -- $(grep "^$NN " $W/list.txt); L=$3; N=$4
O=${W10OUT:-$A/w10-$NAME}/$NN; mkdir -p $O
python3 $W/w10cmds.py $T $O $N $((N + 1)) || exit 1
$W/prun.sh $O/rt $T $W/pos/$NN.pos $L $((N + 3)) rt $O/cmds.txt
rm -f $O/rt/trace $O/rt/gt.bin
if [ -d $TV ] && [ -z "$W10NOTN" ]; then
  ML=$(python3 -c "import re;print('%x'%int(re.search(r\"'main_loop':(\d+)\",open('$TV/build/min/e/symbols.txt').read()).group(1)))")
  python3 -c "open('$O/tnmap.bin','wb').write(bytes([1])*(16*65536))"
  echo "cb $O/tn.cb $O/tnmap.bin 4 $ML" > $O/tn.cmds
  W10END=$W/tnend.txt $W/prun.sh $O/tn $TV $W/pos/$NN.pos $L $((N + 3)) tn $O/tn.cmds
  rm -f $O/tn/trace $O/tn/gt.bin $O/tnmap.bin
fi
