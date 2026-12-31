#!/bin/sh
# check/prep.sh: what the gates need before they run, each made once and kept:
#   - the reference data, unpacked into build/data (check/data.py; check/data/MANIFEST.md);
#   - build/min/sprites.json (gate/h/sprdump.py: the original's sprites, for the picture checks);
#   - the oracle's build, build/min/o (ORACLE=1 main/build.sh, without the original disc: its binaries and symbols);
#   - the gates' emulators (emu/variants/build.sh);
#   - the snapshots the gates run on: build/stage/bench/tree-cur (bench/snap.sh cur: the build as it stands) and tree-curv
#     (bench/vbuild.sh cur: the VWM=1 build, the oracle-equivalent one), made again when build/min/e/GAME.rom is not tree-cur's.
# (bench/vbuild.sh builds the VWM=1 build in build/min and then the product build again: the discs are unchanged.)
set -e
cd "$(dirname "$0")/.."
python3 check/data.py > /dev/null
[ -f build/min/sprites.json ] || python3 gate/h/sprdump.py > /dev/null
[ -f build/min/o/symbols.txt ] && [ -f build/min/o/EXL.bin ] || ORIGDISC= ORACLE=1 sh main/build.sh > /dev/null
sh emu/variants/build.sh tn43 o4 et taint outs > /dev/null
md() { python3 -c "import hashlib, sys; print(hashlib.md5(open(sys.argv[1], 'rb').read()).hexdigest())" "$1" 2>/dev/null || echo none; }
if [ "$(md build/min/e/GAME.rom)" != "$(md build/stage/bench/tree-cur/build/min/e/GAME.rom)" ] || [ ! -f build/stage/bench/tree-curv/build/min/e/GAME.rom ]; then
  bench/snap.sh cur > /dev/null; bench/vbuild.sh cur > /dev/null
fi
