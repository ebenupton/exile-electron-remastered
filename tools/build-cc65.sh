#!/bin/sh
# tools/build-cc65.sh: ca65 and ld65 (the playfield engine's assembler and linker, tile/ek) from the pinned submodule
# third_party/cc65 (cc65 V2.19) -> build/tools/ca65, build/tools/ld65.  cc65's own makefile builds them in its tree's
# bin/ and wrk/, which its .gitignore covers; the binaries are then copied out.  Run by build.sh when they are missing.
set -eu
R=$(cd "$(dirname "$0")/.." && pwd)
[ -f "$R/third_party/cc65/src/Makefile" ] || { echo "build-cc65: no submodule: git submodule update --init --depth 1 third_party/cc65" >&2; exit 1; }
make -s -C "$R/third_party/cc65/src" ca65 ld65 -j4
mkdir -p "$R/build/tools"
cp "$R/third_party/cc65/bin/ca65" "$R/third_party/cc65/bin/ld65" "$R/build/tools/"
