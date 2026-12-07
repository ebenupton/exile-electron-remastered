#!/bin/sh
# min/v/runall.sh: every comparison of the genuine standard game against build/stdb (logs: build/stdb/run_*.log)
cd "$(dirname "$0")/../.."
min/v/build.sh > /dev/null || exit 1
r() { n=$1; shift; env "$@" node min/v/cmp.mjs > build/stdb/run_$n.log 2>&1; echo "$n: $(tail -1 build/stdb/run_$n.log | cut -c1-300)"; }
r base EXTRA=1 SOFT=z99
r tour250 EXTRA=1 SOFT=z99 TOUR=250
r tour60 EXTRA=1 SOFT=z99 TOUR=60
r tour1000 EXTRA=1 SOFT=z99 TOUR=1000
r tour137 EXTRA=1 SOFT=z99 TOUR=137
r tour30 EXTRA=1 SOFT=z99 TOUR=30
r tour500 EXTRA=1 SOFT=z99 TOUR=500
r ship EXTRA=1 SOFT=z99 POKE=3000,ship_moving,80
r shiptour EXTRA=1 SOFT=z99 TOUR=250 POKE=30000,ship_moving,80
