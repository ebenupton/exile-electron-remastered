#!/bin/bash
# gate/pfid.sh: the particle fidelity check alone on the live tree (the SUBSQ=1 build into build/min/es, as min/grind/gate.sh makes it;
# the product build is rebuilt after)
R=/Users/ebenupton/exile/port4; cd $R; mkdir -p build/stage/pfid
( SUBSQ=1 sh min/build.sh && rm -rf build/min/es && cp -a build/min/e build/min/es ) > build/stage/pfid/build.log 2>&1
sh min/build.sh > /dev/null 2>&1
BUILD=$R/build/min/es PICTMP=$R/build/stage/pfid node min/h/pfid.mjs > build/stage/pfid/pfid.log 2>&1
grep "steps\|^pfid: \|FAIL" build/stage/pfid/pfid.log | cut -c1-160
