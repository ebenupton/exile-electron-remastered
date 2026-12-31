#!/bin/sh
# tools/build-beebasm.sh: BeebAsm, the assembler, built from its source (the submodule third_party/beebasm, pinned at
# upstream's ca2cc5f: v1.11 and two later commits; the machine code is that of the binary tools/beebasm) with upstream's
# own makefile, into build/tools (objects in build/tools/beebasm-objects); the submodule's tree is not written.
# Does nothing if build/tools/beebasm is newer than every source file.
# Needs make and a C++ compiler (clang on macOS, g++ on Linux).  To fetch the source, shallow:
#   git submodule update --init --depth 1 third_party/beebasm
# (WARNFLAGS: upstream builds with -Werror, which newer compilers trip on; warnings do not change the code)
set -e
cd "$(dirname "$0")/.."
R=$PWD; S=$R/third_party/beebasm/src; O=$R/build/tools
[ -f "$S/Makefile" ] || { echo "build-beebasm: no source: git submodule update --init --depth 1 third_party/beebasm" >&2; exit 1; }
if [ -x "$O/beebasm" ] && [ -z "$(find "$S" -newer "$O/beebasm" -type f | head -1)" ]; then exit 0; fi
mkdir -p "$O"
CPUS=$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 1)
make -C "$S" code BUILD_DIR="$O/beebasm-objects" TARGET="$O/beebasm" CPUS="$CPUS" WARNFLAGS="-Wall -Wno-array-bounds" ${CXX:+CXX="$CXX" LD="$CXX"} >&2
"$O/beebasm" --help 2>&1 | head -1 >&2
