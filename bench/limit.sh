# bench/limit.sh: sourced by everything that starts emulators: the coordinator's limit for this shared machine (2026-12-22, load 190: two at
# nice 19 "until I say otherwise"; before that four at nice 10).  EMU: emulators at once, over everything; lim: waits until fewer than that run here.
EMU=2; NICE=19
renice $NICE -p $$ > /dev/null 2>&1
lim() { while [ $(jobs -rp | wc -l) -ge $EMU ]; do sleep 0.5; done; }
