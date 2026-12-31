#!/bin/bash
# try.sh NAME SRC L [N]: SRC as the game's source, built VWM=1 into tree-NAMEv, one position checked (the live source is put back)
cd /Users/ebenupton/exile/port4; cp game/exile.6502 build/stage/lp/try-keep.6502; cp $2 game/exile.6502
./build.sh > /dev/null 2>&1; bench/snap.sh $1 > /dev/null; bench/vbuild.sh $1 > /dev/null 2>&1
cp build/stage/lp/try-keep.6502 game/exile.6502; bench/pos1.sh $1 $3 ${4:-40}
