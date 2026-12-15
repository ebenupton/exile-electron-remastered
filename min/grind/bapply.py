#!/usr/bin/env python3
"""bapply.py -- gate a farm's byte-grind proposals in parallel chunks, then the union once.

    python3 min/grind/bapply.py [--out build/min/grind/bytes/apply] [--chunk 25] [--jobs 3] [--gate 3000]
                                build/min/grind/bytes/proposals/*.json

Every proposal must come from windows cut from the SAME sources (one bwindows.py run on one analyse.py run of the
tree as it is now): `lines` are those sources' line numbers (--windows W/windows.json: checked).  Steps:
  0. (round 2) apply.py without a gate on all of them in OUT/check: a proposal whose original is not at its stated
     lines is refused, exact duplicates and overlapping proposals dropped (one kept); only the rest go on;
  1. the proposals (each tagged with its file) are split into chunks of CHUNK, in source order;
  2. each chunk: a private tree (snap.sh OUT/c_K) and `apply.py --root OUT/c_K/port --gate N chunk` (the gated
     bisection), JOBS at a time (each gate builds three images and runs elkx twice: about 3.5 min a gate);
  3. the proposals every chunk accepted: OUT/accepted.json; then a fresh tree OUT/final and `apply.py --gate N` on
     all of them together (interactions between chunks are bisected there).
Writes OUT/report.json and prints the last gate line (bank and cold free bytes) of the final tree.
Nothing outside OUT is written: OUT/final/port/min/*.6502 are the sources to take (diff them against min/), once
min/grind/bfinal.sh OUT/final/port (the whole recording and the underground positions) has passed."""
import os, sys, json, argparse, subprocess, concurrent.futures as cf, re
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
ap = argparse.ArgumentParser()
ap.add_argument('--out', default=os.path.join(REPO, 'build', 'min', 'grind', 'bytes', 'apply'))
ap.add_argument('--chunk', type=int, default=25)
ap.add_argument('--jobs', type=int, default=3)
ap.add_argument('--gate', type=int, default=3000)
ap.add_argument('--root', default=None, help='the port whose min/ the proposals edit (default this one; a snap.sh tree for a test)')
ap.add_argument('--windows', default=None, help='windows.json of the windows the proposals answer (checks the sources are theirs)')
ap.add_argument('files', nargs='+')
A = ap.parse_args()
if A.root: REPO = os.path.abspath(A.root)
OUT = os.path.abspath(A.out); os.makedirs(OUT, exist_ok=True)
props = []
for f in A.files:
    try:
        L = json.load(open(f))
    except (OSError, ValueError) as e:
        print(f"bapply: {f}: unreadable ({e}): skipped"); continue
    for k, p in enumerate(L if isinstance(L, list) else []):
        if isinstance(p, dict) and p.get('original'):
            p['window'] = f"{os.path.basename(f)}#{k}"; props.append(p)
# (2026-12-14, round 2) the sources must be those the windows were cut from: the analysis's copy (windows.json's `analysis`)
if A.windows:
    an = json.load(open(A.windows)).get('analysis')
    for f in ('exile', 'gfx', 'part', 'sndg', 'redraw', 'wpub', 'sndc'):
        a_, b_ = os.path.join(an, 'port', 'min', f + '.6502'), os.path.join(REPO, 'min', f + '.6502')
        if os.path.exists(a_) and open(a_, 'rb').read() != open(b_, 'rb').read():
            sys.exit(f"bapply: min/{f}.6502 is not the source the windows were cut from ({a_}): cut the windows again")
# (round 2) every proposal located at its stated lines, exact duplicates and overlaps dropped, ONCE over the whole batch
# (apply.py without --gate in a private tree OUT/check): only the survivors are chunked
d = os.path.join(OUT, 'check'); os.makedirs(d, exist_ok=True); pf = os.path.join(d, 'proposals.json'); json.dump(props, open(pf, 'w'), indent=1)
root = subprocess.run(['sh', os.path.join(HERE, 'snap.sh'), d, REPO], capture_output=True, text=True, check=True).stdout.strip()
r = subprocess.run([sys.executable, os.path.join(HERE, 'apply.py'), '--root', root, pf], capture_output=True, text=True)
open(os.path.join(d, 'apply.log'), 'w').write(r.stdout + r.stderr)
chk = json.load(open(os.path.join(d, 'applied.json')))
print(f"bapply: check: {r.stdout.splitlines()[0] if r.stdout else r.stderr[-300:]}", flush=True)
import collections as _c
for st, n in _c.Counter(re.sub(r' (of|overlaps) .*', r' \1 ...', re.sub(r'stated lines .*', 'stated lines', x['status'])) for x in chk).most_common():
    print(f"    {n:4d}  {st}")
