#!/bin/bash
# lcyc.sh TREE: the logic's own cycles: 38 of the 112 positions in real time on tree-TREE (a VWM=1 tree: the same game in every build) with the
# per-PC profile; prints executions and 2 MHz cycles in the game bank and in main memory's cold area (the engine's banks and waits left out)
. /Users/ebenupton/exile/port4/build/stage/gt-by/bench/env.sh; T=$BS/tree-$1; SET=$BS/lc-$1; rm -rf $SET; mkdir -p $SET; cd $R
one() { L=$1; n=$2; O=$SET/$L; mkdir -p $O; PD=$O/img; python3 $R/bench/mkpos.py $T/build/min/e $R/bench/pos-b2/$L.pos $PD || exit 1
  env KEYS=$R/bench/p20-full.keys.bin KEYOFF=$((L+1)) BUILD=$PD SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$ELKX_RT PIC=0 MAXBAD=0 PICTMP=$O TRACEOUT=$O/trace FIELDSOUT=$O/fields.bin PCPROF=$O/prof.bin PCPROF0=$O/prof0.bin \
    node $R/bench/h/elkrun.mjs $n > $O/log 2> $O/err; rm -f $PD/*; rmdir $PD; rm -f $O/trace; }
i=0
for e in $(tr ' ' '\n' < $R/bench/gate-list.txt | grep :); do i=$((i+1)); [ $((i % 3)) = 1 ] || continue
  while [ $(jobs -rp | wc -l) -ge 6 ]; do sleep 0.5; done
  one ${e%%:*} ${e##*:} &
done; wait
python3 - $SET $T <<'P'
import sys,os,re,numpy as np
D,T=sys.argv[1:3]; tot=np.zeros((16*65536,2),np.float64); loops=0
for L in os.listdir(D):
    d=D+'/'+L
    if not os.path.exists(d+'/prof.bin'): continue
    tot+=np.fromfile(d+'/prof.bin','<u8').reshape(-1,2).astype(np.float64)-np.fromfile(d+'/prof0.bin','<u8').reshape(-1,2).astype(np.float64)
    loops+=len(np.fromfile(d+'/fields.bin','<u2'))-3; os.remove(d+'/prof.bin'); os.remove(d+'/prof0.bin')
np.save(D+'/sum.npy',tot)
S={m.group(1):int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?",open(T+'/build/min/e/symbols.txt').read())}
t=tot.reshape(16,65536,2); g=t[4,0x8000:0xC000]; c=t[:,S['cold_start']:0x2800].sum(axis=0)
print('%s: loops %d; game bank: %.0f executions, %.0f cycles (%.1f a loop); cold area: %.0f executions, %.0f cycles (%.1f a loop); together %.1f cycles a loop'%(os.path.basename(D),loops,g[:,1].sum(),g[:,0].sum()/8,g[:,0].sum()/8/loops,c[:,1].sum(),c[:,0].sum()/8,c[:,0].sum()/8/loops,(g[:,0].sum()+c[:,0].sum())/8/loops))
P
touch $SET/done
