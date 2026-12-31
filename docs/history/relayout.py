#!/usr/bin/env python3
"""relayout.py [ROOT] [--dry-run] [--docs]: the tree at ROOT (default: the current directory) moved from the previous
build's directory names (min/ pf/ sp/ src/ world/ harness/ elkemu/ ek/) to four banks by role and main memory:

  game/ tile/ spr/ hot/ main/   the sources assembled into each bank (and each bank's own generators and checks)
  common/                       what every bank includes (the inter-bank area, the delay macros)
  tools/ gate/ bench/ docs/ dist/ experiments/ build/     as before (gate/ takes the harnesses and the oracle)

What it does, in order (nothing is written before every check has passed; --dry-run stops there and prints the plan):
  1. refuses a tree that is already moved (main/ there, min/ not) or half moved;
  2. gives every file under the old directories a fate: MOVE (the table below), REMOVE (a leftover of the old build,
     with its reason) or, for a file the tables do not know, a rule by directory and extension (RULES) -- a file no
     rule covers stops the script with the list;
     a directory removed as a whole loses only the files listed in relayout-leftovers.txt (beside this script: the
     names non-use was proved for): a new file there stops the script too;
  3. proves again that no leftover is named by a file that stays (a path reference outside comments): a named one
     stops the script;
  4. rewrites every path reference in the files that stay (INCLUDE/INCBIN lines, scripts, harnesses, comments):
     root-relative paths (min/gfx.6502 -> game/gfx.6502), the same after the tree's root ($R/, ${ROOT}/, the
     absolute root), ../-relative ones (resolved from the file's old place, written from its new one), python's
     os.path.join(.., 'pf', 'ipc.6502') forms, and a short list of edits by hand (EDITS) for what no rule can see;
     paths under another root (/Users/.../port/min/h/keys.mjs, $PS/...) are left alone;
  5. moves the files (plain renames), removes the leftovers and the emptied directories;
  6. prints `old -> new` for every file moved, the leftovers removed with their reasons, the files placed by rule,
     and what old-style paths are still named (comments about files that no longer exist).
Then: git add -A (git sees the renames), ./build.sh, and the checks of REPORT.md.

Not touched: build/ (outputs keep their names: build/min/e, build/sp, build/pf, build/world: the benches' kept
snapshots and the previous build's tools are given those paths), .git, game/exile.6502 with game/orig.6502,
game/patches and game/series0 (the series must stay byte for byte: their comments keep the old names until a patch
of the series renames them), the two frozen sources (the oracle's and the map's exile.6502), tile/ek's inside
(elkgame is its own project: its src/ is its own), experiments/, and (without --docs) README.md, NOTES.md, REPORT.md,
docs/."""
import os, re, sys, fnmatch

args = [a for a in sys.argv[1:] if not a.startswith('--')]; flags = {a for a in sys.argv[1:] if a.startswith('--')}
ROOT = os.path.realpath(args[0] if args else '.'); DRY = '--dry-run' in flags; DOCS = '--docs' in flags
LIVE = '/Users/ebenupton/exile/port4'            # (the convention: tools hold the absolute root; a copy holds its own)
OLD_TOP = ('min', 'pf', 'sp', 'src', 'world', 'harness', 'elkemu', 'ek')

