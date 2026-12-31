#!/bin/sh
# check/harness.sh N: the key log replayed on the game built here, from the test harness's start, through the keyboard's matrix
# (emu/js/record5.mjs), gives the recording's record for its first N loops, byte for byte.
set -eu
cd "$(dirname "$0")/.."
N=${1:-5000}
node emu/js/record5.mjs playthrough/run.keys.bin build/check/harness.loops.bin "$N"
python3 -c "import sys; n = 10 * int(sys.argv[1]); a = open('build/check/harness.loops.bin', 'rb').read(); b = open('playthrough/run.loops.bin', 'rb').read()[:n]; print(sys.argv[1], 'loops identical to the recording' if a == b else 'loops: DIFFER from the recording'); sys.exit(a != b)" "$N"
