#!/bin/bash
# wm.sh NAME PREV: quick measure: snapshot tree-NAME, the 108 windows only, the four figures against PREV and base
. "$(dirname "$0")/env.sh"; cd $R; N=$1; P=${2:-base}
[ -n "$NOSNAP" ] || bench/snap.sh $N > /dev/null; bench/posset.sh w $N rt 7 > /dev/null
for ref in $P base; do python3 bench/o4an.py $ref $N | awk -v r=$ref '/^mean, random/{a=$NF" "$(NF-1)} /^mean, worst/{b=$NF" "$(NF-1)} /^own worst 1%/{c=$NF" "$(NF-1)} /^own worst 0.1%/{d=$NF" "$(NF-1)} /^ops half drawn/{t=$5" "$6} /^positions never shown/{ns=$5} /^lateness \(all/{la=$NF} /^lateness \(man/{lm=$NF} END{print "vs " r ": rand " a " | worst " b " | 1% " c " | 0.1% " d " | torn " t " never " ns " | late max " la " (man " lm ")" (la > 1 || lm > 1 ? " LATE FAIL" : "")}'; done
