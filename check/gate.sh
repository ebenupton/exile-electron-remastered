#!/bin/bash
# check/gate.sh NAME [ARG]: one of the port's gates on this tree, its output shown and its verdict judged as the install judged it
# (check/README.md: every gate, what it proves, where it came from); exit 0 on PASS.  check/prep.sh runs first.  The gates run on the
# snapshots tree-cur and tree-curv (build/stage/bench), their outputs under build/stage.
cd "$(dirname "$0")/.."; R=$PWD; G=$1; shift
sh check/prep.sh || { echo "check/prep.sh FAILED"; exit 1; }
T=build/stage/check; mkdir -p $T; O=$T/$G.out
pass() { echo "== $G: PASS"; exit 0; }; fail() { echo "== $G: FAIL${1:+ ($1)}"; exit 1; }
case $G in
whole)    # gate/oracle/gate.sh's whole form (ARG: loops; default all 115,570)
  gate/whole.sh ${1:-115570} | tee $O; grep -q "^GATE PASS" $O && pass; fail;;
tn)       # the timing-neutral whole recording against the reference and the oracle variant, with the dead-scratch taint check
  bench/tn.sh cur v | tee $O
  [ $(grep -c "^tracecmp: 115570 loops compared (115570 and 115570 in the files): IDENTICAL at every loop" $O) = 3 ] && grep -q "^TAINT PASS" $O && pass; fail;;
partreq)  # the particles asked for over the recording (bench/tn.sh cur v's log: run tn first)
  [ -f build/stage/bench/tn-curv/tn.log ] || bench/tn.sh cur v > /dev/null
  gate/partreq.sh cur | tee $O; grep -q "^PARTREQ PASS" $O && pass; fail;;
posab)    # the 112 underground positions, timing-neutral, against fin24's
  gate/posab.sh cur ${1:-fin24} | tee $O; grep -qE "^posab cur [a-z0-9]+: 112 positions, 34382 loops; 0 not identical" $O && pass; fail;;
taint)    # the dead-scratch check over the B2 and B4 positions (the whole recording's rides on tn)
  gate/taint/taint.sh cur pos | tee $O; [ "$(tail -1 $O)" = "TAINT PASS" ] && pass; fail;;
unit)     # the unit timing and bank tools on the build (gate/unit.sh has no verdict line: judged as gate/tools.sh judges its tools)
  gate/unit.sh | tee $O
  V='Traceback|Error|[1-9][0-9]* took more|OTHER ACCESSES|FAIL|WRONG|NOT SO|the ways are NOT|(^|[^0-9.])[1-9][0-9]* (wrong|not of their length|over (its|their|what)|differences|not identical)'
  [ $(grep -c "^== " $O) = 13 ] && ! grep -qE "$V" $O && pass; fail;;
tools)    # the banks' own tools (sprite bank, units, keyboard, playfield sim and checks, pftb eight ways, the hot set's report)
  gate/tools.sh cur | tee $O; grep -q "^TOOLS PASS" $O && pass; fail;;
pfid)     # the particle fidelity check alone (also step 5 of whole)
  gate/pfid.sh | tee $O; grep -q "^pfid: PASS" $O && pass; fail;;
lose)     # fields lost by force, twelve lengths on two seeds: back at its place, the picture right
  gate/lose.sh cur | tee $O; grep -q "^LOST PASS" $O && pass; fail;;
viewkeys) # the view keys from a standing man: the window goes where they ask and comes back
  gate/viewkeys.sh cur | tee $O; grep -q "^VIEWKEYS PASS" $O && pass; fail;;
enter)    # every square that enters the spawning view gets its objects
  gate/enter.sh cur 2 | tee $O; grep -q "^ENTER PASS" $O && pass; fail;;
edge)     # the edge test: seeds EDGE_SEEDS ("A B", default the install's "301 480"), 6,000 fields each: all clean
  set -- ${EDGE_SEEDS:-301 480}; gate/edge.sh cur $1 $2 | tee $O; grep -qE "^edge $1-$2: *$(($2 - $1 + 1)) seeds, 0 not clean" $O && pass; fail;;
late)     # updates always drawn, none more than one loop late: 108 windows, 112 B2, 30 B4 in real time
  gate/late.sh cur | tee $O; grep -q "^LATE PASS" $O && pass; fail;;
flick)    # zero flicker: no display inside a sprite op (late's sets, B1, the playthrough in pieces)
  gate/flick.sh cur | tee $O; grep -q "^FLICK PASS" $O && pass; fail;;
