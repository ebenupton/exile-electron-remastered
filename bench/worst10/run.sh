#!/bin/bash
# run.sh NAME [PREV]: the ten worst loops (list.txt, pos/) on tree-NAME (a snapshot by bench/snap.sh: build/stage/bench/tree-NAME; and
# tree-NAMEv for the timing-neutral figure, if it is there): a line a loop, and with PREV the differences.  See README.md.
# J=n jobs at once (5); KEEP=1 keeps the traces (10-40 MB each) in build/stage/an-worst/w10-NAME/NN.
W=$(cd "$(dirname "$0")" && pwd); R=$(cd "$(dirname "$0")/../.." && pwd); A=$R/build/stage/an-worst; NAME=$1; PREV=$2; . $(cd "$(dirname "$0")/../.." && pwd)/bench/limit.sh; J=${J:-$EMU}; [ $J -gt $EMU ] && J=$EMU
[ -x $A/emu/elkx-w10 ] && [ -x $A/emu/elkx-w10tn ] || $W/mkemu.sh > /dev/null || { echo "mkemu.sh failed"; exit 1; }
[ -d $R/build/stage/bench/tree-$NAME ] || { echo "no tree-$NAME (bench/snap.sh $NAME)"; exit 1; }
for NN in $(grep -v '^#' $W/list.txt | awk 'NF {print $1}'); do
  while [ $(jobs -rp | wc -l) -ge $(emu $J) ]; do sleep 0.3; done
  $W/w10one.sh $NAME $NN &
done; wait
python3 $W/w10tab.py $NAME $PREV
[ -n "$KEEP" ] || rm -f ${W10OUT:-$A/w10-$NAME}/*/trace.txt
