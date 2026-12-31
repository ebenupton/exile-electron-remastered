#!/bin/sh
# mkbuild.sh OUT [ROOT]: the provenance build of the minimal port's Electron build.  A private tree (snap.sh:
# OUT/port, min/ copied from ROOT as it is now) is built with main/build.sh (tools/beebasm-path.sh), then assembled once
# more with the patched BeebAsm (tools/grind/bin/beebasm-grind), which writes OUT/gmap.tsv; the images of the two
# assemblies must be identical, and (LIVE=0 skips this) identical to ROOT/build/min/e's: if they are not,
# ROOT/build/min/e is stale (run main/build.sh) or the sources changed under it.
# (2026-12-14: the -D flags of main/build.sh's Electron assembly since plan sections 67/77 -- VWM, SUBSQ, VW* -- passed
# here too, with the same defaults: without them the patched assembly failed at main/redraw.6502's IF VWM.)
# Leaves: OUT/gmap.tsv, OUT/symbols.txt, OUT/tree -> OUT/port (the model reads sources and images there).
set -e
HERE=$(cd "$(dirname "$0")" && pwd); OUT=$1; ROOT=${2:-$(cd "$HERE/../.." && pwd)}
T=$(sh "$HERE/snap.sh" "$OUT" "$ROOT"); OUT=$(cd "$OUT" && pwd)
( cd "$T" && sh main/build.sh > "$OUT/build.log" 2>&1 ) || { echo "mkbuild: main/build.sh failed:" >&2; tail -20 "$OUT/build.log" >&2; exit 1; }
B=$T/build/min/e; mkdir -p "$OUT/ref"
for f in GAME.bin LOW.bin LOADER.bin; do cp "$B/$f" "$OUT/ref/$f"; done
D=$(sed -n 's/^D="\(.*\)"$/\1/p' "$T/main/build.sh" | head -1)
( cd "$T" && BEEBASM_GRINDMAP="$OUT/gmap.tsv" "$ROOT/tools/grind/bin/beebasm-grind" $D -D MIN=1 -D ELK=0 -D NOGUARD=0 -D VWMX=${VWMX:-5} -D VWMY=${VWMY:-20} -D VWSX=${VWSX:-8} -D VWSY=${VWSY:-32} -D VWM=${VWM:-0} -D SUBSQ=${SUBSQ:-${VWM:-0}} -D VWDBG=${VWDBG:-0} -i main/layout.6502 -v > "$OUT/compile.txt" 2> "$OUT/gmap.stderr" ) || { echo "mkbuild: beebasm-grind failed" >&2; tail -5 "$OUT/compile.txt" >&2; exit 1; }
for f in GAME.bin LOW.bin LOADER.bin; do
  cmp -s "$B/$f" "$OUT/ref/$f" || { echo "mkbuild: $f: the patched BeebAsm's image differs from main/build.sh's" >&2; exit 1; }
  if [ "${LIVE:-1}" = 1 ]; then cmp -s "$B/$f" "$ROOT/build/min/e/$f" || { echo "mkbuild: $f differs from $ROOT/build/min/e (stale build, or sources edited since: run main/build.sh; LIVE=0 to skip)" >&2; exit 1; }; fi
done
cp "$B/symbols.txt" "$OUT/symbols.txt"; rm -f "$OUT/tree"; ln -s "$T" "$OUT/tree"
echo "mkbuild: images identical (patched BeebAsm = main/build.sh$([ "${LIVE:-1}" = 1 ] && echo " = $ROOT/build/min/e")); $(wc -l < "$OUT/gmap.tsv" | tr -d ' ') provenance records"
