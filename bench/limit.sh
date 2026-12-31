# bench/limit.sh: sourced by everything that starts emulators: how many of this repository's emulators may run at once, at what
# priority.  EMU_JOBS (default 3): the most at once; NICE (default 10).  EMU: that limit; emu [J]: how many may start now (J, or EMU,
# while fewer than EMU of this repository's emulators run; else 0); lim: waits until the caller's own jobs are fewer than that.
# (Counted: the processes named .../elkx* whose path is under this repository, paused ones not.  Launchers ask one at a time (a
# lock), and a place given counts as taken for three seconds, till its emulator shows.)
LIMR=$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/.." && pwd)
EMU=${EMU_JOBS:-3}
NICE=${NICE:-10}
renice $NICE -p $$ > /dev/null 2>&1
mkdir -p "$LIMR/build/stage"; EMUL=$LIMR/build/stage/emu.lock
emu() { local m=$EMU q=0 now f u; while ! mkdir "$EMUL" 2>/dev/null; do sleep 0.05; q=$((q+1)); [ $q -gt 100 ] && { rmdir "$EMUL" 2>/dev/null; q=0; }; done; now=$(date +%s); mkdir -p "$EMUL.d"
  u=$(ps -Ao state=,command= | awk -v r="$LIMR/" '$1 !~ /^T/ && $2 ~ /\/elkx[^\/]*$/ && index($2, r) == 1 { n++ } END { print n + 0 }')
  for f in "$EMUL.d"/g*; do [ -f "$f" ] || continue; if [ $((now - $(stat -c %Y "$f" 2>/dev/null || stat -f %m "$f"))) -ge 3 ]; then rm -f "$f"; else u=$((u+1)); fi; done
  if [ $u -ge $m ]; then echo 0; else : > "$EMUL.d/g$$-$RANDOM"; echo ${1:-$m}; fi; rmdir "$EMUL"; }
lim() { while [ $(jobs -rp | wc -l) -ge $(emu) ]; do sleep 0.5; done; sleep 0.2; }
