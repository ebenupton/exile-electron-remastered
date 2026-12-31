#!/bin/sh
# build.sh: emu/build/elkx, emu/build/elkx-tn, emu/build/libclkcore.a and emu/build/roms (emu/README.md).
# Fetches the submodule first if it is empty.  JOBS: parallel compiles (default 4).
set -e
cd "$(dirname "$0")/.."
[ -f third_party/CLK/cmake/CLK_SOURCES.cmake ] || git submodule update --init --depth 1 third_party/CLK
cmake -S emu -B emu/build -DCMAKE_BUILD_TYPE=Release > /dev/null
cmake --build emu/build -j "${JOBS:-4}"
