#!/bin/sh
# mkelkx.sh: the minimal port's copy of the harness emulator -> build/min/elkx (ELKXCPP, ELKXOUT: other places for the source
# and the binary; the source is written for scripts that patch it further, e.g. gate/edgetest/mkelkx-et.sh).
# The commands this script used to patch into gate/elkemu/elkx.cpp (rput, snapr, key, hits, hitlog, pokeat, espan, espanlog,
# lspan with sixteen marks) are now in the one source, emu/elkx.cpp; this copies emu/'s build (emu/README.md).
set -e
cd "$(dirname "$0")/../.."
sh emu/build.sh > /dev/null
C=${ELKXCPP:-build/min/elkx.cpp}; X=${ELKXOUT:-build/min/elkx}
mkdir -p "$(dirname "$C")" "$(dirname "$X")"
cp emu/elkx.cpp "$C"
cp emu/build/elkx "$X.new" && mv "$X.new" "$X"
echo built $X
