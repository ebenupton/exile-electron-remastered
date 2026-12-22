#!/bin/bash
# gate/unit.sh: the unit timing and bank tools on the live tree's build, two lines each (0 wrong / 0 not of their length everywhere is the gate)
R=/Users/ebenupton/exile/port4; cd $R; export BUILD=$R/build/min/e SPSYM=$R/build/sp/symbols.txt PFSYM=$R/build/pf/symbols.txt
while read -r c; do echo "== $c"; $c 2>&1 | tail -2 | cut -c1-${W:-220}; done <<'L'
python3 hot/tcheck.py
python3 spr/patcheck.py
env UNIT=506 node gate/h/pcal.mjs 6
node gate/h/tkcal.mjs 300
env SHEET=0 node gate/h/jcal.mjs
node gate/h/pslot_t.mjs
node gate/h/pstep_t.mjs 2000
node gate/h/pmake_t.mjs
python3 hot/lwtest.py
python3 hot/ebtest.py
python3 hot/mxtest.py
python3 spr/fatest.py
env ELKX=/Users/ebenupton/exile/port/build/min/grind/elkx-kb node gate/h/kbtest.mjs
L
