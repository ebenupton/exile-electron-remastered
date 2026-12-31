#!/bin/bash
# gate/snd.sh NAME [REF]: the forty sound effects alone (gate/snd/fxcap.py: elkx sndlog) on tree-NAME and their write
# sequence against tree-REF's (default fin2, the install's reference: its capture committed, check/data snd/fin2/snd.log): every
# register and value the same in the same order is the gate (times may differ)
R=$(cd "$(dirname "$0")/.." && pwd); BS=$R/build/stage/bench; O=$R/build/stage/snd; A=$1; B=${2:-fin2}; mkdir -p $O; sh $R/emu/variants/build.sh snd > /dev/null || exit 1
[ -d $BS/tree-$B ] || { python3 $R/check/data.py snd/$B/snd.log > /dev/null && mkdir -p $O/$B && cp $R/build/data/snd/$B/snd.log $O/$B/snd.log && touch $O/$B/snd.log; }
for n in $A $B; do [ -f $O/$n/snd.log ] && [ $n = $B ] && [ $O/$n/snd.log -nt $R/gate/snd/fxcap.py ] || TREEDIR=$BS/tree-$n python3 $R/gate/snd/fxcap.py ours $O/$n > $O/$n.log 2>&1; done
C=$(python3 $R/gate/snd/sndcmp.py $O/$B/snd.log $O/$A/snd.log | head -4); echo "$C"
w=$(echo "$C" | grep -oE 'B [0-9]+' | head -1 | grep -oE '[0-9]+'); echo "$C" | grep -q 'sequences identical' && [ "${w:-0}" -ge 900 ] && echo "SND PASS: $w writes" || echo "SND FAIL: ${w:-no} writes compared"      # (939 in the capture)
