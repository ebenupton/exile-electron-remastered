#!/bin/bash
# gate/taint/taint.sh NAME [whole|pos|all] [ADDR,...]: the dead-scratch check (docs/audits/dead-scratch.md) on tree-NAMEv: every byte of
# gate/dead-scratch.txt (or those given) is tainted at every sample of the trace (process_keys), a write clears it, a read before the
# next write is a FAULT.  whole: the 115,570 loops; pos: the 112 underground (B2) and 30 endgame (B4) positions.  "TAINT PASS" is the gate.
R=/Users/ebenupton/exile/port4; . $R/bench/env.sh; N=$1; W=${2:-all}; A=$3; cd $R; T=$BS/tree-${N}v; O=$R/build/stage/taint/$N; mkdir -p $O; rm -f $O/*.log; bad=0
[ -x build/stage/taint/elkx-taint ] || gate/taint/mktaint.sh > /dev/null || exit 1
if [ $W != pos ]; then
  python3 gate/taint/mkcmd.py $T/build/min/e $O/whole.log $A > $O/cmds.txt; [ -s $O/cmds.txt ] || { echo "TAINT: nothing listed"; exit 0; }
  ELKCMDS=$O/cmds.txt BUILD=$T/build/min/e SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$R/build/stage/taint/elkx-taint TN="1 30" PIC=0 PICTMP=$O TRACEOUT=$O/tn.trace GTOUT=$O/gt.bin node gate/h/elkrun.mjs $LOOPS > $O/run.out 2> $O/run.err
  n=$(sed -n 's/^samples \([0-9]*\) .*/\1/p' $O/whole.log); want=$(( ${LOOPS:-115570} / 10 * 10 )); echo "whole recording: $(head -1 $O/whole.log)"; grep FAULT $O/whole.log
  { [ "${n:-0}" -ge $want ] && ! grep -q FAULT $O/whole.log; } || bad=1
fi
if [ $W != whole ]; then
  for K in b2:gate-list.txt:pos-b2 b4:b4-list.txt:pos-b4; do k=${K%%:*}; r=${K#*:}
    for e in $(tr ' ' '\n' < bench/${r%%:*} | grep :); do L=${e%%:*}
      while [ $(jobs -rp | wc -l) -ge $(emu) ]; do sleep 0.3; done
      TAINT=1 bench/posrun.sh $O/$k/$L $T $R/bench/${r##*:} $L ${e##*:} tn & done; wait
    np=$(ls -d $O/$k/[0-9]* | wc -l); nl=$(ls $O/$k/*/taint.log 2>/dev/null | wc -l); f=$(cat $O/$k/*/taint.log | grep -c FAULT)
    echo "$k: $np positions, $nl checked, $(cat $O/$k/*/taint.log | awk '/^samples/{s+=$2; r+=$6; w+=$8} END{print s" samples, "r" reads, "w" writes"}'); $f faults"; cat $O/$k/*/taint.log | grep FAULT | sed 's/: .*//' | sort | uniq -c | head -20
    ns=$(cat $O/$k/*/taint.log | awk '/^samples/{s+=$2} END{print s+0}'); [ $k = b2 ] && wn=34350 || wn=4490      # (34,360 and 4,500 when every scene is played to its end)
    [ $ns -ge $wn ] || { echo "  $k: only $ns samples: not every scene whole"; bad=1; }
    { [ $np -eq $nl ] && [ $f -eq 0 ]; } || bad=1; rm -f $O/$k/*/trace; done
fi
[ $bad = 0 ] && echo "TAINT PASS" || { echo "TAINT FAIL"; exit 1; }
