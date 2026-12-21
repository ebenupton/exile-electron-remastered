#!/usr/bin/env python3
"""bwindows -- cut the game-time code of the minimal port (Electron build) into BYTE windows for the size grind.

    python3 min/grind/bwindows.py [--grind build/min/grind/bytes/an] [--out build/min/grind/bytes]
                                  [--pcprof FILE --loops N] [--bytes 64] [--stride 32] [--context 6]

Reads insns.json (analyse.py --out GRIND: the static analysis of the current build) and an elkx pcprof dump of that
same build (uint64 pairs per (slot, PC): time in 1/16 us, executions; min/grind/prof.mjs or PCPROF=... elkrun.mjs)
over N game loops.  Only code assembled into the game bank (&8000-&BFDF) or the cold area (main RAM) and run at game
time is cut: min/exile.6502 (the MIN side), min/gfx.6502, min/part.6502, min/sndg.6502, min/redraw.6502,
min/wpub.6502, min/sndc.6502.  Not cut: low (min/low.6502, min/snd.6502, min/sndl.6502: not reviewable), the
interrupt's stub (min/low2.6502: calibrated), the loader, the Supervisor and the UI pieces (uilow*, uiaux, super,
boot), min/lowsd.6502.

A window is the code lines (in source order, per file) whose first byte lies in [k*STRIDE, k*STRIDE+BYTES) of the
file's assembled code bytes counted in source order: so every byte of code is in two windows.  Data (EQUB / EQUW /
SKIP) is never counted and is shown only as fixed context: no proof of safety for a data rewrite is offered.

Writes into OUT:
  bwindows/b_NNNN.txt   one window (the header, CONTEXT raw lines before it, every source line of the window as
                        `line area | nominal cycles | cycles/loop | executions/loop | cycles/execution | annotation |
                        source`, then: labels inside and who enters them; transfer targets outside it; every other
                        reference to a label inside it (data reads of code, address taken, stores into it = SMC);
                        the labels inside it that tools outside the source name)
  windows.json          {windows: [{id, file, lines, start_line, end_line, bytes, bank_bytes, cold_bytes, area,
                        cycles_per_loop, execs_per_loop, hotness, routine}], ranking, totals, profile}
  windows.md            the list, coldest first (the byte grind's best ground), and per-area totals
  windows.txt           the window ids, one a line, in that order (the farm's work list)

hotness: the window's executions per loop of its most-run instruction (cycles_per_loop beside it); `cold-run` <
0.01, `rare` < 0.1, `warm` < 1, `hot` >= 1.
"""
import os, sys, re, json, argparse, collections, array, glob

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
FILES = ('min/exile.6502', 'min/gfx.6502', 'min/part.6502', 'min/sndg.6502', 'min/redraw.6502', 'min/wpub.6502',
         'min/sndc.6502')
AREA = {'bank': 'b', 'cold': 'c'}
GMB = 4
# per-file notes put in the header of every window of that file
FILENOTE = {
    'min/sndg.6502': "INTERRUPT CODE (the sound tick, run from the display interrupt; plan sections 58, 71, 73): its time is "
                     "charged to the sprite bank's tail by calibrated constants (SND_C0, SND_CC per channel ticked: "
                     "`ADC #SND_CC`). Only changes that save bytes at no cost in cycles on ANY path; never add a cycle.",
    'min/wpub.6502': "INTERRUPT CODE (lw_pp: run from the stub, I set, the playfield bank paged). Only changes that save "
                     "bytes at no cost in cycles on any path; touch no game memory, keep the read protocol (count, bytes, "
                     "count) and WP_* order.",
    'min/sndc.6502': "SOUND DRIVER (snd_nr, run from the interrupt). Only changes that save bytes at no cost in cycles.",
    'min/gfx.6502': "THE DRAWING LAYER: see the brief's drawing-layer rules (protocol, thunk calls, pushed parameters, gr_* records).",
    'min/part.6502': "THE PARTICLES' REQUESTS (pq_push etc.): registers, flags, zero page and game state must be as they "
                     "were on return (the oracle has no particles); PQ_* bytes have one writer each.",
    'min/redraw.6502': "redraw_screen's squares (plan section 76), cold area.",
}
_CODE = re.compile(r'^\s*(\.[\w%$]+\s+)?([A-Za-z]{3,4})\b')
_MN = set('''ADC AND ASL BCC BCS BEQ BIT BMI BNE BPL BRK BVC BVS CLC CLD CLI CLV CMP CPX CPY DEC DEX DEY EOR INC INX
INY JMP JSR LDA LDX LDY LSR NOP ORA PHA PHP PLA PLP ROL ROR RTI RTS SBC SEC SED SEI STA STX STY TAX TAY TSX TXA TXS
TYA'''.split())
_DATA = set('EQUB EQUW EQUS EQUD SKIP'.split())
TRANSFER = set('JSR JMP BCC BCS BEQ BMI BNE BPL BVC BVS'.split())


