# bench/limit.sh: sourced by everything that starts emulators: the coordinator's limit for this shared machine (2026-12-23, evening: six at nice 10 until 08:00 on the 24th, then four;
# two while the load average is over 30).  EMU: the most ever; emu: how many now; lim: waits until fewer than that run here.
EMU=4; [ $(date +%s) -lt $(date -j -f "%Y-%m-%d %H:%M" "2026-12-24 08:00" +%s) ] && EMU=6
NICE=10
renice $NICE -p $$ > /dev/null 2>&1
emu() { local l=$(sysctl -n vm.loadavg | awk '{print int($2)}'); if [ $l -ge 30 ]; then echo 2; else echo ${1:-$EMU}; fi; }
lim() { while [ $(jobs -rp | wc -l) -ge $(emu) ]; do sleep 0.5; done; }
