#!/bin/bash
# lagset.sh NAME [J]: bench/lagblog.py's logs on tree-NAME over the windows and B2 -> build/stage/bench/lag-NAME; then bench/lag.py
. "$(dirname "$0")/env.sh"; N=$1; J=${2:-$EMU}; T=$BS/tree-$N; S=$BS/lag-$N; mkdir -p $S; export BLOG=lagblog.py
for x in "win-all pos-win" "gate-list pos-b2"; do set -- $x; for e in $(tr ' ' '\n' < $R/bench/$1.txt | grep :); do while [ $(jobs -rp | wc -l) -ge $(emu $J) ]; do sleep 0.5; done; ( $R/bench/posrun.sh $S/$2-${e%%:*} $T $R/bench/$2 ${e%%:*} ${e##*:} rt 1; rm -f $S/$2-${e%%:*}/trace ) & done; done; wait
python3 $R/bench/lag.py $S; echo "lagset $N done"
