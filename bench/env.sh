# bench/env.sh: paths for the benches and gates (sourced).  R: the repository.  BS: the benches' output (build/stage/bench).
# D: the reference data (build/data: check/data.py unpacks it).  The emulators the benches and gates ran (emu/variants/build.sh,
# built here if they are not): ELKX_RT the real-time one with the loggers (o4), ELKX_TN the timing-neutral one (tn43).
# (How many emulators at once, at what priority: bench/limit.sh)
R=$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/.." && pwd)
command -v md5 > /dev/null || PATH=$R/tools/compat:$PATH   # (md5 where the system has none)
. "$R/bench/limit.sh"
BS=$R/build/stage/bench; D=$R/build/data
ELKX_RT=$R/emu/build/elkx-o4; ELKX_TN=$R/emu/build/elkx-tn43
[ -x "$ELKX_TN" ] && [ -x "$ELKX_RT" ] || sh "$R/emu/variants/build.sh" tn43 o4 > /dev/null
