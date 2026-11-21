#!/bin/bash
# pf/build.sh: the playfield bank -> build/pf/PF.bin (16,384 bytes), and the demo disc build/pf/pf.ssd
set -e
cd "$(dirname "$0")/.."
BEEBASM=${BEEBASM:-tools/beebasm}; EK=${ELKGAME:-$HOME/exile/elkgame}; B=build/pf
mkdir -p $B
make -s -C "$EK" BUILD=build/pf SCRMODE=2 HOSTED=1 WINH=128 Y0=30 HOSTBUF=1 HBUF_LIN=1 WIN_W=56 PF=1 CFG=cfg/pf.cfg build/pf/elk.bin
python3 pf/mkpf.py labels "$EK/build/pf" > $B/engine.6502
[ -f build/world/wmap.6502 ] && [ build/world/wmap.6502 -nt src/exile.6502 ] && [ build/world/wmap.6502 -nt tools/scroll/mkwmap.py ] || python3 tools/scroll/mkwmap.py src/exile.6502 build/world/wmap.6502 $BEEBASM | cut -c1-200
python3 pf/mkpfmap.py build/world/wmap.6502 $B/pfmap.6502 > /dev/null
$BEEBASM -i pf/pf.6502 -v > $B/compile.txt 2>&1 || { grep -B4 -A8 "error" $B/compile.txt | head -40; exit 1; }
$BEEBASM -i pf/pf.6502 -d 2>/dev/null | grep "^\[{" > $B/symbols.txt
grep "^playfield bank" $B/compile.txt
$BEEBASM -i pf/demo.6502 -v > $B/demo.txt 2>&1 || { grep -B4 -A8 "error" $B/demo.txt | head -40; exit 1; }
$BEEBASM -i pf/demo.6502 -d 2>/dev/null | grep "^\[{" > $B/demo-symbols.txt
python3 pf/mkpf.py image "$EK/build/pf"
