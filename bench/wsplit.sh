#!/bin/bash
# wsplit.sh NAME SCENE:FIRST:LAST...: loops FIRST to LAST of windows' scenes traced instruction by instruction in tree-NAME (bench/worst10's emulator) -> build/stage/an-worst/ws/NAME-SCENE; read by bench/wsplit.py
cd /Users/ebenupton/exile/port4; . bench/limit.sh; N=$1; shift; T=$PWD/build/stage/bench/tree-$N
for e in "$@"; do lim; ( IFS=: read S A Z <<< "$e"; O=$PWD/build/stage/an-worst/ws/$N-$S; rm -rf $O; mkdir -p $O; python3 bench/worst10/w10cmds.py $T $O $A $((Z + 1)); bench/worst10/prun.sh $O/rt $T bench/pos-win/$S.pos $S $((Z + 4)) rt $O/cmds.txt; rm -f $O/rt/trace $O/rt/gt.bin ) & done; wait