# ---------------------------------------------------------------------------------------------------------------
# MOVE: old path (a file, or a directory ending in / for all of it) -> new path.  The first match wins; files before
# directories.  One line of reason for each group.
MOVE = [
    # -- game: the game-bank glue joins the game source (the hot code the game calls every loop or field)
    ('min/gfx.6502', 'game/gfx.6502'), ('min/part.6502', 'game/part.6502'), ('min/sndg.6502', 'game/sndg.6502'),
    ('min/streams.py', 'game/streams.py'),          # the game source's splitter by area: the game's own generator
    # -- main: main memory's sources (stubs, loader, sound driver, cold glue, UI) and the last link step (the layout
    #    that places main memory and the game bank, its build script, the tools that pack the images and the disc)
    ('min/build.sh', 'main/build.sh'), ('min/layout.6502', 'main/layout.6502'), ('min/defs.6502', 'main/defs.6502'),
    ('min/low.6502', 'main/low.6502'), ('min/low2.6502', 'main/low2.6502'), ('min/lowfx.6502', 'main/lowfx.6502'),
    ('min/lowsd.6502', 'main/lowsd.6502'), ('min/memo.6502', 'main/memo.6502'), ('min/wpub.6502', 'main/wpub.6502'),
    ('min/redraw.6502', 'main/redraw.6502'), ('min/vwe.6502', 'main/vwe.6502'), ('min/gfxc.6502', 'main/gfxc.6502'),
    ('min/snd.6502', 'main/snd.6502'), ('min/sndc.6502', 'main/sndc.6502'), ('min/sndl.6502', 'main/sndl.6502'),
    ('min/sndz.6502', 'main/sndz.6502'), ('min/loader.6502', 'main/loader.6502'), ('min/boot.6502', 'main/boot.6502'),
    ('min/super.6502', 'main/super.6502'), ('min/ui.6502', 'main/ui.6502'), ('min/uilow.6502', 'main/uilow.6502'),
    ('min/uilow2.6502', 'main/uilow2.6502'), ('min/sv.6502', 'main/sv.6502'), ('min/sv/', 'main/sv/'), ('min/ui/', 'main/ui/'),
    ('min/mkbanks.py', 'main/mkbanks.py'), ('min/mkgame.py', 'main/mkgame.py'), ('min/sizes.py', 'main/sizes.py'),
    # -- spr: the slow-path bank's sources (map lookup, sheet, particles' AUX side, plot logic, vw_make's long way,
    #    thunks, the UI's share, the sound tick's items) and its own placing tool and checks
    ('pf/aux.6502', 'spr/aux.6502'), ('sp/ax.6502', 'spr/ax.6502'), ('sp/pa.6502', 'spr/pa.6502'),
    ('sp/papads.6502', 'spr/papads.6502'), ('sp/pl.6502', 'spr/pl.6502'), ('sp/vw.6502', 'spr/vw.6502'),
    ('sp/axth.6502', 'spr/axth.6502'), ('sp/path.6502', 'spr/path.6502'), ('min/uiaux.6502', 'spr/uiaux.6502'),
    ('min/sndk.6502', 'spr/sndk.6502'), ('sp/paplace.py', 'spr/paplace.py'), ('sp/patcheck.py', 'spr/patcheck.py'),
    ('sp/fatest.py', 'spr/fatest.py'),
    # -- hot: the hot blitter's sources, its build script (which also assembles spr's sprite side after it), its
    #    generators (images, variables, placing), its data (the hot set) and its bare-6502 checks
    ('sp/build.sh', 'hot/build.sh'), ('sp/sp.6502', 'hot/sp.6502'), ('sp/plot.6502', 'hot/plot.6502'),
    ('sp/po.6502', 'hot/po.6502'), ('sp/dx.6502', 'hot/dx.6502'), ('sp/loops.6502', 'hot/loops.6502'),
    ('sp/part.6502', 'hot/part.6502'), ('sp/partf.6502', 'hot/partf.6502'), ('sp/costs.6502', 'hot/costs.6502'),
    ('sp/costs-bg0.6502', 'hot/costs-bg0.6502'), ('sp/mksp.py', 'hot/mksp.py'), ('sp/mkvars.py', 'hot/mkvars.py'),
    ('sp/place.py', 'hot/place.py'), ('sp/tcheck.py', 'hot/tcheck.py'), ('sp/hotuse.json', 'hot/hotuse.json'),
    ('sp/hotuse.json.orig0', 'hot/hotuse.json.orig0'), ('sp/hotuse.py', 'hot/hotuse.py'),
    ('sp/lwtest.py', 'hot/lwtest.py'), ('sp/kftest.py', 'hot/kftest.py'), ('sp/ebtest.py', 'hot/ebtest.py'),
    ('tools/sprites/spdata.py', 'hot/sprites/spdata.py'), ('tools/sprites/hotset.json', 'hot/sprites/hotset.json'),
    # -- tile: the playfield's sources, its build script, its generators and checks, its data (tiles, the squares'
    #    dump, the palette tables), the source the map's code is cut from, and elkgame
    ('pf/build.sh', 'tile/build.sh'), ('pf/pf.6502', 'tile/pf.6502'), ('pf/water.6502', 'tile/water.6502'),
    ('pf/eqw.6502', 'tile/eqw.6502'), ('pf/demo.6502', 'tile/demo.6502'), ('pf/mkpf.py', 'tile/mkpf.py'),
    ('pf/mkpfmap.py', 'tile/mkpfmap.py'), ('pf/sim.py', 'tile/sim.py'), ('pf/sqcheck.py', 'tile/sqcheck.py'),
    ('pf/memcheck.py', 'tile/memcheck.py'), ('tools/scroll/mkwmap.py', 'tile/mkwmap.py'),
    ('tools/scroll/squares.bin', 'tile/data/squares.bin'), ('world/tiles.bin', 'tile/data/tiles.bin'),
    ('world/tiles.json', 'tile/data/tiles.json'), ('world/ptv.bin', 'tile/data/ptv.bin'), ('world/pvv.bin', 'tile/data/pvv.bin'),
    ('src/exile.6502', 'tile/mapsrc/exile.6502'), ('src/exilemc_data.dat', 'tile/mapsrc/exilemc_data.dat'),
    ('ek/', 'tile/ek/'),
    # -- common: included by every bank's top file
    ('pf/ipc.6502', 'common/ipc.6502'),             # the inter-bank area: tile, spr, hot, main and the game bank's thunks
    ('src/espad.6502', 'common/espad.6502'),        # the exact-delay macros: tile, hot/spr and the oracle
    # -- gate: the harnesses (node and python: they run the whole machine, whatever the bank), the edge test, the
    #    oracle (the BBC Micro reference build: its sources, its sums, its trace's maker, the gate against it), the
    #    emulator's source
    ('min/h/', 'gate/h/'), ('harness/pbj.mjs', 'gate/h/pbj.mjs'), ('harness/elk.mjs', 'gate/h/elk.mjs'),
    ('harness/pftb.mjs', 'gate/h/pftb.mjs'), ('harness/water.mjs', 'gate/h/water.mjs'),
    ('min/edgetest/', 'gate/edgetest/'),
    ('min/grind/gate.sh', 'gate/oracle/gate.sh'), ('min/grind/snap.sh', 'gate/oracle/snap.sh'),
    ('min/grind/oracle.mjs', 'gate/oracle/oracle.mjs'), ('min/grind/oracle.md5', 'gate/oracle/oracle.md5'),
    ('min/exile.6502', 'gate/oracle/exile.6502'), ('src/layout.6502', 'gate/oracle/layout.6502'),
    ('src/loader.6502', 'gate/oracle/loader.6502'), ('src/glue.6502', 'gate/oracle/glue.6502'),
    ('src/glue-common.6502', 'gate/oracle/glue-common.6502'), ('src/kernels.6502', 'gate/oracle/kernels.6502'),
    ('src/fused.6502', 'gate/oracle/fused.6502'), ('src/stubs-common.txt', 'gate/oracle/stubs-common.txt'),
    ('elkemu/', 'gate/elkemu/'),
]
# REMOVE: leftovers of the old build (a file, a directory ending in /, or a glob) -> the reason.  Checked after MOVE.
REMOVE = [
    ('*.orig', 'a patch backup'), ('*.orig0', 'a patch backup'), ('*.rej', 'a patch reject'),
    ('*.pyc', 'python cache'), ('*.DS_Store', 'finder'),
    ('sp/costs-noparticles.6502', "included only by sp/sp-noparticles.6502, which nothing assembles"),
    ('sp/sp-noparticles.6502', "an old variant of the hot bank's top file: no build script names it"),
    ('sp/sp-queue.6502', "an old variant of the hot bank's top file: no build script names it"),
    ('sp/sp-records-layer.6502', "an old variant of the hot bank's top file: no build script names it"),
    ('sp/DRIVER', "a stored image of the old stand-alone sprite demo's driver (the harness read build/sp/DRIVER, not this)"),
    ('sp/driver.6502', "the old stand-alone sprite demo's driver: sp/build.sh no longer assembles it"),
    ('sp/dtest.py', "the old sp_draw test (imports tools/sprites/twobank.py's model of the two-bank build): no gate runs it"),
    ('sp/kcal.py', 'the old kernel timing tool (superseded by the node unit tools pcal, jcal): nothing runs it'),
    ('sp/ktest.py', "the old line-loop test against a build of the previous tree's stage: nothing runs it"),
    ('sp/mkrec.py', 'hand-made records for the old sprite demo (harness/spk.mjs): nothing runs it'),
    ('pf/simx.py', 'the BG8=0 against BG8=1 comparison of section 50: nothing runs it'),
    ('pf/pf.ssd', 'a stored image: pf/build.sh writes build/pf/pf.ssd'),
    ('pf/pf-demo.mp4', "a stored recording of the old playfield demo"),
    ('min/banked.txt', "an old block list: min/streams.py reads one only through BANKED, which no script sets"),
    ('min/cold.txt', "the old cold-block list: min/streams.py reads one only through OVERFLOW, which no script sets (placement is the source's Area tags)"),
    ('min/hot.txt', 'read only by min/pickcold.py'),
    ('min/pickcold.py', "wrote min/cold.txt: superseded by the Area tags and tools/cold.py"),
    ('min/flatten.py', 'nothing runs it'), ('min/inventory.py', 'nothing runs it'),
    ('min/strict/', "the previous build's strict variant (its own sources, build and gate): nothing here names it"),
    ('min/v/', "the previous build's v variant (route and fidelity studies): nothing here names it"),
    ('min/stim/', "the previous build's stimulus workshop (segments, old builds' runs): the benches' keys are bench/p20-full.keys.bin, the gates' build/min/loopkeys.bin; nothing here names it"),
    ('min/grind/', "the previous build's grind study (all but the gate, its snapshot script and the oracle's trace maker and sums, which move to gate/oracle)"),
    ('src/', "the previous build's kernel-queue engine and testbed (elk, engr*, engs, kq*, deferred, testbed, the inline lists): the oracle is assembled with ELK=0 and none of them (all but the files moved to gate/oracle, common and tile/mapsrc)"),
    ('world/', "the stand-alone world scroller and its test bed (all but the four data files the tile and hot banks' generators read, moved to tile/data)"),
    ('harness/', "the previous builds' harnesses (all but pbj, elk, pftb and water, which the gates run: moved to gate/h)"),
    ('tools/grind/', "the previous build's grind tools: nothing here names them"),
    ('tools/scroll/', "the scroll studies' tools (all but mkwmap.py and squares.bin, moved to tile)"),
    ('tools/sprites/', "the hot set's first studies (all but spdata.py and hotset.json, moved to hot/sprites)"),
    ('tools/callprice.py', 'nothing runs it'), ('tools/candidates.py', 'nothing runs it'), ('tools/crossings.py', 'nothing runs it'),
    ('tools/englabels.py', 'nothing runs it'), ('tools/farhandlers.py', 'nothing runs it'), ('tools/inlfix.py', 'nothing runs it'),
    ('tools/inline.py', 'nothing runs it'), ('tools/kcyc.py', 'nothing runs it'), ('tools/kqfit.py', 'nothing runs it'),
    ('tools/longbranch.py', 'nothing runs it'), ('tools/objbank.py', 'nothing runs it'), ('tools/pcprof.py', 'nothing runs it'),
    ('tools/stubregs.py', 'nothing runs it'), ('tools/tmap.py', 'nothing runs it'),
    ('tools/streams.py', "the previous build's splitter: the build runs min/streams.py (now game/streams.py)"),
    ('bench/h/', "copies of the baseline's harness directory: the benches run bench/h/elkrun.mjs alone, which imports the baseline's own modules by absolute path"),
]
KEEP = {'bench/h/elkrun.mjs'}                       # (inside a REMOVE directory, but used where it is)
# RULES: a file under an old directory that neither table knows (the live tree has moved on): by place and extension.
RULES = [
    ('sp/*.6502', 'hot/'), ('sp/*.py', 'hot/'), ('sp/*.json', 'hot/'), ('sp/*.sh', 'hot/'),
    ('pf/*.6502', 'tile/'), ('pf/*.py', 'tile/'), ('pf/*.sh', 'tile/'),
    ('min/*.6502', 'main/'), ('min/*.py', 'main/'), ('min/*.sh', 'main/'),
]
# EDITS: what the path rules cannot see: (new path, regex, replacement).  Applied after the path rules; one that no
# longer matches is reported (the live tree may have changed the line: look at it).
EDITS = [
    ('build.sh', r'ELKGAME=\$PWD/ek ', 'ELKGAME=$PWD/tile/ek '),
    ('gate/gtree.sh', r'for d in min pf sp src tools harness world game elkemu gate bench; do', 'for d in game tile spr hot main common tools gate bench; do'),
    ('gate/gcopy.sh', r'cp -R ek docs \$G/', 'cp -R docs $G/'),
    ('gate/gcopy.sh', r'gate/gtree\.sh \+ elkgame, docs', 'gate/gtree.sh + docs'),
    ('hot/tcheck.py', r"os\.path\.join\(os\.path\.dirname\(os\.path\.abspath\(__file__\)\), 'patcheck\.py'\)", "os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'spr', 'patcheck.py')"),
    ('tile/mkpf.py', r"W = os\.path\.join\(here, '\.\.', 'world'\)", "W = os.path.join(here, 'data')"),
    ('tile/mkpf.py', r"os\.path\.join\(os\.path\.dirname\(os\.path\.abspath\(__file__\)\), 'ipc\.6502'\)", "os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common', 'ipc.6502')"),
    ('tile/sim.py', r"\{here\}/ipc\.6502", "{here}/../common/ipc.6502"),
    ('tile/sqcheck.py', r"\{here\}/ipc\.6502", "{here}/../common/ipc.6502"),
    ('tile/memcheck.py', r"\{here\}/ipc\.6502", "{here}/../common/ipc.6502"),
    ('gate/h/mkelkx.sh', r'-Ielkemu ', '-Igate/elkemu '),
    ('gate/h/mkelkx-tn.sh', r'-Ielkemu ', '-Igate/elkemu '),
    ('gate/edgetest/mkelkx-et.sh', r'-Ielkemu ', '-Igate/elkemu '),
    ('bench/rptab.py', r"\{here\}/\.\./sp'", "{here}/../hot'"),
    ('gate/oracle/snap.sh', r'for d in src tools pf sp harness; do ln -s', 'for d in tools tile spr hot common gate; do ln -s'),
    ('gate/oracle/snap.sh', r'mkdir "\$T/min"; \( cd "\$ROOT/min" && tar cf - --exclude grind --exclude v --exclude __pycache__ \. \) \| \( cd "\$T/min" && tar xf - \)',
     'for d in main game; do mkdir "$T/$d"; ( cd "$ROOT/$d" && tar cf - --exclude __pycache__ . ) | ( cd "$T/$d" && tar xf - ); done'),
    ('gate/oracle/snap.sh', r'\n# COLD=file: [^\n]*\nif \[ -n "\$COLD" \]; then cp "\$COLD" "\$T/min/cold\.txt"; fi', ''),
    ('gate/oracle/snap.sh', r'(?s)# snap\.sh OUT \[ROOT\]:.*?\nset -e', '''# snap.sh OUT [ROOT]: a private copy of the build tree, so that building and running it never touches ROOT/build/min
# (other work goes on there).  ROOT (default: this tree) gives main/ and game/ (copied: the sources as they are now)
# and, by symbolic link, what the build only reads: tools/ tile/ spr/ hot/ common/ gate/ build/pf build/sp
# build/min/init.bin and ../disc.  The tree is OUT/port (so ../disc resolves); builds go to OUT/port/build/min/{e,o}.
set -e'''),
]
# Files whose text is never rewritten (their bytes are part of a proof, or they are records).
NOREWRITE = ('game/exile.6502', 'game/orig.6502', 'game/patches/', 'game/series0/', 'experiments/', 'tile/ek/', 'dist/',
             'tile/mapsrc/', 'gate/oracle/exile.6502', 'bench/pos-', 'NOTES.md', 'REPORT.md')
