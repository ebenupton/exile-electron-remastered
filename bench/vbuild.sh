#!/bin/bash
# vbuild.sh NAME: the VWM=1 build (the logic's view forced to Exile's own: the oracle-equivalent build) of the sources as they stand
# -> build/stage/bench/tree-NAMEv; the product build is rebuilt after
. "$(dirname "$0")/env.sh"; cd $R; N=$BS/tree-$1v
(VWM=1 PFBIN=build/pf/PF.bin SPBIN=build/sp/SP.bin sh main/build.sh > build/b-min-v.log 2>&1) || { echo BUILD FAILED; tail -3 build/b-min-v.log; exit 1; }
rm -rf "$N"; mkdir -p $N/build/min $N/build/sp $N/build/pf; cp -R build/min/e $N/build/min/e; cp build/sp/*.txt build/sp/*.bin $N/build/sp/; cp build/pf/*.txt build/pf/*.bin $N/build/pf/
(PFBIN=build/pf/PF.bin SPBIN=build/sp/SP.bin sh main/build.sh > build/b-min.log 2>&1) || { echo REBUILD FAILED; exit 1; }
cp gate/dead-scratch.txt $N/
md5 -q $N/build/min/e/GAME.rom
