#!/bin/sh
# fullsoak.sh OUT: the whole stimulus through elkloop.mjs (the Electron build against its oracle),
# rerun from the start if the harness stalls (elkloop's watchdog exits 3), up to four times.
cd "$(dirname "$0")"
n=0
while [ $n -lt 4 ]; do
  TIMING=1 node elkloop.mjs > "$1" 2>&1
  rc=$?
  [ $rc -ne 3 ] && break
  cp "$1" "$1.stall$n"; n=$((n+1))
  pkill -f "port/beebjit/beebjit"; pkill -f elkemu/elkx; sleep 2
done
grep -E "PASS|FAIL|differ|STALL" "$1" | head -5 | cut -c1-250
