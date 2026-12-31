#!/bin/bash
# tailset.sh NAME [J]: bench/tailblog.py's logs on tree-NAME over the windows, B2 and B4 -> build/stage/bench/tt-NAME/{L}; then bench/tailtime.py
. "$(dirname "$0")/env.sh"; N=$1; J=${2:-$EMU}; T=$BS/tree-$N; S=$BS/tt-$N; mkdir -p $S; export BLOG=tailblog.py
for x in "win-all pos-win" "gate-list pos-b2" "b4-list pos-b4"; do set -- $x; for e in $(tr ' ' '\n' < $R/bench/$1.txt | grep :); do lim; ( $R/bench/posrun.sh $S/$2-${e%%:*} $T $R/bench/$2 ${e%%:*} ${e##*:} rt 1; rm -f $S/$2-${e%%:*}/trace ) & done; done; wait
python3 $R/bench/tailtime.py $S; echo "tailset $N done"
