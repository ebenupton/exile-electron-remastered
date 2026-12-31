#!/usr/bin/env python3
"""series.py: the game source as the original plus a numbered series of patches.

  game/orig.6502              Tom Seddon's disassembly of Exile, untouched
  game/patches/series.json    the series: [{id, name, group, title, desc, worth?}], in order
  game/patches/ID-name.diff   each patch, a unified diff against the result of those before it
  game/exile.6502             the result (the source the build assembles)

  series.py carry             (once) write the carried-over patches from game/series0 (the hunks between the original, resolved for the
                              standard Model B, and the previous build's source, classified by idea: classify.json), then the Area tags
  series.py check             apply the series to the original; the result must be game/exile.6502, byte for byte
  series.py new ID-name TITLE DESC [WORTH]   what game/exile.6502 has beyond the series becomes its next patch
  series.py refresh           the same, into the series' last patch (it is rewritten)
  series.py doc               docs/patches.md from series.json
"""
import sys, os, re, json, difflib, subprocess, tempfile, shutil
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); G = R + '/game'; PD = G + '/patches'; SJ = PD + '/series.json'
rd = lambda p: open(p, encoding='latin-1').read()
def lines(p): return rd(p).split('\n')
def udiff(a, b, name):
    return ''.join(l if l.endswith('\n') else l + '\n' for l in difflib.unified_diff(a, b, 'a/exile.6502', 'b/exile.6502', lineterm='', n=3)).replace('\n\\ No newline', '')
def write_patch(e, a, b):
    t = tempfile.mkdtemp()
    for n, x in (('a', a), ('b', b)): open(f'{t}/{n}', 'w', encoding='latin-1').write('\n'.join(x))
    d = subprocess.run(['diff', '-u', '--label', 'a/exile.6502', '--label', 'b/exile.6502', t + '/a', t + '/b'], capture_output=True).stdout
    shutil.rmtree(t); open(f"{PD}/{e['id']}-{e['name']}.diff", 'wb').write(d); return d.count(b'\n@@')
def apply_diff(text, diff, name):
    """One unified diff applied exactly (no fuzz): every hunk's old lines must be at its stated place, or at the nearest
    place they match exactly (as patch's offset); context and removed lines must match byte for byte."""
    a = text.split('\n'); out = []; i = 0; d = diff.split('\n'); k = 0
    while k < len(d) and not d[k].startswith('@@'): k += 1
    while k < len(d):
        m = re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', d[k]); assert m, (name, d[k]); k += 1
        old, new = [], []; last = None; nonl_old = nonl_new = False
        while k < len(d) and not d[k].startswith('@@'):
            l = d[k]; k += 1
            if l.startswith('\\'):   # (no newline at the end of the file on that side)
                if last in ' -': nonl_old = True
                if last in ' +': nonl_new = True
                continue
            last = l[:1]
            if l.startswith(' '): old.append(l[1:]); new.append(l[1:])
            elif l.startswith('-'): old.append(l[1:])
            elif l.startswith('+'): new.append(l[1:])
            elif l == '' and k >= len(d): break
            else: raise SystemExit('series: %s: a line that is not a diff line: %r' % (name, l))
        at = int(m.group(1)) - (1 if old else 0)
        for off in sorted(range(-at, len(a) - at + 1), key=abs):
            j = at + off
            if j >= i and a[j:j + len(old)] == old: break
        else: raise SystemExit('series: %s: a hunk at line %s does not apply' % (name, m.group(1)))
        out += a[i:j] + new; i = j + len(old)
        if nonl_old and not nonl_new and i == len(a): out.append('')
        if nonl_new and not nonl_old and a[i:] == ['']: i = len(a)
    return '\n'.join(out + a[i:])
