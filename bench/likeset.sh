#!/bin/bash
# likeset.sh NAME [J]: tree-NAMEv (the measuring build: the game's own course the same in every build) in real time over B2's 112 positions, with bench/jdblog.py's logs -> build/stage/bench/lk-NAME.  Loop n of a scene is the same loop in every build: bench/like.py A B compares the times
. "$(dirname "$0")/env.sh"; N=$1; J=${2:-2}; S=$BS/lk-$N; mkdir -p $S; export BLOG=jdblog.py
for e in $(tr ' ' '\n' < $R/bench/gate-list.txt | grep :); do while [ $(jobs -rp | wc -l) -ge $J ] || [ "$(emu 1)" = 0 ]; do sleep 0.4; done; ( $R/bench/posrun.sh $S/${e%%:*} $BS/tree-${N}v $R/bench/pos-b2 ${e%%:*} ${e##*:} rt 1; rm -f $S/${e%%:*}/trace ) & sleep 0.3; done; wait; echo "likeset $N done"
