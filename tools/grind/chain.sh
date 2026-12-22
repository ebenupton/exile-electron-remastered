#!/bin/bash
# chain.sh: every step's source in turn: build, VWM build, the 112 positions (step.sh) -> build/stage/log/posab-cNN.out; then the final tree's checks
cd /Users/ebenupton/exile/port4/build/stage/gt-by; S=build/stage-src; LG=build/stage/log
for i in 01 02 03 04 05 06 07; do
  cp $S/$i.6502 game/exile.6502
  if [ $i -ge 05 ]; then cp $S/05.gfx.6502 min/gfx.6502; cp $S/05.gfxc.6502 min/gfxc.6502; else cp min/gfx.6502.orig0 min/gfx.6502; cp min/gfxc.6502.orig0 min/gfxc.6502; fi
  build/stage/an/step.sh c$i
  python3 tools/mapreport.py | head -1 >> $LG/posab-c$i.out; grep -a "cold free" build/min/e/compile.txt | tail -1 >> $LG/posab-c$i.out
  rm -rf build/stage/bench/tree-c$i 2>/dev/null
  [ $i = 07 ] || rm -rf build/stage/bench/tree-c${i}v
done
touch $LG/chain.done
# the final tree (c07v = the VWM build of step 7; the live tree is step 7's product build)
( build/stage/an/lcyc.sh c07v > $LG/lcyc-c07.out 2>&1; python3 build/stage/an/mxv.py by0vv c07v >> $LG/lcyc-c07.out 2>&1 )
bench/snap.sh f7 > /dev/null; rm -rf build/stage/bench/tree-f7v; cp -R build/stage/bench/tree-c07v build/stage/bench/tree-f7v
( bench/tn.sh f7 v > $LG/tn-f7.out 2>&1; rm -f build/stage/bench/tn-f7v/tn.trace; touch $LG/tn-f7.done ) &
( NOSNAP=1 bench/wm.sh f7 by0 > $LG/wm-f7.out 2>&1; touch $LG/wm-f7.done ) &
sleep 30
gate/whole.sh 3000 > $LG/whole-f7.out 2>&1
gate/pfid.sh > $LG/pfid-f7.out 2>&1
wait
touch $LG/final.done
