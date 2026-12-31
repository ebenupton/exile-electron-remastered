#!/bin/bash
# evset.sh NAME [J]: bench/jdblog.py's logs on tree-NAME over fourteen scenes with the longest falls, flights and runs -> build/stage/bench/ev-NAME (for bench/even.py, judder.py while a pacing is being tuned; the whole: bench/jdset.sh)
. "$(dirname "$0")/env.sh"; N=$1; J=${2:-2}; S=$BS/ev-$N; mkdir -p $S; export BLOG=jdblog.py
for l in 74905 75000 3000 17007 66139 58812 58304 31000 72643 55000 73694 68087 21477 43000; do while [ $(jobs -rp | wc -l) -ge $J ] || [ "$(emu 1)" = 0 ]; do sleep 0.6; done; ( $R/bench/posrun.sh $S/$l $BS/tree-$N $R/bench/pos-b2 $l 300 rt 1; rm -f $S/$l/trace ) & sleep 0.6; done; wait; echo "evset $N done"
