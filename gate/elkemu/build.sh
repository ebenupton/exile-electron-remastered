#!/bin/sh
# build.sh: elkx (the Electron harness for Exile) against elkgame's Clock Signal core
# (make -C ~/elkgame emu first: build-emu/libclkcore.a).
set -e
cd "$(dirname "$0")"
E=$HOME/elkgame
c++ -O3 -DNDEBUG -arch arm64 -std=c++20 -DCLK_HEADLESS -Wno-everything -I$E/emu -I$E/emu/clk elkx.cpp -o elkx \
  $E/build-emu/libclkcore.a -lz -framework Accelerate