def apply_all(upto=None):
    S = json.load(open(SJ)); text = rd(G + '/orig.6502')
    for e in S[:upto]:
        p = f"{PD}/{e['id']}-{e['name']}.diff"
        if os.path.getsize(p) < 5: continue
        text = apply_diff(text, open(p, encoding='latin-1').read(), e['id'])
    return text
cmd = sys.argv[1]
if cmd == 'carry':
    os.makedirs(PD, exist_ok=True); S0 = G + '/series0'
    base, target, tagged = lines(S0 + '/base.6502'), lines(S0 + '/target.6502'), lines(S0 + '/tagged.6502')
    H = json.load(open(S0 + '/hunks.json')); C = json.load(open(S0 + '/classify.json'))
    S = [dict(id='000', name='standard-model-b', group='A', title="The standard Model B game", desc="The original's `IF SRAM` conditionals resolved for the standard (no sideways RAM) Model B: SRAM=0. The enhanced version's code is not assembled.")]
    write_patch(S[0], lines(G + '/orig.6502'), base)
    def state(done):
        out = []; i = 0
        for k, (i1, i2, j1, j2) in enumerate(H):
            out += base[i:i1]; out += target[j1:j2] if C['hunks'][str(k)] in done else base[i1:i2]; i = i2
        return out + base[i:]
    prev = base; done = set()
    for p in C['patches']:
        done.add(p['id']); cur = state(done); e = {k: p[k] for k in ('id', 'name', 'group', 'title', 'desc', 'worth', 'sections') if k in p}
        e['hunks'] = write_patch(e, prev, cur); S.append(e); prev = cur
    assert prev == target
    e = dict(id='990', name='areas', group='F', title="The Area tags", desc="Each block's place: `; Area: hot` (the game bank), `cold` (main memory, 1 MHz), `low` (the original's tables and state, in the game bank in the original's order), `common` (page-aligned tables at the bank's start). A tag holds until the next one. game/streams.py emits the source once for each area.")
    write_patch(e, target, tagged); S.append(e); json.dump(S, open(SJ, 'w'), indent=1); print(len(S), 'patches')
elif cmd == 'check':
    ok = apply_all() == rd(G + '/exile.6502'); print('series check:', 'orig + series == game/exile.6502' if ok else 'DIFFERS'); sys.exit(0 if ok else 1)
elif cmd in ('new', 'refresh'):
    S = json.load(open(SJ))
    if cmd == 'new':
        idn, title, desc = sys.argv[2:5]; i, n = idn.split('-', 1); e = dict(id=i, name=n, group='P', title=title, desc=desc)
        if len(sys.argv) > 5: e['worth'] = sys.argv[5]
        prev = apply_all().split('\n'); S.append(e)
    else:
        e = S[-1]; prev = apply_all(len(S) - 1).split('\n')
    e['hunks'] = write_patch(e, prev, lines(G + '/exile.6502')); json.dump(S, open(SJ, 'w'), indent=1); print(e['id'], e['name'], e['hunks'], 'hunks')
elif cmd == 'doc':
    S = json.load(open(SJ)); GN = dict(A='Base and removals', B='The platform: how the game talks to the engine', C='Fidelity', D='Logic speed-ups (trace-identical)', E='Miscellaneous', F='Placement', P='port4 patches')
    out = ["# The game source as patches to the original\n", "`game/orig.6502` is the original; `game/patches/` holds the series in order (`series.json`); `python3 tools/series.py check` proves the original plus the series is `game/exile.6502`. Engine-side patches (the banks, the loader) are listed in `docs/engine-patches.md`.\n"]
    g = None
    for e in S:
        if e['group'] != g: g = e['group']; out.append(f"\n## {GN.get(g, g)}\n")
        w = f" *Worth: {e['worth']}.*" if e.get('worth') else ''
        out.append(f"- **{e['id']} {e['name']}** — {e['title']}. {e['desc']}{w}")
    open(R + '/docs/patches.md', 'w').write('\n'.join(out) + '\n'); print(len(S), 'patches listed')
