#!/bin/bash
# gate/pfid.sh: the particle fidelity check alone on the live tree (the VWM=1 build, which stays on the recorded course: its wind scene is loop 4,800's (E85, E90: the build itself is by then elsewhere: 4 particles followed); into build/min/es, as gate/oracle/gate.sh makes it;
# the product build is rebuilt after)
R=$(cd "$(dirname "$0")/.." && pwd); cd $R; mkdir -p build/stage/pfid
( VWM=1 sh main/build.sh && rm -rf build/min/es && cp -a build/min/e build/min/es ) > build/stage/pfid/build.log 2>&1
sh main/build.sh > /dev/null 2>&1
BUILD=$R/build/min/es PICTMP=$R/build/stage/pfid node gate/h/pfid.mjs > build/stage/pfid/pfid.log 2>&1
grep "steps\|^pfid: \|FAIL" build/stage/pfid/pfid.log | cut -c1-160
