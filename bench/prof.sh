#!/bin/bash
# prof.sh NAME [J]: the 108 windows on tree-NAME in real time with elkx's per-(slot, PC) profile -> build/stage/bench/prof-NAME/L/{prof.bin,prof0.bin}
# (16 MB each: bench/profan.py sums them into prof-NAME/sum.npy and DELETES them)
. "$(dirname "$0")/env.sh"; N=$1; J=${2:-4}; [ $J -gt $EMU ] && J=$EMU; T=$BS/tree-$N; SET=$BS/prof-$N; mkdir -p $SET; echo $T > $SET/tree
one() { L=$1; n=$2; O=$SET/$L; mkdir -p $O; PD=$O/img; python3 $R/bench/mkpos.py $T/build/min/e $R/bench/pos-win/$L.pos $PD || exit 1
  env KEYS=$R/bench/p20-full.keys.bin KEYOFF=$((L+1)) BUILD=$PD SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$ELKX_RT PIC=0 MAXBAD=0 PICTMP=$O TRACEOUT=$O/trace FIELDSOUT=$O/fields.bin PCPROF=$O/prof.bin PCPROF0=$O/prof0.bin \
    node $R/bench/h/elkrun.mjs $n > $O/log 2> $O/err; rm -f $PD/*; rmdir $PD; rm -f $O/trace; }
cd $R
for e in $(tr ' ' '\n' < $R/bench/win-all.txt | grep :); do
  while [ $(jobs -rp | wc -l) -ge $(emu $J) ]; do sleep 0.5; done
  one ${e%%:*} ${e##*:} &
done; wait; echo "prof $N done"
