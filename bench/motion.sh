#!/bin/bash
# motion.sh NAME [SCENE:POS...]: bench/motion.py's scenes on tree-NAME (the product), with bench/jankblog.py's logs -> build/stage/bench/mo-NAME/SCENE-POS (bench/jank.py); SHOTS=1: every displayed field too (bench/mkshots.sh's emulator)
. "$(dirname "$0")/env.sh"; cd $R; N=$1; shift; T=$BS/tree-$N; [ -d $T ] || exit 1
one() { s=${1%:*}; q=${1#*:}; V=$BS/${MOUT:-mo}-$N/$s-$q; mkdir -p $V; python3 bench/motion.py make $s $V/keys.bin; python3 bench/mkpos.py $T/build/min/e bench/pos-b2/$q.pos $V/img; python3 bench/${MBLOG:-jankblog.py} $T $V > $V/cmds.txt; X=$ELKX_RT; [ -n "$SHOTS" ] && { X=$R/build/stage/jank/elkx-shots; echo "shots $V/shots.bin" >> $V/cmds.txt; }
  ELKCMDS=$V/cmds.txt KEYS=$V/keys.bin KEYOFF=0 BUILD=$V/img SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$X PIC=0 MAXBAD=0 PICTMP=$V TRACEOUT=$V/trace FIELDSOUT=$V/fields.bin node bench/h/elkrun.mjs ${LOOPS:-280} > $V/log 2> $V/err; rm -f $V/trace $V/img/*; rmdir $V/img; }
for e in ${*:-$(python3 bench/motion.py list)}; do while [ $(jobs -rp | wc -l) -ge 4 ] || [ "$(emu 1)" = 0 ]; do sleep 0.3; done; one $e & sleep 0.2; done; wait; echo "motion $N done"