ledger)   # the long slot's ledger over the 220 scenes and the whole recording
  gate/ledger.sh cur | tee $O; grep -q "^LEDGER PASS" $O && pass; fail;;
leak)     # &7E07 kept zero and page 3's code whole in every run of the sets the other gates left (run late, flick, whole first)
  S=build/stage/bench; L=""; for d in $S/w-cur $S/b2-cur-log $S/b4-cur-log build/stage/gate/whole-115570 $S/pc-cur $S/fb1-cur; do [ -d $d ] && L="$L $d"; done
  gate/leak.sh $L | tee $O; grep -q "^LEAK PASS" $O && grep -q "^PAGE3 PASS" $O && pass; fail;;
camera)   # what moves the view or depends on it, scripted on the product build and on fin24 (the game's own camera)
  [ -d build/stage/bench/tree-fin24 ] || sh check/reftree.sh fin24 > /dev/null; gate/camera.sh cur | tee $O; grep -q "^CAMERA PASS" $O && pass; fail;;
quick)    # eqstick (real time and TN), the forced water/flash/earthquake runs (fxt A, B, C), the UI flow on four machine models
  gate/quick.sh cur | tee $O; grep -q "^QUICK PASS" $O && pass; fail;;
proofs)   # save and restore: from the disc, saved at a loop and restored, identical to saving and going on (gates.sh's four loops and more31's 49,100)
  gate/proofs.sh cur ${*:-3000 20000 49100 60000 100000} | tee $O; n=$(echo ${*:-3000 20000 49100 60000 100000} | wc -w)
  [ $(grep -c "^proof [0-9]*: PROOF PASS" $O) = $n ] && pass; fail;;
viewflow) # from the disc by the real keys: the view moved, a pause, a save, a new game, the save loaded
  python3 gate/viewflow.py cur | tee $O; grep -q "^VIEWFLOW PASS" $O && pass; fail;;
snd)      # the forty sound effects alone: the sound registers' write sequence the same as fin2's (the install's reference, committed)
  gate/snd.sh cur fin2 | tee $O; grep -q "^SND PASS" $O && pass; fail;;
outs)     # what the game sends out over the whole recording, timing-neutral: each channel's events and checksums.  The install compared
          # with fin13 and reported plot and target apart (the drawing and the camera changed since); judged here: fin40's outputs exactly
  python3 check/data.py outs/fin13-115570.txt outs/fin40-115570.txt > /dev/null || fail data
  gate/outs/run.sh cur | tee $O; F=build/stage/outs/cur-115570.txt
  echo "== against fin13's (the install's report):" | tee -a $O; python3 gate/outs/outs.py cmp build/data/outs/fin13-115570.txt $F | tee -a $O
  echo "== against fin40's:" | tee -a $O; python3 gate/outs/outs.py cmp build/data/outs/fin40-115570.txt $F | tee -a $O | tail -1 | grep -q "^OUTS PASS" && pass; fail;;
reqs)     # every particle request the ring takes, in order, the same as fin25's over the whole recording (fin25's and the control fin27's
          # runs committed: check/data reqs/); the control has to fail
  for n in fin25 fin27; do for f in rq-$n/log rq-$n/took.txt rq-$n/full.txt tree-${n}v/build/min/e/symbols.txt tree-${n}v/build/min/e/LOWIMG; do
    python3 check/data.py reqs/$f > /dev/null || fail data; [ -f build/stage/bench/$f ] || { mkdir -p $(dirname build/stage/bench/$f); cp build/data/reqs/$f build/stage/bench/$f; }; done; done
  gate/reqs.sh cur | tee $O; python3 gate/reqs.py cmp cur fin25 | tee -a $O; echo "== the control, which has to fail:" | tee -a $O
  python3 gate/reqs.py cmp fin27 fin25 | tee -a $O | tail -1 | grep -q "^REQS FAIL" && [ "$(grep -c '^REQS PASS' $O)" = 1 ] && pass; fail;;
audit)    # what the state gates cannot see: code and constant data left whole (250 scenes of the product, the whole recording, a session
          # from the disc), the paths only the product runs, the squares that enter and the views on the 6502 model
  gate/audit.sh cur | tee $O; grep -q "^AUDIT PASS" $O && pass; fail;;
start)    # the display's start written in a safe place in every field, wherever a ULA takes it (20 scenes and the disc's own session)
  gate/glitch/start.sh cur | tee $O; grep -q "START PASS" $O && pass; fail;;
*) echo "check/gate.sh: no gate $G"; exit 1;;
esac
