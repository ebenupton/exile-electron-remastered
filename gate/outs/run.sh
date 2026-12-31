#!/bin/bash
# run.sh NAME [LOOPS]: tree-NAMEv timing-neutral with the outputs' checksums -> build/stage/outs/NAME-LOOPS.txt
R=$(cd "$(dirname "$0")/../.." && pwd); cd $R; . bench/env.sh; . bench/limit.sh; N=$1; L=${2:-115570}; while [ "$(emu 1)" = 0 ]; do sleep 1; done; T=$BS/tree-${N}v; O=$R/build/stage/outs; V=$O/run-$N-$L; mkdir -p $V; F=$O/$N-$L.txt
python3 gate/outs/outs.py cmds $T $F > $V/cmds.txt || exit 1; echo outq > $V/end.txt
TN="1 30" ELKCMDS=$V/cmds.txt BUILD=$T/build/min/e SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$O/elkx-outs PIC=0 MAXBAD=0 PICTMP=$V FIELDSOUT=$V/fields.bin node bench/h/elkrun.mjs $L > $V/log 2> $V/err; grep -h "@err" $V/err | head -3; head -1 $F
