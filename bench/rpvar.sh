#!/bin/bash
# rpvar.sh NAME USEFILE [SP_X=V ...]: a hot set variant: USEFILE as hot/hotuse.json (and mksp's switches in the environment), build, the hot bank's checks, the 108 windows against rp0 -> build/stage/bench/rpvar-NAME.txt (the tree is left as built: the variant's)
. "$(dirname "$0")/env.sh"; cd $R; N=$1; U=$2; shift 2; for e in "$@"; do export "$e"; done; O=$BS/rpvar-$N.txt
{ echo "variant $N: $U $*"; cp $U hot/hotuse.json
  ./build.sh > $O.b 2>&1 || { tail -5 $O.b; echo "BUILD FAILED"; exit 1; }; grep "^sprite bank\|mksp" $O.b build/b-sp.log | cut -c1-200
  python3 hot/tcheck.py | tail -1; python3 hot/ebtest.py 2>&1 | tail -1; node gate/h/pslot_t.mjs 2>&1 | tail -1; SHEET=0 node gate/h/jcal.mjs 2>&1 | tail -1
  bench/wm.sh $N rp0 2>/dev/null | head -1; } > $O 2>&1
touch $O.done
