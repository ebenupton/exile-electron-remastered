#!/bin/sh
# min/strict/gate.sh [LOOPS]: the STRICT gate, kept as a tool: the build of 22 November 2026 before Exile's plotter was
# put on the real window (docs/minimal-port-plan.md section 12): the game's logic worked out against its own view, the
# sprite bank's records layer (sp/SP-records-layer.bin), the keyboard read in the foreground; its state is identical
# to the oracle's trace (build/min/otrace.bin) on every loop.  The sources of that build are here (exile.6502,
# gfx.6502, low.6502, ipc.6502, layout.6502, part.6502, defs.6502, cold.txt, hot.txt, build.sh, mkbanks.py, elkrun.mjs,
# sp-symbols.txt); the rest (the tools) is the present tree's.  A private
# tree is made in build/min/strict (nothing of build/min/e is touched), built, and gated.  (Section 32: the playfield bank's
# image is section 31's, kept in min/strict/pf-r1: the records-layer sprite bank takes its slots by the inter-bank call that the
# gates replaced; and the loader is section 31's, min/strict/loader.6502: the present one writes a byte of the present low.)
set -e
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../.." && pwd); N=${1:-3000}
OUT=$ROOT/build/min/strict; T=$OUT/port
rm -rf "$T"; mkdir -p "$T/build/min" "$T/pf"
for d in src tools sp harness; do ln -s "$ROOT/$d" "$T/$d"; done
ln -s "$HERE/pf-r1" "$T/build/pf"; ln -s "$ROOT/build/sp" "$T/build/sp"; ln -s "$ROOT/build/min/init.bin" "$T/build/min/init.bin"
rm -f "$OUT/disc"; ln -s "$(cd "$ROOT/../disc" && pwd)" "$OUT/disc"
( cd "$ROOT/pf" && tar cf - . ) | ( cd "$T/pf" && tar xf - ); cp "$HERE/ipc.6502" "$T/pf/ipc.6502"
mkdir "$T/min"; ( cd "$ROOT/min" && tar cf - --exclude grind --exclude v --exclude strict --exclude __pycache__ . ) | ( cd "$T/min" && tar xf - )
cp "$HERE/exile.6502" "$HERE/gfx.6502" "$HERE/low.6502" "$HERE/mkbanks.py" "$HERE/layout.6502" "$HERE/cold.txt" "$HERE/hot.txt" "$HERE/part.6502" "$HERE/defs.6502" "$HERE/build.sh" "$HERE/loader.6502" "$T/min/"
( cd "$T" && PFBIN=build/pf/PF.bin SPBIN=sp/SP-records-layer.bin sh min/build.sh ) > "$OUT/build.log" 2>&1 || { tail -5 "$OUT/build.log"; echo "STRICT GATE FAIL build"; exit 1; }
grep "^bank" "$OUT/build.log"
cd "$ROOT" && BUILD="$T/build/min/e" SPSYM="$HERE/sp-symbols.txt" node "$HERE/elkrun.mjs" "$N" | tee "$OUT/run.log" | grep -a "^elkrun\|picture" | cut -c1-300
grep -aq "all identical to the oracle" "$OUT/run.log" && echo "STRICT GATE PASS" || { echo "STRICT GATE FAIL"; exit 1; }
