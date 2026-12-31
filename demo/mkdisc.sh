#!/bin/sh
# demo/mkdisc.sh [OUT]: the automatic playthrough's disc (default build/exile-electron-demo.ssd) from the repository's own
# inputs, with no emulator: the game's build (./build.sh first: build/min/e), the playthrough's key log and record
# (playthrough/), the reader's pads (demo/pads.json) and the divergence checks' values (demo/checks.json, learned by
# demo/build.sh's emulator run and committed). The disc is exile-electron-demo.ssd byte for byte.
set -eu
cd "$(dirname "$0")/.."
OUT=${1:-build/exile-electron-demo.ssd}; B=build/min/e; W=build/demo
BEEBASM=$(sh tools/beebasm-path.sh); case $BEEBASM in /*) ;; */*) BEEBASM=$PWD/$BEEBASM ;; esac; export BEEBASM
[ -f $B/exile-min.ssd ] || { echo "demo/mkdisc.sh: build the game first (./build.sh)"; exit 1; }
mkdir -p $W
python3 demo/mkdemo.py playthrough/run.keys.bin playthrough/run.loops.bin 0 $W/final --syms $B/symbols.txt \
    --pads demo/pads.json --cut 70000 --checks demo/checks.json > $W/final.txt
( cd $W/final && "$BEEBASM" -i ../../../demo/boot.6502 -D TCS=2200 -v > asm.txt 2>&1 )
python3 demo/mkgo.py $B/LOADER.bin $W/final/GO.bin $B/symbols.txt > /dev/null
printf '*RUN DEMO\r' > $W/final/BOOT.txt
python3 demo/mkssd.py $B/exile-min.ssd "$OUT" "EXILE DEMO" "!BOOT=$W/final/BOOT.txt" "DEMO=$W/final/DEMO.bin@5D00,5D00" \
    "GO=$W/final/GO.bin" "PB1=$W/final/PB1" "PB2=$W/final/PB2" > /dev/null
echo "$OUT"
