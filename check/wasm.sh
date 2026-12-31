#!/bin/sh
# check/wasm.sh N: the web page's emulator (web/site/elkweb.wasm) boots the playback image and gives the recording's fields for N loops.
set -eu
cd "$(dirname "$0")/.."
N=${1:-3000}
node web/tools/fidelity.mjs build/web/playback.ssd "$N" playthrough/run.loops.bin | tee build/check/wasm.txt
grep -qi "identical" build/check/wasm.txt