DOCFILES = ('README.md', 'docs/')
# Roots a path may follow and still be this tree's: $R/min/..., ${ROOT}/min/..., {ROOT}/min/... (python f-strings).
ROOTVARS = ('$R', '${R}', '$ROOT', '${ROOT}', '{ROOT}', '{R}', '$T', '$GT', '$G', '$PWD', '$P', '{SRC}', '{P.R}')
# Paths that comments use in two senses (the previous build's game source, now game/exile.6502, and the file itself):
# rewritten in code only; comments keep the old name.
AMBIG = ('min/exile.6502', 'src/exile.6502')
# Leftovers a file that stays names in a line that EDITS removes.
NAMED_OK = {('min/grind/snap.sh', 'min/cold.txt')}
# A leftover's name that every mention uses for a file that stays: tools/streams.py is the previous build's splitter,
# but the usage lines, docstrings and generated headers that say tools/streams.py mean the one the build runs.
ALIAS = {'tools/streams.py': 'game/streams.py'}
# Files that name leftovers only in branches the build never takes (the oracle's layout is the previous build's whole
# layout: its IF ELK / DEFERRED / KQ / ROWS / TESTBED / STRIP branches are off, min/build.sh ORACLE=1: the proof is
# the oracle's binaries, gate/oracle/oracle.md5; harness/elk.mjs keeps the old engine's start-up beside the playfield's)
NAMED_DEAD = ('src/layout.6502', 'harness/elk.mjs')
# ---------------------------------------------------------------------------------------------------------------

