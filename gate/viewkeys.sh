#!/bin/bash
# gate/viewkeys.sh NAME [POSITION...]: the player's view keys (left, right, up, down: a square a press, to -2, +1 across, -4, +4 down) on tree-NAME, from a standing man: the window goes where they ask, wholly, and comes back.  No recording's
# comparison shows it if it does not: fin27 pulled a view that had been moved away back to the man, and every gate passed or failed for other reasons (2026-12-25)
. "$(dirname "$0")/../bench/env.sh"; cd $R; N=$1; shift; T=$BS/tree-$N; O=$BS/vk-$N; mkdir -p $O; [ -d $T ] || { echo "VIEWKEYS FAIL: no tree-$N"; exit 1; }
python3 - $O/keys.bin <<'P'
import sys
L, k = 1300, 39; b = bytearray(k * L); at = 260        # (no key before: he comes to rest)
for key, n in ((17, 4), (18, 4), (18, 4), (17, 4), (15, 2), (16, 2), (16, 1), (15, 1)):
    for i in range(n): b[k * (at + 8 * i) + key] = 0x80; b[k * (at + 8 * i + 1) + key] = 0x40
    at += 120
open(sys.argv[1], 'wb').write(b)
P
# The places (B2): only those where he stands still are counted, two at the least (viewkeys.py).  2026-12-27 (the coordinator's ruling: the list grown, the rule kept): 1000 3000 5000 11000 15000;
# dropped: 9000 (he does not stand there, fin24 on), 27000 (since E102, fin40, the objects brought to life as the view comes over them move him: so do they with the
# original's camera, fin39v and fin40v); scanned and not taken: 13000, 17000, 39000, 41000, 47000 (he does not stand)
for l in ${*:-1000 3000 5000 11000 15000}; do V=$O/$l; mkdir -p $V; PD=$V/img; while [ "$(emu 1)" = 0 ]; do sleep 0.5; done; python3 bench/mkpos.py $T/build/min/e bench/pos-b2/$l.pos $PD; python3 bench/jdblog.py $T $V > $V/cmds.txt
  ELKCMDS=$V/cmds.txt KEYS=$O/keys.bin KEYOFF=0 BUILD=$PD SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$ELKX_RT PIC=0 MAXBAD=0 PICTMP=$V TRACEOUT=$V/trace FIELDSOUT=$V/fields.bin node bench/h/elkrun.mjs 1210 > $V/log 2> $V/err; rm -f $V/trace; done
python3 gate/viewkeys.py $O ${*:-1000 3000 5000 11000 15000}
