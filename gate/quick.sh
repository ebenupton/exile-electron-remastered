#!/bin/bash
. "$(dirname "$0")/../bench/limit.sh"
# gate/quick.sh NAME: on the build as it stands (build/min/e): eqstick rt and tn, the forced water/flash/earthquake runs (fxt A, B, C),
# uiflow (SECOND=1) on the four machine models -> build/stage/gate/NAME/; one summary line each
R=$(cd "$(dirname "$0")/.." && pwd); G=$R/build/stage/gate/$1; mkdir -p $G; cd $R; sh emu/variants/build.sh tn43 fs sd > /dev/null || exit 1
T=$R/build/stage/bench/tree-$1; [ -d $T ] || { echo "no tree-$1: bench/snap.sh $1 first"; exit 1; }; B=$T/build/min/e; export SPSYM=$T/build/sp/symbols.txt PFSYM=$T/build/pf/symbols.txt
lim; ( TNELKX=$R/emu/build/elkx-tn43 sh gate/h/eqstick.sh $B rt > $G/eqstick-rt.out 2>&1; TNELKX=$R/emu/build/elkx-tn43 sh gate/h/eqstick.sh $B tn > $G/eqstick-tn.out 2>&1 ) &
fx() { O=$G/fxt$1; rm -rf $O; mkdir -p $O/shots; shift; env ELKX=$R/emu/build/elkx BUILD=$B PICTMP=$O FXSHOTS=$O/shots "$@" node gate/h/elkrun.mjs 6000 > $O/fx.log 2> $O/fx.err; }
lim; fx A WATERAT="200 300 64" FXFLASH="210 7" &
lim; fx B FXQUAKE="300 250" FXFLASH="2000 37" &
lim; fx C WATERAT="200 300 64" FXQUAKE="300 250" FXFLASH="1000 23" &
python3 check/data.py menu-bar.bin > /dev/null; U=$R/gate/ui/uiflow.py
lim; ( SECOND=1 python3 $U $B $G/uf-def > $G/uf-def.log 2>&1; SECOND=1 ELKFS=4 ELKRAM=0123 python3 $U $B $G/uf-45 > $G/uf-45.log 2>&1 ) &
lim; ( SECOND=1 ELKFS=3 ELKRAM=4567 python3 $U $B $G/uf-p3 > $G/uf-p3.log 2>&1; SECOND=1 UIEXE=$R/emu/build/elkx-sd ELKSD128=1 python3 $U $B $G/uf-sd > $G/uf-sd.log 2>&1 ) &
wait
for m in rt tn; do echo "eqstick $m: $(tail -1 $G/eqstick-$m.out | cut -c1-200)"; done
for x in A B C; do echo "fxt $x: $(grep -o '^elkrun: [0-9]* loops' $G/fxt$x/fx.log) $(grep -oE 'picture: [0-9]+ checked against the map[^,]*, [0-9]+ with something wrong' $G/fxt$x/fx.log) $(grep -oE 'water[^:]*: [0-9]+ pictures[^;]*, [0-9]+ wrong' $G/fxt$x/fx.log | tail -1 | cut -c1-120)"; done
for m in def 45 p3 sd; do echo "uiflow $m: $(grep -c '^ok' $G/uf-$m.log) ok, $(grep -c '^FAIL' $G/uf-$m.log) FAIL; $(tail -1 $G/uf-$m.log | cut -c1-120)"; done
# (the verdict: 2026-12-24: it had none: a run that hung or was not there was only a line without a number) fxt: each its loops and pictures, none wrong; uiflow: 28 checks each; eqstick its own two
q=0; for x in A B C; do f=$G/fxt$x/fx.log; l=$(grep -oE '^elkrun: [0-9]+ loops' $f | grep -oE '[0-9]+'); p=$(grep -oE 'picture: [0-9]+ checked' $f | grep -oE '[0-9]+'); w=$(grep -oE '[0-9]+ with something wrong' $f | head -1 | grep -oE '^[0-9]+'); [ "${l:-0}" -ge 100 ] && ! grep -q "GAME STOPPED" $f && [ "${p:-0}" -ge 10 ] && [ "${w:-1}" = 0 ] || { q=$((q + 1)); echo "  fxt $x: ${l:-no} loops, ${p:-no} pictures, ${w:-?} wrong"; }; done
for m in def 45 p3 sd; do [ "$(grep -c '^ok' $G/uf-$m.log)" -ge 28 ] && [ "$(grep -c '^FAIL' $G/uf-$m.log)" = 0 ] || { q=$((q + 1)); echo "  uiflow $m not whole or not right"; }; done
for m in rt tn; do grep -q "EQSTICK PASS: 608 loops" $G/eqstick-$m.out || { q=$((q + 1)); echo "  eqstick $m"; }; done
[ $q = 0 ] && echo "QUICK PASS: 3 fxt, 4 uiflow, 2 eqstick, all whole" || echo "QUICK FAIL: $q"
