#!/bin/bash
# audset.sh NAME [v]: tree-NAME[v] over the windows, B2 and B4 (250 scenes) in real time: every instruction run (elkx's profile, added up: sum.npy) and all memory as each run leaves it (gate/memaudit.py takes it: the bytes unlike the image, by scene) -> build/stage/bench/aud-NAME[v]
. "$(dirname "$0")/env.sh"; cd $R; N=$1$2; T=$BS/tree-$N; S=$BS/aud-$N; mkdir -p $S; echo $T > $S/tree
one() { O=$S/$1-$2; [ -f $O/done ] && return; mkdir -p $O; python3 bench/mkpos.py $T/build/min/e bench/pos-$1/$2.pos $O/img
  env KEYS=$R/bench/p20-full.keys.bin KEYOFF=$(($2+1)) BUILD=$O/img SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$ELKX_RT PIC=0 MAXBAD=0 PICTMP=$O TRACEOUT=$O/trace FIELDSOUT=$O/fields.bin PCPROF=$O/prof.bin MEMDUMP=$O/mem.bin node bench/h/elkrun.mjs $3 > $O/log 2> $O/err
  rm -f $O/trace; python3 gate/memaudit.py take $S $1-$2 && touch $O/done; }
for e in $(tr ' ' '\n' < bench/win-all.txt | grep : | sed 's/^/win:/') $(tr ' ' '\n' < bench/gate-list.txt | grep : | sed 's/^/b2:/') $(tr ' ' '\n' < bench/b4-list.txt | grep : | sed 's/^/b4:/'); do IFS=: read k l n <<< "$e"
  while [ $(jobs -rp | wc -l) -ge 4 ] || [ "$(emu 1)" = 0 ]; do sleep 0.4; done; one $k $l $n & sleep 0.2; done; wait; echo "audset $N done"