def die(msg): print('relayout: ' + msg); sys.exit(1)
def walk(root):
    out = []
    for d, ds, fs in os.walk(root):
        rel = os.path.relpath(d, root); rel = '' if rel == '.' else rel + '/'
        ds[:] = sorted(x for x in ds if not (rel == '' and x in ('build', '.git')) and not os.path.islink(os.path.join(d, x)))
        out += [rel + f for f in sorted(fs)]
    return out
def match(table, p):
    for pat, v in table:
        if pat.endswith('/'):
            if p.startswith(pat): return pat, v
        elif any(c in pat for c in '*?['):
            if fnmatch.fnmatch(p, pat) or fnmatch.fnmatch(os.path.basename(p), pat): return pat, v
        elif p == pat: return pat, v
    return None

# ---- 1. the tree's state
if not os.path.isfile(f'{ROOT}/build.sh') or not os.path.isdir(f'{ROOT}/game'): die(f'{ROOT} is not the tree (no build.sh, no game/)')
old_there = [d for d in OLD_TOP if os.path.isdir(f'{ROOT}/{d}')]; new_there = [d for d in ('main', 'tile', 'spr', 'hot', 'common') if os.path.isdir(f'{ROOT}/{d}')]
if not old_there and new_there: die(f'{ROOT} is already moved (main/ tile/ spr/ hot/ are there, min/ pf/ sp/ are not): nothing done');
if new_there: die(f'{ROOT} is half moved (old: {" ".join(old_there)}; new: {" ".join(new_there)}): nothing done; start from a clean tree')
if len(old_there) != len(OLD_TOP): die(f'{ROOT} lacks {" ".join(d for d in OLD_TOP if d not in old_there)}: not the tree this script knows; nothing done')

