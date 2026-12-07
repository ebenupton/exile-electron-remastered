#!/bin/sh
# baseline.sh [TAG] [FIELDS] (MAIN=0: the targeted runs only): the bed's baseline runs on a build (BED_TAG, default fg: mkbed.py --draw fg), in parallel:
# four main runs (the full mix) and the targeted ones, then the report.  Runs: build/min/stage/w1/bed/runs/TAG-*.
# The same seeds and options on another build (e.g. an irq one) give the runs to compare with these.
set -e
cd "$(dirname "$0")/../.."
T=${1:-fg}; N=${2:-50000}; R=build/min/stage/w1/bed/runs; L=build/min/stage/w1/bed/logs; mkdir -p $L
run() { tag=$1; shift; BED_TAG=$T python3 world/bed/bedrun.py --tag $T-$tag "$@" > $L/$T-$tag.log 2>&1 & }
if [ "${MAIN:-1}" = 1 ]; then for s in 101 102 103 104; do run main-s$s --seed $s --fields $N; done; fi
run osc    --seed 201 --fields $((N / 2)) --modes osc --objmodes edge,edge,static --edges L,R,L,R,TL,BR
run hfast  --seed 202 --fields $((N / 2)) --modes hfast,walk --pool bigsheet --edges L,R
run vert   --seed 203 --fields $((N / 2)) --modes vfast,vosc,diag --edges T,B,TL,TR,BL,BR
run part   --seed 204 --fields $((N / 2)) --particles 0.5
run follow --seed 205 --fields $((N / 2)) --modes follow --objmodes teleport,mover,edge,blink
run load16 --seed 206 --fields $((N / 5)) --load max --nobj 16,16 --particles 0 --modes follow,walk,osc
run load8  --seed 207 --fields $((N / 5)) --load max --nobj 8,8 --particles 0 --modes follow,walk,osc
run still  --seed 208 --fields $((N / 2)) --still
wait
[ "${MAIN:-1}" = 1 ] && python3 world/bed/bedreport.py $R/$T-main-s10[1-4] > $R/$T-report-main.txt
for t in osc hfast vert part follow load16 load8 still; do python3 world/bed/bedreport.py $R/$T-$t > $R/$T-report-$t.txt; done
cat $R/$T-report-*.txt
