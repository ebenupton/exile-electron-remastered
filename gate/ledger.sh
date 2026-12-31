#!/bin/bash
# ledger.sh NAME: the slot's ledger watched (bench/ledblog.py) over the 220 scenes on tree-NAME and the whole recording on tree-NAMEv -> build/stage/bench/led-NAME; then gate/ledger.py.  The edge seeds have their own watch (gate/edgetest: `ledger')
. "$(dirname "$0")/../bench/env.sh"; cd $R; N=$1; T=$BS/tree-$N; S=$BS/led-$N; mkdir -p $S/b1; export BLOG=ledblog.py
V=$S/b1; W=$BS/tree-${N}v; python3 bench/ledblog.py $W $V > $V/cmds.txt; while [ "$(emu 1)" = 0 ]; do sleep 0.5; done
( ELKCMDS=$V/cmds.txt BUILD=$W/build/min/e SPSYM=$W/build/sp/symbols.txt PFSYM=$W/build/pf/symbols.txt ELKX=$ELKX_RT PIC=0 MAXBAD=0 PICTMP=$V FIELDSOUT=$V/fields.bin node bench/h/elkrun.mjs > $V/log 2> $V/err; echo done >> $V/log ) &
for x in "win-all pos-win" "gate-list pos-b2"; do set -- $x; for e in $(tr ' ' '\n' < $R/bench/$1.txt | grep :); do while [ $(jobs -rp | wc -l) -ge $(emu 4) ]; do sleep 0.5; done; ( $R/bench/posrun.sh $S/$2-${e%%:*} $T $R/bench/$2 ${e%%:*} ${e##*:} rt 1; rm -f $S/$2-${e%%:*}/trace ) & done; done; wait
python3 gate/ledger.py $N
