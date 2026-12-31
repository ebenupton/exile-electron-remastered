#!/bin/bash
# lose.sh NAME [SEED...]: (E101) gate/edgetest/lose.py on the build as it stands, twelve lengths of loss, a third of a field to 32 fields, on each seed (303 412) -> build/stage/gate/NAME/lose.txt; all LOSE PASS is the gate
R=$(cd "$(dirname "$0")/.." && pwd); G=$R/build/stage/gate/$1; mkdir -p $G; shift; . "$(dirname "$0")/../bench/limit.sh"; cd $R; sh emu/variants/build.sh et > /dev/null || exit 1; O=$G/lose.txt; : > $O; python3 gate/edgetest/mkdrv.py > $G/lose-mkdrv.log 2>&1 || exit 1
for s in ${*:-303 412}; do for q in 600 1000 1500 1997 2996 3994 5990 7987 9984 11981 40000 63898; do while [ $(jobs -rp | wc -l) -ge $(emu 4) ]; do sleep 0.5; done; ( r=$(python3 gate/edgetest/lose.py $q $s 2>&1 | tail -1); echo "seed $s $r" >> $O ) & done; done; wait
sort $O; n=$(grep -c "LOSE PASS" $O); [ $n = $(wc -l < $O) ] && [ $n -ge 24 ] && echo "LOST PASS: $n" || echo "LOST FAIL: $n of $(wc -l < $O)"
