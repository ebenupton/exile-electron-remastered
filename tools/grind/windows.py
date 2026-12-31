#!/usr/bin/env python3
"""windows -- cut the annotated game code of the minimal port into overlapping review windows, ranked by profile.

    python3 tools/grind/windows.py [--grind build/stage/grind] [--profile build/tools/grind/profile.json]
                                 [--size 32] [--overlap 8] [--context 6]

Reads insns.json (analyse.py) and profile.json (mkprofile.py).  Only the game's sources are cut: game/exile.6502,
game/gfx.6502 and main/low.6502 (not the loader).  A window is SIZE code lines (a source line that assembles to
instructions in THIS build: the MIN side of each IF) in source order, inside one routine (the nearest global
label) where possible: a routine longer than SIZE is cut into windows overlapping by OVERLAP lines; consecutive
short routines are packed together up to SIZE.  Writes:

  windows/w_NNNN.txt  the window: header; CONTEXT raw source lines before it; every source line of the window
                      (comment-only lines dropped) as
                          line area | nominal cycles | measured cycles/loop | executions/loop | measured cycles
                          per execution | annotation | source
                      (the line number is the line of the file named in the header: edit that file at that line;
                      area b = the bank, c = cold, l = low; lines of the oracle's side of an IF, not assembled
                      here, are marked `(not assembled)`); then the labels inside it and who enters them, and
                      the transfer targets outside it with their annotations
  windows.json        [{id, file, start_line, end_line, routine, seg, n_lines, n_insns, bytes,
                        cycles_per_loop, execs_per_loop}] in file order; 'ranking' (ids by cycles_per_loop);
                      'totals'
  windows.md          the ranking and per-area totals

cycles_per_loop: the measured 2 MHz cycles of the window's instructions per game loop.  Overlapping windows
share lines, so the column does not sum to the total.
"""
import os, sys, json, argparse, collections, re

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
FILES = ('game/exile.6502', 'game/gfx.6502', 'main/low.6502')
AREA = {'bank': 'b', 'cold': 'c', 'low': 'l'}
_CODE = re.compile(r'^\s*(\.[\w%$]+\s+)?([A-Za-z]{3,4})\b')
_MN = set('''ADC AND ASL BCC BCS BEQ BIT BMI BNE BPL BRK BVC BVS CLC CLD CLI CLV CMP CPX CPY DEC DEX DEY EOR INC INX
INY JMP JSR LDA LDX LDY LSR NOP ORA PHA PHP PLA PLP ROL ROR RTI RTS SBC SEC SED SEI STA STX STY TAX TAY TSX TXA TXS
TYA EQUB EQUW EQUS EQUD SKIP'''.split())


