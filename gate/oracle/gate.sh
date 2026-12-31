#!/bin/sh
# gate.sh [N]: the gate every applied grind change goes through.  In a private copy of the tree (snap.sh: the
# sources as they are now; ROOT/build/min is not touched):
#   1. ORACLE=1 main/build.sh and main/build.sh (a build error, an assertion or an overflowing bank fails);
#   2. the oracle's binaries must be those of gate/oracle/oracle.md5 -- unless BOTH=1 (the change is meant to touch
#      the oracle's side too): then they may differ, and on PASS the new sums are printed (BLESS=1 writes them);
#   3. the oracle's trace of the first 300 loops (gate/oracle/oracle.mjs) must have md5 8933636da00d3bebad8efc6400885b22;
#   4. gate/h/elkrun.mjs N (default 3000) on the Electron build: state identical to the reference trace every loop
#      (zero page &00-&DF and the state block, less elkrun's listed exceptions), the picture every PIC loops (50).
#      (st, plan section 58: the reference is GATETRACE, default build/data/tn-c12.trace (check/data): the port's own
#      timing-neutral trace of the whole recording, plan section 53, which tracecmp proves identical to the oracle's
#      variant otrace-p1b.bin under section 53's exemptions; build/data/otrace.bin is the oracle's own, which the port
#      has differed from at loop 0 since section 53 in bytes elkrun does not except (tracecmp's EXTRA: &0F &10 &A4 &A5 &93
#      &94 &B0-&B3 &71 &72, and &31 bit 7).
#      PASS needs elkrun's own success line, "elkrun: N loops; against the oracle's trace: identical throughout", and
#      its picture line's "0 with something wrong"; the old test looked for "all identical", which elkrun has not
#      printed since its comparison's report changed, so this step could not pass.)
#      (win, plan section 67: the logic's visibility view follows the window, so the real-time game is no longer the timing-
#      neutral one.  This step runs on the build made with VWM=1 (main/build.sh: the visibility view forced to the game's own,
#      everything else as built): that build's state must still be the reference's every loop -- the equivalence with the
#      oracle, kept in the gate.)
#   4b. (win, plan section 67) gate/h/elkrun.mjs N on the build itself (VWM=0): the picture every PIC loops, 0 wrong; its state
#      is not compared (it plays another game, by design, from wherever the window lags beyond the margin).
#   5. (pt, plan section 66) gate/h/pfid.mjs: the particle fidelity check, the port's particles in two scenes against
#      the BBC original's (gate/h/pfid-ref.json), unless PFID=0.  (Plan section 77: on the build made with SUBSQ=1, the
#      removal test's sub-square term kept, everything else as built: the build itself plays another game from loop 128 of
#      the recording, and its player is not in the wind scene at loop 4,800; the particles' code is the same in both.  2026-12-25: since E85 not the SUBSQ=1 build's
#      either, whose window follows the man: the VWM=1 build again, step 4's)
#   (Plan section 77: VWM=1 implies SUBSQ=1 in main/build.sh: step 4's build is the original's logic, the term kept.)
# Prints the steps and one last line: GATE PASS|FAIL <step>; fields a loop; the bank's free bytes.  Exit 0 on PASS.
#   env: KB=1 (the keyboard test too: needed for any change to scan_keys, kb_back or low's kb_read), ROOT (the port
#        directory: default this one), WORK (default ROOT/build/min/grind/gate; give each parallel
#        gate its own), BOTH, BLESS, PIC, TREE (an existing snap.sh tree to gate as it is, not a new copy),
#        GATETRACE (step 4's reference trace), TRACESYM (its build's symbols: default clip/tree-c12's, the default trace's)
HERE=$(cd "$(dirname "$0")" && pwd); N=${1:-3000}
ROOT=${ROOT:-$(cd "$HERE/../.." && pwd)}; WORK=${WORK:-$ROOT/build/min/grind/gate}
MD5=8933636da00d3bebad8efc6400885b22
mkdir -p "$WORK"; WORK=$(cd "$WORK" && pwd)
# (the picture check reads the sprite bank's variables by build/sp/symbols.txt, which must be the installed image's
# (sp/SP.bin); while another build of the sprite bank is under way there, build/min/grind/spsym-installed.txt holds
# the installed image's: remove that file once the two agree again)
if [ -z "$SPSYM" ] && [ -f "$ROOT/build/min/grind/spsym-installed.txt" ]; then SPSYM=$ROOT/build/min/grind/spsym-installed.txt; export SPSYM; fi
fail() { echo "GATE FAIL $1"; exit 1; }
if [ -n "$TREE" ]; then T=$TREE; else T=$(sh "$HERE/snap.sh" "$WORK" "$ROOT") || fail "snapshot"; fi
( cd "$T" && ORACLE=1 sh main/build.sh ) > "$WORK/oracle-build.log" 2>&1
if [ $? -ne 0 ] || grep -qiE "error|assert" "$WORK/oracle-build.log" || [ ! -s "$T/build/min/o/EXL.bin" ]; then
  grep -iE -A2 "error|assert" "$WORK/oracle-build.log" | head -6 | cut -c1-200; fail "oracle build ($WORK/oracle-build.log)"; fi
