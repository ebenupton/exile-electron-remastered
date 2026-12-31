#!/bin/bash
# fieldset.sh NAME: bench/fieldmem.py's states on tree-NAME at seven places of the recording -> build/stage/bench/fm-NAME (30 MB); then bench/tailmodel.py on them, three seeds: build/stage/log/tm-NAME-S.txt.  FIELDS: a seed (1500000)
. "$(dirname "$0")/env.sh"; N=$1; F=${FIELDS:-1500000}; export BLOG=fieldmem.py; mkdir -p $BS/fm-$N
for l in 21477:12 40099:12 72209:12 4031:8 53000:8 86211:8 97021:8; do L=${l%:*}; d=pos-b2; [ -f $R/bench/$d/$L.pos ] || d=pos-b4; [ -f $BS/fm-$N/$L/f.bin ] || $R/bench/posrun.sh $BS/fm-$N/$L $BS/tree-$N $R/bench/$d $L ${l#*:} rt 1 > /dev/null 2>&1; done
for s in 1 2 3; do nice python3 $R/bench/tailmodel.py $BS/tree-$N $F $s $BS/fm-$N/*/f.bin > $R/build/stage/log/tm-$N-$s.txt 2>&1 & done; wait
grep -h TAILS $R/build/stage/log/tm-$N-?.txt | tee /dev/stderr | awk '{ t += $2 + 0; v = $0; sub(/.*given: /, "", v); if (NR == 1 || v + 0 < m) m = v + 0 } END { print (NR == 3 && m >= 1.6 ? "TAILTIME PASS" : "TAILTIME FAIL") " (" t " tails, the least over what is given " m "; 1.6 wanted)" }'
