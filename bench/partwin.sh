#!/bin/bash
# partwin.sh NAME SEED: bench/partset.sh's windows on tree-NAME with the particles' random seed changed (as bench/partseeds.sh) -> build/stage/bench/part-NAMEsSEED
. "$(dirname "$0")/env.sh"; N=$1; s=$2; T=$BS/tree-${N}s$s; [ -d $T ] || { mkdir -p $T/build/min; cp -R $BS/tree-$N/build/min/e $T/build/min/e; cp -R $BS/tree-$N/build/sp $BS/tree-$N/build/pf $T/build/; python3 - $T/build/min/e/AUX.bin $s <<'P'
import sys, random
p, s = sys.argv[1], int(sys.argv[2]); b = bytearray(open(p, 'rb').read()); assert b.count(b'EXIL') == 1; i = b.index(b'EXIL'); b[i:i + 4] = bytes(random.Random(s).randrange(1, 256) for _ in range(4)); open(p, 'wb').write(b)
P
}
$R/bench/partset.sh ${N}s$s 4
