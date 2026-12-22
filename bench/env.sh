# (the machine is shared: how many emulators, at what priority: bench/limit.sh)
. /Users/ebenupton/exile/port4/bench/limit.sh
# bench/env.sh: paths for the benches (sourced).  R: port4.  BS: the benches' output (build/stage/bench).  Emulators are the baseline's own (read only).
R=/Users/ebenupton/exile/port4; BS=$R/build/stage/bench; PS=/Users/ebenupton/exile/port/build/min/stage
ELKX_RT=$PS/delta/emu/elkx-o4; ELKX_TN=$PS/s43/tn/elkx
