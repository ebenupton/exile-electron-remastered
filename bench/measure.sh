#!/bin/bash
# measure.sh NAME [PREV]: snapshot the build as tree-NAME, run the 108 windows (with the display loggers), B2 and B4 in real time, and print
# the table against base (port @ 5968c52) and, if given, against PREV -> also appended to build/stage/bench/measure-NAME.txt
. "$(dirname "$0")/env.sh"; cd $R; N=$1; P=$2
bench/snap.sh $N > /dev/null; bench/posset.sh w $N rt 7 > /dev/null; bench/posset.sh b2 $N rt 7 > /dev/null; bench/posset.sh b4 $N rt 7 > /dev/null
python3 bench/table.py $N base $P | tee $BS/measure-$N.txt