def load_pcprof(path, loops, recs):
    """(seg, addr) -> (cycles per loop, executions per loop)"""
    a = array.array('Q'); a.frombytes(open(path, 'rb').read())
    want = {}
    for r in recs:
        pc = int(r['addr'], 16)
        want[(GMB if r['seg'] == 'bank' else None, pc)] = (r['seg'], pc)
    out = collections.defaultdict(lambda: [0.0, 0.0])
    for idx in range(0, len(a), 2):
        t, e = a[idx], a[idx + 1]
        if not t and not e:
            continue
        k = idx // 2; slot, pc = k >> 16, k & 0xFFFF
        key = (slot if pc >= 0x8000 else None, pc)
        if key in want:
            o = out[want[key]]
            o[0] += t / 8.0 / loops; o[1] += e / loops
    return out


def external_names(labels):
    """label -> [where]: labels the harness, the build's lists and the other banks' sources name"""
    found = collections.defaultdict(set)
    pats = [('min/h/*.mjs', 'mjs'), ('min/grind/*.mjs', 'mjs'), ('min/h/*.py', 'py'), ('min/*.py', 'py'),
            ('min/cold.txt', 'list'), ('min/hot.txt', 'list'), ('min/banked.txt', 'list'),
            ('pf/*.6502', 'asm'), ('sp/*.6502', 'asm'), ('min/low.6502', 'asm'), ('min/low2.6502', 'asm'),
            ('min/snd.6502', 'asm'), ('min/sndl.6502', 'asm'), ('min/loader.6502', 'asm'), ('min/super.6502', 'asm'),
            ('min/sv.6502', 'asm'), ('min/ui.6502', 'asm'), ('min/uiaux.6502', 'asm'), ('min/uilow.6502', 'asm'),
            ('min/uilow2.6502', 'asm'), ('min/layout.6502', 'asm'), ('min/memo.6502', 'asm')]
    for pat, kind in pats:
        for p in glob.glob(os.path.join(REPO, pat)):
            try:
                t = open(p, 'rb').read().decode('latin-1')
            except OSError:
                continue
            rel = os.path.relpath(p, REPO)
            if kind == 'mjs':
                ws = set(re.findall(r'\b[A-Z]{1,3}\.([A-Za-z_]\w*)', t)) | set(re.findall(r'["\']([A-Za-z_]\w*)["\']', t))
            elif kind == 'py':
                ws = set(re.findall(r'["\']([A-Za-z_]\w*)["\']', t))
            elif kind == 'list':
                ws = set(re.findall(r'^\s*([A-Za-z_]\w*)', t, re.M))
            else:   # assembler: words outside comments
                ws = set()
                for l in t.split('\n'):
                    l = re.split(r'[;\\]', l, maxsplit=1)[0]
                    ws |= set(re.findall(r'[A-Za-z_]\w*', l))
            for w in ws & labels:
                found[w].add(rel)
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--grind', default=os.path.join(REPO, 'build', 'min', 'grind', 'bytes', 'an'))
    ap.add_argument('--out', default=os.path.join(REPO, 'build', 'min', 'grind', 'bytes'))
    ap.add_argument('--pcprof', default=None)
    ap.add_argument('--loops', type=int, default=None)
    ap.add_argument('--bytes', type=int, default=64)
    ap.add_argument('--stride', type=int, default=32)
    ap.add_argument('--context', type=int, default=6)
    a = ap.parse_args()
    G, OUT = a.grind, a.out
    J = json.load(open(os.path.join(G, 'insns.json')))
    allrecs = J['insns']
    recs = [r for r in allrecs if r['file'] in FILES and r['seg'] in AREA]
    build = J['meta']['build']
    asm = {f: set(v) for f, v in J['meta'].get('assembled', {}).items()}
    pmeta = dict(note='no profile: hotness unknown')
    if a.pcprof:
        if not a.loops:
            m = re.search(r'(\d+)', os.path.basename(a.pcprof))
            a.loops = int(m.group(1)) if m else None
        assert a.loops, '--loops N needed (the profile\'s game loops)'
        prof = load_pcprof(a.pcprof, a.loops, recs)
        pmeta = dict(pcprof=os.path.abspath(a.pcprof), loops=a.loops)
    else:
        prof = {}
    for r in recs:
        r['prof'], r['execs'] = prof.get((r['seg'], int(r['addr'], 16)), (0.0, 0.0))
    labs = {r['label']: int(r['addr'], 16) for r in allrecs if r.get('label')}
    SPECIAL = [('bank', 'gd_l', 'gd_c', 'WAIT', "the wait for the window to arrive (polls lw_arr): do not change")]
    for r in recs:
        a_ = int(r['addr'], 16)
        for seg, l0, l1, kind, why in SPECIAL:
            if r['seg'] == seg and l0 in labs and l1 in labs and labs[l0] <= a_ < labs[l1]:
                r['special'] = (kind, why)
    bykey = {f"{r['seg']}:{r['addr']}": r for r in allrecs}
    preds = collections.defaultdict(list)
    for r in allrecs:
        for t in r.get('targets', []):
            preds[t].append(r)
    files = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in recs:
        files[r['file']][r['line']].append(r)
    src = {}
    for f in files:
        try:
            src[f] = open(os.path.join(build, 'tree', f), 'rb').read().decode('latin-1').split('\n')
        except OSError:
            src[f] = []
    # every source line of the game's files that names a label (for "other references")
    code_labels = {r['label'] for r in recs if r.get('label')}
    refs = collections.defaultdict(list)          # label -> [(file, line, text)] (not its own definition)
    for f in set(FILES) | {'min/low.6502', 'min/low2.6502', 'min/snd.6502', 'min/sndl.6502'}:
        try:
            t = open(os.path.join(build, 'tree', f), 'rb').read().decode('latin-1').split('\n')
        except OSError:
            continue
        aset = asm.get(f)
        for n, l in enumerate(t, 1):
            body = re.split(r'[;\\]', l, maxsplit=1)[0]
            if not body.strip():
                continue
            if f == 'min/exile.6502' and aset is not None and n not in aset and not re.match(r'\s*\.', body) \
                    and not re.match(r'\s*(EQU|SKIP|ASSERT)', body.strip(), re.I) and not re.search(r'=', body):
                continue       # (the oracle's side)
            for w in set(re.findall(r'[A-Za-z_]\w*', body)) & code_labels:
                if re.match(r'\s*\.' + re.escape(w) + r'\b', body):
                    continue
                refs[w].append((f, n, l.strip()))
    ext = external_names(code_labels)
    try:
        finds = json.load(open(os.path.join(G, 'findings.json')))
    except OSError:
        finds = []
    wins = []
    for f in [f for f in FILES if f in files]:
        units = [(ln, files[f][ln]) for ln in sorted(files[f])]
        off, starts = 0, []
        for ln, rs in units:
            starts.append(off)
            off += sum(r['len'] for r in rs if not r.get('pseudo'))
        total = off
        k = 0
        while k * a.stride < max(total, 1):
            lo, hi = k * a.stride, k * a.stride + a.bytes
            us = [u for u, s in zip(units, starts) if lo <= s < hi]
            if us:
                wins.append(dict(file=f, units=us))
            if hi >= total:
                break
            k += 1
    bdir = os.path.join(OUT, 'bwindows')
    os.makedirs(bdir, exist_ok=True)
    for old in os.listdir(bdir):
        if old.startswith('b_') and old.endswith('.txt'):
            os.remove(os.path.join(bdir, old))
    out = []
    for n, w in enumerate(wins):
        wid = f"b_{n:04d}"
        f = w['file']
        ins = [r for _, rs in w['units'] for r in rs]
        lo, hi = w['units'][0][0], w['units'][-1][0]
        segs = sorted({r['seg'] for r in ins})
        nb = sum(r['len'] for r in ins if not r.get('pseudo'))
        bb = sum(r['len'] for r in ins if not r.get('pseudo') and r['seg'] == 'bank')
        ex = max(r['execs'] for r in ins)
        hot = 'unknown' if not prof else 'cold-run' if ex < 0.01 else 'rare' if ex < 0.1 else 'warm' if ex < 1 else 'hot'
        rts = list(dict.fromkeys(r['routine'] for r in ins))
        rec = dict(id=wid, file=os.path.join(bdir, wid + '.txt'), source=f, lines=f"{lo}-{hi}", start_line=lo, end_line=hi,
                   bytes=nb, bank_bytes=bb, cold_bytes=nb - bb, area='/'.join(segs), n_insns=len(ins),
                   cycles_per_loop=round(sum(r['prof'] for r in ins), 2), execs_per_loop=round(ex, 4), hotness=hot,
                   routine=','.join(rts)[:120])
        out.append(rec)
        fw = [x for x in finds if x.get('file') == f and lo <= x.get('line', 0) <= hi]
        seenl = {(x['line'], x.get('insn', '').lower()) for x in fw}
        fw += [x for x in range_findings(ins) if (x['line'], x['insn']) not in seenl]
        rec['findings'] = len(fw); rec['findings_bytes'] = sum(x.get('bytes') or 0 for x in fw)
        write_window(rec['file'], rec, w, src.get(f, []), files[f], bykey, preds, refs, ext, a.context, J['meta'], pmeta,
                     asm.get(f, set()), fw)
    order = {'cold-run': 0, 'rare': 1, 'warm': 2, 'hot': 3, 'unknown': 4}
    ranking = sorted(out, key=lambda r: (order[r['hotness']], r['cycles_per_loop']))
    tot = collections.defaultdict(lambda: dict(insns=0, bytes=0, cycles_per_loop=0.0))
    for r in recs:
        k = f"{r['file']}:{r['seg']}"
        tot[k]['insns'] += 1; tot[k]['bytes'] += 0 if r.get('pseudo') else r['len']; tot[k]['cycles_per_loop'] += r['prof']
    hc = collections.Counter(r['hotness'] for r in out)
    totals = dict(windows=len(out), code_bytes=sum(v['bytes'] for v in tot.values()), by_file_area=tot, by_hotness=hc,
                  window_bytes=a.bytes, stride=a.stride)
    json.dump(dict(windows=out, ranking=[r['id'] for r in ranking], totals=totals, profile=pmeta,
                   analysis=os.path.abspath(G)), open(os.path.join(OUT, 'windows.json'), 'w'), indent=1)
    with open(os.path.join(OUT, 'windows.txt'), 'w') as fh:     # (the farm's list: one id a line, coldest first)
        fh.write(''.join(r['id'] + '\n' for r in ranking))
    with open(os.path.join(OUT, 'windows.md'), 'w') as fh:
        fh.write(f"# Byte-grind windows (minimal port, Electron build)\n\n{len(out)} windows of {a.bytes} code bytes at a "
                 f"{a.bytes - a.stride if False else a.stride}-byte stride (each byte in two windows); "
                 f"{totals['code_bytes']} code bytes in all.\n\n")
        fh.write(f"Analysis: `{os.path.abspath(G)}`.  Profile: {pmeta}.\n\n")
        fh.write('| file : area | insns | code bytes | cycles/loop |\n|---|---:|---:|---:|\n')
        for k, v in sorted(tot.items()):
            fh.write(f"| {k} | {v['insns']} | {v['bytes']} | {v['cycles_per_loop']:.0f} |\n")
        fh.write('\nBy hotness (max executions a loop of a window\'s instructions): ' +
                 ', '.join(f"{k} {hc[k]}" for k in ('cold-run', 'rare', 'warm', 'hot', 'unknown') if hc[k]) + '\n\n')
        fh.write('| # | window | source:lines | area | bytes (b/c) | hotness | max exec/loop | cyc/loop | findings (bytes) | routines |\n'
                 '|---:|---|---|---|---|---|---:|---:|---|---|\n')
        for k, r in enumerate(ranking, 1):
            fh.write(f"| {k} | {r['id']} | {r['source']}:{r['lines']} | {r['area']} | {r['bytes']} ({r['bank_bytes']}/"
                     f"{r['cold_bytes']}) | {r['hotness']} | {r['execs_per_loop']:.3f} | {r['cycles_per_loop']:.1f} | "
                     f"{r['routine'][:50]} |\n")
    print(f"{len(out)} windows -> {bdir}/, {OUT}/windows.json, windows.md; hotness {dict(hc)}")


