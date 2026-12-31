#!/bin/bash
# prove.sh: the recorder's disc with one fault put in at a time (nine seconds in), each run's report read from its bank: what it counted
R=$(cd "$(dirname "$0")/../../.." && pwd); cd $R; . bench/limit.sh; O=$R/build/stage/glitch/v; I=29e7
C=$(python3 -c "import re;s={m[1]:int(m[2]) for m in re.finditer(r\"'(\w+)':(\d+)L?\",open('$R/build/stage/glitch/dt/build/dbg/symbols.txt').read())};print('%x'%s['cl_s'])")
one() { local k=$1; shift; while [ $(jobs -rp | wc -l) -ge $(emu 4) ]; do sleep 0.2; done; END="romm 1 $C 20" gate/glitch/dbg/play.sh $O/$k ${LOOPS:-500} "$@" & }
one none; for n in 20 40 60; do one lateA$n "fault 900 stall $I $n"; one lateB$n "fault 901 stall $I $n"; done
one late400 "fault 900 stall $I 400"; one late39000 "fault 900 stall $I 39000"; one par "fault 900 parity 0 0"; VIA= one novia
F=$(($(awk 'NR==1{print $1}' $R/build/stage/glitch/p4/g.txt))); LOOPS=5400 one chg_w3 "fault $((16092 - F)) wait 3 40"; LOOPS=5400 one chg_late "fault $((16092 - F)) stall $I 40"
wait
for k in none lateA20 lateB20 lateA40 lateB40 lateA60 lateB60 late400 late39000 par novia chg_w3 chg_late; do python3 - $k $O/$k/log <<'P'
import sys, re
m = re.search(r'romm 1 \w+ 20: @m ([0-9a-f]+)', open(sys.argv[2]).read()); b = bytes.fromhex(m[1]) if m else b''
if not b: print(sys.argv[1], 'no report'); sys.exit()
c = [b[2 + i] | b[5 + i] << 8 for i in range(3)]; l = b[15] | b[16] << 8; l -= 65536 * (l > 32767)
print(f'{sys.argv[1]:10s} torn {c[0]}, lock slipped {c[1]}, display missed {c[2]}; fields {b[8] | b[9] << 8}, starts late {b[13] | b[14] << 8}, the latest {l} us')
P
done
