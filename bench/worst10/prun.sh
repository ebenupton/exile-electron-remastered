#!/bin/bash
# prun.sh OUT TREE POSFILE L N MODE [CMDSFILE]: TREE's build started from the position POSFILE (a .pos: bench/mkpos.py) and run N loops of the
# recording's keys from loop L+1 (bench/p20-full.keys.bin), on this bench's emulators (mkemu.sh): MODE rt (elkx-w10, real time) or tn
# (elkx-w10tn, TN "1 30"); CMDSFILE: extra emulator commands (itr, cb, mdump, blog ...) -> OUT/{fields.bin,trace,gt.bin,log,err}
# W10X=path: another emulator (e.g. the stock one, to compare).  Like bench/posrun.sh, which it follows; writes only under OUT.
R=$(cd "$(dirname "$0")/../.." && pwd); EM=$R/build/stage/an-worst/emu
O=$1; T=$2; POS=$3; L=$4; N=$5; MODE=$6; mkdir -p $O; cd $R
PD=$O/img; python3 $R/bench/mkpos.py $T/build/min/e $POS $PD || exit 1
if [ "$MODE" = tn ]; then X=${W10X:-$EM/elkx-w10tn}; TNV="1 30"; else X=${W10X:-$EM/elkx-w10}; TNV=""; fi
[ -n "$7" ] && export ELKCMDS=$7
[ -n "$W10END" ] && export ELKEND=$W10END
env KEYS=$R/bench/p20-full.keys.bin KEYOFF=$((L+1)) BUILD=$PD SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$X ${TNV:+TN="$TNV"} PIC=0 MAXBAD=0 PICTMP=$O TRACEOUT=$O/trace GTOUT=$O/gt.bin FIELDSOUT=$O/fields.bin \
  node $R/bench/h/elkrun.mjs $N > $O/log 2> $O/err
rm -f $PD/*; rmdir $PD; echo done >> $O/log
