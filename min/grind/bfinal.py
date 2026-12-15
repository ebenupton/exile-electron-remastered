#!/usr/bin/env python3
"""bfinal.py TREE: the byte grind's final gate on a batch's candidate tree (bapply.py's OUT/final/port), after bapply's
3,000-loop union gate.  (2026-12-14, round 2: round 1's whole-recording gate hung on a relative TREE and its defect was found
only by hand: plan 82.1.)  Every path here is made absolute.

    sh min/grind/bfinal.sh TREE            (= python3 min/grind/bfinal.py TREE)
       [--work W] (default TREE/../bfinal)  [--jobs J] (default 6)  [--props FILE] (default TREE/../applied.json)
       [--base PORT] (the port whose min/ the proposals' lines number: default this one)  [--no-bisect]

The gate, on TREE's own build (min/build.sh, rebuilt first):
  (a) WHOLE: the timing-neutral run (TN "1 30", build/min/stage/s43/tn/elkx, TREE's min/h/elkrun.mjs) of the whole regression
      recording, tracecmp'd against section 78's reference build/min/stage/place/ref (trace and game_time): identical at all
      115,570 loops;
  (b) UNDERGROUND: the 112 positions of build/min/stage/hot/gate-list.txt (hot/posrun.sh, timing-neutral, from the
      playthrough's harvested positions hot/pos), each tracecmp'd (state and game_time) against the installed build's own runs
      POSREF (default build/min/stage/g82/runs/gb-tn, symbols POSREFSYM: g82/tree-gb's): identical at every loop, each run
      as long as the reference's.
Prints one line per part and the last line `BFINAL PASS ...` or `BFINAL FAIL ...` (where it diverged).
On FAIL (unless --no-bisect): the culprits are found by proposal.  The applied proposals (PROPS, status `applied`) are split
into JOBS groups, each applied ALONE to a fresh copy of BASE (apply.py, no gate) and run only as far as the failure (the
whole recording to its first differing loop + 100; the failing positions); failing groups are split again until single
proposals remain.  (If no group fails alone, the culprit is an interaction: the sequential halving of apply.py --gate is used,
each set tried on top of those kept.)  The culprits are dropped, the rest applied to a fresh tree W/r_K/port, gated by
min/grind/gate.sh 3000 and then (a) and (b) again; up to 3 rounds.  W/accepted.json lists the proposals of the tree that
passed; W/report.json the rounds."""
import os, sys, json, re, argparse, subprocess, shutil, concurrent.futures as cf, time
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
ST = os.path.join(REPO, 'build', 'min', 'stage')
TNELKX = os.path.join(ST, 's43', 'tn', 'elkx')
WREF = os.path.join(ST, 'place', 'ref')
POSLIST = os.path.join(ST, 'hot', 'gate-list.txt')
POSRUN = os.path.join(ST, 'hot', 'posrun.sh')
POSREF = os.environ.get('POSREF', os.path.join(ST, 'g82', 'runs', 'gb-tn'))
POSREFSYM = os.environ.get('POSREFSYM', os.path.join(ST, 'g82', 'tree-gb', 'build', 'min', 'e', 'symbols.txt'))
POSREFROM = os.path.join(os.path.dirname(POSREFSYM), 'GAME.rom')
WHOLE_LOOPS = 115570
ap = argparse.ArgumentParser()
ap.add_argument('tree'); ap.add_argument('--work'); ap.add_argument('--jobs', type=int, default=6)
ap.add_argument('--props'); ap.add_argument('--base', default=REPO); ap.add_argument('--no-bisect', action='store_true')
ap.add_argument('--rounds', type=int, default=3)
A = ap.parse_args()
TREE = os.path.abspath(A.tree); BASE = os.path.abspath(A.base)
W = os.path.abspath(A.work or os.path.join(os.path.dirname(TREE), 'bfinal')); os.makedirs(W, exist_ok=True)
PROPS = os.path.abspath(A.props or os.path.join(os.path.dirname(TREE), 'applied.json'))
POSITIONS = [(int(L), int(N)) for L, N in re.findall(r'(\d+):(\d+)', open(POSLIST).read())]


def say(*a):
    print(*a, flush=True)
    with open(os.path.join(W, 'bfinal.log'), 'a') as fh:
        print(time.strftime('%H:%M:%S'), *a, file=fh)


def sh(cmd, log, cwd=REPO, env=None, timeout=None):
    """run; output to log; True when it exits 0 in time"""
    with open(log, 'w') as fh:
        try:
            return subprocess.run(cmd, cwd=cwd, env=dict(os.environ, **(env or {})), stdout=fh, stderr=subprocess.STDOUT,
                                  timeout=timeout).returncode == 0
        except subprocess.TimeoutExpired:
            fh.write(f'\nbfinal: TIMEOUT after {timeout} s\n'); return False


