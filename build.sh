#!/bin/sh
# build.sh: everything, in order: the hot bank (with the spr bank's sprite side), the tile bank (elkgame from ek/), the game bank, main
# memory, the loader and the disc -> build/min/e (exile-min.ssd).  Logs in build/b-*.log
set -e
cd "$(dirname "$0")"
sh sp/build.sh > build/b-sp.log 2>&1 || { echo "sp/build.sh FAILED"; tail -12 build/b-sp.log; exit 1; }
ELKGAME=$PWD/ek sh pf/build.sh > build/b-pf.log 2>&1 || { echo "pf/build.sh FAILED"; tail -12 build/b-pf.log; exit 1; }
PFBIN=build/pf/PF.bin SPBIN=build/sp/SP.bin sh min/build.sh > build/b-min.log 2>&1 || { echo "min/build.sh FAILED"; tail -12 build/b-min.log; exit 1; }
grep -a "^sprite bank\|^aux particles" build/sp/compile.txt | tail -2; grep "^playfield bank" build/pf/compile.txt; grep -a "cold free" build/min/e/compile.txt | tail -1; grep "^bank \|^disc" build/b-min.log