def range_findings(ins):
    """mechanical candidates from the range analysis's states (sharper than df/findings.py's constants pass, which
    does not see what the ranges prove): a flag set to what it already is; an immediate load of the value the
    register is proven to hold, or a reload of the byte it is proven equal to, with N and Z dead after it"""
    out = []
    for r in ins:
        if r.get('smc') or r.get('variant') or r.get('pseudo') or not r.get('ranges'):
            continue
        R, mn, lo_ = r['ranges'], r['mn'], r.get('live_out', '')
        d = r['disasm']
        if (mn, R.get('C')) in (('CLC', '0'), ('SEC', '1')) or (mn, R.get('V')) == ('CLV', '0'):
            out.append(dict(cat='flag_known', file=r['file'], line=r['line'], insn=d, bytes=1, cycles=2,
                            detail=f"{'C' if mn != 'CLV' else 'V'} is already {'1' if mn == 'SEC' else '0'} (ranges)", evidence=r['ann'].split('|')[1].strip()))
        if mn in ('LDA', 'LDX', 'LDY') and 'N' not in lo_ and 'Z' not in lo_:
            reg = mn[2]
            m = re.match(r'ld[axy] #\$([0-9a-f]{2})$', d, re.I)
            if m and R.get(reg) == '$' + m.group(1).upper():
                out.append(dict(cat='imm_known', file=r['file'], line=r['line'], insn=d, bytes=2, cycles=2,
                                detail=f"{reg} already holds ${m.group(1).upper()} (ranges); N, Z dead after it", evidence=r['ann'].split('|')[1].strip()))
            eq = (R.get('eq') or {}).get(reg)
            if eq and not m and re.match(r'ld[axy] ' + re.escape(eq) + r'$', d, re.I):
                out.append(dict(cat='reload', file=r['file'], line=r['line'], insn=d, bytes=r['len'], cycles=r['cycles'],
                                detail=f"{reg} already equals {eq} (ranges); N, Z dead after it", evidence=r['ann'].split('|')[1].strip()))
        if mn in ('BCC', 'BCS', 'BEQ', 'BNE', 'BMI', 'BPL', 'BVC', 'BVS') and 'NEVER' in r.get('ann', ''):
            out.append(dict(cat='branch_never', file=r['file'], line=r['line'], insn=d, bytes=2, cycles=2,
                            detail="never taken (ranges): remove it", evidence=r['ann'].split('|')[1].strip()))
    return out


