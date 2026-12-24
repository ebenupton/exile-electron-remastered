#!/bin/bash
# gate/posab.sh NAME [BASE]: the 112 underground positions timing-neutral on tree-NAMEv (bench/vbuild.sh NAME) and each trace against
# tree-BASEv's (default base: run once, kept): 0 not identical is the gate
R=/Users/ebenupton/exile/port4; BS=$R/build/stage/bench; A=$1; B=${2:-base}; cd $R
[ -f $BS/b2-${B}v-tn/934/trace ] || bench/posset.sh b2 ${B}v tn 4 > /dev/null
bench/posset.sh b2 ${A}v tn 6 > /dev/null
O=$BS/posab-$A-$B.txt; : > $O; nl=0; bad=0
for e in $(tr ' ' '\n' < bench/gate-list.txt | grep :); do L=${e%%:*}
  o=$(node gate/h/tracecmp.mjs $BS/b2-${A}v-tn/$L/trace $BS/b2-${B}v-tn/$L/trace $BS/tree-${A}v/build/min/e/symbols.txt $BS/tree-${B}v/build/min/e/symbols.txt 2>&1 | tail -1)
  na=$(( $(stat -f %z $BS/b2-${A}v-tn/$L/trace) / 0x459 )); nb=$(( $(stat -f %z $BS/b2-${B}v-tn/$L/trace) / 0x459 ))
  echo "$L ($na / $nb loops): $o" >> $O; nl=$((nl + nb))
  { echo "$o" | grep -q "IDENTICAL at every loop" && [ $na = $nb ]; } || bad=$((bad + 1))
done
[ $nl = 34382 ] || bad=$((bad + 1))      # (the reference itself whole)
echo "posab $A $B: 112 positions, $nl loops; $bad not identical (or of another length)" | tee -a $O
