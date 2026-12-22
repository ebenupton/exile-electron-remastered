#!/bin/bash
# rpb1.sh NAME: B1 (the whole recording in real time on tree-NAMEv) with the hot set study's loggers (RP=1 bench/mkblog.py) -> build/stage/bench/rpb1-NAME/{q,f,b,c,g,..}.bin, fields.bin
. "$(dirname "$0")/env.sh"; cd $R; T=$BS/tree-$1v; V=$BS/rpb1-$1; mkdir -p $V
RP=1 python3 $R/bench/mkblog.py $T $V > $V/cmds.txt
ELKCMDS=$V/cmds.txt BUILD=$T/build/min/e SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$ELKX_RT PIC=0 MAXBAD=0 PICTMP=$V TRACEOUT=$V/trace FIELDSOUT=$V/fields.bin node $R/bench/h/elkrun.mjs > $V/log 2> $V/err
rm -f $V/trace; echo done >> $V/log; touch $V/done
