#!/bin/sh
# build.sh: the harness emulator, built from emu/ (emu/README.md: Clock Signal's core from the submodule third_party/CLK)
# -> emu/build/elkx, copied to gate/elkemu/elkx for the scripts that run it from here.
set -e
cd "$(dirname "$0")/../.."
sh emu/build.sh
cp emu/build/elkx gate/elkemu/elkx
