#!/usr/bin/env python3
"""apply.py --root TREE [--gate N] [--both] PROPOSALS.json...: apply reviewers' proposals to a private tree
(snap.sh's OUT/port: never the live sources) and, with --gate, keep the largest set that passes gate.sh.

A proposals file is a JSON list of {file, original, replacement, ...} (BRIEF.md "Output"); other keys are kept
for the log.  Each is applied mechanically: `original` (whole lines, verbatim but for white space) must be the
lines of TREE/<file> that `lines` states ("first-last": the window's numbers, i.e. TREE's sources as they are when the
applier starts, which must be the sources the windows were cut from); a proposal that does not match there is refused,
never looked for elsewhere (round 1, plan 82.1).  Exact duplicates (same lines, same replacement) are dropped, and of
proposals whose lines overlap one is kept (most bytes saved, then a win, then the cheapest).  Each kept original is
replaced by its `replacement` (the edits never overlap, so any subset applies the same way).  In game/exile.6502, which the oracle is assembled from too, the
replacement goes in as
        IF MIN
        <replacement>
        ELSE
        <original>
        ENDIF
so the oracle's side is the code that was there (--both: plain replacement, for a change meant for both; gate
with BOTH=1).  A proposal whose original lies in the oracle's side of a conditional (IF MIN=0, or the ELSE of
IF MIN) is refused; one wholly inside a MIN side is replaced plainly.  game/gfx.6502 is the Electron's only: plain.
main/low.6502 likewise (gate it with KB=1 in the environment: the keyboard test); and (the byte grind) game/part.6502,
game/sndg.6502, main/redraw.6502, main/wpub.6502, main/sndc.6502.  Anything else: refused.

--gate N: all proposals applied and gated (TREE=..., N loops); if that fails, halves are tried (a proposal is
dropped only when it fails on top of everything already accepted).  The tree is left with the accepted set
applied; TREE/../applied.json lists every proposal with status applied / refused: why / failed the gate."""
import sys, os, json, re, subprocess, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('--root', required=True); ap.add_argument('--gate', type=int, default=0)
ap.add_argument('--both', action='store_true'); ap.add_argument('files', nargs='+'); A = ap.parse_args()
ALLOWED = {'game/exile.6502': True, 'game/gfx.6502': False, 'main/low.6502': False}        # file -> wrap in IF MIN (low: gate with KB=1)
# (2026-12-14, the byte grind: the other game-time sources of the bank and the cold area, Electron only: plain)
ALLOWED.update({f: False for f in ('game/part.6502', 'game/sndg.6502', 'main/redraw.6502', 'main/wpub.6502', 'main/sndc.6502')})
props = []
for f in A.files:
    for k, p in enumerate(json.load(open(f))):
        p['_id'] = f"{os.path.basename(f)}#{k}"; props.append(p)
orig = {f: open(os.path.join(A.root, f), 'rb').read().decode('latin-1') for f in ALLOWED}

def side(text, pos):
    """'min' / 'oracle' / None: the conditional the line at pos is inside (multi-line IF MIN blocks only)"""
    st = []
    for l in text[:pos].split('\n'):
        u = l.split(';')[0].split('\\')[0].strip().upper()
        if re.match(r'IF\b', u) and 'ENDIF' not in u:
            m = re.match(r'IF\s+MIN\s*(=\s*(\d))?\s*$', u)
            st.append(('min' if not m.group(1) or m.group(2) == '1' else 'oracle') if m else 'other')
        elif re.match(r'ELSE\b', u) and st and 'ENDIF' not in u:
            st[-1] = {'min': 'oracle', 'oracle': 'min'}.get(st[-1], 'other')
        elif re.match(r'ENDIF\b', u) and st:
            st.pop()
    return 'oracle' if 'oracle' in st else 'min' if 'min' in st else None

def norm(s):
    """a source line as compared: white space at either end and runs inside it ignored"""
    return ' '.join(s.split())

def locate(p):
    """(2026-12-14, round 2) a proposal's place, fixed ONCE against the tree's sources as they were when the windows were
    cut: `original` must match, line for line (white space aside), the lines `lines` states (the first number; the
    second, if given, must agree with the original's length).  No searching elsewhere: round 1's applier, finding the
    same lines twice, put a second copy of an edit at another place in the file (plan 82.1).  Sets p['_loc'] =
    (file, first line index, end index) and p['_new'] (the lines that replace them), or p['_st'] = 'refused: ...'."""
    f = p.get('file', ''); o = str(p.get('original', '')); r = str(p.get('replacement', '')).strip('\n')
    if f not in ALLOWED:
        p['_st'] = f'refused: {f} is not a file the grind edits'; return
    if not o.strip():
        p['_st'] = 'refused: empty original'; return
    m = re.match(r'\s*(\d+)\s*(?:-\s*(\d+))?\s*$', str(p.get('lines', '')))
    if not m:
        p['_st'] = 'refused: no `lines` ("first-last")'; return
    ol = o.split('\n')
    while ol and not ol[-1].strip() and len(ol) > 1 and o.endswith('\n'):   # a trailing newline is not a line
        ol.pop(); o = o[:-1]
    a = int(m.group(1)); b = int(m.group(2) or a + len(ol) - 1)
    if b != a + len(ol) - 1:
        p['_st'] = f'refused: `lines` {a}-{b} is {b - a + 1} lines, the original {len(ol)}'; return
    tl = orig[f].split('\n')
    if a < 1 or a - 1 + len(ol) > len(tl) or [norm(x) for x in tl[a - 1:a - 1 + len(ol)]] != [norm(x) for x in ol]:
        p['_st'] = f'refused: the original does not match the source at its stated lines {a}-{b}'; return
    o = '\n'.join(tl[a - 1:a - 1 + len(ol)])
    sd = side(orig[f], sum(len(x) + 1 for x in tl[:a - 1])) if ALLOWED[f] else 'min'
    if sd == 'oracle':
        p['_st'] = "refused: the original is in the oracle's side of a conditional"; return
    if re.search(r'^\s*(IF|ELSE|ENDIF)\b', o, re.M | re.I) or re.search(r'^\s*(IF|ELSE|ENDIF)\b', r, re.M | re.I):
        p['_st'] = 'refused: the original or the replacement contains IF / ELSE / ENDIF'; return
    new = r if (sd == 'min' or A.both or not ALLOWED[f]) else f"IF MIN\n{r}\nELSE\n{o}\nENDIF"
    p['_loc'] = (f, a - 1, a - 1 + len(ol)); p['_new'] = new.split('\n') if r or sd != 'min' else []; p['_st'] = 'applied'

