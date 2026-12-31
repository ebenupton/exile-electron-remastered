#!/bin/bash
# gate/whole.sh [N]: gate/oracle/gate.sh on the tree as it stands (the oracle's binaries, its trace, the keyboard test, the VWM=1 build
# identical to the reference trace for N loops (default the whole recording, 115570), pictures 0 wrong, the build's own pictures, the
# particle fidelity check) -> build/stage/gate/whole-N/; the product build is rebuilt last by gate.sh itself.
# The reference (check/data/MANIFEST.md): the port's own timing-neutral trace of the whole recording, tn-c12, with its build's symbols,
# as at the install of fin40.  Without the original disc the oracle is not run: step 3 checks the committed oracle trace instead.
# (It rebuilds build/min in this tree: run nothing else that reads build/min/e beside it.)
R=$(cd "$(dirname "$0")/.." && pwd); D=$R/build/data; N=${1:-115570}; W=$R/build/stage/gate/whole-$N; mkdir -p $W
cd $R && python3 check/data.py otrace.bin loopkeys.bin world.bin tn-c12.trace tn-c12.symbols.txt > /dev/null || { echo "GATE FAIL reference data (check/data.py)"; exit 1; }
ORIGDISC=${ORIGDISC-} KB=1 ELKXKB=$R/emu/build/elkx ROOT=$R TREE=$R WORK=$W SPSYM=$R/build/sp/symbols.txt PFSYM=$R/build/pf/symbols.txt \
  GATETRACE=$D/tn-c12.trace TRACESYM=$D/tn-c12.symbols.txt sh gate/oracle/gate.sh $N
