#!/bin/sh
# mkbuild.sh OUT [ROOT]: the provenance build of the minimal port's Electron build.  A private tree (snap.sh:
# OUT/port, min/ copied from ROOT as it is now) is built with min/build.sh (tools/beebasm), then assembled once
# more with the patched BeebAsm (tools/grind/bin/beebasm-grind), which writes OUT/gmap.tsv; the images of the two
# assemblies must be identical, and (LIVE=0 skips this) identical to ROOT/build/min/e's: if they are not,
# ROOT/build/min/e is stale (run min/build.sh) or the sources changed under it.
# Leaves: OUT/gmap.tsv, OUT/symbols.txt, OUT/tree -> OUT/port (the model reads sources and images there).
set -e
HERE=$(cd "$(dirname "$0")" && pwd); OUT=$1; ROOT=${2:-$(cd "$HERE/../.." && pwd)}
T=$(sh "$HERE/snap.sh" "$OUT" "$ROOT"); OUT=$(cd "$OUT" && pwd)
( cd "$T" && sh min/build.sh > "$OUT/build.log" 2>&1 ) || { echo "mkbuild: min/build.sh failed:" >&2; tail -20 "$OUT/build.log" >&2; exit 1; }
B=$T/build/min/e; mkdir -p "$OUT/ref"
for f in GAME.bin LOW.bin LOADER.bin; do cp "$B/$f" "$OUT/ref/$f"; done
D=$(sed -n 's/^D="\(.*\)"$/\1/p' "$T/min/build.sh" | head -1)
( cd "$T" && BEEBASM_GRINDMAP="$OUT/gmap.tsv" "$ROOT/tools/grind/bin/beebasm-grind" $D -D MIN=1 -D ELK=0 -D NOGUARD=0 -i min/layout.6502 -v > "$OUT/compile.txt" 2> "$OUT/gmap.stderr" ) || { echo "mkbuild: beebasm-grind failed" >&2; tail -5 "$OUT/compile.txt" >&2; exit 1; }
for f in GAME.bin LOW.bin LOADER.bin; do
  cmp -s "$B/$f" "$OUT/ref/$f" || { echo "mkbuild: $f: the patched BeebAsm's image differs from tools/beebasm's" >&2; exit 1; }
  if [ "${LIVE:-1}" = 1 ]; then cmp -s "$B/$f" "$ROOT/build/min/e/$f" || { echo "mkbuild: $f differs from $ROOT/build/min/e (stale build, or sources edited since: run min/build.sh; LIVE=0 to skip)" >&2; exit 1; }; fi
done
cp "$B/symbols.txt" "$OUT/symbols.txt"; rm -f "$OUT/tree"; ln -s "$T" "$OUT/tree"
echo "mkbuild: images identical (patched BeebAsm = tools/beebasm$([ "${LIVE:-1}" = 1 ] && echo " = $ROOT/build/min/e")); $(wc -l < "$OUT/gmap.tsv" | tr -d ' ') provenance records"
