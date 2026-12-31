#!/bin/bash
# pdunits.sh NAME SCENE...: what every particles' unit does, in real time, tree-NAMEv (the same game in every build) over scenes of B2 -> build/stage/bench/pu-NAME; bench/pdunits.py
. "$(dirname "$0")/env.sh"; cd $R; N=$1; shift; T=$BS/tree-${N}v; S=$BS/pu-$N${TAG:+-$TAG}; mkdir -p $S
one() { V=$S/$1; mkdir -p $V; python3 - $T $V > $V/cmds.txt <<'P'
import sys, re
T, O = sys.argv[1:]; sy = lambda f: {a: int(b) for a, b in re.findall(r"'(\w+)':(\d+)L?", open(T + f).read())}; S = sy('/build/sp/symbols.txt'); G = sy('/build/min/e/symbols.txt'); P = sy('/build/pf/symbols.txt')
print(f"blog 0 {O}/g.bin 4 {G['gfx_sync']:x} 7:{S['kp_n']:x}:1")
for k, n in enumerate(('kp_step', 'kt_make', 'kp_open1', 'kp_open2', 'kt_new', 'kt_none'), 1): print(f"blog {k} {O}/{n}.bin 7 {S[n]:x} r:2f70:2{',y:0:1' if n == 'kp_step' else ''}")
for k, n in ((7, 'ss_mv'), (8, 'ss_lf'), (9, 'rq_go'), (10, 'sq_in'), (11, 'ss_6')):
    if n in S: print(f"blog {k} {O}/{n}.bin 5 {S[n]:x} r:2f70:2")
P
[ -n "$POL" ] && python3 - $T "$POL" "$NOO2" >> $V/cmds.txt <<'P'
import sys, re
T, P, Q = sys.argv[1:]; sy = lambda f: {a: int(b) for a, b in re.findall(r"'(\w+)':(\d+)L?", open(T + f).read())}; S = sy('/build/sp/symbols.txt'); n, s = P.split(',')[:2]; K = P.split(',')[2:]; K and print(f"sndskip {K[0]} b25a b9ee"); print(f"policy {int(n):x} {int(s):x} {S['kp_left']:x} {S['kp_n']:x} {S['kt_new']:x} {0 if Q else S['kt_o2']:x} 4f8")
P
python3 bench/mkpos.py $T/build/min/e bench/pos-b2/$1.pos $V/img; env ELKCMDS=$V/cmds.txt KEYS=$R/bench/p20-full.keys.bin KEYOFF=$(($1+1)) BUILD=$V/img SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$R/build/stage/jank/${EY:-elkx-y} PIC=0 MAXBAD=0 PICTMP=$V FIELDSOUT=$V/fields.bin node bench/h/elkrun.mjs $2 > $V/log 2> $V/err; rm -f $V/img/*; rmdir $V/img; }
for l in ${*:-72209 53906 55611 68541 61000 65000 82206 83000 57802 85404 83192}; do n=$(tr ' ' '\n' < bench/gate-list.txt | grep "^$l:" | cut -d: -f2); while [ $(jobs -rp | wc -l) -ge 4 ] || [ "$(emu 1)" = 0 ]; do sleep 0.3; done; one $l $n & done; wait; echo "pdunits $N done"
