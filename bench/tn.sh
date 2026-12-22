#!/bin/bash
# tn.sh NAME [v]: timing-neutral whole recording (TN "1 30") of tree-NAME[v] -> build/stage/bench/tn-NAME[v]/{tn.trace,gt.bin,tn.log};
# with v: compared with the reference clip/tn-c12 (identical at all 115,570 loops is the logic gate) and the oracle variant eq/otrace-eq.bin
. "$(dirname "$0")/env.sh"; cd $R; T=$BS/tree-$1$2; V=$BS/tn-$1$2; mkdir -p $V
BUILD=$T/build/min/e SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$ELKX_TN TN="1 30" PIC=0 PICTMP=$V TRACEOUT=$V/tn.trace GTOUT=$V/gt.bin node $R/gate/h/elkrun.mjs > $V/tn.log 2> $V/tn.err
if [ "$2" = v ]; then
  node gate/h/tracecmp.mjs $V/tn.trace $PS/clip/tn-c12/tn.trace $T/build/min/e/symbols.txt $PS/clip/tree-c12/build/min/e/symbols.txt 2>&1 | tail -1
  GTA=$V/gt.bin GTB=$PS/pm/tn-f5/gt.bin node gate/h/tracecmp.mjs $V/tn.trace $V/tn.trace $T/build/min/e/symbols.txt $T/build/min/e/symbols.txt 2>&1 | tail -2
  EXTRA=0f,10,a4,a5,93,94,b0,b1,b2,b3,71,72 BITS=31:80 node gate/h/tracecmp.mjs $V/tn.trace $PS/eq/otrace-eq.bin $T/build/min/e/symbols.txt $PS/eq/tree-oq/build/min/o/symbols.txt 2>&1 | tail -1
fi
grep -o 'free_cycles [0-9]*' $V/tn.log
