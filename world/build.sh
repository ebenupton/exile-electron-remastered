#!/bin/bash
# world/build.sh: the Exile world scroller (world/world.6502) -> build/world/WORLD, world.ssd
set -e
cd "$(dirname "$0")/.."
BEEBASM=${BEEBASM:-tools/beebasm}; EK=${ELKGAME:-$HOME/exile/elkgame}; B=build/world
mkdir -p $B
make -s -C "$EK" BUILD=build/lin SCRMODE=2 HOSTED=1 WINH=128 Y0=30 HSLOT=1 HOSTBUF=1 HBUF_COLS=8 WIN_W=56 HBUF_LIN=1 START_WX=0 START_WY=0 build/lin/elk.bin
python3 tools/englabels.py "$EK/build/lin/elk.lbl" > $B/engine.6502
[ -f $B/wmap.6502 ] && [ $B/wmap.6502 -nt src/exile.6502 ] && [ $B/wmap.6502 -nt tools/scroll/mkwmap.py ] || python3 tools/scroll/mkwmap.py src/exile.6502 $B/wmap.6502 $BEEBASM | cut -c1-200
awk '/^\.dbg_post/{f=1} !f' $B/wmap.6502 > $B/wmap-equ.6502
awk '/^\.dbg_post/{f=1} f' $B/wmap.6502 > $B/wmap-code.6502
python3 - <<'PY'
import json
T = json.load(open('world/tiles.json')); st = bytearray(0x71); sf = bytearray(0x71)
for s, t in T['sprite_tile'].items():
    st[int(s)] = t | (0x80 if int(s) in T['two'] else 0); sf[int(s)] = T['sprite_flips'][s]
open('build/world/tb_st.bin', 'wb').write(st); open('build/world/tb_sf.bin', 'wb').write(sf)
PY
D="-D ESDBG=${ESDBG:-0}"
$BEEBASM $D -i world/world.6502 -v > $B/compile.txt 2>&1 || { grep -B4 -A8 "error" $B/compile.txt | head -40; exit 1; }
$BEEBASM $D -i world/world.6502 -d 2>/dev/null | grep "^\[{" > $B/symbols.txt
grep "^main RAM\|^scroll bank\|^loader" $B/compile.txt
python3 world/mkworld.py "$EK/build/lin/elk.bin"
