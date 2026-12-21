#!/bin/bash
# lpq.sh PREV NAME:PATCH...: for each, apply build/stage/lp/apply.py PATCH (skipped if PATCH is "-"), build, keep the source as
# build/stage/lp/NAME.6502, snapshot tree-NAME and tree-NAMEv; then, for each in turn, posab and the windows against the one before
# -> build/stage/bench/lp-NAME.txt.  Stops at the first build that fails (the source restored to the last good one).
. "$(dirname "$0")/env.sh"; cd $R; P=$1; shift; OK=""
for e in "$@"; do N=${e%%:*}; X=${e##*:}; cp game/exile.6502 build/stage/lp/before-$N.6502
  [ "$X" = "-" ] || python3 build/stage/lp/apply.py $X > $BS/lp-$N.txt 2>&1 || { echo "apply $X failed" | tee -a $BS/lp-$N.txt; cp build/stage/lp/before-$N.6502 game/exile.6502; break; }
  ./build.sh > $BS/lp-$N.b 2>&1 || { echo "build $N FAILED"; tail -8 build/b-min.log | cut -c1-200; cp build/stage/lp/before-$N.6502 game/exile.6502; ./build.sh > /dev/null 2>&1; break; }
  grep "^bank\|cold free" $BS/lp-$N.b >> $BS/lp-$N.txt; cp game/exile.6502 build/stage/lp/$N.6502; bench/snap.sh $N > /dev/null; bench/vbuild.sh $N > /dev/null; OK="$OK $N"; done
echo "trees made:$OK" > $BS/lpq.ready
for N in $OK; do { gate/posab.sh $N | tail -1; NOSNAP=1 bench/wm.sh $N $P; } >> $BS/lp-$N.txt 2>&1; P=$N; done
for N in $OK; do echo "== $N"; cat $BS/lp-$N.txt | cut -c1-200; done