def build(T, d):
    """TREE's plain Electron build (the gate's last build is the plain one already: rebuilt anyway, the sources may be newer)"""
    log = os.path.join(d, 'build.log'); ok = sh(['sh', 'min/build.sh'], log, cwd=T, timeout=900)
    txt = open(log, errors='replace').read()
    return ok and not re.search(r'error|assert', txt, re.I) and os.path.getsize(os.path.join(T, 'build/min/e/GAME.rom')) > 0


def tcmp(ta, tb, sa, sb, ga, gb):
    """tracecmp: (identical, compared, na, nb, first differing loop or None, the summary lines)"""
    r = subprocess.run(['node', os.path.join(REPO, 'min/h/tracecmp.mjs'), ta, tb, sa, sb], cwd=REPO, capture_output=True,
                       text=True, env=dict(os.environ, GTA=ga, GTB=gb))
    out = r.stdout + r.stderr
    m = re.search(r'tracecmp: (\d+) loops compared \((\d+) and (\d+) in the files\)', out)
    if not m:
        return False, 0, 0, 0, 0, out.strip().split('\n')[-1:]
    firsts = [int(x) for x in re.findall(r'the first at loop (\d+)', out)]
    ident = 'DIFFER' not in out
    return ident, int(m.group(1)), int(m.group(2)), int(m.group(3)), (min(firsts) if firsts else None), \
        [l for l in out.split('\n') if l.startswith('tracecmp:')]


