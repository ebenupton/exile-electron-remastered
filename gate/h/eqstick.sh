#!/bin/bash
# eqstick.sh [BUILD_E] [rt|tn]: plan section 86's regression test (the screen that stopped following in the earthquake).  The build
# (default build/min/e) started from the playthrough's position at pin3 loop 97,528 (autoplay runs-pin3/p20; harvested by
# build/min/stage/hot/tools/harvest.mjs; gate/h/eqstick/97528.pos) through the loader's restore (eqstick/mkpos.py), the earthquake in
# its first stage (shuddering every loop), and run 608 loops of p20's keys from loop 97,529 with the four pan keys cleared
# (eqstick/keys.bin: the first record is loop 97,528's, skipped): the man flies west along the mushroom corridor's ceiling at speed and
# then up the x 912 shaft.  PASS: the window never a square or more behind the game's target (elkrun's lag, every loop: under 8
# columns and 32 lines) and every picture checked right.  Before section 86 the window stuck at a square's edge at loop 97,671 for
# 109 loops (real time; 95 timing-neutral), 96 columns behind at most.  rt (default): build/min/elkx; tn: the timing-neutral emulator.
cd "$(dirname "$0")/../.." || exit 1; P=$PWD; B=$(cd "${1:-build/min/e}" && pwd); M=${2:-rt}
W=$(mktemp -d "${TMPDIR:-/tmp}/eqstick.XXXXXX"); trap "[ -n \"$EQKEEP\" ] && echo kept $W || rm -rf $W" EXIT
python3 gate/h/eqstick/mkpos.py $B gate/h/eqstick/97528.pos $W/img > /dev/null || { echo "EQSTICK FAIL: mkpos"; exit 1; }
if [ "$M" = tn ]; then X=${TNELKX:-/Users/ebenupton/exile/port4/build/min/stage/s43/tn/elkx}; TNV="1 30"; else X=${RTELKX:-/Users/ebenupton/exile/port4/build/min/elkx}; TNV=""; fi
PFS=${PFSYM:-$B/../../pf/symbols.txt}; SPS=${SPSYM:-$B/../../sp/symbols.txt}
env KEYS=$P/gate/h/eqstick/keys.bin KEYOFF=1 BUILD=$W/img SPSYM=$SPS PFSYM=$PFS ELKX=$X ${TNV:+TN="$TNV"} PIC=5 MAXBAD=0 PICTMP=$W \
  node gate/h/elkrun.mjs 608 > $W/log 2>&1
grep -E "^elkrun: [0-9]+ loops|picture" $W/log | cut -c1-200 | head -3
L=$(grep "the window against its target" $W/log); echo "$L" | cut -c1-300
python3 - "$L" "$W/log" <<'PY'
import sys, re
m = re.search(r'([0-9]+) and ([0-9]+) at most', sys.argv[1]); log = open(sys.argv[2]).read()
n = re.search(r'^elkrun: ([0-9]+) loops', log, re.M); pic = re.search(r'([0-9]+) with something wrong', log)
ok = m and n and int(n[1]) == 608 and int(m[1]) < 8 and int(m[2]) < 32 and (pic is None or pic[1] == '0')
print(("EQSTICK PASS" if ok else "EQSTICK FAIL") + (f": {n[1] if n else '?'} loops; the window at most {m[1]} columns and {m[2]} lines behind its target" if m else ": no lag line") + (f"; pictures: {pic[1]} wrong" if pic else ""))
sys.exit(0 if ok else 1)
PY
