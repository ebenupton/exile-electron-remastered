#!/usr/bin/env python3
"""govern.py MAX PID...: while any of the root processes PID (one's own job scripts) lives, at most MAX of the emulators under them run at once: the newest
beyond MAX are paused (SIGSTOP), and resumed oldest first as others end.  Everything under them is put at nice 10.  Only descendants of the PIDs given are
touched.  (The machine is shared: the coordinator's rule, NOTES.md.  Nothing in the gates or benches reads the wall clock, so a pause changes no result.)"""
import sys, os, time, signal, subprocess
MAX = int(sys.argv[1]); roots = {int(p) for p in sys.argv[2:]}; paused = set()
def table():
    t = {}
    for l in subprocess.run(['ps', '-axo', 'pid=,ppid=,ni=,state=,command='], capture_output=True, text=True).stdout.splitlines():
        f = l.split(None, 4)
        if len(f) == 5: t[int(f[0])] = (int(f[1]), int(f[2]), f[3], f[4])
    return t
def quiet(p, s):
    try: os.kill(p, s)
    except ProcessLookupError: pass
try:
    while True:
        t = table(); live = roots & set(t)
        if not live: break
        mine = set(live); grew = True
        while grew: n = {p for p, v in t.items() if v[0] in mine} - mine; mine |= n; grew = bool(n)
        for p in mine:
            if t[p][1] < 10:
                try: os.setpriority(os.PRIO_PROCESS, p, 10)
                except (ProcessLookupError, PermissionError): pass
        emu = sorted(p for p in mine if 'elkx' in t[p][3].split()[0] or 'beebjit' in t[p][3].split()[0])
        for k, p in enumerate(emu):
            if k < MAX and p in paused: quiet(p, signal.SIGCONT); paused.discard(p)
            elif k >= MAX and p not in paused: quiet(p, signal.SIGSTOP); paused.add(p)
        paused &= set(emu); time.sleep(3)
finally:
    for p in paused: quiet(p, signal.SIGCONT)
