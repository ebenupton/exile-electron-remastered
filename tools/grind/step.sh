#!/bin/bash
# step.sh NAME: snapshot, VWM build, rebuild, posab -> build/stage/log/posab-NAME.out (+ .done)
cd /Users/ebenupton/exile/port4/build/stage/gt-by; N=$1; O=build/stage/log/posab-$N.out; rm -f $O.done
{ ./build.sh | grep -a "cold free\|^bank" ; bench/snap.sh $N; bench/vbuild.sh $N; ./build.sh > /dev/null; gate/posab.sh $N; } > $O 2>&1
cat build/stage/bench/b2-${N}v-tn/*/log | grep -ao 'free_cycles [0-9]*' | awk '{s+=$2} END{printf "free_cycles %d over %d positions\n", s, NR}' >> $O
rm -rf build/stage/bench/b2-${N}v-tn
touch $O.done
