#!/bin/bash
# gate/snd.sh NAME [REF]: the forty sound effects alone (gate/snd/fxcap.py: elkx sndlog) on tree-NAME and their write
# sequence against tree-REF's (default base): every register and value the same in the same order is the gate (times may differ)
R=/Users/ebenupton/exile/port4; PS=/Users/ebenupton/exile/port/build/min/stage; BS=$R/build/stage/bench; O=$R/build/stage/snd; A=$1; B=${2:-base}; mkdir -p $O
for n in $A $B; do [ -f $O/$n/snd.log ] && [ $n = $B ] && [ $O/$n/snd.log -nt $R/gate/snd/fxcap.py ] || TREEDIR=$BS/tree-$n python3 $R/gate/snd/fxcap.py ours $O/$n > $O/$n.log 2>&1; done
python3 $R/gate/snd/sndcmp.py $O/$B/snd.log $O/$A/snd.log | head -4
