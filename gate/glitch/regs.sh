#!/bin/bash
# regs.sh NAME [SCENE:LOOPS...]: every access to a ULA register whose effect hangs on when it falls, where it fell (elkx-h, rhist): tree-NAME over scenes of B2, then the same with a Ferranti ULA's mode value 7 (ELKFERR); the table by regs.py
R=$(cd "$(dirname "$0")/../.." && pwd); cd $R; N=$1; shift; S="$@"; [ -n "$S" ] || S="3000:900 15000:900 40099:900 53000:900 65000:900 72643:900 75000:900 86211:900"; . $R/bench/env.sh
[ -x build/stage/glitch/elkx-h ] || BIN=elkx-h gate/glitch/mk.sh
for f in "" 1; do for e in $S; do L=${e%:*}; O=$R/build/stage/glitch/rh$f-$N/$L; mkdir -p $O; while [ $(jobs -rp | wc -l) -ge $(emu 4) ]; do sleep 0.3; done; EG=elkx-h ELKFERR=$f gate/glitch/run.sh $O $BS/tree-$N $R/bench/pos-b2 $L ${e#*:} "rhist $O/h.txt" & sleep 0.3; done; wait; done
for f in "" 1; do rm -f $R/build/stage/glitch/rh$f-$N/*/trace; done
python3 gate/glitch/regs.py build/stage/glitch/rh-$N build/stage/glitch/rh1-$N