def load_profile(path, recs):
    """(seg, addr) -> [cycles per loop, executions per loop], meta"""
    if not path or not os.path.exists(path):
        return {}, dict(note='no profile')
    pj = json.load(open(path))
    sc = pj['scenarios']['flight']
    n = sc['iterations']
    prof = {}
    for k, c in sc['pcs'].items():
        seg, a = k.split(':')
        prof[(seg, int(a, 16))] = [c / n, sc['execs'].get(k, 0) / n]
    return prof, dict(loops=n, cycles_per_loop=sc['cycles_per_iteration'], totals=pj.get('totals'),
                      fields_per_loop=pj.get('fields_per_loop'), build=pj.get('build'))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--grind', default=os.path.join(REPO, 'build', 'stage', 'grind'))
    ap.add_argument('--profile', default=None)
    ap.add_argument('--size', type=int, default=32)
    ap.add_argument('--overlap', type=int, default=8)
    ap.add_argument('--context', type=int, default=6)
    a = ap.parse_args()
    G = a.grind
    a.profile = a.profile or os.path.join(G, 'profile.json')
    J = json.load(open(os.path.join(G, 'insns.json')))
    recs = [r for r in J['insns'] if r['file'] in FILES and r['seg'] in AREA]
    build = J['meta']['build']
    asm = {f: set(v) for f, v in J['meta'].get('assembled', {}).items()}
    prof, pmeta = load_profile(a.profile, recs)
    for r in recs:
        p = prof.get((r['seg'], int(r['addr'], 16)), (0.0, 0.0))
        r['prof'], r['execs'] = p
    # a soundness cross-check: an instruction the profile executed that the range analysis
    # never reached means the analysis missed a path
    bad = [r for r in recs if r.get('ranges_run') and r.get('ranges') is None and r['execs']]
    pmeta['executed_but_unreached'] = [f"{r['file']}:{r['line']} {r['disasm']}" for r in bad]
    if bad:
        print(f"WARNING: {len(bad)} instructions executed in the profile were never reached by "
              f"the range analysis (see windows.md)")
    # lines whose measured time is not work the grind can save: the wait loops (the time is the scroll's or the
    # kernels', whatever the poll costs), and the interrupt stub (timing-locked, and not foreground time)
    labs = {r['label']: int(r['addr'], 16) for r in J['insns'] if r.get('label')}
    SPECIAL = [('bank', 'gd_l', 'gd_c', 'WAIT', "the wait for the window to arrive (polls lw_arr, which the interrupt writes): its time is the scroll's, not the poll's; making it faster gains nothing"),
               ('low', 'lw_irq', 'pf_start', 'LOCKED', "the interrupt stub: its cycle count up to JSR PF_FRAME is what the playfield's timing is calibrated for, and it is not foreground time: DO NOT CHANGE")]
    for r in recs:
        a_ = int(r['addr'], 16)
        for seg, l0, l1, kind, why in SPECIAL:
            if r['seg'] == seg and l0 in labs and l1 in labs and labs[l0] <= a_ < labs[l1]:
                r['special'] = (kind, why)
    bykey = {f"{r['seg']}:{r['addr']}": r for r in J['insns']}
    preds = collections.defaultdict(list)
    for r in J['insns']:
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
    wins = []
    for f in [f for f in FILES if f in files]:
        lines = sorted(files[f])
        units = [(ln, files[f][ln]) for ln in lines]
        regions = []
        for u in units:
            rt = u[1][0]['routine']
            if regions and regions[-1][0] == rt:
                regions[-1][1].append(u)
            else:
                regions.append((rt, [u]))
        pending = []

        def flush():
            if pending:
                us = [u for _, rr in pending for u in rr]
                wins.append(dict(file=f, units=us, routine=','.join(dict.fromkeys(n for n, _ in pending))))
                pending.clear()
        for rt, us in regions:
            if len(us) > a.size:
                flush()
                step = a.size - a.overlap
                starts = list(range(0, len(us) - a.size + 1, step))
                if starts[-1] + a.size < len(us):
                    starts.append(len(us) - a.size)
                for s in starts:
                    wins.append(dict(file=f, units=us[s:s + a.size], routine=rt))
            else:
                if sum(len(r_) for _, r_ in pending) + len(us) > a.size:
                    flush()
                pending.append((rt, us))
        flush()
    os.makedirs(os.path.join(G, 'windows'), exist_ok=True)
    for old in os.listdir(os.path.join(G, 'windows')):
        if old.startswith('w_') and old.endswith('.txt'):
            os.remove(os.path.join(G, 'windows', old))
    out = []
    for n, w in enumerate(wins):
        wid = f"w_{n:04d}"
        f = w['file']
        ins = [r for _, rs in w['units'] for r in rs]
        lo, hi = w['units'][0][0], w['units'][-1][0]
        segs = sorted({r['seg'] for r in ins})
        nb = sum(r['len'] for r in ins if not r.get('pseudo'))
        rec = dict(id=wid, file=f, start_line=lo, end_line=hi, routine=w['routine'],
                   seg='/'.join(segs), n_lines=len(w['units']), n_insns=len(ins), bytes=nb,
                   cycles_per_loop=round(sum(r['prof'] for r in ins if not r.get('special')), 1),
                   other_cycles_per_loop=round(sum(r['prof'] for r in ins if r.get('special')), 1),
                   execs_per_loop=round(max(r['execs'] for r in ins), 2))
        out.append(rec)
        write_window(os.path.join(G, 'windows', wid + '.txt'), rec, w, src.get(f, []), files[f],
                     bykey, preds, a.context, J['meta'], pmeta, asm.get(f, set()))
    ranking = sorted(out, key=lambda r: -r['cycles_per_loop'])
    segtot = collections.defaultdict(lambda: dict(insns=0, bytes=0, cycles_per_loop=0.0, windows=0))
    for r in recs:
        k = 'gfx' if r['file'] == 'game/gfx.6502' else r['seg']
        s = segtot[k]
        s['insns'] += 1
        s['bytes'] += 0 if r.get('pseudo') else r['len']
        s['cycles_per_loop'] += r['prof']
    for w in out:
        for s in w['seg'].split('/'):
            segtot['gfx' if w['file'] == 'game/gfx.6502' else s]['windows'] += 1
    totals = dict(insns=len(recs), bytes=sum(s['bytes'] for s in segtot.values()),
                  windows=len(out), areas=segtot, profile=pmeta)
    json.dump(dict(windows=out, ranking=[r['id'] for r in ranking], totals=totals),
              open(os.path.join(G, 'windows.json'), 'w'), indent=1)
    with open(os.path.join(G, 'windows.md'), 'w') as fh:
        fh.write(f"# Grind windows (minimal port, Electron build)\n\n{len(out)} windows of up to {a.size} code lines "
                 f"(overlap {a.overlap}); {len(recs)} instructions, {totals['bytes']} code bytes.\n\n")
        if pmeta.get('loops'):
            fh.write(f"Profile: {pmeta['loops']} game loops, {pmeta.get('fields_per_loop', 0):.3f} fields a loop; unit: 2 MHz "
                     f"cycles per game loop.\n\n")
        if pmeta.get('executed_but_unreached'):
            fh.write("**WARNING: executed in the profile but never reached by the range analysis "
                     "(a missed path: ranges there are not sound):** " +
                     '; '.join(pmeta['executed_but_unreached'][:50]) + "\n\n")
        elif pmeta.get('loops'):
            fh.write("Cross-check: every instruction the profile executed was reached by the range analysis.\n\n")
        fh.write('| area | insns | code bytes | windows | cycles/loop |\n|---|---:|---:|---:|---:|\n')
        for s in ('bank', 'gfx', 'cold', 'low'):
            if s in segtot:
                v = segtot[s]
                nm = {'bank': "bank: game code (game/exile.6502)", 'gfx': 'bank: drawing layer (game/gfx.6502)',
                      'cold': 'cold (main RAM)', 'low': 'low (main RAM, main/low.6502)'}[s]
                fh.write(f"| {nm} | {v['insns']} | {v['bytes']} | {v['windows']} | {v['cycles_per_loop']:.0f} |\n")
        fh.write('\n## Ranking by measured cycles per loop\n\n(`cyc/loop` leaves out lines that are waiting or timing-locked -- the wait '
                 'loop of gfx_sync, the interrupt stub -- which are in `wait/locked`.)\n\n'
                 '| # | window | file:lines | routine | area | insns | bytes | cyc/loop | wait/locked | max exec/loop |\n'
                 '|---:|---|---|---|---|---:|---:|---:|---:|---:|\n')
        for k, r in enumerate(ranking, 1):
            fh.write(f"| {k} | {r['id']} | {r['file']}:{r['start_line']}-{r['end_line']} | "
                     f"{r['routine'][:40]} | {r['seg']} | {r['n_insns']} | {r['bytes']} | "
                     f"{r['cycles_per_loop']:.1f} | {r['other_cycles_per_loop']:.1f} | {r['execs_per_loop']:.2f} |\n")
    print(f"{len(out)} windows -> {G}/windows/, windows.json, windows.md")


