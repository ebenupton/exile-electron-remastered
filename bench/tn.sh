#!/bin/bash
# tn.sh NAME [v]: timing-neutral whole recording (TN "1 30") of tree-NAME[v] -> build/stage/bench/tn-NAME[v]/{tn.trace,gt.bin,tn.log};
# with v: compared with the reference tn-c12 (identical at all 115,570 loops is the logic gate) and the oracle variant otrace-eq.bin
# (the reference data: build/data, check/data/MANIFEST.md; the game_time line against tn-f5's is shown, not judged: it differed at every loop at fin40's install too)
. "$(dirname "$0")/env.sh"; cd $R; python3 check/data.py tn-c12.trace tn-c12.symbols.txt otrace-eq.bin otrace-eq.symbols.txt tn-f5.gt.bin loopkeys.bin otrace.bin world.bin > /dev/null || exit 1; T=$BS/tree-$1$2; V=$BS/tn-$1$2; mkdir -p $V
X=$ELKX_TN; unset ELKCMDS
if [ "$2" = v ]; then   # (the dead-scratch check rides on the gate's run: gate/taint/taint.sh, docs/audits/dead-scratch.md)
  X=$R/build/stage/taint/elkx-taint; [ -x $X ] || gate/taint/mktaint.sh > /dev/null || exit 1
  python3 gate/taint/mkcmd.py $T/build/min/e $V/taint.log > $V/taint.cmds; export ELKCMDS=$V/taint.cmds; fi
BUILD=$T/build/min/e SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$X TN="1 30" PIC=0 PICTMP=$V TRACEOUT=$V/tn.trace GTOUT=$V/gt.bin node $R/gate/h/elkrun.mjs > $V/tn.log 2> $V/tn.err
if [ "$2" = v ]; then
  node gate/h/tracecmp.mjs $V/tn.trace $D/tn-c12.trace $T/build/min/e/symbols.txt $D/tn-c12.symbols.txt 2>&1 | tail -1
  GTA=$V/gt.bin GTB=$D/tn-f5.gt.bin node gate/h/tracecmp.mjs $V/tn.trace $V/tn.trace $T/build/min/e/symbols.txt $T/build/min/e/symbols.txt 2>&1 | tail -2
  EXTRA=0f,10,a4,a5,93,94,b0,b1,b2,b3,71,72 BITS=31:80 node gate/h/tracecmp.mjs $V/tn.trace $D/otrace-eq.bin $T/build/min/e/symbols.txt $D/otrace-eq.symbols.txt 2>&1 | tail -1
fi
if [ "$2" = v ]; then head -1 $V/taint.log; { [ $(sed -n 's/^samples \([0-9]*\) .*/\1/p' $V/taint.log) -ge 115570 ] && ! grep FAULT $V/taint.log; } && echo "TAINT PASS (whole recording)" || echo "TAINT FAIL"; fi
grep -o 'free_cycles [0-9]*' $V/tn.log
