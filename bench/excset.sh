#!/bin/bash
# excset.sh NAME...: the long gate's exceptions (bench/long.py EXC): each one's own start (bench/pos-exc: the state at its first loop) given to the build, to fin24 and to fin13: the same loops in all of them -> build/stage/bench/exc-NAME/L
. "$(dirname "$0")/env.sh"; export BLOG=jdblog.py
for n in $* fin24 fin13; do for f in $R/bench/pos-exc/*.pos; do l=$(basename $f .pos); O=$BS/exc-$n/$l; [ "$n" != "$1" ] && [ -f $O/fields.bin ] && continue; while [ "$(emu 1)" = 0 ]; do sleep 0.5; done; $R/bench/posrun.sh $O $BS/tree-$n $R/bench/pos-exc $l 40 rt 1; done; done
