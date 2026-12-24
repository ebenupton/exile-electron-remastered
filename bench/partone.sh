#!/bin/bash
# partone.sh NAME SCENE SEED0 SEED1: one window (bench/win-all.txt's SCENE) on tree-NAME with each of the particles' seeds SEED0..SEED1 -> build/stage/bench/part1-NAME-SCENE/SEED (makes no copy of the tree but the state's banks)
. "$(dirname "$0")/env.sh"; N=$1; L=$2; S=$BS/part1-$N-$L; mkdir -p $S; n=$(tr ' ' '\n' < $R/bench/win-all.txt | grep "^$L:" | cut -d: -f2)
for s in $(seq $3 $4); do T=$BS/tree-p1$N; D=$T-$s; [ -d $D ] || { mkdir -p $D/build/min; cp -R $BS/tree-$N/build/min/e $D/build/min/e; ln -s $BS/tree-$N/build/sp $D/build/sp; ln -s $BS/tree-$N/build/pf $D/build/pf; python3 - $D/build/min/e/AUX.bin $s <<'P'
import sys, random
p, s = sys.argv[1], int(sys.argv[2]); b = bytearray(open(p, 'rb').read()); assert b.count(b'EXIL') == 1; i = b.index(b'EXIL'); b[i:i + 4] = bytes(random.Random(s).randrange(1, 256) for _ in range(4)); open(p, 'wb').write(b)
P
}
  while [ $(jobs -rp | wc -l) -ge $(emu 4) ]; do sleep 0.5; done; ( BLOG=partblog.py $R/bench/posrun.sh $S/$s $D $R/bench/pos-win $L $n rt 1 > /dev/null 2>&1 ) & done; wait; echo "partone $N $L done"