def whole(T, d, loops=None):
    """(a): (ok, first differing loop or None, message)"""
    os.makedirs(d, exist_ok=True)
    env = dict(BUILD=f'{T}/build/min/e', SPSYM=f'{T}/build/sp/symbols.txt', PFSYM=f'{T}/build/pf/symbols.txt', ELKX=TNELKX,
               TN='1 30', PIC='0', PICTMP=d, TRACEOUT=f'{d}/tn.trace', GTOUT=f'{d}/gt.bin')
    for f in ('tn.trace', 'gt.bin'):
        if os.path.exists(os.path.join(d, f)):
            os.remove(os.path.join(d, f))
    want = loops or WHOLE_LOOPS
    ran = sh(['node', f'{T}/min/h/elkrun.mjs'] + ([str(loops)] if loops else []), os.path.join(d, 'tn.log'), env=env,
             timeout=max(600, want // 40))
    if not os.path.exists(f'{d}/tn.trace'):
        return False, 0, f"no trace ({'hung or crashed' if not ran else 'elkrun wrote none'}: {d}/tn.log)"
    ok, n, na, nb, first, lines = tcmp(f'{d}/tn.trace', f'{WREF}/tn.trace', f'{T}/build/min/e/symbols.txt', f'{WREF}/symbols.txt',
                                       f'{d}/gt.bin', f'{WREF}/gt.bin')
    if ok and na >= want:
        return True, None, f"identical to section 78's reference at all {n} loops (trace and game_time)"
    if ok:
        return False, na, f"identical for the {na} loops run, but the run stopped short of {want} ({d}/tn.log)"
    return False, first, f"DIVERGED at loop {first}: " + ' | '.join(lines)


def pos1(T, d, L, N):
    o = os.path.join(d, str(L)); shutil.rmtree(o, ignore_errors=True)
    sh(['bash', POSRUN, o, f'{T}/build/min/e', f'{T}/build/sp/symbols.txt', f'{T}/build/pf/symbols.txt', str(L), str(N), 'tn'],
       os.path.join(d, f'{L}.run.log'), timeout=900)
    r = os.path.join(POSREF, str(L))
    if not os.path.exists(f'{o}/trace'):
        return L, False, 0, 'no trace (hung or crashed)'
    ok, n, na, nb, first, lines = tcmp(f'{r}/trace', f'{o}/trace', POSREFSYM, f'{T}/build/min/e/symbols.txt', f'{r}/gt.bin', f'{o}/gt.bin')
    if ok and nb >= na:
        return L, True, n, ''
    if ok:
        return L, False, nb, f'stopped at loop {nb} of {na}'
    return L, False, first, f'diverged at loop {first} of the run: ' + ' | '.join(lines)


def positions(T, d, plist, jobs):
    """(b): (ok, {L: (first loop, why)}, loops compared)"""
    os.makedirs(d, exist_ok=True); bad = {}; loops = 0
    with cf.ThreadPoolExecutor(max(1, jobs)) as ex:
        for L, ok, n, why in ex.map(lambda p: pos1(T, d, *p), plist):
            if ok:
                loops += n
            else:
                bad[L] = (n, why)
    return not bad, bad, loops


def full(T, d, jobs):
    """(a) and (b) together, the whole recording beside the positions"""
    with cf.ThreadPoolExecutor(2) as ex:
        fa = ex.submit(whole, T, os.path.join(d, 'whole'))
        fb = ex.submit(positions, T, os.path.join(d, 'pos'), POSITIONS, max(1, jobs - 1))
        wa, wb = fa.result(), fb.result()
    say(f"  (a) whole recording, timing-neutral: {'PASS' if wa[0] else 'FAIL'}: {wa[2]}")
    say(f"  (b) underground, {len(POSITIONS)} positions against the installed build's runs: "
        + (f"PASS: state and game_time identical at every loop, all {len(POSITIONS)} ({wb[2]} loops)" if wb[0] else
           f"FAIL: {len(wb[1])} positions differ: " + '; '.join(f"pos {L}: {w}" for L, (n, w) in sorted(wb[1].items())[:8])))
    return wa, wb


# ---------- bisection by proposal ----------
def mktree(tag, plist):
    """a fresh copy of BASE with plist applied (apply.py, no gate): the tree, or None (refused or not built)"""
    d = os.path.join(W, 'bis', tag); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    pf = os.path.join(d, 'proposals.json'); json.dump(plist, open(pf, 'w'), indent=1)
    T = subprocess.run(['sh', os.path.join(HERE, 'snap.sh'), d, BASE], capture_output=True, text=True, check=True).stdout.strip()
    r = subprocess.run([sys.executable, os.path.join(HERE, 'apply.py'), '--root', T, pf], capture_output=True, text=True)
    open(os.path.join(d, 'apply.log'), 'w').write(r.stdout + r.stderr)
    log = json.load(open(os.path.join(d, 'applied.json')))
    if sum(x['status'] == 'applied' for x in log) != len(plist):
        say(f"    {tag}: not every proposal applied to the base (see {d}/apply.log)")
    return T if build(T, d) else None


def failing(tag, plist, fail):
    """True when plist alone (on BASE) shows the failure: fail = dict(whole=first loop or None, pos={L: N})"""
    T = mktree(tag, plist)
    if T is None:
        say(f"    {tag}: {len(plist)} proposals: the build fails (counted as failing)"); return True
    d = os.path.dirname(T); bad = False
    if fail.get('whole') is not None:
        ok, first, msg = whole(T, os.path.join(d, 'whole'), loops=fail['whole'] + 100)
        bad |= not ok
    if fail.get('pos'):
        ok, b, _ = positions(T, os.path.join(d, 'pos'), sorted(fail['pos'].items()), 1)
        bad |= not ok
    say(f"    {tag}: {len(plist)} proposals alone: {'FAIL' if bad else 'pass'}")
    return bad


def bisect(plist, fail, rnd):
    """the culprits among plist"""
    k = [0]

    def tag():
        k[0] += 1; return f"r{rnd}_{k[0]:03d}"

    def split(group):
        n = min(A.jobs, len(group)); return [group[i::n] for i in range(n)] if n > 1 else [group]

    culprits = []
    todo = [plist]
    while todo:
        group = todo.pop()
        if len(group) == 1:
            culprits += group; continue
        parts = [sorted(p, key=lambda x: plist.index(x)) for p in split(group)]
        tags = [tag() for _ in parts]
        with cf.ThreadPoolExecutor(len(parts)) as ex:
            res = list(ex.map(lambda tp: failing(tp[0], tp[1], fail), zip(tags, parts)))
        bad = [p for p, r in zip(parts, res) if r]
        if bad:
            todo += bad
        else:       # an interaction: the sequential halving, each set on top of those kept
            say(f"    no part of {len(group)} fails alone: an interaction; sequential halving")
            acc = []

            def add(g):
                if not failing(tag(), acc + g, fail):
                    acc.extend(g)
                elif len(g) > 1:
                    h = len(g) // 2; add(g[:h]); add(g[h:])
                else:
                    culprits.append(g[0])
            add(group)
    return culprits


def pid(p):
    return p.get('window') or p.get('proposal') or p.get('lines')


def main():
    say(f"bfinal: {TREE}")
    if not os.path.exists(POSREFROM) or open(POSREFROM, 'rb').read() != open(os.path.join(REPO, 'build/min/e/GAME.rom'), 'rb').read():
        say(f"bfinal: WARNING: the underground reference's build ({POSREFROM}) is not the installed GAME.rom: set POSREF/POSREFSYM "
            f"to TN runs of the installed build (hot/posrun.sh ... tn)")
    props = []
    if os.path.exists(PROPS):
        props = [{k: v for k, v in x.items() if k not in ('proposal', 'status')} for x in json.load(open(PROPS)) if x.get('status') == 'applied']
    rep = dict(tree=TREE, rounds=[]); T = TREE; dropped = []
    for rnd in range(A.rounds + 1):
        d = os.path.join(W, f'r_{rnd}'); os.makedirs(d, exist_ok=True)
        if rnd == 0:
            if not build(T, d):
                say(f"BFINAL FAIL: {T} does not build ({d}/build.log)"); return 1
        wa, wb = full(T, d, A.jobs)
        rr = dict(tree=T, whole=wa[2], positions_bad={str(L): v for L, v in wb[1].items()}, n=len(props))
        rep['rounds'].append(rr); json.dump(rep, open(os.path.join(W, 'report.json'), 'w'), indent=1)
        if wa[0] and wb[0]:
            json.dump(props, open(os.path.join(W, 'accepted.json'), 'w'), indent=1)
            say(f"BFINAL PASS: {T}: whole recording identical at all {WHOLE_LOOPS} loops; underground {len(POSITIONS)} positions "
                f"identical ({wb[2]} loops); {len(props)} proposals ({W}/accepted.json)"
                + (f"; dropped {len(dropped)}: {', '.join(pid(p) for p in dropped)}" if dropped else ''))
            return 0
        where = (f"whole recording diverged at loop {wa[1]}" if not wa[0] else '') + \
                ('; ' if not wa[0] and not wb[0] else '') + \
                (f"underground positions {', '.join(str(L) for L in sorted(wb[1]))}" if not wb[0] else '')
        if A.no_bisect or not props or rnd == A.rounds:
            say(f"BFINAL FAIL: {T}: {where}" + ('' if props else f" (no applied proposals in {PROPS}: cannot bisect)")); return 1
        say(f"bfinal: round {rnd}: FAIL ({where}); bisecting {len(props)} proposals on {BASE}")
        fail = dict(whole=(wa[1] if not wa[0] else None), pos={L: N for L, N in POSITIONS if L in wb[1]})
        if fail['whole'] is None and not wa[0]:
            fail['whole'] = WHOLE_LOOPS - 100
        cul = bisect(props, fail, rnd)
        if not cul:
            say(f"BFINAL FAIL: {where}; the bisection found no culprit (the base itself fails? {W}/bis)"); return 1
        for p in cul:
            say(f"  culprit: {pid(p)} ({p.get('file')} {p.get('lines')}): {str(p.get('original', '')).strip()[:80]!r}")
        dropped += cul; props = [p for p in props if p not in cul]
        rr['culprits'] = [pid(p) for p in cul]; json.dump(rep, open(os.path.join(W, 'report.json'), 'w'), indent=1)
        # re-gate the rest: a fresh tree, gate.sh 3000, then (a) and (b)
        nd = os.path.join(W, f'r_{rnd + 1}'); shutil.rmtree(nd, ignore_errors=True); os.makedirs(nd)
        pf = os.path.join(nd, 'proposals.json'); json.dump(props, open(pf, 'w'), indent=1)
        T = subprocess.run(['sh', os.path.join(HERE, 'snap.sh'), nd, BASE], capture_output=True, text=True, check=True).stdout.strip()
        r = subprocess.run([sys.executable, os.path.join(HERE, 'apply.py'), '--root', T, pf], capture_output=True, text=True)
        open(os.path.join(nd, 'apply.log'), 'w').write(r.stdout + r.stderr)
        g = subprocess.run(['sh', os.path.join(HERE, 'gate.sh'), '3000'], cwd=REPO, capture_output=True, text=True,
                           env=dict(os.environ, TREE=T, WORK=os.path.join(nd, 'gate'), ROOT=REPO))
        open(os.path.join(nd, 'gate.out'), 'w').write(g.stdout + g.stderr)
        last = (g.stdout.strip().split('\n') or [''])[-1]
        say(f"bfinal: round {rnd + 1}: {len(props)} proposals; gate.sh 3000: {last[:200]}")
        if not last.startswith('GATE PASS'):
            say(f"BFINAL FAIL: the re-gated tree {T} fails gate.sh 3000 ({nd}/gate.out)"); return 1
    return 1


if __name__ == '__main__':
    sys.exit(main())
