#!/bin/bash
# pos1.sh NAME L [N]: one underground position timing-neutral on tree-NAMEv against tree-basev's trace (for bisecting a posab failure)
. "$(dirname "$0")/env.sh"; A=$1; L=$2; N=${3:-300}; O=$BS/pos1-$A-$L; rm -rf $O
$R/bench/posrun.sh $O $BS/tree-${A}v $R/bench/pos-b2 $L $N tn > /dev/null
node $R/gate/h/tracecmp.mjs $O/trace $BS/b2-basev-tn/$L/trace $BS/tree-${A}v/build/min/e/symbols.txt $BS/tree-basev/build/min/e/symbols.txt 2>&1 | tail -1 | cut -c1-200
