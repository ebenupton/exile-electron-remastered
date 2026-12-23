#!/bin/bash
# pool.sh NAME POS:LOOPS...: the pool's asks, fills and finds (build/stage/fc-NAME.cmds) on window positions
cd /Users/ebenupton/exile/port4; python3 bench/poolcmds.py $1; . bench/env.sh; t=$1; shift
for e in "$@"; do lim; ( L=${e%%:*}; O=$BS/fc-$t/$L; mkdir -p $O; sed "s#@/#$O/#" build/stage/fc-$t.cmds > $O/cmds.txt; T=$BS/tree-$t; python3 bench/mkpos.py $T/build/min/e bench/pos-win/$L.pos $O/img
env KEYS=$R/bench/p20-full.keys.bin KEYOFF=$((L+1)) ELKCMDS=$O/cmds.txt BUILD=$O/img SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$ELKX_RT PIC=0 MAXBAD=0 PICTMP=$O TRACEOUT=$O/trace FIELDSOUT=$O/fields.bin node bench/h/elkrun.mjs ${e##*:} > $O/log 2>&1; rm -rf $O/img $O/trace ) & done; wait