# the root the tree's own tools hold (bench/env.sh R=...): the live root in the live tree, a copy's own in a gate/gcopy.sh copy
_m = re.search(r'(?m)^R=([^;\s]+)', open(f'{ROOT}/bench/env.sh').read()) if os.path.exists(f'{ROOT}/bench/env.sh') else None
HELD = _m.group(1) if _m else ROOT
if HELD not in (ROOT, LIVE): print(f'relayout: note: the tools here hold the root {HELD} (not {ROOT}): paths after it are rewritten as this tree\'s')

# ---- 2. every file's fate
files = walk(ROOT); fate = {}; byrule = []; unknown = []; reasons = {}
for p in files:
    top = p.split('/')[0]
    m = match(MOVE, p)
    if m: fate[p] = m[1] + p[len(m[0]):] if m[0].endswith('/') else m[1]; continue
    if p in KEEP: continue
    r = match(REMOVE, p)
    if r and (top in OLD_TOP or top in ('tools', 'bench') or any(c in r[0] for c in '*?[')): fate[p] = None; reasons[p] = r; continue
    if top in OLD_TOP:
        q = match(RULES, p)
        if q and '/' not in p[len(top) + 1:]: fate[p] = q[1] + os.path.basename(p); byrule.append(p)
        else: unknown.append(p)
