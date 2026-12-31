#!/bin/bash
# jdset.sh NAME [J]: bench/jdblog.py logs on tree-NAME over the windows and B2 -> build/stage/bench/jd-NAME; then bench/judder.py
. "$(dirname "$0")/env.sh"; N=$1; J=${2:-$EMU}; T=$BS/tree-$N; S=$BS/jd-$N; mkdir -p $S; export BLOG=jdblog.py
for x in "win-all pos-win" "gate-list pos-b2"; do set -- $x; for e in $(tr ' ' '\n' < $R/bench/$1.txt | grep :); do while [ $(jobs -rp | wc -l) -ge $(emu $J) ]; do sleep 0.5; done; ( $R/bench/posrun.sh $S/$2-${e%%:*} $T $R/bench/$2 ${e%%:*} ${e##*:} rt 1; rm -f $S/$2-${e%%:*}/trace ) & done; done; wait
python3 $R/bench/judder.py $S; echo "jdset $N done"
