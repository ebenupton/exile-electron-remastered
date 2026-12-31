#!/bin/sh
# web/playback/learn.sh KEYS OUT.ssd [WORK]: the web player's playback image from a key log, in one go, learning the
# divergence checks' values with the emulator (checks.json is what this learns; mkimage.sh uses the committed copy).
# docs/playback-plan.md, web/playback/README.md.
#   KEYS: the playthrough's key log (39 bytes a loop: autoplay's run.keys.bin), recorded on fin40 through the keyboard's matrix.
#   OUT: the game's disc (exile-electron.ssd, every other file unchanged) with !BOOT -> *RUN DEMO, DEMO (web/playback/boot.6502), GO
#   (web/playback/mkgo.py: the product's with the reader's hook at ld_run's end), PB1, PB2.
#   WORK (default build/web/learn): the record, the learning banks, the checks' values, the final banks, the proof.
# Steps (three emulator runs, one at a time, nice 10):
#   1 the record: the key log replayed on fin40's harness start (emu/js/record5.mjs: build/min/e on emu/build/elkx): ten bytes a loop
#   2 the learning banks (enf 0) played on the harness start with the keyboard empty: the values the checks see
#   3 the final banks (the values in), the boot, the disc
#   4 THE PROOF: the disc booted with SHIFT+BREAK, the keyboard empty: the record must be the recording's at every loop
# env: FIN (fin40's build directory: symbols.txt; default build/min/e, ./build.sh's, which is fin40's), BASE (the product disc),
#      CUT (the bank switch's read; default 70000), TCS (the start key's timer, centiseconds from the boot's end: 2200, the menu up
#      about ten seconds), SKIPREC=1 (WORK/rec.loops.bin kept), NOPROOF=1
set -e
HERE=$(cd "$(dirname "$0")" && pwd); P4=$(dirname "$(dirname "$HERE")")
KEYS=$(cd "$(dirname "$1")" && pwd)/$(basename "$1"); OUT=$2; W=${3:-$P4/build/web/learn}
FIN=${FIN:-$P4/build/min/e}; BASE=${BASE:-$P4/exile-electron.ssd}; CUT=${CUT:-70000}; TCS=${TCS:-2200}
mkdir -p "$W"; W=$(cd "$W" && pwd)
[ "$(python3 -c "import hashlib,sys; print(hashlib.md5(open(sys.argv[1],'rb').read()).hexdigest())" "$BASE")" = 7b4a5334986f439746ac105831c03f24 ] || { echo "BASE is not fin40's disc"; exit 1; }
N=$(( $(wc -c < "$KEYS") / 39 ))
echo "1 the record of $N loops"
[ "${SKIPREC:-0}" = 1 ] && [ -f "$W/rec.loops.bin" ] || ( nice -n 10 node "$P4/emu/js/record5.mjs" "$KEYS" "$W/rec.loops.bin" > "$W/rec.txt" ); tail -1 "$W/rec.txt"
echo "2 the learning banks"
python3 "$HERE/mkbanks.py" "$KEYS" "$W/rec.loops.bin" 0 "$W/learn" --syms "$FIN/symbols.txt" --pads "$HERE/pads.json" --cut $CUT --learn > "$W/learn.txt"; cat "$W/learn.txt"
nice -n 10 node "$HERE/play.mjs" "$W/learn" $((N + 60)) "$W/learn/play.bin" --learn "$W/checks.json" > "$W/learn/play.txt"; tail -3 "$W/learn/play.txt"
python3 "$HERE/cmprec.py" "$W/learn/play.bin" "$W/rec.loops.bin" $N
echo "3 the final banks and the disc"
python3 "$HERE/mkbanks.py" "$KEYS" "$W/rec.loops.bin" 0 "$W/final" --syms "$FIN/symbols.txt" --pads "$HERE/pads.json" --cut $CUT --checks "$W/checks.json" > "$W/final.txt"; cat "$W/final.txt"
S() { python3 -c "import re,sys; d={m[0]:int(m[1]) for m in re.findall(r\"'(\w+)':(\d+)L?\", open('$FIN/symbols.txt').read())}; print(d['$1'])"; }
BEEBASM=${BEEBASM:-$(sh "$P4/tools/beebasm-path.sh")}
( cd "$W/final" && "$BEEBASM" -i "$HERE/boot.6502" -D TCS=$TCS -v > asm.txt 2>&1 ) || { tail -5 "$W/final/asm.txt"; exit 1; }
python3 "$HERE/mkgo.py" "$FIN/LOADER.bin" "$W/final/GO.bin" "$FIN/symbols.txt"
grep "demo boot" "$W/final/asm.txt"
printf '*RUN DEMO\r' > "$W/final/BOOT.txt"
python3 "$HERE/mkssd.py" "$BASE" "$OUT" "EXILE DEMO" "!BOOT=$W/final/BOOT.txt" "DEMO=$W/final/DEMO.bin@5D00,5D00" "GO=$W/final/GO.bin" "PB1=$W/final/PB1" "PB2=$W/final/PB2"
md5 "$OUT"
[ "${NOPROOF:-0}" = 1 ] && exit 0
echo "4 the proof: the disc booted, the keyboard empty, $N loops against the record"
nice -n 10 node "$HERE/bootplay.mjs" "$OUT" $((N + 60)) "$W/proof.loops.bin" "$W/rec.loops.bin" | tee "$W/proof.txt"
grep -q "IDENTICAL at every loop" "$W/proof.txt" && grep -q "cause 3" "$W/proof.txt" && echo "PROOF: PASS" || { echo "PROOF: FAIL"; exit 1; }
