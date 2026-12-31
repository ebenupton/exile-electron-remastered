#!/bin/bash
# start.sh NAME: a standing gate (E81): the display's start (&FE02, &FE03) written in a safe place in every field, wherever a ULA takes it: at the last line's sync (h 768), at the sync's end (832) or at the line's end (1023, as the FPGA and the emulator).  tree-NAME over sixteen scenes of B2 and four full of
# jumps, and its disc from the boot through the title, the Supervisor, the game, SHIFT+f9, the Supervisor and the game again; then the sixteen scenes shown by a ULA that takes it at 768 and one that takes it at 832.  "START PASS"
R=/Users/ebenupton/exile/port4; . $R/bench/env.sh; cd $R; N=$1; O=$R/build/stage/glitch/st-$N; T=$BS/tree-$N; mkdir -p $O; [ -x build/stage/glitch/elkx-g ] || gate/glitch/mk.sh; [ -x build/stage/glitch/elkx-s ] || BIN=elkx-s gate/glitch/mk.sh      # (elkx-s: the start forced for a field, the instruction of every write: start.py)
EG=elkx-s ELKLATCH=1023 OUTP=st bash gate/glitch/set.sh $N 3000:900 9000:900 15000:900 21477:900 31000:900 40099:900 47437:900 53000:900 58304:900 65000:900 68541:900 72209:900 75000:900 81000:900 86211:900 93000:900 72643:900 71192:900 43000:900 13161:900
while [ "$(emu 1)" = 0 ]; do sleep 1; done
ELKLATCH=1023 D=$T VIA= DISC=$T/build/min/e/exile-min.ssd END="key d8 1
key d2 1
fields 6
key 41 1
fields 14
key 41 0
key d2 0
key d8 0
boot 25
type 0
boot 30
key d8 1
key d2 1
fields 6
key 41 1
fields 14
key 41 0
key d2 0
key d8 0
boot 25" gate/glitch/dbg/play.sh $O/disc 300
for h in 768 832; do ELKLATCH=$h OUTP=st$h bash gate/glitch/set.sh $N 3000:900 9000:900 15000:900 21477:900 31000:900 40099:900 47437:900 53000:900 58304:900 65000:900 68541:900 72209:900 75000:900 81000:900 86211:900 93000:900; done
TREE=$N python3 gate/glitch/start.py $O build/stage/glitch/st768-$N build/stage/glitch/st832-$N
