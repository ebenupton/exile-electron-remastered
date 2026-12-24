#!/bin/bash
# gate/late.sh NAME: the user's rule "updates always drawn, no more than one loop delayed" (real time, tree-NAME, a snapshot by
# bench/snap.sh): on the 108 windows, the 112 underground positions (B2) and the 30 endgame positions (B4), every op published is drawn,
# none more than one loop after its loop (bench/o4an.py's lateness, one yardstick for every build), all ops and the man's.  "LATE PASS".
R=/Users/ebenupton/exile/port4; . $R/bench/env.sh; N=$1; cd $R; bad=0
[ -f $BS/w-$N/tree ] || bench/posset.sh w $N rt 6 > /dev/null
for K in b2 b4; do LOG=1 bench/posset.sh $K $N rt 6 > /dev/null; done
for K in w b2 b4; do S=$N; [ $K = w ] || S=$N-log
  O=$(KIND=$K LATE=1 python3 bench/o4an.py $S) || { echo "$K: o4an failed"; bad=1; continue; }
  echo "$O" | grep -E "^lateness|^positions never" | sed "s/^/$K: /"
  echo "$O" | grep -E "^lateness" | grep -qvE "max [01]$" && bad=1; echo "$O" | grep "^positions never" | grep -q "replaced 0 .*man's 0 " || bad=1; done
python3 gate/complete.py $N --need w,b2log,b4log | grep -E " w |b2log|b4log|COMPLETE" || true; python3 gate/complete.py $N --need w,b2log,b4log > /dev/null || bad=1      # (every scene whole: gate/complete.py)
[ $bad = 0 ] && echo "LATE PASS" || { echo "LATE FAIL"; exit 1; }
