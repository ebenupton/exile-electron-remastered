#!/bin/bash
# gate/all.sh NAME: every gate on the tree as it stands (tree-NAME must be its snapshot: bench/snap.sh or wm/measure): the VWM=1 build,
# then, one stage after another: TN whole recording + the 112 positions; the banks' tools; the edge sweep 301-480 (2026-12-26: 120 fresh seeds more); eqstick, fxt, uiflow; the save proofs.
# The live tree must not be rebuilt until build/stage/gate/NAME/live.done exists (the VWM=1 build and the copy for the tools and the edge test).
R=/Users/ebenupton/exile/port4; G=$R/build/stage/gate/$1; mkdir -p $G; cd $R; rm -f $G/live.done $G/all.done; . /Users/ebenupton/exile/port4/bench/limit.sh   # (one stage at a time: the machine is shared)
bench/vbuild.sh $1 > $G/vbuild.out 2>&1
GT=$(gate/gtree.sh $1); touch $G/live.done   # (the live tree is free from here: the tools and the edge test run in the copy)
( bench/tn.sh $1 v > $G/tn.out 2>&1; gate/partreq.sh $1 > $G/partreq.out 2>&1; gate/posab.sh $1 > $G/posab.out 2>&1; gate/taint/taint.sh $1 pos > $G/taint.out 2>&1 )
( $GT/gate/tools.sh $1 > $G/tools.out 2>&1; $GT/gate/edge.sh $1 301 480 4 > $G/edge.out 2>&1; rm -rf $GT/build/min/edgetest/runs )
( gate/late.sh $1 > $G/late.out 2>&1 )
( gate/controls.sh $1 > $G/controls.out 2>&1 )
( gate/quick.sh $1 > $G/quick.out 2>&1; [ -n "$NOPROOF" ] || gate/proofs.sh $1 > $G/proofs.out 2>&1 )
wait; touch $G/all.done
echo "== tn:"; cat $G/tn.out | cut -c1-160; echo "== partreq:"; cat $G/partreq.out; echo "== posab:"; tail -1 $G/posab.out; echo "== tools:"; cut -c1-200 $G/tools.out; echo "== edge:"; tail -1 $G/edge.out; echo "== controls:"; cut -c1-300 $G/controls.out; echo "== quick:"; cut -c1-200 $G/quick.out; echo "== proofs:"; cat $G/proofs.out 2>/dev/null | cut -c1-160; echo "== taint (B2, B4):"; tail -1 $G/taint.out; echo "== late:"; cat $G/late.out
