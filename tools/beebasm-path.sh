#!/bin/sh
# tools/beebasm-path.sh: prints the assembler every build script runs: $BEEBASM if set; else build/tools/beebasm, built
# from the submodule third_party/beebasm (tools/build-beebasm.sh: only if it is missing or older than the source;
# its output in build/tools/beebasm-make.log); else, with no submodule checked out, `beebasm` on PATH.
if [ -n "$BEEBASM" ]; then echo "$BEEBASM"; exit 0; fi
R=$(cd "$(dirname "$0")/.." && pwd)
if [ -f "$R/third_party/beebasm/src/Makefile" ]; then
  mkdir -p "$R/build/tools"
  sh "$R/tools/build-beebasm.sh" > "$R/build/tools/beebasm-make.log" 2>&1 ||
    { echo "beebasm-path: building BeebAsm failed (build/tools/beebasm-make.log):" >&2; tail -5 "$R/build/tools/beebasm-make.log" >&2; exit 1; }
  echo "$R/build/tools/beebasm"; exit 0
fi
command -v beebasm 2>/dev/null && exit 0
echo "beebasm-path: no assembler: git submodule update --init --depth 1 third_party/beebasm (the build then makes it), or put beebasm on PATH, or set BEEBASM" >&2
exit 1
