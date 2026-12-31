#!/bin/bash
# check.sh [NAME]: determinism: each of the ten run three times on tree-NAME (fin7) in real time: the fields of every loop of the run and
# the trace of THE loop must be the same each time -> a line a loop
W=$(cd "$(dirname "$0")" && pwd); R=$(cd "$(dirname "$0")/../.." && pwd); A=$R/build/stage/an-worst; NAME=${1:-fin7}; . $(cd "$(dirname "$0")/../.." && pwd)/bench/limit.sh; J=${J:-$EMU}; [ $J -gt $EMU ] && J=$EMU
for k in 1 2 3; do for NN in $(grep -v '^#' $W/list.txt | awk 'NF {print $1}'); do
  while [ $(jobs -rp | wc -l) -ge $(emu $J) ]; do sleep 0.3; done
  W10NOTN=1 W10OUT=$A/chk$k $W/w10one.sh $NAME $NN &
done; done; wait
for NN in $(grep -v '^#' $W/list.txt | awk 'NF {print $1}'); do
  a=$(md5 -q $A/chk1/$NN/rt/fields.bin)$(md5 -q $A/chk1/$NN/trace.txt); b=$(md5 -q $A/chk2/$NN/rt/fields.bin)$(md5 -q $A/chk2/$NN/trace.txt); c=$(md5 -q $A/chk3/$NN/rt/fields.bin)$(md5 -q $A/chk3/$NN/trace.txt)
  if [ "$a" = "$b" ] && [ "$b" = "$c" ]; then echo "$NN: three runs the same (fields of every loop, the trace of THE loop: $(wc -l < $A/chk1/$NN/trace.txt) lines)"; else echo "$NN: THE RUNS DIFFER"; fi
done; rm -rf $A/chk1 $A/chk2 $A/chk3