( cd "$T" && VWM=1 sh main/build.sh && rm -rf build/min/ev && cp -a build/min/e build/min/ev ) > "$WORK/elk-build-vwm.log" 2>&1
if [ $? -ne 0 ] || grep -qiE "error|assert" "$WORK/elk-build-vwm.log" || [ ! -s "$T/build/min/ev/GAME.rom" ]; then
  grep -iE -B2 -A4 "error|assert" "$WORK/elk-build-vwm.log" | head -12 | cut -c1-200; fail "Electron build, VWM=1 ($WORK/elk-build-vwm.log)"; fi
( cd "$T" && VWM=1 sh main/build.sh && rm -rf build/min/es && cp -a build/min/e build/min/es ) > "$WORK/elk-build-subsq.log" 2>&1
if [ $? -ne 0 ] || grep -qiE "error|assert" "$WORK/elk-build-subsq.log" || [ ! -s "$T/build/min/es/GAME.rom" ]; then
  grep -iE -B2 -A4 "error|assert" "$WORK/elk-build-subsq.log" | head -12 | cut -c1-200; fail "Electron build for pfid, VWM=1 ($WORK/elk-build-subsq.log)"; fi
( cd "$T" && sh main/build.sh ) > "$WORK/elk-build.log" 2>&1
if [ $? -ne 0 ] || grep -qiE "error|assert" "$WORK/elk-build.log" || [ ! -s "$T/build/min/e/GAME.rom" ]; then
  grep -iE -B2 -A4 "error|assert" "$WORK/elk-build.log" | head -12 | cut -c1-200; fail "Electron build ($WORK/elk-build.log)"; fi
SIZES=$(python3 - "$T/build/min/e/symbols.txt" <<'P'
import re, sys
s = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(sys.argv[1]).read())}
print(f"bank free {0xBFE0 - s['game_end']} bytes (ends &{s['game_end']:04X}); cold &0500-&{s['cold_end']:04X} ({0x3000 - s['cold_end']} free below &3000); low {s['low_end'] - s['low_start']} bytes")
P
)
( cd "$T/build/min/o" && md5 -r EXL.bin EXH.bin EXC.bin EXMC.bin ) > "$WORK/oracle.md5" 2>/dev/null || fail "oracle binaries missing"
if cmp -s "$WORK/oracle.md5" "$HERE/oracle.md5"; then echo "oracle binaries: unchanged"
elif [ "$BOTH" = 1 ]; then echo "oracle binaries: CHANGED (BOTH=1: allowed; the trace must still be the oracle's)"
else diff "$HERE/oracle.md5" "$WORK/oracle.md5" | head -8; echo "$SIZES"; fail "oracle binaries changed (the oracle's side of an IF MIN was touched; BOTH=1 if that is meant)"; fi
if [ -s "$T/build/min/o/exile.ssd" ]; then   # (the oracle's disc: made only with the original disc (main/build.sh ORIGDISC); run on beebjit, gate/h/pbj.mjs)
  O=$(cd "$ROOT" && BUILDO="$T/build/min/o" node "$HERE/oracle.mjs" 300 2> "$WORK/oracle-run.log" | tail -1)
  case "$O" in *"$MD5"*) echo "oracle trace: 300 loops, md5 $MD5 (right)";; *) echo "oracle trace: $O (want $MD5)"; echo "$SIZES"; fail "oracle trace md5";; esac
else   # (no original disc, so no oracle run: the committed oracle trace (check/data, OTRACE) is checked instead: its first 300 loops' md5 is this
  #    step's; the binaries that made it are those of step 2)
  OT=${OTRACE:-$ROOT/build/data/otrace.bin}; O=$(head -c $((300 * 0x459)) "$OT" 2>/dev/null | python3 -c "import hashlib, sys; print(hashlib.md5(sys.stdin.buffer.read()).hexdigest())")
  [ "$O" = "$MD5" ] && echo "oracle trace: not run (no original disc); the committed oracle trace's first 300 loops: md5 $MD5 (right)" || { echo "oracle trace: the committed one's first 300 loops: md5 $O (want $MD5)"; echo "$SIZES"; fail "oracle trace md5"; }
