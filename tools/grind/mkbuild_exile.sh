#!/bin/sh
# mkbuild_exile.sh <outdir>: the provenance map of the Electron build in port/build (run ELK=1 ./build.sh
# first, with the flags below): copies port/src and port/build to <outdir>/tree, assembles
# src/layout.6502 there again with the patched BeebAsm (images checked identical), writes
# <outdir>/gmap.tsv and <outdir>/symbols.txt (port/build/elk-symbols.txt).
set -e
PORT=$(cd "$(dirname "$0")/../.." && pwd); OUT=$1
mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd)
rm -rf "$OUT/tree"; mkdir -p "$OUT/tree"
cp -R "$PORT/src" "$PORT/build" "$OUT/tree/"
D=${GRIND_D:-"-D DEFERRED=0 -D NARROW=1 -D NOSOUND=1 -D SYNCKEYS=1 -D ELK=1 -D RTC=0 -D NVH=4 -D KQ=1 -D KQFL=0 -D PISO=1 -D NOPART=0 -D KPSTAT=0 -D KPC=0"}
( cd "$OUT/tree" && BEEBASM_GRINDMAP="$OUT/gmap.tsv" "$PORT/tools/grind/bin/beebasm-grind" $D -i src/layout.6502 -v > "$OUT/compile.txt" 2> "$OUT/gmap.stderr" )
for f in elk-EXL elk-EXH elk-EXC elk-EXK; do cmp -s "$OUT/tree/build/$f.bin" "$PORT/build/$f.bin" || { echo "mkbuild_exile: $f differs from port/build (flags?)" >&2; exit 1; }; done
cp "$PORT/build/elk-symbols.txt" "$OUT/symbols.txt"