# a leftover by glob (a backup) inside a directory that moves as a whole would otherwise have moved: the glob wins only
# for names the MOVE table did not list by name
for p in files:
    m = match(MOVE, p); r = match(REMOVE, p)
    if m and m[0].endswith('/') and r and any(c in r[0] for c in '*?['): fate[p] = None; reasons[p] = r
# a directory removed as a whole: only the files that were there when non-use was proved (relayout-leftovers.txt, beside this
# script); a file that has appeared since is nobody's leftover: it stops the script
MAN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'relayout-leftovers.txt')
indir = sorted(p for p in fate if fate[p] is None and reasons[p][0].endswith('/'))
if '--write-manifest' in flags: open(MAN, 'w').write('\n'.join(indir) + '\n'); print(f'relayout: {len(indir)} names written to {MAN}'); sys.exit(0)
if not os.path.exists(MAN): die(f'{MAN} is missing (the list of the leftovers proved unused): nothing done')
known = set(open(MAN).read().split('\n'))
new = [p for p in indir if p not in known]
if new: die('files in directories that are removed as a whole, but new since non-use was proved (move each where it belongs, or add it to relayout-leftovers.txt if it is a leftover too):\n  ' + '\n  '.join(new))
if unknown: die('files no table or rule covers (add each to MOVE or REMOVE, or move it by hand first):\n  ' + '\n  '.join(unknown))
moved = {p: q for p, q in fate.items() if q}; gone = [p for p, q in fate.items() if q is None]
clash = [q for q in set(moved.values()) if os.path.exists(f'{ROOT}/{q}') and q not in moved] + [q for q in set(moved.values()) if list(moved.values()).count(q) > 1]
if clash: die('two files would land on one path: ' + ' '.join(sorted(set(clash))))
newof = lambda p: moved.get(p, p)
stay = [p for p in files if fate.get(p, p) is not None]

# directory tokens: a directory all of whose files move to one place is a path too (min/h, tools/sprites, min/edgetest)
dirmap = {}
for pat, v in MOVE:
    if pat.endswith('/'): dirmap[pat[:-1]] = v[:-1]
for extra_old, extra_new in (('tools/sprites', 'hot/sprites'), ('min/grind', 'gate/oracle')): dirmap[extra_old] = extra_new
def lookup(path):
    """an old root-relative path (a file, a mapped directory, or something under one) -> its new one, or None"""
    if path in ALIAS: return ALIAS[path]
    if path in moved: return moved[path]
    if path in fate: return None                                # (a leftover)
    if path.endswith('/') and path[:-1] in dirmap: return dirmap[path[:-1]] + '/'
    if path in dirmap: return dirmap[path]
    for d, n in dirmap.items():
        if path.startswith(d + '/'): return n + path[len(d):]
    return None
def ours(prefix):
    """the path after this prefix: 'root' (root-relative: no prefix, the tree's root, a root variable), ('rel', head, ups)
    (../ steps from the file's own directory, after nothing or {here}/ or $HERE/), or None (another root's)"""
    if prefix == '': return 'root'
    q = prefix[:-1]
    if q in (ROOT, LIVE, HELD) or q in ROOTVARS: return 'root'
    m = re.fullmatch(r'(|\{here\}/|\$HERE/)((?:\.\./)+)', prefix)
    if m: return ('rel', m.group(1), m.group(2))
    return None
