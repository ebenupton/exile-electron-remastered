#!/bin/bash
# faults.sh TREE: one fault at a time, a clean run and a faulted one of the same seconds of play (B2's 3000: the man falling; the window goes down two to four lines a field), fetched addresses of twelve fields each -> build/stage/glitch/f/K/{a.bin,g.txt}; then faults.py
R=/Users/ebenupton/exile/port4; . $R/bench/env.sh; cd $R; T=$BS/tree-$1; O=$R/build/stage/glitch/f; L=${L:-3000}; W=${W:-400}; N=${LOOPS:-260}; S=$(python3 -c "import re;s={m[1]:int(m[2]) for m in re.finditer(r\"'(\w+)':(\d+)L?\",open('$T/build/min/e/symbols.txt').read())};print('%x'%s['lw_irq'])")
one() { local k=$1; shift; while [ $(jobs -rp | wc -l) -ge $(emu 4) ]; do sleep 0.2; done; gate/glitch/run.sh $O/$k $T $R/bench/pos-b2 $L $N "fields $((W - 2))" "gaddr $O/$k/a.bin 12" "$@" & }
mkdir -p $O; one clean
for n in 2 8 16 24 30 36 40 44 50 60 80 120 128 256; do one irq$n "fault 2 stall $S $n"; done
one no02 "fault 2 drop 2 0"; one no03 "fault 2 drop 3 0"; one no07 "fault 2 drop 7 0"; one noboth "fault 2 drop 2 0" "fault 2 drop 3 0"
for n in 8 16 24 32 40 44 48 64; do one w03-$n "fault 2 wait 3 $n"; done
for k in 1 2 3 4 5 8 20 30; do one e07-$k-1 "fault 2 fe07 $k 1"; one e07-$k-2 "fault 2 fe07 $k 2"; one e07-$k-8 "fault 2 fe07 $k 8"; done
one par "fault 2 parity 0 0"; one sp02 "fault 2 spurious 2 40"; one sp03 "fault 2 spurious 3 1f"; one sp07 "fault 2 spurious 7 18"
wait; rm -f $O/*/trace
