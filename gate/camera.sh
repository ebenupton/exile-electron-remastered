#!/bin/bash
# gate/camera.sh NAME: what the player does that moves the view or depends on it, scripted on the PRODUCT build (tree-NAME) and on fin24, whose window is the game's own camera: gate/camera.py's scenes.  (The view keys: gate/viewkeys.sh; from the disc, by the
# real keys, pause, save, load, a new game: gate/viewflow.py; the whole recording: bench/camrec.sh, gate/camera.py rec)
. "$(dirname "$0")/../bench/env.sh"; cd $R; N=$1; [ -d $BS/tree-$N ] || { echo "CAMERA FAIL: no tree-$N"; exit 1; }
one() { n=$1; s=$2; T=$BS/tree-$n; V=$BS/cs-$n/$s; mkdir -p $V; python3 gate/camera.py make $s $T $V > $V/env.sh || return; . $V/env.sh; python3 bench/mkpos.py $T/build/min/e bench/pos-b2/$POS.pos $V/img; rm -f $V/trace $V/fields.bin; python3 bench/jdblog.py $T $V > $V/cmds.txt
  ELKCMDS=$V/cmds.txt KEYS=$V/keys.bin KEYOFF=0 BUILD=$V/img SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$ELKX_RT PIC=0 MAXBAD=0 PICTMP=$V TRACEOUT=$V/trace FIELDSOUT=$V/fields.bin POKE="$POKE" node bench/h/elkrun.mjs $LOOPS > $V/log 2> $V/err; }
rm -f $BS/cs-$N/*/ok
for n in $N fin24; do for s in ${SCENES:-$(python3 gate/camera.py list)}; do [ "$n" = fin24 ] && [ "$N" != fin24 ] && [ -f $BS/cs-fin24/$s/ok ] && continue
  while [ "$(emu 1)" = 0 ] || [ $(jobs -rp | wc -l) -ge 3 ]; do sleep 0.5; done; ( one $n $s; touch $BS/cs-$n/$s/ok ) & sleep 1; done; done; wait
python3 gate/camera.py judge $N
