#!/usr/bin/env python3
"""check/run.py TIER [NAME...]: run the repository's checks and print a PASS/FAIL table; exit 1 if any fails.

TIER is quick (minutes) or full (everything; hours). NAME restricts the run to those checks. Each check is a
command run from the repository's root; it passes when it exits 0. Its output goes to build/check/NAME.log.
The list of checks, with what each proves, is check/README.md. Needs: python3 >= 3.9, node >= 18.
"""
import os, subprocess, sys, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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
    ('replay-all', 'full', "the web player's image booted from SHIFT+BREAK replays the whole recording, all 113,218 loops",
     'sh check/replay.sh 0'),
    ('timing-all', 'full', "the web player's reader: 248 cycles on every path, over the whole playthrough",
     'sh check/timing.sh 113278'),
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