def resolve(prefix, tok, oldfile):
    """the old root-relative path a reference means, or None if it is not this tree's"""
    k = ours(prefix)
    if k == 'root': return tok
    if k: return os.path.normpath(os.path.join(os.path.dirname(oldfile), k[2] + tok))
    return None
def cstart(p, l):
    """where a line's comment starts (its length if it has none)"""
    if p.endswith('.6502'):
        if l.lstrip().startswith(';'): return 0
        i = l.find('\\'); return i if i >= 0 else len(l)
    if p.endswith(('.py', '.sh')) or '.' not in os.path.basename(p):
        m = re.search(r'(^|\s)#', l); return m.start() if m else len(l)
    if p.endswith(('.mjs', '.js', '.cpp', '.h')):
        m = re.search(r'(^|\s)//', l); return m.start() if m else len(l)
    return len(l)

# ---- text of the files that stay
def istext(b): return b'\0' not in b[:8192]
def norewrite(newp):
    if newp.startswith(NOREWRITE) or newp in NOREWRITE: return True
    if not DOCS and (newp.startswith(DOCFILES) or newp in DOCFILES): return True
    return False
text = {}
for p in stay:
    try: b = open(f'{ROOT}/{p}', 'rb').read()
    except OSError: continue
    if len(b) < 4_000_000 and istext(b): text[p] = b.decode('latin-1')
def code(p, s):
    """s without its comments (for the proof of non-use: a comment is not a use)"""
    if p.endswith(('.md', '.txt', '.json', '.diff', '.patch')) or os.path.basename(p) == 'README': return ''
    return '\n'.join(l[:cstart(p, l)] for l in s.split('\n'))

# ---- 3. no leftover is named by a file that stays
B0 = r'(?<![A-Za-z0-9_.-])'; B1 = r'(?![A-Za-z0-9_-])(?!\.[A-Za-z0-9])'
named = []
gone_pat = re.compile('(?P<pre>(?:[^\\s"\'`()=:,;<>|&\\[\\]]*/)?)' + B0 + '(?P<tok>' + '|'.join(re.escape(g) for g in sorted(gone, key=len, reverse=True)) + ')' + B1) if gone else None
for p in stay:
    if p not in text or norewrite(newof(p)) or not gone_pat: continue
    for m in gone_pat.finditer(code(p, text[p])):
        if resolve(m.group('pre'), m.group('tok'), p) == m.group('tok') and (p, m.group('tok')) not in NAMED_OK and p not in NAMED_DEAD and m.group('tok') not in ALIAS: named.append(f'{p}: {m.group(0)}')
# siblings by bare name: an import or a run of a leftover that sat beside a file that stays
for p in stay:
    if p not in text or norewrite(newof(p)): continue
    c = code(p, text[p]); d = os.path.dirname(p)
    for g in gone:
        if os.path.dirname(g) != d: continue
        b = os.path.basename(g); stem = b.rsplit('.', 1)[0]
        if re.search(r'["\'/]\./' + re.escape(b) + r'["\']|\{here\}/' + re.escape(b) + r"|here, '" + re.escape(b) + "'", c) or (b.endswith('.py') and re.search(r'(?m)(^|;\s*)\s*(import|from)\s+' + re.escape(stem) + r'\b', c)):
            named.append(f'{p}: {b} (a sibling)')
if named: die('leftovers still named by files that stay (not removed; nothing done):\n  ' + '\n  '.join(sorted(set(named))[:60]))

# ---- 4. the rewriting
keys = sorted(set(moved) | set(ALIAS) | {d for d in dirmap if '/' in d}, key=len, reverse=True)
fkeys = [k for k in keys if k not in dirmap]; dkeys = [k for k in keys if k in dirmap]   # (a directory's name takes what follows it too)
tok_pat = re.compile('(?P<pre>(?:[^\\s"\'`()=:,;<>|&\\[\\]]*/)?)' + B0 + '(?P<tok>(?:' + '|'.join(re.escape(k) for k in fkeys) + ')' + B1 + '|(?:' + '|'.join(re.escape(k) for k in dkeys) + ')(?:/[A-Za-z0-9_*-][A-Za-z0-9_.*-]*)*/?' + B1 + '|(?:ek|elkemu)/[A-Za-z0-9_.*/-]*)')
join_pat = re.compile(r"""(?P<q>['"])\.\.(?P=q)(?:\s*,\s*(?P=q)[A-Za-z0-9_.-]+(?P=q))+""")
skipped = {}; missed = []
def rewrite(p, s):
    oldd = os.path.dirname(p); newd = os.path.dirname(newof(p)); L = []
    for l in s.split('\n'):
        cs = cstart(p, l)
        def tok(m):
            pre, t = m.group('pre'), m.group('tok'); k = ours(pre)
            if t in AMBIG and m.start('tok') >= cs: return m.group(0)
            if k is None:
                if not pre.startswith(('build/', '$B/')) and '/build/' not in pre: skipped[pre + t] = skipped.get(pre + t, 0) + 1
                return m.group(0)
            if k == 'root':
                n = lookup(t); return pre + n if n else m.group(0)
            n = lookup(os.path.normpath(os.path.join(oldd, k[2] + t)))
            if not n: return m.group(0)
            r = os.path.relpath(n, newd)
            return k[1] + (r if k[1] or r.startswith('.') else './' + r)     # (an import of a sibling needs its ./)
        L.append(tok_pat.sub(tok, l) if '/' in l else l)
    def join(m):
        q = m.group('q'); comps = re.findall(q + r'([^' + q + r']+)' + q, m.group(0))
        for cut in range(len(comps), 1, -1):                      # the longest leading run that is a path we moved
            n = lookup(os.path.normpath(os.path.join(oldd, *comps[:cut])))
            if n: return ', '.join(q + c + q for c in os.path.relpath(n, newd).split('/') + comps[cut:])
        return m.group(0)
    return join_pat.sub(join, '\n'.join(L))
