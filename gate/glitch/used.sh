#!/bin/bash
# used.sh TREE POSDIR LOOPS SCENE...: the bytes of main memory under &3000 that no run touches (elkx-g's `used`), over scenes from saved places: runs of six and more common to all
R=/Users/ebenupton/exile/port4; . $R/bench/env.sh; T=$1; PDR=$2; N=$3; shift 3; O=$R/build/stage/glitch/used-$$; mkdir -p $O; printf 'used\nfields 500\nused\n' > $O/end.txt; : > $O/cmds.txt      # (from the last loop on, 500 fields more: what the MOS did before the start is not counted)
for L in "$@"; do while [ $(jobs -rp | wc -l) -ge 3 ] || [ "$(emu 1)" = 0 ]; do sleep 0.4; done; ( mkdir -p $O/$L; python3 $R/bench/mkpos.py $T/build/min/e $PDR/$L.pos $O/$L/img; env ELKCMDS=$O/cmds.txt ELKEND=$O/end.txt KEYS=$R/bench/p20-full.keys.bin KEYOFF=$((L+1)) BUILD=$O/$L/img SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$R/build/stage/glitch/elkx-g PIC=0 MAXBAD=0 PICTMP=$O/$L TRACEOUT=$O/$L/trace node $R/bench/h/elkrun.mjs $N > $O/$L/log 2> $O/$L/err; rm -f $O/$L/trace ) & sleep 0.3; done; wait
python3 - $O <<'P'
import sys, glob, re
free = None; n = 0
for f in glob.glob(sys.argv[1] + '/*/err'):
    m = re.findall(r'UNUSED(.*)', open(f).read())
    if not m: print('no map:', f); continue
    s = {a for x, y in re.findall(r'([0-9a-f]{4})-([0-9a-f]{4})', m[-1]) for a in range(int(x, 16), int(y, 16) + 1)}; free = s if free is None else free & s; n += 1
r = []
for a in sorted(free): 
    if r and a == r[-1][1] + 1: r[-1][1] = a
    else: r.append([a, a])
print(n, 'runs; untouched in all:', ' '.join(f'{a:04x}-{b:04x}({b - a + 1})' for a, b in r))
P
