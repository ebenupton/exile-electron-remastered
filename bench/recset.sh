#!/bin/bash
# recset.sh NAME [KIND:SCENE...]: every loop's picture, in real time, against the map and what the hot bank's own records say is drawn (bench/h/elkrun-rec.mjs, RECCHK), over the recorded scenes (w: the windows, b: the 112 positions) and the scripted motions (m: as they are; q: with water put across the window, WATERAT) -> build/stage/bench/rec-NAME; bench/recsum.py
. "$(dirname "$0")/env.sh"; cd $R; N=$1; shift; T=$BS/tree-$N; S=$BS/rec-$N; mkdir -p $S; X=$R/bench/h/elkrun-rec.mjs
one() { IFS=: read k a b <<< "$1"; V=$S/$k-$a-$b; mkdir -p $V; LP=280; WT=""; case $k in w) D=pos-win; O=$((a+1)); K=bench/p20-full.keys.bin; LP=$b;; b) D=pos-b2; O=$((a+1)); K=bench/p20-full.keys.bin; LP=$b;; *) D=pos-b2; O=0; K=$V/keys.bin; python3 bench/motion.py make $a $K; [ $k = q ] && WT="20 25 sweep";; esac
  P=$a; case $k in m|q) P=$b;; esac; python3 bench/mkpos.py $T/build/min/e bench/$D/$P.pos $V/img || return
  env ${WT:+WATERAT="$WT"} KEYS=$K KEYOFF=$O BUILD=$V/img SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt ELKX=$ELKX_RT PIC=0 MAXBAD=0 RECCHK=1 RECSHOW=3 PICTMP=$V TRACEOUT=$V/trace FIELDSOUT=$V/fields.bin node $X $LP > $V/log 2> $V/err; rm -f $V/trace $V/img/* $V/keys.bin; rmdir $V/img; }
A="$*"; [ -n "$A" ] || A="$(tr ' ' '\n' < bench/win-all.txt | grep : | sed 's/^/w:/') $(tr ' ' '\n' < bench/gate-list.txt | grep : | sed 's/^/b:/') $(for e in $(python3 bench/motion.py list); do echo m:$e q:$e; done)"
for e in $A; do while [ $(jobs -rp | wc -l) -ge 4 ] || [ "$(emu 1)" = 0 ]; do sleep 0.3; done; one $e & sleep 0.2; done; wait; echo "recset $N done"
