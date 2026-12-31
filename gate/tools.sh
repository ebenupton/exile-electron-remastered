#!/bin/bash
. "$(dirname "$0")/../bench/limit.sh"
# gate/tools.sh NAME: the banks' own tools on the build as it stands (as the last study's gate.sh): the sprite bank's lwtest, tcheck, ebtest,
# kftest; the units' pslot_t, pstep_t, pmake_t, pcal, jcal; the keyboard test; the playfield's sim (four ways), sqcheck, memcheck, pftb
# (eight ways); the hot set's report -> build/stage/gate/NAME/tools/*.log and a line each
R=$(cd "$(dirname "$0")/.." && pwd); G=$R/build/stage/gate/$1/tools; mkdir -p $G; cd $R; python3 check/data.py world.bin sp-before/SP.bin sp-before/symbols.txt > /dev/null || exit 1; sh emu/variants/build.sh o4 > /dev/null; PX=$R/emu/build/elkx-o4   # (PX: the old harness elkx of 7 Dec, whose driver o4 is with commands added)
export BUILD=$R/build/min/e SPSYM=$R/build/sp/symbols.txt PFSYM=$R/build/pf/symbols.txt PFENG=$R/build/pf/engine.6502
lim; ( python3 hot/lwtest.py > $G/lwtest.log 2>&1; python3 hot/bftest.py > $G/bftest.log 2>&1; python3 hot/lntest.py > $G/lntest.log 2>&1; python3 hot/rqtest.py > $G/rqtest.log 2>&1; python3 hot/optest.py > $G/optest.log 2>&1; python3 hot/cutest.py 1 > $G/cutest.log 2>&1; python3 hot/cuttest.py 2 > $G/cuttest.log 2>&1; python3 hot/charge.py 150000 1 > $G/charge.log 2>&1; python3 hot/ljtest.py 10000 1 > $G/ljtest.log 2>&1; python3 hot/roomtest.py 3 > $G/roomtest.log 2>&1; python3 hot/kfcrtest.py > $G/kfcrtest.log 2>&1; python3 hot/tcheck.py > $G/tcheck.log 2>&1; python3 hot/ebtest.py 20000 > $G/ebtest.log 2>&1; python3 hot/kftest.py 20000 8000 $R/build/data/sp-before > $G/kftest.log 2>&1 ) &
lim; ( node gate/h/pslot_t.mjs > $G/pslot.log 2>&1; node gate/h/pstep_t.mjs 2000 > $G/pstep.log 2>&1; node gate/h/pmake_t.mjs > $G/pmake.log 2>&1; ELKX=$R/emu/build/elkx node gate/h/kbtest.mjs > $G/kbtest.log 2>&1; node gate/h/pcal.mjs 6 > $G/pcal.log 2>&1; SHEET=0 node gate/h/jcal.mjs > $G/jcal.log 2>&1 ) &
lim; ( python3 tile/sim.py 20000 7 > $G/sim.log 2>&1; KMASK=12 python3 tile/sim.py 20000 7 > $G/sim-k12.log 2>&1; NEAR=1 python3 tile/sim.py 20000 7 > $G/sim-near.log 2>&1; X0=255 Y0=255 python3 tile/sim.py 20000 7 > $G/sim-corner.log 2>&1 ) &
lim; ( python3 tile/sqcheck.py > $G/sqcheck.log 2>&1; python3 tile/memcheck.py 3000 > $G/memcheck.log 2>&1 ) &
lim; ( for k in "" "KFIX=2" "KFIX=8" "KFIX=10" "PFX0=255 PFY0=255" "PFY0=85" "PFY0=85 KFIX=8" "PFY0=85 KMASK=12"; do env ELKX=$PX PF=1 PICTMP=$G $k node gate/h/pftb.mjs 20000 2>&1 | tail -5 | cut -c1-900; done > $G/pftb.log 2>&1 ) &
wait
python3 hot/mksp.py report > $G/hot.log 2>&1
for f in lwtest bftest lntest rqtest optest cutest cuttest charge ljtest roomtest kfcrtest tcheck ebtest kftest pslot pstep pmake kbtest pcal jcal sim sim-k12 sim-near sim-corner sqcheck memcheck hot; do echo "== $f: $(tail -${TL:-2} $G/$f.log | cut -c1-300 | tr '\n' ' ')"; done
echo "== pftb:"; grep -E "^pftb|^timing|^lock|^leak" $G/pftb.log | cut -c1-300
# the verdict (2026-12-24: a line of memcheck's had said OTHER ACCESSES for a day, and nobody saw it): a tool that says so, or did not end
V='Traceback|[1-9][0-9]* took more|OTHER ACCESSES|FAIL|WRONG|NOT SO|the ways are NOT|(^|[^0-9.])[1-9][0-9]* (wrong|not of their length|over (its|their|what)|differences|not identical)'
bad=$(grep -lE "$V" $G/*.log | xargs -n1 basename 2>/dev/null | tr '\n' ' '); for f in $G/*.log; do [ -s $f ] || bad="$bad$(basename $f):empty "; done; [ -z "$bad" ] && echo "TOOLS PASS" || echo "TOOLS FAIL: $bad"
