#!/bin/bash
# gate/edge.sh NAME [A B [J]]: the edge test (gate/edgetest) on the build as it stands, seeds A..B (default 301 360; particles 0.5, 6000
# fields), J at a time -> build/stage/gate/NAME/edge.txt: a line a seed (border-lit fields, display-mismatched fields, G, g); all 0 is the gate
R=$(cd "$(dirname "$0")/.." && pwd); G=$R/build/stage/gate/$1; A=${2:-301}; B=${3:-360}; . "$(dirname "$0")/../bench/limit.sh"; J=${4:-$EMU}; [ $J -gt $EMU ] && J=$EMU; mkdir -p $G/et; cd $R; sh emu/variants/build.sh et > /dev/null || exit 1; O=$G/edge.txt; : > $O
python3 gate/edgetest/mkdrv.py > $G/et/mkdrv.log 2>&1 || { echo "mkdrv failed"; tail -3 $G/et/mkdrv.log; exit 1; }
one() { sd=$1; python3 gate/edgetest/etrun.py --seed $sd --particles 0.5 --fields 6000 --tag g-$sd > $G/et/et-$sd.log 2>&1
  l=$(grep "g-.*: @ok" $G/et/et-$sd.log | tail -1); grep -qE '"plots": [0-9]{4}' $G/et/et-$sd.log && grep -qE '"disp_checked": [0-9]{4}' $G/et/et-$sd.log || l="an empty run"      # (2026-12-24: a driver that hung had passed)
  grep -qE '"ledger": "@ok ledger [1-9][0-9]* over 0 ' $G/et/et-$sd.log || l="$l LEDGER"      # (E100: the long slot's ledger looked at in every slot, never under 0)
  echo "$sd $(echo "$l" | grep -o "border lit fields [0-9]*" | grep -o "[0-9]*$") $(echo "$l" | grep -o "display mismatched fields [0-9]*" | grep -o "[0-9]*$") $(echo "$l" | grep -o "'G': [0-9]*, 'g': [0-9]*")$(echo "$l" | grep -o " LEDGER")" >> $O
  rm -rf $R/build/min/edgetest/runs/g-$sd; }
for sd in $(seq $A $B); do while [ $(jobs -rp | wc -l) -ge $(emu $J) ]; do sleep 0.5; done; one $sd & done; wait
n=$(wc -l < $O); bad=$(grep -cv "^[0-9]* 0 0 'G': 0, 'g': 0$" $O)
echo "edge $A-$B: $n seeds, $bad not clean"
if [ $bad -gt 0 ]; then sd=$(grep -v "^[0-9]* 0 0 'G': 0, 'g': 0$" $O | head -1 | cut -d' ' -f1); echo "the first not clean, seed $sd: its log's end ($G/et/et-$sd.log):"; tail -8 $G/et/et-$sd.log | cut -c1-300; fi
