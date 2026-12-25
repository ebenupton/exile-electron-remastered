#!/bin/bash
# profone.sh TREENAME POSITION LOOPS OUT: one B2 position in real time with elkrun's profile (for bench/profone.py)
. "$(dirname "$0")/env.sh"; T=$BS/tree-$1; O=$4; mkdir -p $O; PD=$O/img; python3 $R/bench/mkpos.py $T/build/min/e $R/${POSD:-bench/pos-b2}/$2.pos $PD; cd $R
env KEYS=$R/bench/p20-full.keys.bin KEYOFF=$(($2+1)) BUILD=$PD SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$ELKX_RT PIC=0 MAXBAD=0 PICTMP=$O TRACEOUT=$O/trace FIELDSOUT=$O/fields.bin PCPROF=$O/prof.bin PCPROF0=$O/prof0.bin node $R/bench/h/elkrun.mjs $3 > $O/log 2> $O/err
