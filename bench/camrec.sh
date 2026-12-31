#!/bin/bash
# camrec.sh NAME: the whole recording in real time on tree-NAMEv (the game's own course) with bench/jdblog.py's logs -> build/stage/bench/cam-NAME: for gate/camera.py rec
. "$(dirname "$0")/env.sh"; cd $R; T=$BS/tree-$1v; V=$BS/cam-$1; mkdir -p $V; echo $T > $V/tree; python3 bench/jdblog.py $T $V > $V/cmds.txt; python3 gate/camera.py klog $T $V >> $V/cmds.txt
while [ "$(emu 1)" = 0 ]; do sleep 1; done
ELKCMDS=$V/cmds.txt BUILD=$T/build/min/e SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$ELKX_RT PIC=0 MAXBAD=0 PICTMP=$V TRACEOUT=$V/trace FIELDSOUT=$V/fields.bin node bench/h/elkrun.mjs > $V/log 2> $V/err; echo done >> $V/log; touch $V/done
