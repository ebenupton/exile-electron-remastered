# (2026-12-27: and at most MINE (2) of this project's own while the playthrough (autoplay/) has the others)
# bench/limit.sh: sourced by everything that starts emulators: the coordinator's limit for this shared machine (2026-12-23, evening: six at nice 10 until 08:00 on the 24th, then four;
# two while the load average is over 30).  EMU: the most ever; emu: how many now; lim: waits until fewer than that run here.
EMU=4; [ $(date +%s) -lt $(date -j -f "%Y-%m-%d %H:%M" "2026-12-24 08:00" +%s) ] && EMU=6
NICE=10
renice $NICE -p $$ > /dev/null 2>&1
# (counted over every script of this project that runs, paused ones not: a bench started beside the gates takes what they leave)
# (2026-12-25: launchers that ask at the same moment all saw the same free place: seven ran for four.  Now one asks at a time (a lock), and a place given counts as taken for three seconds, till its emulator shows)
EMUL=/Users/ebenupton/exile/port4/build/stage/emu.lock
emu() { local l=$(sysctl -n vm.loadavg | awk '{print int($2)}') m=$EMU t q=0 now f; while ! mkdir $EMUL 2>/dev/null; do sleep 0.05; q=$((q+1)); [ $q -gt 100 ] && { rmdir $EMUL 2>/dev/null; q=0; }; done; [ $l -ge 30 ] && m=2; now=$(date +%s); mkdir -p $EMUL.d
  t=$(ps -Ao state=,command= | awk '$1 !~ /^T/ && $2 ~ /\/elkx/ { n++ } END { print n + 0 }'); for f in $EMUL.d/g*; do [ -f $f ] || continue; if [ $((now - $(stat -f %m $f))) -ge 3 ]; then rm -f $f; else t=$((t+1)); fi; done
  u=$(ps -Ao state=,command= | awk '$1 !~ /^T/ && $2 ~ /\/elkx/ && $2 !~ /\/autoplay\// { n++ } END { print n + 0 }'); for f in $EMUL.d/g*; do [ -f $f ] && u=$((u+1)); done
  if [ $t -ge $m ] || [ $u -ge ${MINE:-2} ]; then echo 0; else : > $EMUL.d/g$$-$RANDOM; echo ${1:-$m}; fi; rmdir $EMUL; }
lim() { while [ $(jobs -rp | wc -l) -ge $(emu) ]; do sleep 0.5; done; sleep 0.2; }
