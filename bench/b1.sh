#!/bin/bash
# b1.sh NAME: B1: the whole recording in real time (elkx-o4, the shared harness) on tree-NAMEv (the VWM=1 build: the same game in every
# build) -> build/stage/bench/b1-NAME/fields.bin; then b1an.py NAME base prints mean, own worst 1% / 0.1%, most
. "$(dirname "$0")/env.sh"; cd $R; T=$BS/tree-$1v; V=$BS/b1-$1; mkdir -p $V
BUILD=$T/build/min/e SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$ELKX_RT PIC=0 MAXBAD=0 PICTMP=$V TRACEOUT=$V/trace FIELDSOUT=$V/fields.bin node $R/bench/h/elkrun.mjs > $V/log 2> $V/err
rm -f $V/trace; echo done >> $V/log
