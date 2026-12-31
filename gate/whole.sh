#!/bin/bash
# gate/whole.sh [N]: gate/oracle/gate.sh on the tree as it stands (the oracle's binaries, its trace, the keyboard test, the VWM=1 build
# identical to the reference trace for N loops (default the whole recording, 115570), pictures 0 wrong, the build's own pictures, the
# particle fidelity check) -> build/stage/gate/whole-N/; the product build is rebuilt last by gate.sh itself
R=/Users/ebenupton/exile/port4; PS=/Users/ebenupton/exile/port/build/min/stage; N=${1:-115570}; W=$R/build/stage/gate/whole-$N; mkdir -p $W
cd $R && KB=1 ELKXKB=/Users/ebenupton/exile/port/build/min/grind/elkx-kb ROOT=$R TREE=$R WORK=$W SPSYM=$R/build/sp/symbols.txt PFSYM=$R/build/pf/symbols.txt \
  GATETRACE=$PS/clip/tn-c12/tn.trace TRACESYM=$PS/clip/tree-c12/build/min/e/symbols.txt sh gate/oracle/gate.sh $N
