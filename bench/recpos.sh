#!/bin/bash
# recpos.sh CAMDIR LOOP N NAME...: the whole recording's own loops LOOP to LOOP+N again, from its state there (bench/camrec.sh's trace, the player's view offset worked out from the keys) and with its keys, on tree-NAME each -> build/stage/bench/rp-NAME/LOOP; prints the fields
. "$(dirname "$0")/env.sh"; cd $R; C=$1; L=$2; N=$3; shift 3; mkdir -p $BS/pos-rec
python3 - $C $L $BS/pos-rec/$L.pos <<'P'
import numpy as np, sys
C, L, o = sys.argv[1], int(sys.argv[2]), sys.argv[3]; k = np.fromfile('build/min/loopkeys.bin', 'u1').reshape(-1, 39); x = y = 0
for r in k[:L + 1]:
    if r[15] & 0xC0 == 0x80: x = max(-2, x - 1)
    if r[16] & 0xC0 == 0x80: x = min(1, x + 1)
    if r[17] & 0xC0 == 0x80: y = max(-4, y - 1)
    if r[18] & 0xC0 == 0x80: y = min(4, y + 1)
t = np.memmap(C + '/trace', 'u1', 'r'); t = t[:t.size // 0x459 * 0x459].reshape(-1, 0x459); p = open('bench/pos-b2/72209.pos', 'rb').read()
open(o, 'wb').write(p[:10] + t[L, 0xE0:].tobytes() + t[L, :0xE0].tobytes() + bytes([x & 255, y & 255]) + p[0x465:]); print('offset', x, y)
P
for n in $*; do T=$BS/tree-$n; V=$BS/rp-$n/$L; mkdir -p $V; while [ "$(emu 1)" = 0 ]; do sleep 0.3; done; python3 bench/mkpos.py $T/build/min/e $BS/pos-rec/$L.pos $V/img; python3 bench/${BLOG:-jdblog.py} $T $V > $V/cmds.txt
  ELKCMDS=$V/cmds.txt KEYS=$R/build/min/loopkeys.bin KEYOFF=$((L+1)) BUILD=$V/img SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$ELKX_RT PIC=0 MAXBAD=0 PICTMP=$V TRACEOUT=$V/trace FIELDSOUT=$V/fields.bin node bench/h/elkrun.mjs $N > $V/log 2> $V/err
  python3 -c "
import numpy as np; a=np.fromfile('$V/fields.bin','<u2').astype(int); print('$n'.ljust(8),a.tolist(),'sum',a[3:].sum(),'most',a[3:].max())"; done
