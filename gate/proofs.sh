#!/bin/bash
# gate/proofs.sh NAME [LOOPS...]: the save-and-restore proof (the last study's proof.sh) on the build as it stands, at loops 3000 20000
# 60000 100000 (to the end of the recording), four at once -> build/stage/gate/NAME/proof-L/proof.txt; "PROOF PASS" at each is the gate.
# The reference for the informational "never saved" comparison is bench's tn-NAME (the product build's own TN run) if it exists, else tn-NAMEv.
R=/Users/ebenupton/exile/port4; PS=/Users/ebenupton/exile/port/build/min/stage; G=$R/build/stage/gate/$1; BS=$R/build/stage/bench; N0=$1; shift; mkdir -p $G; cd $R
T=$BS/tree-$N0; [ -d $T ] || { echo "no tree-$N0: bench/snap.sh first"; exit 1; }
one() { L=$1; N=${PROOFN:-$((115570 - L - 1))};   # (PROOFN: a short one, for finding a fault: never the gate)
  O=$G/proof-$L; mkdir -p $O; cp $T/build/min/e/exile-min.ssd $O/d.ssd
  ENV="BUILD=$T/build/min/e SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt PICTMP=$O PIC=0 ELKX=$PS/ui/elkx/elkx-tnfs"; EL=$R/gate/h/elkrun-sv.mjs
  env $ENV TN="1 30" BOOTDISC=$O/d.ssd SAVEAT=$L SAVENAME=P$L CONTINUE=1 SAVEDUMP=1 TRACEOUT=$O/a.trace GTOUT=$O/a.gt node $EL $((L + 1 + N)) > $O/a.log 2>&1
  RNG=$(grep -o "@rng [0-9a-f]*" $O/a.log | cut -d' ' -f2)
  python3 - $O $L <<'PY'
import sys; O, L = sys.argv[1], int(sys.argv[2]); R = 0x459
a = open(O + '/a.trace', 'rb').read(); open(O + '/cont.trace', 'wb').write(a[(L + 1) * R:])
g = open(O + '/a.gt', 'rb').read(); open(O + '/cont.gt', 'wb').write(g[(L + 1) * 4:])
PY
  cp $O/d.ssd $O/r.ssd
  env $ENV TN="1 30" BOOTDISC=$O/r.ssd LOADPOS=P$L TNRNG=$RNG KEYOFF=$((L + 1)) TRACEOUT=$O/rest.trace GTOUT=$O/rest.gt node $EL $N > $O/b.log 2>&1
  SY=$T/build/min/e/symbols.txt
  python3 $PS/pan/tools/posfile.py $O/d.ssd P$L > $O/proof.txt; python3 $PS/pan/tools/posmatch.py $O/save-state.bin $O/d.ssd P$L $SY >> $O/proof.txt
  echo "== restore against save-and-continue:" >> $O/proof.txt; GTA=$O/rest.gt GTB=$O/cont.gt node gate/h/tracecmp.mjs $O/rest.trace $O/cont.trace $SY $SY >> $O/proof.txt 2>&1
  n=$(grep -c 'IDENTICAL at every loop' $O/proof.txt)   # (and over every loop there is: two empty traces are identical too)
  m=$(grep -oE "[0-9]+ loops compared" $O/proof.txt | awk '{print $1}' | sort -n | head -1); [ "$n" = 2 ] && [ "${m:-0}" -ge $((N - 2)) ] && echo "PROOF PASS: restore = save-and-continue (trace and game_time)" >> $O/proof.txt || echo "PROOF FAIL: restore differs from save-and-continue" >> $O/proof.txt
  rm -f $O/a.trace $O/cont.trace $O/rest.trace; echo "proof $L: $(tail -1 $O/proof.txt)"; }
for L in ${@:-3000 20000 60000 100000}; do . /Users/ebenupton/exile/port4/bench/limit.sh; lim; one $L & done; wait
