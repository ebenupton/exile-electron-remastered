#!/bin/sh
# gate.sh N OUT: build the oracle and the Electron image from src, then elkloop N loops (retrying stalls).
# Prints build errors, PASS/FAIL, the oracle's end state md5 and the timing lock.
cd "$(dirname "$0")/.."
N=${1:-1000}; OUT=${2:-/tmp/gate.log}
INLINE=0 DEFERRED=0 NARROW=1 NOSOUND=1 SYNCKEYS=1 ./build.sh > "$OUT.ob" 2>&1 || { echo "ORACLE BUILD FAILED"; grep -i "error" "$OUT.ob" | head -5; exit 1; }
ELK=1 ./build.sh > "$OUT.eb" 2>&1 || { echo "ELK BUILD FAILED"; grep -i "error" "$OUT.eb" | head -5; exit 1; }
grep -E "^(hot|cold) " "$OUT.eb"
n=0
while [ $n -lt 4 ]; do
  STALL=300 SCR=1000000 TIMING=1 node harness/elkloop.mjs $N > "$OUT" 2>&1; rc=$?
  [ $rc -ne 3 ] && break
  n=$((n+1)); pkill -f "port/beebjit/beebjit"; pkill -f elkemu/elkx; sleep 2
done
pkill -f "port/beebjit/beebjit"; pkill -f elkemu/elkx
grep -E "PASS|FAIL|differ|STALL|oracle state|pal |fields" "$OUT" | head -8 | cut -c1-250
# PIX=1: also the pixels (the view every 25 loops) against the oracle's: a build that empties the kernel
# queue each loop and draws no particles (the reference has none), then the ordinary build again
if [ "$PIX" = 1 ]; then
  KQFL=1 NOPART=1 ELK=1 ./build.sh > "$OUT.pb" 2>&1 || { echo "PIXEL BUILD FAILED"; exit 1; }
  SCR=25 STALL=300 node harness/elkloop.mjs $N > "$OUT.pix" 2>&1
  pkill -f "port/beebjit/beebjit"; pkill -f elkemu/elkx
  echo "pixels: $(grep -E 'PASS|FAIL' "$OUT.pix" | cut -c1-60) $(grep -m1 ' view ' "$OUT.pix" | cut -c1-100)"
  ELK=1 ./build.sh > "$OUT.eb" 2>&1
fi
