#!/usr/bin/env python3
"""check/run.py TIER [NAME...]: run the repository's checks and print a PASS/FAIL table; exit 1 if any fails.

TIER is quick (minutes) or full (everything; hours). NAME restricts the run to those checks. Each check is a
command run from the repository's root; it passes when it exits 0. Its output goes to build/check/NAME.log.
The list of checks, with what each proves, is check/README.md. Needs: python3 >= 3.9, node >= 18.
"""
import os, shutil, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if not shutil.which('md5'): os.environ['PATH'] = os.path.join(R, 'tools', 'compat') + os.pathsep + os.environ['PATH']   # (the scripts' md5, where the system has none)
E = 'emu/build/elkx'   # (the harness emulator: make emu)
# (name, tier, what it proves, command)
CHECKS = [
    ('discs', 'quick', "the game's disc byte for byte, and the web player's playback image (md5s)",
     'sh check/discs.sh'),
    ('series', 'quick', 'the game source is the original plus the patch series, exactly',
     'python3 tools/series.py check'),
    ('playback-audit', 'quick', "the web player's reader: its stores and bank numbers (static audit of both banks)",
     'python3 web/playback/audit.py build/web/playback/final'),
    ('manifest', 'quick', 'every binary file is in MANIFEST.md with its sha256, and every hash is right',
     'python3 check/manifest.py'),
    ('links', 'quick', 'every relative link in the Markdown files resolves',
     'python3 check/links.py'),
    ('harness', 'quick', 'the key log on the game built here, from the harness start: the recording, first 5,000 loops',
     'sh check/harness.sh 5000'),
    ('replay', 'quick', "the web player's image booted from SHIFT+BREAK replays the recording, first 5,000 loops",
     'sh check/replay.sh 5000'),
    ('timing', 'quick', "the web player's reader: 248 cycles on every path (3,000 loops)",
     'sh check/timing.sh 3000'),
    ('wasm', 'quick', "the web page's emulator gives the recording's fields, first 3,000 loops",
     'sh check/wasm.sh 3000'),
    ('whole-3000', 'quick', "the oracle gate's short form: the oracle's binaries, the keyboard, the VWM=1 build's state identical to the reference 3,000 loops",
     'bash check/gate.sh whole 3000'),
    ('edge-2', 'quick', 'the edge test on two seeds (301, 302): 6,000 fields each, the border never lit, the display never mismatched, the ledger never under 0',
     'EDGE_SEEDS="301 302" bash check/gate.sh edge'),
    ('replay-all', 'full', "the web player's image booted from SHIFT+BREAK replays the whole recording, all 113,218 loops",
     'sh check/replay.sh 0'),
    ('timing-all', 'full', "the web player's reader: 248 cycles on every path, over the whole playthrough",
     'sh check/timing.sh 113278'),
    # ---- the port's gates (check/gate.sh; check/README.md lists every gate, these and those that cannot run here)
    ('whole', 'full', "the oracle gate: the oracle's binaries, the keyboard, the VWM=1 build's state identical to the reference all 115,570 loops, pictures, pfid",
     'bash check/gate.sh whole'),
    ('tn', 'full', 'the timing-neutral whole recording identical to the reference and to the oracle variant; no dead scratch read (taint)',
     'bash check/gate.sh tn'),
    ('partreq', 'full', 'every one of the 68,123 particles asked for on the screen is taken (the tn run)',
     'bash check/gate.sh partreq'),
    ('posab', 'full', "the 112 underground positions, timing-neutral, identical to fin24's",
     'bash check/gate.sh posab'),
    ('taint', 'full', 'no dead-scratch byte read before its write over the 112 B2 and 30 B4 positions',
     'bash check/gate.sh taint'),
    ('unit', 'full', 'the unit timing and bank tools on the build: 0 wrong, 0 not of their length',
     'bash check/gate.sh unit'),
    ('pfid', 'full', "the particles of two scenes against the BBC original's (gate/h/pfid-ref.json)",
     'bash check/gate.sh pfid'),
    ('lose', 'full', 'fields lost by force (a third of a field to 32), two seeds: back at its place, the picture right',
     'bash check/gate.sh lose'),
    ('enter', 'full', 'every square that enters the spawning view gets its objects (62 scripted runs)',
     'bash check/gate.sh enter'),
    ('viewkeys', 'full', 'the view keys from a standing man: the window goes where they ask, wholly, and comes back',
     'bash check/gate.sh viewkeys'),
    ('viewflow', 'full', 'from the disc by the real keys: the view, a pause, a save, a new game, the save loaded',
     'bash check/gate.sh viewflow'),
    ('snd', 'full', "the forty sound effects: the sound registers' writes, in order, the same as fin2's",
     'bash check/gate.sh snd'),
    ('quick', 'full', 'eqstick (real time and TN), the forced water, flash and earthquake runs, the UI flow on four machines',
     'bash check/gate.sh quick'),
    ('proofs', 'full', 'save and restore from the disc at five loops: restored identical to saved-and-continued, to the end',
     'bash check/gate.sh proofs'),
    ('tools', 'full', "the banks' own tools: sprite bank, units, keyboard, playfield simulation and checks, pftb eight ways",
     'bash check/gate.sh tools'),
    ('late', 'full', 'every op published is drawn, none more than one loop late (108 windows, 112 B2, 30 B4, real time)',
     'bash check/gate.sh late'),
    ('flick', 'full', "zero flicker: no display inside a sprite op (late's sets, B1, the playthrough in pieces)",
     'bash check/gate.sh flick'),
    ('ledger', 'full', "the long slot's ledger never over or under (220 scenes and the whole recording)",
     'bash check/gate.sh ledger'),
    ('camera', 'full', "what moves the view or depends on it, scripted on the product and on fin24 (the game's own camera)",
     'bash check/gate.sh camera'),
    ('outs', 'full', "what the game sends out over the whole recording (TN): every channel as fin40's",
     'bash check/gate.sh outs'),
    ('reqs', 'full', "every particle request taken, in order, as fin25's; the control fin27 fails",
     'bash check/gate.sh reqs'),
    ('start', 'full', "the display's start written safely in every field, wherever a ULA takes it",
     'bash check/gate.sh start'),
    ('audit', 'full', 'code and constant data left whole, the paths only the product runs, the entering squares and the views',
     'bash check/gate.sh audit'),
    ('edge', 'full', 'the edge test, the install\'s 180 seeds (301-480): every one clean',
     'bash check/gate.sh edge'),
    ('leak', 'full', "&7E07 kept zero and page 3's code whole in every run of the sets left by whole, late and flick",
     'bash check/gate.sh leak'),
]
def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ('quick', 'full'):
        sys.exit(__doc__)
    tier, only = sys.argv[1], set(sys.argv[2:])
    todo = [c for c in CHECKS if (tier == 'full' or c[1] == 'quick') and (not only or c[0] in only)]
    os.makedirs(os.path.join(R, 'build', 'check'), exist_ok=True)
    rows, bad = [], 0
    for name, t, what, cmd in todo:
        t0 = time.time(); log = os.path.join(R, 'build', 'check', name + '.log')
        with open(log, 'w') as f:
            rc = subprocess.run(cmd, shell=True, cwd=R, stdout=f, stderr=subprocess.STDOUT).returncode
        dt = time.time() - t0; ok = rc == 0; bad += not ok
        rows.append((name, 'PASS' if ok else 'FAIL', dt, what))
        print('%-14s %s  %7.1f s  %s' % rows[-1], flush=True)
    print('-' * 60)
    print('%d checks, %d passed, %d failed (%s tier)' % (len(rows), len(rows) - bad, bad, tier))
    if bad: print('logs: build/check/NAME.log')
    sys.exit(1 if bad else 0)
if __name__ == '__main__':
    main()
