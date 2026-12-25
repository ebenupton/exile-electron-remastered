#!/bin/bash
# gate/reqs.sh NAME...: every particle request the ring takes over the whole recording, timing-neutral on tree-NAMEv: its sixteen bytes, in order, with its loop; and every one dropped at a full ring: who asked, where, on the screen or not (gate/reqs.py compares) -> build/stage/bench/rq-NAME
. "$(dirname "$0")/../bench/env.sh"; cd $R; X=$R/build/stage/outs/elkx-outs; strings $X | grep -q outr || sh gate/outs/mkouts.sh > /dev/null || exit 1
for n in "$@"; do T=$BS/tree-${n}v; V=$BS/rq-$n; mkdir -p $V; python3 gate/reqs.py cmds $T $V > $V/cmds.txt || exit 1; while [ "$(emu 1)" = 0 ]; do sleep 1; done
( TN="1 30" ELKCMDS=$V/cmds.txt BUILD=$T/build/min/e SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$X PIC=0 MAXBAD=0 PICTMP=$V FIELDSOUT=$V/fields.bin node bench/h/elkrun.mjs $LOOPS > $V/log 2> $V/err; echo done >> $V/log ) & sleep 1; done; wait
