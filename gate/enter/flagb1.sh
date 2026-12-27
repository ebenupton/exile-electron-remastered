#!/bin/bash
# flagb1.sh NAME: (E102) the strip's handlers flag (rd_flag) at every strip, over the whole recording in real time on tree-NAMEv (the measuring build): fin39v computes it; ec3 on keeps it at &80
. "$(dirname "$0")/../../bench/env.sh"; cd $R; T=$BS/tree-$1v; V=$R/build/stage/enter-b1-$1; mkdir -p $V
python3 - $T $V > $V/cmds.txt <<'P'
import sys, re
T, O = sys.argv[1:3]; G = {n: int(v) for n, v in re.findall(r"'(\w+)':(\d+)", open(T + '/build/min/e/symbols.txt').read())}
print(f"blog 0 {O}/s.bin 4 {G['L3767']:x} r:{G['rd_flag']:x}:1")
P
ELKCMDS=$V/cmds.txt BUILD=$T/build/min/e SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$R/build/stage/jank/elkx-y PIC=0 MAXBAD=0 PICTMP=$V TRACEOUT=$V/trace FIELDSOUT=$V/fields.bin nice -n 10 node bench/h/elkrun.mjs > $V/log 2> $V/err
rm -f $V/trace; python3 -c "
import sys, collections; sys.path.insert(0, 'bench'); from flick import bl
s = bl('$V/s.bin', 1); c = collections.Counter(s[1][:, 0].tolist()); n = sum(c.values())
print(f'flagb1 $1: {n} strips over the whole recording; the flag read {dict(c)}'); print('FLAG', 'PASS' if n > 10000 and set(c) == {128} else 'FAIL')"
