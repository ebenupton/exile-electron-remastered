# bench/limit.sh: sourced by everything that starts emulators: the coordinator's limit for this shared machine (2026-12-23, evening: six at nice 10 until 08:00 on the 24th, then four;
# two while the load average is over 30).  EMU: the most ever; emu: how many now; lim: waits until fewer than that run here.
EMU=4; [ $(date +%s) -lt $(date -j -f "%Y-%m-%d %H:%M" "2026-12-24 08:00" +%s) ] && EMU=6
NICE=10
renice $NICE -p $$ > /dev/null 2>&1
# (counted over every script of this project that runs, paused ones not: a bench started beside the gates takes what they leave)
emu() { local l=$(sysctl -n vm.loadavg | awk '{print int($2)}') m=$EMU t; [ $l -ge 30 ] && m=2; t=$(ps -Ao state=,command= | awk '$1 !~ /^T/ && $2 ~ /\/elkx/ { n++ } END { print n + 0 }')
  if [ $t -ge $m ]; then echo 0; else echo ${1:-$m}; fi; }
lim() { while [ $(jobs -rp | wc -l) -ge $(emu) ]; do sleep 0.5; done; sleep 0.2; }
