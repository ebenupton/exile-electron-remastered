#!/bin/bash
# snap.sh NAME: the build as it stands (build/min/e, build/sp, build/pf) kept as build/stage/bench/tree-NAME for the benches
. "$(dirname "$0")/env.sh"; T=$BS/tree-$1; [ -n "$1" ] || exit 1
rm -rf "$T"; mkdir -p $T/build/min; cp -R $R/build/min/e $T/build/min/e; mkdir -p $T/build/sp $T/build/pf
cp $R/build/sp/*.txt $R/build/sp/*.bin $T/build/sp/ 2>/dev/null; cp $R/build/pf/*.txt $R/build/pf/*.bin $T/build/pf/ 2>/dev/null
cp $R/gate/dead-scratch.txt $T/   # (the dead bytes listed for THIS build: gate/h/tracecmp.mjs, gate/taint/mkcmd.py)
md5 -q $T/build/min/e/GAME.rom