fi
# KB=1: the keyboard test first (gate/h/kbtest.mjs: the gate's run cannot see the keyboard).  It needs an elkx with the
# `key` command (gate/h/mkelkx.sh): ELKXKB, else build/min/grind/elkx-kb if there is one, else elkrun's
if [ "$KB" = 1 ]; then
  KX=${ELKXKB:-$ROOT/build/min/grind/elkx-kb}; [ -x "$KX" ] || KX=${ELKX:-$ROOT/emu/build/elkx}
  K=$(cd "$ROOT" && ELKX="$KX" BUILD="$T/build/min/e" node gate/h/kbtest.mjs 2> "$WORK/kbtest.err" | tee "$WORK/kbtest.log" | tail -4)
  echo "$K" | cut -c1-240
  case "$K" in *"0 wrong: PASS"*) ;; *) echo "$SIZES"; fail "keyboard test ($WORK/kbtest.log)";; esac
fi
GT=${GATETRACE:-$ROOT/build/data/tn-c12.trace}; [ -f "$GT" ] || fail "step 4's reference trace $GT is missing"
# (hot, plan section 81: the reference is a port's trace, whose pointers' pages (zero page &7D, &81, &A5: wall_base_y_lookup's and
# map_data's) follow that port's placement, not the oracle's: elkrun takes them from TRACESYM, the reference build's symbols; default
# the default reference's own build)
GTS=${TRACESYM:-$ROOT/build/data/tn-c12.symbols.txt}; [ -f "$GTS" ] || fail "step 4's reference symbols $GTS are missing"
( cd "$ROOT" && TRACE="$GT" TRACESYM="$GTS" BUILD="$T/build/min/ev" PICTMP="$WORK" PIC=${PIC:-50} node gate/h/elkrun.mjs "$N" ) > "$WORK/elkrun.log" 2> "$WORK/elkrun.err"; RC=$?
echo "(step 4: the VWM=1 build against the reference)"
grep -E "^loop [0-9]+: " "$WORK/elkrun.log" | head -4 | cut -c1-240
R=$(grep "^elkrun:" "$WORK/elkrun.log" | cut -c1-260); echo "${R:-elkrun: no result (see $WORK/elkrun.log, elkrun.err)}"
grep -E "picture:" "$WORK/elkrun.log" | sed 's/^ *//' | cut -c1-240
F=$(echo "$R" | sed -n 's/.*fields: \([0-9.]*\) a loop.*/\1/p')
if [ $RC -eq 0 ] && echo "$R" | grep -q "^elkrun: $N loops; against the oracle's trace: identical throughout" && grep -qE "picture: [0-9]+ checked against the map[^,]*, 0 with something wrong" "$WORK/elkrun.log"; then
  if [ "$BOTH" = 1 ] && ! cmp -s "$WORK/oracle.md5" "$HERE/oracle.md5"; then
    if [ "$BLESS" = 1 ]; then cp "$WORK/oracle.md5" "$HERE/oracle.md5"; echo "gate/oracle/oracle.md5 rewritten"; else echo "(BLESS=1 to record the new oracle binaries in gate/oracle/oracle.md5)"; fi; fi
  # 4b. (win, plan section 67) the build itself: its pictures (its state is another game's, by design)
  ( cd "$ROOT" && TRACE="$GT" TRACESYM="$GTS" BUILD="$T/build/min/e" PICTMP="$WORK" PIC=${PIC:-50} node gate/h/elkrun.mjs "$N" ) > "$WORK/elkrun-v.log" 2> "$WORK/elkrun-v.err"; VRC=$?
  RV=$(grep "^elkrun:" "$WORK/elkrun-v.log" | cut -c1-300); echo "(step 4b: the build itself) ${RV:-elkrun: no result (see $WORK/elkrun-v.log)}"
  grep -E "picture:" "$WORK/elkrun-v.log" | sed 's/^ *//' | cut -c1-200
  echo "$RV" | grep -q "^elkrun: $N loops" && grep -qE "picture: [0-9]+ checked against the map[^,]*, 0 with something wrong" "$WORK/elkrun-v.log" || { echo "$SIZES"; fail "the build's own pictures ($WORK/elkrun-v.log)"; }
  F=$(echo "$RV" | sed -n 's/.*fields: \([0-9.]*\) a loop.*/\1/p')
  # 5. (pt, plan section 66) the particle fidelity check: the port's particles in two scenes against the BBC original's
  #    (gate/h/pfid.mjs, its reference gate/h/pfid-ref.json); PFID=0 leaves it out
  if [ "${PFID:-1}" != 0 ]; then
    ( cd "$ROOT" && BUILD="$T/build/min/es" PICTMP="$WORK" node gate/h/pfid.mjs ) > "$WORK/pfid.log" 2>&1; PRC=$?
    grep -E "^pfid: " "$WORK/pfid.log" | cut -c1-200
    [ $PRC -eq 0 ] || { grep FAIL "$WORK/pfid.log" | head -8 | cut -c1-200; echo "$SIZES"; fail "particle fidelity ($WORK/pfid.log)"; }
  fi
  echo "GATE PASS $N loops; $F fields a loop; $SIZES"; exit 0
fi
echo "$SIZES"; fail "elkrun (state or picture differs, or the run stopped: $WORK/elkrun.log)"