props = [{k: v for k, v in x.items() if k not in ('proposal', 'status')} for x in chk if x['status'] == 'applied']
line0 = lambda p: int((re.match(r'\s*(\d+)', str(p.get('lines', ''))) or re.match('', '0')).group(0) or 0)
props.sort(key=lambda p: (p.get('file', ''), line0(p)))
chunks = [props[i:i + A.chunk] for i in range(0, len(props), A.chunk)]
print(f"bapply: {len(props)} proposals from {len(A.files)} files -> {len(chunks)} chunks of up to {A.chunk}, {A.jobs} at a time", flush=True)


def run(tag, plist):
    d = os.path.join(OUT, tag); os.makedirs(d, exist_ok=True)
    pf = os.path.join(d, 'proposals.json'); json.dump(plist, open(pf, 'w'), indent=1)
    root = subprocess.run(['sh', os.path.join(HERE, 'snap.sh'), d, REPO], capture_output=True, text=True, check=True).stdout.strip()
    r = subprocess.run([sys.executable, os.path.join(HERE, 'apply.py'), '--root', root, '--gate', str(A.gate), pf],
                       capture_output=True, text=True)
    open(os.path.join(d, 'apply.log'), 'w').write(r.stdout + r.stderr)
    log = json.load(open(os.path.join(d, 'applied.json')))
    gates = [l for l in r.stdout.split('\n') if l.strip().startswith('gate,')]
    try:      # (the gate's line cannot show the cold area's room: the memo tables end it; the build prints it)
        m = re.search(r'cold free\s*(\d+)', open(os.path.join(root, 'build', 'min', 'e', 'compile.txt')).read())
        if m and gates:
            gates[-1] = gates[-1].rstrip() + f"; cold area free {m.group(1)} bytes (min/layout.6502's PRINT)"
    except OSError:
        pass
    print(f"  {tag}: {sum(1 for x in log if x['status'] == 'applied')} of {len(plist)} accepted; {len(gates)} gates; "
          f"last: {gates[-1].strip()[:160] if gates else '-'}", flush=True)
    return tag, log, gates


acc, rep = [], dict(chunks={})
with cf.ThreadPoolExecutor(A.jobs) as ex:
    for tag, log, gates in ex.map(lambda kv: run(*kv), [(f"c_{k:02d}", c) for k, c in enumerate(chunks)]):
        rep['chunks'][tag] = dict(accepted=sum(1 for x in log if x['status'] == 'applied'), n=len(log), gates=gates)
        acc += [{k: v for k, v in x.items() if k not in ('proposal', 'status')} for x in log if x['status'] == 'applied']
json.dump(acc, open(os.path.join(OUT, 'accepted.json'), 'w'), indent=1)
print(f"bapply: {len(acc)} accepted in the chunks; the union gated in {OUT}/final", flush=True)
tag, log, gates = run('final', acc) if acc else ('final', [], [])
rep['final'] = dict(accepted=sum(1 for x in log if x['status'] == 'applied'), n=len(log), gates=gates,
                    bytes_claimed=sum(float(x.get('bytes_delta') or 0) for x in log if x['status'] == 'applied'))
json.dump(rep, open(os.path.join(OUT, 'report.json'), 'w'), indent=1)
print(f"bapply: final {rep['final']['accepted']} applied, {rep['final']['bytes_claimed']:+.0f} bytes claimed; "
      f"{gates[-1].strip() if gates else 'no gate'}")
print(f"  sources: {OUT}/final/port/min/  (diff -u min/exile.6502 {OUT}/final/port/min/exile.6502)")
print(f"  next, the final gate (whole recording + underground; bisects and drops culprits): sh {HERE}/bfinal.sh {OUT}/final/port")
