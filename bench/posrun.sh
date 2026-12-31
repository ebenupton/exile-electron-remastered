#!/bin/bash
# posrun.sh OUT TREE POSDIR L N MODE [CMDS]: TREE's build started from POSDIR/L.pos and run N loops of the p20 keys from loop L+1:
# MODE tn (TN "1 30") or rt (elkx-o4, with CMDS=1 the o4 loggers) -> OUT/{trace,gt.bin,fields.bin,log}
. "$(dirname "$0")/env.sh"; cd $R; O=$1; T=$2; mkdir -p $O; L=$4; N=$5
PD=$O/img; python3 $R/bench/mkpos.py $T/build/min/e $3/$L.pos $PD || exit 1
if [ "$6" = tn ]; then X=$ELKX_TN; TNV="1 30"; else X=$ELKX_RT; TNV=""; fi
if [ -n "$7" ]; then python3 $R/bench/${BLOG:-mkblog.py} $T $O > $O/cmds.txt; export ELKCMDS=$O/cmds.txt; fi
# (TAINT=1, tn mode: on the taint emulator, the bytes of gate/dead-scratch.txt watched: gate/taint/taint.sh)
if [ -n "$TAINT" ]; then X=$R/build/stage/taint/elkx-taint; python3 $R/gate/taint/mkcmd.py $T/build/min/e $O/taint.log > $O/cmds.txt; [ -z "$DEAD" ] || echo "dead $O/dead.txt" >> $O/cmds.txt; export ELKCMDS=$O/cmds.txt; fi
env KEYS=$R/bench/p20-full.keys.bin KEYOFF=$((L+1)) BUILD=$PD SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$X ${TNV:+TN="$TNV"} PIC=0 MAXBAD=0 PICTMP=$O TRACEOUT=$O/trace GTOUT=$O/gt.bin FIELDSOUT=$O/fields.bin \
  node $R/bench/h/elkrun.mjs $N > $O/log 2> $O/err
[ ! -f $O/t.bin ] || python3 $R/bench/blmerge.py $O
rm -f $PD/*; rmdir $PD; echo done >> $O/log
