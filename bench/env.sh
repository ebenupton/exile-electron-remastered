# (the coordinator's rule, 2026-12-22: the machine is shared: at most four emulators at once over everything, at nice 10; no bench set during a gate set)
[ "$(nice)" -ge 10 ] || renice 10 -p $$ > /dev/null 2>&1
# bench/env.sh: paths for the benches (sourced).  R: port4.  BS: the benches' output (build/stage/bench).  Emulators are the baseline's own (read only).
R=/Users/ebenupton/exile/port4; BS=$R/build/stage/bench; PS=/Users/ebenupton/exile/port/build/min/stage
ELKX_RT=$PS/delta/emu/elkx-o4; ELKX_TN=$PS/s43/tn/elkx