def write_window(path, rec, w, text, flines, bykey, preds, ctx, meta, pmeta, asm):
    f = rec['file']
    lo, hi = rec['start_line'], rec['end_line']
    keys = {f"{r['seg']}:{r['addr']}" for _, rs in w['units'] for r in rs}
    o = []
    o.append(f"# {rec['id']}  EDIT {f} lines {lo}-{hi}  routine {rec['routine']}  area {rec['seg']}  "
             f"{rec['n_insns']} insns, {rec['bytes']} bytes")
    o.append(f"# measured: {rec['cycles_per_loop']:.1f} cycles per game loop (2 MHz cycles; "
             f"{pmeta.get('loops', '?')} loops of the recorded game)"
             + (f"; plus {rec['other_cycles_per_loop']:.1f} on WAIT / LOCKED lines (not work: see NOTE)" if rec['other_cycles_per_loop'] else ''))
    for kind, why in dict.fromkeys(r['special'] for _, rs in w['units'] for r in rs if r.get('special')):
        ls = [n for n, rs in w['units'] if any(r.get('special', (None,))[0] == kind and r['special'][1] == why for r in rs)]
        o.append(f"# NOTE {kind} lines {ls[0]}-{ls[-1]}: {why}")
    if not meta.get('ranges_sound', False) and meta.get('ranges'):
        o.append("# WARNING: the range analysis did not finish: ranges are NOT sound")
    o.append("# columns: line (of the file above) + area (b bank 2 MHz, c cold 1 MHz, l low 1 MHz) | nominal 6502 "
             "cycles (+p page cross, +t branch taken) | measured cycles per loop | executions per loop | measured "
             "cycles per execution | live in:/out: (AXYNZCV) | state before: A= X= Y= (≡m: equals byte m) flags "
             "CZNV (0/1/?) [operand]=range, NEVER/ALWAYS = branch feasibility | source")
    o.append("## context")
    for n in range(max(1, lo - ctx), lo):
        if n - 1 < len(text):
            o.append(f"{n:5}                              | {text[n - 1].rstrip()}")
    o.append("## window")
    for n in range(lo, hi + 1):
        t = text[n - 1].rstrip() if n - 1 < len(text) else ''
        rs = flines.get(n)
        if not rs:
            s = t.strip()
            if not s or s.startswith('\\') or s.startswith(';'):
                continue
            m = _CODE.match(t)
            na = '(not assembled)' if (m and m.group(2).upper() in _MN and n not in asm) else ''
            o.append(f"{n:5}   {na:<28} | {'':<60} | {t}")
            continue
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
        ex = max(r['execs'] for r in rs)
        per = f"{pr / ex:5.1f}" if ex > 0 else '    -'
        if any(r.get('special') for r in rs):
            flags += ' ' + next(r['special'][0] for r in rs if r.get('special'))
        o.append(f"{n:5} {AREA[rs[0]['seg']]} {cyc:3}{cx:2} {pr:8.2f} {ex:7.3f} {per} | {ann}{flags} | {t}")
    o.append("## labels in this window: entered from")
    for _, rs in w['units']:
        for r in rs:
            k = f"{r['seg']}:{r['addr']}"
            ps = preds.get(k, [])
            if r.get('label') or ps or r.get('entry'):
                ext = [p for p in ps if f"{p['seg']}:{p['addr']}" not in keys]
                if not ext and not r.get('entry'):
                    continue
                desc = ', '.join(f"{p['mn']} at {os.path.basename(p['file'])}:{p['line']}" for p in ext[:8])
                if len(ext) > 8:
                    desc += f" ... ({len(ext)} sites)"
                ent = ' '.join(r.get('entry', []))
                o.append(f"  .{r.get('label') or '?'} ({os.path.basename(r['file'])}:{r['line']}, "
                         f"{k}){' [' + ent + ']' if ent else ''}: {desc or '-'}")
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
                o.append(f"  {r['disasm']} -> .{tr.get('label') or '?'} "
                         f"{os.path.basename(tr['file'])}:{tr['line']} [{t}]: {tr['ann']}")
            if 'targets' in r and not r['targets']:
                o.append(f"  {r['disasm']} (line {r['line']}): unresolved target (another bank's entry, or patched)")
    with open(path, 'w') as fh:
        fh.write('\n'.join(o) + '\n')


if __name__ == '__main__':
    main()
