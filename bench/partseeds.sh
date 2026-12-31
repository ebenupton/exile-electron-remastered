#!/bin/bash
# partseeds.sh NAME SEEDS...: the particles with other random seeds (cr_rng in AUX.bin, "EXIL" as built: seed 0), everything else the same: B1's first 5,200 loops on tree-NAMEv (gate/pfid's two scenes in it: loops 0-400, 4800-5100) -> build/stage/bench/ps-NAME-SEED/1
. "$(dirname "$0")/env.sh"; cd $R; N=$1; shift; T0=$BS/tree-${N}v
for s in "$@"; do T=$BS/ps-$N-$s/tree; V=$BS/ps-$N-$s/1; [ -f $V/ok ] && continue; mkdir -p $V $T/build/min; cp -R $T0/build/min/e $T/build/min/e; cp -R $T0/build/sp $T0/build/pf $T/build/
  python3 - $T/build/min/e/AUX.bin $s <<'P'
import sys, random
p, s = sys.argv[1], int(sys.argv[2]); b = bytearray(open(p, 'rb').read()); assert b.count(b'EXIL') == 1; i = b.index(b'EXIL')
if s: b[i:i + 4] = bytes(random.Random(s).randrange(1, 256) for _ in range(4)); open(p, 'wb').write(b)
P
  python3 bench/partblog2.py $T $V > $V/cmds.txt; while [ $(jobs -rp | wc -l) -ge $(emu 4) ]; do sleep 0.5; done
  ( ELKCMDS=$V/cmds.txt BUILD=$T/build/min/e SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$ELKX_RT PIC=0 MAXBAD=0 PICTMP=$V FIELDSOUT=$V/fields.bin node bench/h/elkrun.mjs 5200 > $V/log 2> $V/err; touch $V/ok ) & done; wait
