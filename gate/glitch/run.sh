#!/bin/bash
# run.sh OUT TREE POSDIR L N [ELKX COMMAND...]: gate/glitch/mk.sh's emulator over N loops from a position, the field log (OUT/g.txt) and any commands (faults, gaddr) given after the start
R=/Users/ebenupton/exile/port4; . $R/bench/env.sh; O=$1; T=$2; L=$4; N=$5; mkdir -p $O; PD=$O/img; python3 $R/bench/mkpos.py $T/build/min/e $3/$L.pos $PD || exit 1
IRQ=$(python3 -c "import re;print('%x'%{m[1]:int(m[2]) for m in re.finditer(r\"'(\w+)':(\d+)L?\",open('$T/build/min/e/symbols.txt').read())}['lw_irq'])")
{ echo "glog $O/g.txt $IRQ"; echo "slog $O/w.txt"; shift 5; for c in "$@"; do echo "$c"; done; } > $O/cmds.txt
env ELKCMDS=$O/cmds.txt KEYS=$R/bench/p20-full.keys.bin KEYOFF=$((L+1)) BUILD=$PD SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$R/build/stage/glitch/${EG:-elkx-g} PIC=0 MAXBAD=0 PICTMP=$O TRACEOUT=$O/trace FIELDSOUT=$O/fields.bin node $R/bench/h/elkrun.mjs $N > $O/log 2> $O/err
rm -f $PD/*; rmdir $PD