def write_window(path, rec, w, text, flines, bykey, preds, refs, ext, ctx, meta, pmeta, asm, fw=()):
    f = rec['source']
    lo, hi = rec['start_line'], rec['end_line']
    keys = {f"{r['seg']}:{r['addr']}" for _, rs in w['units'] for r in rs}
    o = []
    o.append(f"# {rec['id']}  EDIT {f} lines {lo}-{hi}  routines {rec['routine']}  area {rec['area']}  "
             f"{rec['n_insns']} insns, {rec['bytes']} code bytes ({rec['bank_bytes']} bank, {rec['cold_bytes']} cold)")
    if pmeta.get('loops'):
        o.append(f"# measured over {pmeta['loops']} loops of the recorded play-through: {rec['cycles_per_loop']:.2f} cycles "
                 f"per game loop in all; its most-run instruction {rec['execs_per_loop']:.4f} times a loop ({rec['hotness']})")
    else:
        o.append("# no profile: execution counts unknown (treat every line as hot)")
    if f in FILENOTE:
        o.append(f"# NOTE {FILENOTE[f]}")
    for kind, why in dict.fromkeys(r['special'] for _, rs in w['units'] for r in rs if r.get('special')):
        o.append(f"# NOTE {kind} lines: {why}")
    if not meta.get('ranges_sound', False) and meta.get('ranges'):
        o.append("# WARNING: the range analysis did not finish: ranges are NOT sound")
    o.append("# columns: line + area (b bank 2 MHz, c cold 1 MHz) | nominal 6502 cycles (+p page cross, +t taken) | measured "
             "cycles per loop | executions per loop | measured cycles per execution | live in:/out: (AXYNZCV) | state "
             "before: A= X= Y= (≡m: equals byte m) flags CZNV (0/1/?) [operand]=range, NEVER/ALWAYS = branch "
             "feasibility | source")
    o.append("## context (before the window; not to be edited)")
    for n in range(max(1, lo - ctx), lo):
        if n - 1 < len(text):
            o.append(f"{n:5}                              | {text[n - 1].rstrip()}")
    o.append("## window")
    def fmt(n):
            t = text[n - 1].rstrip() if n - 1 < len(text) else ''
            rs = flines.get(n)
            if not rs:
                # (every line is shown, blank and comment-only ones too, so that a run of lines can be copied verbatim)
                m = _CODE.match(t)
                mn = m.group(2).upper() if m else ''
                na = '(not assembled)' if (mn in _MN and n not in asm) else '(DATA: fixed)' if mn in _DATA else ''
                return f"{n:5}   {na:<28} | {'':<60} | {t}"
            cyc = sum(r['cycles'] for r in rs)
            pr = sum(r['prof'] for r in rs)
            cx = rs[0]['cycles_extra'] if len(rs) == 1 else ''
            if len(rs) == 1:
                ann = rs[0]['ann']
            elif len(rs) <= 4:
                ann = ' ‖ '.join(f"[{r['disasm']}] {r['ann']}" for r in rs)
            else:
                ann = f"[x{len(rs)}: {rs[0]['disasm']} ...] {rs[0]['ann']}"
            flags = ''
            if any(r.get('smc') for r in rs):
                flags += ' SMC:' + next(r['smc'] for r in rs if r.get('smc'))
            if any(r.get('variant') for r in rs):
                flags += ' SMC:opcode-toggle'
            if any(r.get('pseudo') for r in rs):
                flags += ' (BIT-skip / hidden instruction in an operand)'
            if any(r.get('special') for r in rs):
                flags += ' ' + next(r['special'][0] for r in rs if r.get('special'))
            ex = max(r['execs'] for r in rs)
            per = f"{pr / ex:5.1f}" if ex > 0 else '    -'
            return f"{n:5} {AREA[rs[0]['seg']]} {cyc:3}{cx:2} {pr:8.2f} {ex:7.3f} {per} | {ann}{flags} | {t}"
    for n in range(lo, hi + 1):
        o.append(fmt(n))
    o.append("## context after the window (not to be edited: the code that follows, annotated)")
    for n in range(hi + 1, min(len(text), hi + ctx) + 1):
        o.append(fmt(n))
    o.append("## labels in this window: transfers into them from outside the window")
    inl = []
    for _, rs in w['units']:
        for r in rs:
            k = f"{r['seg']}:{r['addr']}"
            ps = preds.get(k, [])
            if r.get('label'):
                inl.append(r['label'])
            if r.get('label') or ps or r.get('entry'):
                ext_ = [p for p in ps if f"{p['seg']}:{p['addr']}" not in keys]
                if not ext_ and not r.get('entry'):
                    continue
                desc = ', '.join(f"{p['mn']} at {os.path.basename(p['file'])}:{p['line']}" for p in ext_[:8])
                if len(ext_) > 8:
                    desc += f" ... ({len(ext_)} sites)"
                ent = ' '.join(r.get('entry', []))
                o.append(f"  .{r.get('label') or '?'} ({os.path.basename(r['file'])}:{r['line']}, {k}, "
                         f"{AREA[r['seg']]}){' [' + ent + ']' if ent else ''}: {desc or '-'}")
    o.append("## other references to labels in this window (anything but a plain JSR/JMP/branch to the label: data reads of "
             "code bytes, address taken into tables or immediates, label+N entries, stores into code = SMC)")
    any_ = False
    for lab in inl:
        rr = [x for x in refs.get(lab, [])
              if not (x[0] == f and lo <= x[1] <= hi)
              and not re.match(r'\s*(\.\S+\s+)?(' + '|'.join(TRANSFER) + r')\s+' + re.escape(lab) + r'\s*($|[;\\:])',
                               x[2], re.I)]
        if rr:
            any_ = True
            o.append(f"  .{lab}: " + '; '.join(f"{os.path.basename(x[0])}:{x[1]} `{x[2][:70]}`" for x in rr[:6])
                     + (f" ... ({len(rr)} in all)" if len(rr) > 6 else ''))
    if not any_:
        o.append("  (none)")
    o.append("## labels in this window named outside the game source (harness, placement lists, other banks): keep each "
             "label, at the same instruction, with the same meaning")
    nm = [f"  .{lab}: {', '.join(sorted(ext[lab]))}" for lab in inl if lab in ext]
    o.extend(nm or ["  (none)"])
    o.append("## the analyser's mechanical findings on these lines (candidates, each sound on the modelled paths: still check "
             "the rules of the brief, e.g. a store's memory, stack protocols, other entries; `bytes` = bytes it would save)")
    for x in fw:
        o.append(f"  line {x['line']} {x['cat']}: `{x['insn']}` saves {x.get('bytes', 0)} bytes, {x.get('cycles', 0)} cycles: "
                 f"{x.get('detail', '')} [{x.get('evidence', '')}]")
    if not fw:
        o.append("  (none)")
    o.append("## transfer targets outside this window")
    seen = set()
    for _, rs in w['units']:
        for r in rs:
            for t in r.get('targets', []):
                if t in keys or t in seen:
                    continue
                seen.add(t)
                tr = bykey.get(t)
                if tr is None:
                    continue
                o.append(f"  {r['disasm']} -> .{tr.get('label') or '?'} {os.path.basename(tr['file'])}:{tr['line']} "
                         f"({AREA.get(tr['seg'], tr['seg'])}) [{t}]: {tr['ann']}")
            if 'targets' in r and not r['targets']:
                o.append(f"  {r['disasm']} (line {r['line']}): unresolved target (another bank's entry, or patched)")
    with open(path, 'w') as fh:
        fh.write('\n'.join(o) + '\n')


if __name__ == '__main__':
    main()
