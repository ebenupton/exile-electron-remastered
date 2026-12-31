#!/bin/bash
# gate/enter.sh NAME [J]: (E102) every square that enters the spawning view S gets its objects: scripted pans of one to three squares each way, walks, creeps, flights,
# diagonals, falls, climbs, from three B2 places and two of the endgame's (B4: the earthquake), on tree-NAME; each strip and its handlers logged (gate/enter/blog.py);
# every column and row that entered S must have had a strip with the handlers (gate/enter/see.py, seey.py).  "ENTER PASS": none missed.  J at a time (2)
. "$(dirname "$0")/../bench/env.sh"; cd $R; sh emu/variants/build.sh y > /dev/null || exit 1; N=$1; J=${2:-2}; T=$BS/tree-$N; S=$R/build/stage/enter-$N; mkdir -p $S; [ -f $T/build/min/e/symbols.txt ] || { echo "no tree-$N"; exit 1; }
one() { s=$1; d=$2; q=$3; V=$S/$s-$q; [ -f $V/done ] && return; mkdir -p $V; python3 gate/enter/keys.py $s $V/keys.bin; python3 bench/mkpos.py $T/build/min/e bench/$d/$q.pos $V/img; python3 gate/enter/blog.py $T $V > $V/cmds.txt
  ELKCMDS=$V/cmds.txt KEYS=$V/keys.bin KEYOFF=0 BUILD=$V/img SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$R/build/stage/jank/elkx-y PIC=0 MAXBAD=0 PICTMP=$V TRACEOUT=$V/trace FIELDSOUT=$V/fields.bin nice -n 10 node bench/h/elkrun.mjs 290 > $V/log 2> $V/err
  rm -f $V/trace $V/img/*; rmdir $V/img; [ $(stat -f %z $V/fields.bin 2>/dev/null || echo 0) -ge 500 ] && touch $V/done; }
for s in pan1 pan2 pan3 walkr walkl creepr creepl flyr flyl driftr diagup diagdown fall fallslow climb walkr+pan1 flyl+pan1 flyr+pan3; do for p in pos-b2:43000 pos-b2:1000 pos-b2:25000; do
  while [ $(jobs -rp | wc -l) -ge $J ] || [ "$(emu 1)" = 0 ]; do sleep 0.3; done; one $s ${p%:*} ${p#*:} & sleep 0.2; done; done
for s in pan1 pan3 walkl flyr; do for p in pos-b4:95071 pos-b4:97321; do while [ $(jobs -rp | wc -l) -ge $J ] || [ "$(emu 1)" = 0 ]; do sleep 0.3; done; one $s ${p%:*} ${p#*:} & sleep 0.2; done; done; wait
n=$(ls -d $S/*/ | wc -l); d=$(ls $S/*/done 2>/dev/null | wc -l); q=$(python3 -c "
import sys,numpy as np; sys.path.insert(0,'bench'); from flick import bl; import glob
print(sum(int((bl(f,6)[1][:,5] & 0x80).any()) for f in glob.glob('$S/*-9[5-9]*/g.bin') if bl(f,6) is not None))")
c=$(python3 gate/enter/see.py $S/*/ | grep -o "MISSED [0-9]* OF [0-9]*"); r=$(python3 gate/enter/seey.py $S/*/ | grep -o "MISSED [0-9]* OF [0-9]*")
echo "enter $N: $d of $n runs; columns $c; rows $r; runs with the earthquake on: $q"
m=$(( $(echo $c | cut -d' ' -f2) + $(echo $r | cut -d' ' -f2) )); [ $d = $n ] && [ $n -ge 62 ] && [ $m = 0 ] && echo "ENTER PASS ($N)" || echo "ENTER FAIL ($N): $m missed"