out = {}
for p in stay:
    if p not in text or norewrite(newof(p)): continue
    s = rewrite(p, text[p])
    for f, rx, rep in EDITS:
        if f == newof(p):
            s, n = re.subn(rx, lambda m, rep=rep: rep, s)
            if n == 0: missed.append(f'{f}: /{rx}/')
    if s != text[p]: out[p] = s
for f, rx, rep in EDITS:
    if not any(newof(p) == f for p in stay): missed.append(f'{f}: no such file')
residue = {}
for p in stay:
    if p not in text or norewrite(newof(p)): continue
    for m in re.finditer('(?P<pre>(?:[^\\s"\'`()=:,;<>|&\\[\\]]*/)?)' + B0 + r'(?P<tok>(?:min|pf|sp|src|world|harness)/[A-Za-z0-9_.*/-]+)', code(p, out.get(p, text[p]))):
        if ours(m.group('pre')): residue.setdefault(m.group('tok'), set()).add(newof(p))

print(f'relayout: {ROOT}: {len(moved)} files to move, {len(gone)} leftovers to remove, {len(byrule)} placed by rule, {len(out)} files to rewrite' + (' (dry run: nothing written)' if DRY else ''))
if not DRY:
    # ---- 5. write, move, remove
    for p, s in out.items(): open(f'{ROOT}/{p}', 'wb').write(s.encode('latin-1'))
    for p in sorted(moved):
        q = f'{ROOT}/{moved[p]}'; os.makedirs(os.path.dirname(q), exist_ok=True); os.rename(f'{ROOT}/{p}', q)
    for p in gone: os.remove(f'{ROOT}/{p}')
    for d, ds, fs in os.walk(ROOT):                               # (python's caches of the directories that moved)
        if os.path.basename(d) == '__pycache__' and not fs and not ds: os.rmdir(d)
    for top in OLD_TOP + ('tools', 'bench'):
        for d, ds, fs in os.walk(f'{ROOT}/{top}', topdown=False):
            if not os.listdir(d): os.rmdir(d)
# ---- 6. the report
print('\n== moved (old -> new)')
for p in sorted(moved): print(f'{p} -> {moved[p]}')
print('\n== removed (leftovers; reason)')
groups = {}
for p in sorted(gone): groups.setdefault(reasons[p], []).append(p)
for (pat, why), ps in sorted(groups.items(), key=lambda t: t[1][0]):
    print(f'{pat} ({len(ps)} file{"s" if len(ps) > 1 else ""}): {why}' + ('' if len(ps) > 12 or ps == [pat] else '\n    ' + ' '.join(ps)))
if byrule: print('\n== placed by rule (not in the table: check)\n' + '\n'.join(f'{p} -> {moved[p]}' for p in byrule))
if missed: print('\n== edits by hand that did not apply (look at each)\n' + '\n'.join(missed))
if skipped: print("\n== paths under another root, left alone\n" + '\n'.join(f'{n:4d}  {t}' for t, n in sorted(skipped.items(), key=lambda t: -t[1])[:40]))
if residue: print('\n== old-style paths still named outside comments (files that no longer exist, or outputs under build/: look)\n' + '\n'.join(f'{t}: {" ".join(sorted(fs)[:4])}' for t, fs in sorted(residue.items())))
print(f'\nrelayout: {"would move" if DRY else "moved"} {len(moved)}, {"would remove" if DRY else "removed"} {len(gone)}, {"would rewrite" if DRY else "rewrote"} {len(out)} files' + ('' if DRY else '.  Next: git add -A; ./build.sh; the checks of REPORT.md'))
