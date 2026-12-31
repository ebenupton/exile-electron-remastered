#!/bin/bash
# mktraces.sh [NAME]: the ten loops' full traces on tree-NAME (fin7) -> build/stage/an-worst/NN/{trace.txt, trace-annot.txt, symbols.txt,
# summary-by-routine.txt, split.json, dump.bin, README.md} (tan.py's outputs); J=n jobs at once (4)
W=$(cd "$(dirname "$0")" && pwd); R=$(cd "$(dirname "$0")/../.." && pwd); A=$R/build/stage/an-worst; NAME=${1:-fin7}; . $(cd "$(dirname "$0")/../.." && pwd)/bench/limit.sh; J=${J:-$EMU}; [ $J -gt $EMU ] && J=$EMU; T=$R/build/stage/bench/tree-$NAME
one() { NN=$1; ID=$2; shift 5; O=$A/$NN; mkdir -p $O
  W10NOTN=1 W10OUT=$A/trw $W/w10one.sh $NAME $NN && mv $A/trw/$NN/trace.txt $A/trw/$NN/dump.bin $O/ && python3 $W/tan.py $T $O/dump.bin $O/trace.txt $O $ID "$*" && rm -rf $A/trw/$NN; }
grep -v '^#' $W/list.txt | awk 'NF' | { while read NN ID L N TAG DESC; do
  while [ $(jobs -rp | wc -l) -ge $(emu $J) ]; do sleep 0.3; done
  one $NN $ID $L $N $TAG $DESC &
done; wait; }; rmdir $A/trw 2>/dev/null; echo "traces done"
