#!/bin/sh
# web/playback/mkimage.sh [OUT]: the web player's playback image (default build/web/playback.ssd): the game's disc with the
# playthrough reader added, built from the repository's own inputs with no emulator: the game's build (./build.sh first:
# build/min/e), the key log and its record (playthrough/), the reader's pads (pads.json) and the divergence checks' values
# (checks.json, learned by learn.sh's emulator run and committed). The image is byte for byte the one the checks prove.
set -eu
cd "$(dirname "$0")/../.."
OUT=${1:-build/web/playback.ssd}; B=build/min/e; W=build/web/playback; P=web/playback
BEEBASM=$(sh tools/beebasm-path.sh); case $BEEBASM in /*) ;; */*) BEEBASM=$PWD/$BEEBASM ;; esac; export BEEBASM
[ -f $B/exile-min.ssd ] || { echo "web/playback/mkimage.sh: build the game first (./build.sh)"; exit 1; }
mkdir -p $W "$(dirname "$OUT")"
python3 $P/mkbanks.py playthrough/run.keys.bin playthrough/run.loops.bin 0 $W/final --syms $B/symbols.txt \
    --pads $P/pads.json --cut 70000 --checks $P/checks.json > $W/final.txt
( cd $W/final && "$BEEBASM" -i ../../../../$P/boot.6502 -D TCS=2200 -v > asm.txt 2>&1 )
python3 $P/mkgo.py $B/LOADER.bin $W/final/GO.bin $B/symbols.txt > /dev/null
printf '*RUN DEMO\r' > $W/final/BOOT.txt
python3 $P/mkssd.py $B/exile-min.ssd "$OUT" "EXILE DEMO" "!BOOT=$W/final/BOOT.txt" "DEMO=$W/final/DEMO.bin@5D00,5D00" \
    "GO=$W/final/GO.bin" "PB1=$W/final/PB1" "PB2=$W/final/PB2" > /dev/null
echo "$OUT"
