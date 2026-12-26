#!/bin/bash
# chset.sh NAME [J]: bench/chblog.py's logs on tree-NAME over the windows and B2 -> build/stage/bench/ch-NAME; then bench/chsee.py
. "$(dirname "$0")/env.sh"; N=$1; J=${2:-$EMU}; T=$BS/tree-$N; S=$BS/ch-$N; mkdir -p $S; export BLOG=chblog.py
for x in "win-all pos-win" "gate-list pos-b2"; do set -- $x; for e in $(tr ' ' '\n' < $R/bench/$1.txt | grep :); do while [ $(jobs -rp | wc -l) -ge $(emu $J) ]; do sleep 0.5; done; ( $R/bench/posrun.sh $S/$2-${e%%:*} $T $R/bench/$2 ${e%%:*} ${e##*:} rt 1; rm -f $S/$2-${e%%:*}/trace ) & done; done; wait
echo "chset $N done"
