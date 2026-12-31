#!/bin/bash
# tile/build.sh: the playfield bank -> build/pf/PF.bin (16,384 bytes), and the demo disc build/pf/pf.ssd
set -e
cd "$(dirname "$0")/.."
BEEBASM=${BEEBASM:-$(sh tools/beebasm-path.sh)}; EK=${ELKGAME:-$PWD/tile/ek}; B=build/pf
export BG8=${BG8:-1}            # (section 50: the background colour 8, colour 0 black always; BG8=0: the images as before)
mkdir -p $B
make -s -C "$EK" BUILD=build/pfw SCRMODE=2 HOSTED=1 WINH=128 Y0=30 HOSTBUF=1 HBUF_LIN=1 WIN_W=56 PF=1 SNDBIT=1 WATER=1 WPAGE=0xBD00 WBG8=$BG8 WTAILB=$([ "$BG8" = 1 ] && echo 0xBC00 || echo 0) WCYAN=$BG8 CFG=cfg/pf.cfg build/pfw/elk.bin   # (wa: the water's split: WATER=1, its page at &BD00; its own build directory; cy, section 61: WCYAN, the surface's cyan at every lead-in)
python3 tile/mkpf.py labels "$EK/build/pfw" > $B/engine.6502
[ -f build/world/wmap.6502 ] && [ build/world/wmap.6502 -nt tile/mapsrc/exile.6502 ] && [ build/world/wmap.6502 -nt tile/mkwmap.py ] || python3 tile/mkwmap.py tile/mapsrc/exile.6502 build/world/wmap.6502 $BEEBASM | cut -c1-200
python3 tile/mkpfmap.py build/world/wmap.6502 $B/pfmap.6502 > /dev/null
$BEEBASM -D BG8=$BG8 -i tile/pf.6502 -v > $B/compile.txt 2>&1 || { grep -B4 -A8 "error" $B/compile.txt | head -40; exit 1; }
$BEEBASM -D BG8=$BG8 -i tile/pf.6502 -d 2>/dev/null | grep "^\[{" > $B/symbols.txt
grep "^playfield bank" $B/compile.txt
$BEEBASM -D AUXT=0 -i spr/aux.6502 -v > $B/aux.txt 2>&1 || { grep -B4 -A8 "error" $B/aux.txt | head -40; exit 1; }   # (wa: the fourth bank, the map lookup)
$BEEBASM -D AUXT=0 -i spr/aux.6502 -d 2>/dev/null | grep "^\[{" > $B/aux-symbols.txt
$BEEBASM -D AUXT=1 -i spr/aux.6502 -v > $B/auxt.txt 2>&1 || { grep -B4 -A8 "error" $B/auxt.txt | head -40; exit 1; }   # (its copy at &C000 for the bare-6502 tools)
grep "^aux bank" $B/aux.txt
$BEEBASM -i tile/demo.6502 -v > $B/demo.txt 2>&1 || { grep -B4 -A8 "error" $B/demo.txt | head -40; exit 1; }
$BEEBASM -i tile/demo.6502 -d 2>/dev/null | grep "^\[{" > $B/demo-symbols.txt
python3 tile/mkpf.py image "$EK/build/pfw"
