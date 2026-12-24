#!/bin/bash
# flb1.sh NAME: B1 (the whole recording in real time, tree-NAMEv) with the ordinary loggers, for bench/flick.py -> build/stage/bench/fb1-NAME/1/
. "$(dirname "$0")/env.sh"; cd $R; T=$BS/tree-$1v; V=$BS/fb1-$1/1; mkdir -p $V; echo $T > $BS/fb1-$1/tree
python3 $R/bench/mkblog.py $T $V > $V/cmds.txt
ELKCMDS=$V/cmds.txt BUILD=$T/build/min/e SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$ELKX_RT PIC=0 MAXBAD=0 PICTMP=$V TRACEOUT=$V/trace FIELDSOUT=$V/fields.bin node $R/bench/h/elkrun.mjs > $V/log 2> $V/err
rm -f $V/trace; [ ! -f $V/t.bin ] || python3 $R/bench/blmerge.py $V; echo done >> $V/log; touch $BS/fb1-$1/done
