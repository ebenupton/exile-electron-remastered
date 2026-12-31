#!/bin/bash
# audrec.sh NAME: the whole recording in real time on tree-NAMEv (the build the state gates compare) with the instructions run and the memory left -> build/stage/bench/audrec-NAMEv/rec (gate/memaudit.py, gate/paths.py)
. "$(dirname "$0")/env.sh"; cd $R; T=$BS/tree-$1v; S=$BS/audrec-$1v; O=$S/rec; mkdir -p $O; echo $T > $S/tree; while [ "$(emu 1)" = 0 ]; do sleep 1; done
BUILD=$T/build/min/e SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$ELKX_RT PIC=0 MAXBAD=0 PICTMP=$O TRACEOUT=$O/trace FIELDSOUT=$O/fields.bin PCPROF=$O/prof.bin MEMDUMP=$O/mem.bin node bench/h/elkrun.mjs > $O/log 2> $O/err; rm -f $O/trace; python3 gate/memaudit.py take $S rec; touch $S/done
