#!/bin/bash
# partset.sh NAME [J]: bench/partblog.py's logs on tree-NAME over the windows -> build/stage/bench/part-NAME (then bench/parts.py SETA SETB)
. "$(dirname "$0")/env.sh"; N=$1; J=${2:-$EMU}; T=$BS/tree-$N; S=$BS/part-$N; mkdir -p $S; export BLOG=partblog.py
for e in $(tr ' ' '\n' < $R/bench/win-all.txt | grep :); do while [ $(jobs -rp | wc -l) -ge $(emu $J) ]; do sleep 0.5; done; ( $R/bench/posrun.sh $S/${e%%:*} $T $R/bench/pos-win ${e%%:*} ${e##*:} rt 1; rm -f $S/${e%%:*}/trace ) & done; wait; echo "partset $N done"
