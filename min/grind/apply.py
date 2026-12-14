#!/usr/bin/env python3
"""apply.py --root TREE [--gate N] [--both] PROPOSALS.json...: apply reviewers' proposals to a private tree
(snap.sh's OUT/port: never the live sources) and, with --gate, keep the largest set that passes gate.sh.

A proposals file is a JSON list of {file, original, replacement, ...} (BRIEF.md "Output"); other keys are kept
for the log.  Each is applied mechanically: `original` (whole lines, verbatim) must occur in TREE/<file>, once, or
else at the line `lines` gives (the window's number of its first line, moved by the edits already made); it is
replaced by `replacement`.  In min/exile.6502, which the oracle is assembled from too, the
replacement goes in as
        IF MIN
        <replacement>
        ELSE
        <original>
        ENDIF
so the oracle's side is the code that was there (--both: plain replacement, for a change meant for both; gate
with BOTH=1).  A proposal whose original lies in the oracle's side of a conditional (IF MIN=0, or the ELSE of
IF MIN) is refused; one wholly inside a MIN side is replaced plainly.  min/gfx.6502 is the Electron's only: plain.
min/low.6502 likewise (gate it with KB=1 in the environment: the keyboard test); and (the byte grind) min/part.6502,
min/sndg.6502, min/redraw.6502, min/wpub.6502, min/sndc.6502.  Anything else: refused.

--gate N: all proposals applied and gated (TREE=..., N loops); if that fails, halves are tried (a proposal is
dropped only when it fails on top of everything already accepted).  The tree is left with the accepted set
applied; TREE/../applied.json lists every proposal with status applied / refused: why / failed the gate."""
import sys, os, json, re, subprocess, argparse
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('--root', required=True); ap.add_argument('--gate', type=int, default=0)
ap.add_argument('--both', action='store_true'); ap.add_argument('files', nargs='+'); A = ap.parse_args()
ALLOWED = {'min/exile.6502': True, 'min/gfx.6502': False, 'min/low.6502': False}        # file -> wrap in IF MIN (low: gate with KB=1)
# (2026-12-14, the byte grind: the other game-time sources of the bank and the cold area, Electron only: plain)
ALLOWED.update({f: False for f in ('min/part.6502', 'min/sndg.6502', 'min/redraw.6502', 'min/wpub.6502', 'min/sndc.6502')})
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

def apply(sel):
    """the texts with the selected proposals applied in order; sets p['_st']"""
    cur = dict(orig); shifts = {f: [] for f in orig}       # per file: (source line, lines added) of each edit made
    for p in sel:
        f = p.get('file', ''); o = p.get('original', '').strip('\n'); r = p.get('replacement', '').strip('\n')
        if f not in ALLOWED:
            p['_st'] = f'refused: {f} is not a file the grind edits'; continue
        t = cur[f]
        if not o.strip():
            p['_st'] = 'refused: empty original'; continue
        occ = []; k = t.find(o)
        while k >= 0:
            if (k == 0 or t[k - 1] == '\n') and (k + len(o) == len(t) or t[k + len(o)] == '\n'):
                occ.append(k)
            k = t.find(o, k + 1)
        m = re.match(r'\s*(\d+)', str(p.get('lines', '')))
        want = int(m.group(1)) if m else None          # the window's line number of the original's first line
        exp = want + sum(d for l, d in shifts[f] if l < want) if want else None
        if len(occ) > 1:        # the same lines elsewhere in the file: the one at the stated line (as moved by earlier edits)
            occ = [k for k in occ if exp is not None and t.count('\n', 0, k) + 1 == exp]
            if len(occ) != 1:
                p['_st'] = "refused: original occurs more than once and none starts at the stated `lines`"; continue
        elif not occ:
            # (2026-12-14) the windows show lines without trailing white space: match whole lines ignoring it
            tl = t.split('\n'); ol = [x.rstrip() for x in o.split('\n')]; tr = [x.rstrip() for x in tl]
            hits = [i for i in range(len(tl) - len(ol) + 1) if tr[i:i + len(ol)] == ol]
            if len(hits) > 1:
                hits = [i for i in hits if exp is not None and i + 1 == exp]
            if len(hits) != 1:
                p['_st'] = ("refused: original occurs more than once and none starts at the stated `lines`" if hits else
                            "refused: original not found as whole lines (already changed by an earlier proposal, or not verbatim)"); continue
            i = hits[0]; k = sum(len(x) + 1 for x in tl[:i]); o = '\n'.join(tl[i:i + len(ol)]); occ = [k]
        at = occ[0]
        sd = side(t, at) if ALLOWED[f] else 'min'
        if sd == 'oracle':
            p['_st'] = "refused: the original is in the oracle's side of a conditional"; continue
        if re.search(r'^\s*(IF|ELSE|ENDIF)\b', o, re.M | re.I) or re.search(r'^\s*(IF|ELSE|ENDIF)\b', r, re.M | re.I):
            p['_st'] = 'refused: the original or the replacement contains IF / ELSE / ENDIF'; continue
        new = r if (sd == 'min' or A.both or not ALLOWED[f]) else f"IF MIN\n{r}\nELSE\n{o}\nENDIF"
        here = t.count('\n', 0, at) + 1
        shifts[f].append((here - sum(d for l, d in shifts[f] if l < (want or here)), new.count('\n') - o.count('\n')))
        cur[f] = t[:at] + new + t[at + len(o):]; p['_st'] = 'applied'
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

apply(props); cand = [p for p in props if p['_st'] == 'applied']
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
    write(apply(props)); final = cand
log = [dict(proposal=p['_id'], status=('applied' if p in final else p['_st']), **{k: v for k, v in p.items() if not k.startswith('_')}) for p in props]
json.dump(log, open(os.path.join(os.path.dirname(A.root.rstrip('/')), 'applied.json'), 'w'), indent=1)
by = lambda k: sum(float(p.get(k) or 0) for p in final)
print(f"apply: {len(props)} proposals: {len(final)} applied ({by('cycles_per_loop_saved'):.1f} cycles/loop and {by('bytes_delta'):+.0f} bytes claimed), "
      f"{len(refused)} refused, {len(cand) - len(final)} failed the gate -> {os.path.join(os.path.dirname(A.root.rstrip('/')), 'applied.json')}")
for p in props:
    if p not in final:
        print(f"  {p['_id']}: {p['_st']}")
