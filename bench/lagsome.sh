#!/bin/bash
# lagsome.sh NAME OUT SCENE...: bench/lagset.sh's log on tree-NAME for some scenes (pos-win-L, pos-b2-L as it names them) -> build/stage/bench/OUT (new)
. "$(dirname "$0")/env.sh"; N=$1; S=$BS/$2; shift 2; T=$BS/tree-$N; mkdir -p $S; export BLOG=${BLOG:-lagblog.py}
for x in "$@"; do L=${x##*-}; D=${x%-*}; F=$R/bench/$([ $D = pos-win ] && echo win-all || echo gate-list).txt; n=$(tr ' ' '\n' < $F | grep "^$L:" | cut -d: -f2)
  while [ $(jobs -rp | wc -l) -ge $(emu 4) ]; do sleep 0.5; done; ( $R/bench/posrun.sh $S/$x $T $R/bench/$D $L $n rt 1 > /dev/null 2>&1 ) & done; wait
