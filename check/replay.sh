#!/bin/sh
# check/replay.sh N: the demo disc booted as a user boots it (SHIFT+BREAK, the keyboard empty) replays the recorded playthrough:
# for N loops (0: all of it) every loop's fields, reads and state hashes are the recording's (playthrough/run.loops.bin).
set -eu
cd "$(dirname "$0")/.."
N=${1:-5000}; [ "$N" = 0 ] && N=$(( $(wc -c < playthrough/run.loops.bin) / 10 ))
node demo/bootdemo.mjs build/exile-electron-demo.ssd "$N" build/check/replay.loops.bin playthrough/run.loops.bin | tee build/check/replay.txt
grep -q "IDENTICAL at every loop" build/check/replay.txt
