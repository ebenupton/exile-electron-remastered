#!/bin/sh
# build.sh: everything, in order: the hot bank (with the spr bank's sprite side), the tile bank (elkgame from tile/ek/), the game bank, main
# memory, the loader and the disc -> build/min/e (exile-min.ssd).  Logs in build/b-*.log
set -e
cd "$(dirname "$0")"
mkdir -p build build/world
[ -x build/tools/ca65 ] && [ -x build/tools/ld65 ] || sh tools/build-cc65.sh > build/tools-cc65.log 2>&1 || { echo "building ca65 and ld65 failed (build/tools-cc65.log)"; tail -5 build/tools-cc65.log; exit 1; }
CA65=$PWD/build/tools/ca65; LD65=$PWD/build/tools/ld65; export CA65 LD65
BEEBASM=$(sh tools/beebasm-path.sh) || { echo "no assembler (above)"; exit 1; }; export BEEBASM; echo "assembler: $BEEBASM"
sh hot/build.sh > build/b-sp.log 2>&1 || { echo "hot/build.sh FAILED"; tail -12 build/b-sp.log; exit 1; }
ELKGAME=$PWD/tile/ek sh tile/build.sh > build/b-pf.log 2>&1 || { echo "tile/build.sh FAILED"; tail -12 build/b-pf.log; exit 1; }
PFBIN=build/pf/PF.bin SPBIN=build/sp/SP.bin sh main/build.sh > build/b-min.log 2>&1 || { echo "main/build.sh FAILED"; tail -12 build/b-min.log; exit 1; }
grep -a "^sprite bank\|^aux particles" build/sp/compile.txt | tail -2; grep "^playfield bank" build/pf/compile.txt; grep -a "cold free" build/min/e/compile.txt | tail -1; grep "^bank \|^disc" build/b-min.log
