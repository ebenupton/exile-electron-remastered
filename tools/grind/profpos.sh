#!/bin/bash
# profpos.sh KIND(b2|b4): the positions of KIND on tree-by0 in real time with the per-PC profile -> build/stage/bench/pp-KIND/sum.npy (loops in meta.npy)
. /Users/ebenupton/exile/port4/build/stage/gt-by/bench/env.sh; K=$1; T=$BS/tree-by0; SET=$BS/pp-$K; mkdir -p $SET
case $K in b2) LIST=$R/bench/gate-list.txt; PD0=$R/bench/pos-b2;; b4) LIST=$R/bench/b4-list.txt; PD0=$R/bench/pos-b4;; esac
one() { L=$1; n=$2; O=$SET/$L; mkdir -p $O; PD=$O/img; python3 $R/bench/mkpos.py $T/build/min/e $PD0/$L.pos $PD || exit 1
  env KEYS=$R/bench/p20-full.keys.bin KEYOFF=$((L+1)) BUILD=$PD SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$ELKX_RT PIC=0 MAXBAD=0 PICTMP=$O TRACEOUT=$O/trace FIELDSOUT=$O/fields.bin PCPROF=$O/prof.bin PCPROF0=$O/prof0.bin \
    node $R/bench/h/elkrun.mjs $n > $O/log 2> $O/err; rm -f $PD/*; rmdir $PD; rm -f $O/trace; }
cd $R
for e in $(tr ' ' '\n' < $LIST | grep :); do
  while [ $(jobs -rp | wc -l) -ge 6 ]; do sleep 0.5; done
  one ${e%%:*} ${e##*:} &
done; wait
python3 - $SET <<'P'
import sys,os,numpy as np
D=sys.argv[1]; tot=np.zeros((16*65536,2),np.float64); loops=0
for L in os.listdir(D):
    d=D+'/'+L
    if not os.path.exists(d+'/prof.bin'): continue
    a=np.fromfile(d+'/prof.bin','<u8').reshape(-1,2).astype(np.float64); b=np.fromfile(d+'/prof0.bin','<u8').reshape(-1,2).astype(np.float64)
    tot+=a-b; loops+=len(np.fromfile(d+'/fields.bin','<u2'))-3
    os.remove(d+'/prof.bin'); os.remove(d+'/prof0.bin')
np.save(D+'/sum.npy',tot); np.save(D+'/meta.npy',np.array([loops]))
print(D,'loops',loops)
P
touch $SET/done