def dedup(props):
    """(2026-12-14, round 2) the 32-byte stride puts every byte in two windows, so a finding comes twice: of proposals
    with the same place and the same replacement (white space aside) the first is kept, the rest 'dropped: duplicate';
    of proposals whose lines overlap, one is kept (the most bytes saved, then a win, then the cheapest, then the first)
    and the rest 'dropped: overlaps'."""
    live = [p for p in props if p.get('_st') == 'applied']
    seen = {}
    for p in live:
        key = (p['_loc'], tuple(norm(x) for x in p['_new'] if norm(x)))
        if key in seen:
            p['_st'] = f"dropped: duplicate of {seen[key]['_id']}"
        else:
            seen[key] = p
    live = [p for p in live if p['_st'] == 'applied']
    num = lambda v: float(v) if isinstance(v, (int, float)) or re.match(r'^-?[\d.]+$', str(v or '')) else 0.0
    pref = sorted(live, key=lambda p: (num(p.get('bytes_delta')), p.get('kind') != 'win', -num(p.get('cycles_per_loop_saved')), props.index(p)))
    kept = []
    for p in pref:
        f, i0, i1 = p['_loc']
        clash = [q for q in kept if q['_loc'][0] == f and q['_loc'][1] < i1 and i0 < q['_loc'][2]]
        if clash:
            p['_st'] = f"dropped: overlaps {clash[0]['_id']} (lines {clash[0].get('lines')}), kept"
        else:
            kept.append(p)

def apply(sel):
    """the texts with the selected (located, non-overlapping) proposals applied, bottom up in each file"""
    cur = {}
    for f in orig:
        tl = orig[f].split('\n')
        for p in sorted([p for p in sel if p.get('_st') == 'applied' and p['_loc'][0] == f], key=lambda p: -p['_loc'][1]):
            _, i0, i1 = p['_loc']; tl[i0:i1] = p['_new']
        cur[f] = '\n'.join(tl)
    return cur

def write(cur):
    for f, t in cur.items():
        open(os.path.join(A.root, f), 'wb').write(t.encode('latin-1'))

def gate(sel):
    write(apply(sel)); live = [p for p in sel if p['_st'] == 'applied']
    env = dict(os.environ, TREE=A.root, WORK=os.path.join(os.path.dirname(A.root.rstrip('/')), 'gate'))
    if A.both: env['BOTH'] = '1'
    out = subprocess.run(['sh', os.path.join(HERE, 'gate.sh'), str(A.gate)], env=env, capture_output=True, text=True).stdout.strip().split('\n')
    print(f"  gate, {len(live)} proposals: {out[-1][:150]}", flush=True)
    return out[-1].startswith('GATE PASS'), out[-1]

for p in props:
    locate(p)
dedup(props); cand = [p for p in props if p['_st'] == 'applied']
refused = [p for p in props if p['_st'] != 'applied']
acc = []
if A.gate:
    def add(group):
        ok, _ = gate(acc + group)
        if ok:
            acc.extend(group)
        elif len(group) > 1:
            h = len(group) // 2; add(group[:h]); add(group[h:])
        else:
            group[0]['_st'] = 'failed the gate'
    add(cand)
    for p in cand:
        if p not in acc and p['_st'] == 'applied':
            p['_st'] = 'failed the gate'
    final = [p for p in cand if p in acc]
    write(apply(final))
else:
    write(apply(cand)); final = cand
log = [dict(proposal=p['_id'], status=('applied' if p in final else p['_st']), **{k: v for k, v in p.items() if not k.startswith('_')}) for p in props]
json.dump(log, open(os.path.join(os.path.dirname(A.root.rstrip('/')), 'applied.json'), 'w'), indent=1)
by = lambda k: sum(float(p.get(k) or 0) for p in final)
print(f"apply: {len(props)} proposals: {len(final)} applied ({by('cycles_per_loop_saved'):.1f} cycles/loop and {by('bytes_delta'):+.0f} bytes claimed), "
      f"{len(refused)} refused or dropped, {len(cand) - len(final)} failed the gate -> {os.path.join(os.path.dirname(A.root.rstrip('/')), 'applied.json')}")
for p in props:
    if p not in final:
        print(f"  {p['_id']}: {p['_st']}")
