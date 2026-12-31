#!/usr/bin/env python3
"""analyse -- static analysis of the minimal port's Electron build (the GAME code) for the grind.

    python3 tools/grind/analyse.py [--root PORT] [--out DIR] [--no-build] [--no-ranges] [--budget N]

1. the provenance build (mkbuild.sh: a private copy of PORT/min built in DIR/port, assembled again with the
   patched BeebAsm; images checked identical) -- DIR defaults to PORT/build/stage/grind;
2. the model (df/model.py: segments low / cold / bank / BOOT, instructions with their source file:line --
   the stream files' lines are game/exile.6502's --, data, labels, equates; min_config.py: the interrupt,
   patched jumps, the calls out to the playfield and sprite banks);
3. the beebgame dataflow analyses (df/analysis.py: CFG, routine summaries, liveness of A X Y N Z C V and of
   memory; df/forward.py: constants; df/ranges.py: value ranges; df/findings.py: mechanical findings);
4. writes DIR/insns.json, DIR/annotated/<file>.txt (line N is source line N), findings.md/json, summary.md.
"""
import os, sys, json, time, argparse, collections, subprocess
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'df'))
import gamecfg
_o = [sys.argv[k + 1] for k, v in enumerate(sys.argv[:-1]) if v == '--out']
_r = [sys.argv[k + 1] for k, v in enumerate(sys.argv[:-1]) if v == '--root']
# (the config reads the handler tables from the source: the root's, which the provenance build copies; with
# --no-build, the copy made before)
os.environ['GRIND_TREE'] = os.path.join(_o[0] if _o else os.path.join(os.path.dirname(os.path.dirname(HERE)), 'build', 'stage', 'grind'), 'port') \
    if '--no-build' in sys.argv else (_r[0] if _r else os.path.dirname(os.path.dirname(HERE)))
gamecfg.load(os.path.join(HERE, 'min_config.py'))
import model, analysis, ranges, findings, dom
from analysis import rf_str, RF
from ranges import collapse, vjoin, vfmt

REPO = os.path.dirname(os.path.dirname(HERE))

# the range analysis's knobs (df/ranges.py; the environment overrides): beebgame's defaults
# (150, 64, 400, 1024) take ~4x as long on Elite for little the grind uses
RANGES_DEFAULTS = dict(RANGES_CLONE_MAX='40', RANGES_PARTS='16', RANGES_VISITS='60',
                       RANGES_PTR_READ_MAX='16')
for _k, _v in RANGES_DEFAULTS.items():
    os.environ.setdefault(_k, _v)


def log(*a):
    print(*a, flush=True)


def run_ranges(P, an, notes, budget=None):
    sc = {P.find(n) for n in gamecfg.C.SCREEN_POINTERS} - {None}
    hints = dict(op=None, O_TYPE=None, screen_ptrs=sc, soa=False)
    mos = gamecfg.C.MOS_LO
    engs = {v for k, v in P.equ.items() if k.startswith(model.EXT_PREFIXES) and model.sideways(v)}
    extw = frozenset(v for v in (P.find(n) for n in getattr(gamecfg.C, 'EXT_WRITES', ())) if v is not None)
    ext = lambda a: (extw if a in engs else frozenset()) if (mos is not None and a >= mos) or a in engs else None

    def make():
        r = ranges.Ranges(P, an, [0], objst=None, iread={}, notes=notes, hints=hints, external=ext)
        if budget:
            r.budget = budget
        return r
    R = ranges.run_phased(make, an, [0], notes, 'ranges')
    R.converged = not R.exhausted
    if R.exhausted:
        notes.append(f"WARNING: the step budget ({R.budget:,}) ran out: the range states are NOT sound")
    return R


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', default=REPO)
    ap.add_argument('--out', default=os.path.join(REPO, 'build', 'stage', 'grind'))
    ap.add_argument('--no-build', action='store_true')
    ap.add_argument('--no-ranges', action='store_true')
    ap.add_argument('--budget', type=int, default=None)
    ap.add_argument('--memlive', default=None, help='labels (a,b,c): write OUT/memlive.txt, the zero-page bytes live at each '
                    '(before the labelled instruction); with GRIND_GATE_EXCEPT=addr,addr (hex) those bytes are taken as not compared by the gate')
    a = ap.parse_args()
    a.build = a.out
    T = {}
    t0 = time.time()
    if not a.no_build:
        subprocess.run(['sh', os.path.join(HERE, 'mkbuild.sh'), a.build, a.root], check=True)
    T['build'] = time.time() - t0
    t = time.time()
    P = model.Program(a.root, a.build)
    an = analysis.Analysis(P)
    T['liveness'] = time.time() - t
    log(f"model+liveness: {len(P.insns)} instructions, {T['liveness']:.1f}s")
    if a.memlive:
        with open(os.path.join(a.out, 'memlive.txt'), 'w') as fh:
            for lab in a.memlive.split(','):
                for v, sg in P.lab_by.get(lab, []):
                    if (sg, v) in P.insns:
                        zp = sorted(x for x in an.names_of(an.live_in[(sg, v)]) if x < 0x100)
                        fh.write(f"{lab}: " + ' '.join(f"{x:02X}" for x in zp) + "\n")
        log(f"-> {a.out}/memlive.txt")
    t = time.time()
    F = findings.find(an)
    T['findings'] = time.time() - t
    R = None
    rnotes = []
    if not a.no_ranges:
        t = time.time()
        R = run_ranges(P, an, rnotes, a.budget)
        T['ranges'] = time.time() - t
        log(f"ranges: {len(R.reached)} reached, {R.steps} steps, {T['ranges']:.1f}s")
    t = time.time()
    write_all(a, P, an, F, R, rnotes, T)
    T['write'] = time.time() - t
    T['total'] = time.time() - t0
    log('timings: ' + ', '.join(f"{k} {v:.1f}s" for k, v in T.items()))


# ---------------------------------------------------------------- per instruction
def range_rows(P, R):
    """insn key -> (joined state, [states]) over every analysis node"""
    by, nodes = {}, collections.defaultdict(list)
    for (proc, k, part), st in R.IN.items():
        nodes[k].append(st)
        if k in by:
            by[k], _ = R.join_into(by[k], st)
        else:
            by[k] = st.clone()
    return by, nodes


def operand_value(R, i, sts):
    v = None
    for st in sts:
        try:
            x = R.read_operand(st, i)
        except Exception:
            x = dom.TOP
        v = vjoin(v, x)
    return v


def rstate(P, R, by, nodes, i):
    """the ranges part of an instruction's record (None: never reached)"""
    st = by.get(i.key)
    if st is None:
        return None
    out = {}
    for r in 'AXY':
        out[r] = vfmt(st.r[r])
    for fl in 'CZNV':
        v = st.f[fl]
        out[fl] = '?' if v is None else str(v)
    eq = {r: P.name(m, i.seg) for r, m in st.mir.items()}
    if eq:
        out['eq'] = eq
    if i.mode not in ('imp', 'acc', 'imm', 'rel') and i.mn not in ('JSR', 'JMP'):
        out['mem'] = vfmt(operand_value(R, i, nodes[i.key]))
    if i.mode == 'rel' and i.mn != 'BRA':
        ok_t = any(R.branch(s, i, True) is not None for s in nodes[i.key])
        ok_f = any(R.branch(s, i, False) is not None for s in nodes[i.key])
        if not ok_t:
            out['branch'] = 'never'
        elif not ok_f:
            out['branch'] = 'always'
    return out


def ann_text(rec):
    """the one-line annotation of an instruction record"""
    p = [f"in:{rec['live_in']} out:{rec['live_out']}"]
    rg = rec.get('ranges')
    if rg is None:
        p.append('UNREACHED' if rec.get('ranges_run') else f"k:{rec['known']}")
    else:
        eq = rg.get('eq', {})
        regs = ' '.join(f"{r}={rg[r]}" + (f"≡{eq[r]}" if r in eq else '') for r in 'AXY')
        fl = ''.join(f"{f}{rg[f]}" for f in 'CZNV')
        s = f"{regs} {fl}"
        if 'mem' in rg:
            s += f" [{rec['opname'] or 'mem'}]={rg['mem']}"
        if 'branch' in rg:
            s += f" {rg['branch'].upper()}"
        p.append(s)
    return ' | '.join(p)


CONSERVATIVE = """
## What is unknown or conservative in this model

Sound but pessimistic (more live, fewer constants) unless it says ASSUMPTION:

- **Routines with an unknown summary** (the list below): the plot's and the background's stack-pointer protocol (TSX /
  STX copy_of_stack_pointer ... restore_stack_pointer's TXS unwinds to it), handle_imp's extra pull, scan_keys (the
  fourteen keyboard columns come back on the stack from low's kb_read), gfx_sync and gf_put (parameters pushed for the
  gateway and dropped by TSX / TXS). A JSR to one is taken to read and clobber every register, flag and byte.
- **The handler dispatch** (dispatch_jmp, hco_typed_jsr) reaches any handler of object_handler_lo/_hi (hco_typed_jsr: from
  entry &14 on); cf_jmp any routine of function_table; tpr_br any of its eight targets. The value a call site sees after
  them is the join over all. Handlers and key functions are address-taken: they return with every register and flag live.
- **Patched operands** (SMC, "Self-modified instructions" below) are unknown values, and a patched address may be any
  byte. **Opcode toggles** (below) are analysed as either instruction. **Patched opcodes not listed as toggles** are
  barriers: everything live before them, the value analysis stops (the particles' L2122 / L215A, never run in this build;
  L161C's BRKs are data).
- **Calls into the playfield and sprite banks** (PF_* in main/low.6502; `JSR TH_PFTARGET` / `JMP TH_SPDRAW`, the thunks at the bank's top, in
  game/gfx.6502): read A X Y, may change every register and flag, read and write no game memory but the gateway's
  cur_bank (written) and lw_gm (read) (ASSUMPTION, from those banks' design: no zero page, no main RAM but the stack and
  the screen). Because they page other banks, bytes at &8000-&BFFF are never treated as dead across such a call or any
  store to ROMSEL (gfx_sync, pf_start, kb_read and so scan_keys): pessimistic, the bank is in fact always the game's
  when game code runs.
- **low's reads with another bank paged** (kb_read's LDA &BF00,Y; kb_o's patched read) are the keyboard's, not the bank's:
  the first is taken as a read of bank bytes &BF00-&BFFF (pessimistic), the second as reading nothing.
- **The game's state block in the bank and keys_pressed** are variables whatever the analysis sees written to them
  (the loader's image has the first state there; the harness or the keyboard writes the keys): never link-time constants.
  Other bank bytes that nothing stores to directly or by an indexed store, and that no pointer can reach, are constants.
- **The gate** reads zero page &00-&DF and the state block (less the excepted bytes) at every entry to process_keys: a
  store to one of them is never dead across the top of the loop.
- **play_sound / play_sound2** (inline data after the JSR, return address games): not interpreted; their callers use the
  contract in min_config.py (A X Y preserved, C set, N Z V and any memory may change). Their own bodies have liveness and
  constants but no value ranges.
- **Stores through pointers** the range analysis could not bound (list below): ASSUMPTION that they do not hit a byte
  whose range is tracked. Liveness makes no such assumption (an indirect store may write anything).
- **Annotations show registers and flags only.** Memory liveness is computed (dead stores in findings.md use it) but
  not printed: a store to memory is never shown as dead in a window.
- **Cycles** in insns.json are the NMOS 6502's nominal counts; what an instruction really costs on the Electron (1 MHz
  main RAM, zero page and stack included) is in the profile, per line.
- Not modelled: decimal mode (assumed clear: the game has no SED), NMI (none), the loader (main/loader.6502 is analysed
  as code but is gone when the game runs), the insides of the two other banks.
"""


def write_all(a, P, an, F, R, rnotes, T):
    out = a.out
    os.makedirs(os.path.join(out, 'annotated'), exist_ok=True)
    by, nodes = (range_rows(P, R) if R is not None else ({}, {}))
    recs = []
    # the bodies of the config's opaque helpers (play_sound: its return address games are not interpreted; its
    # callers take its contract instead): everything reachable from their entries
    opaque = set()
    st = [k for k, labs in P.code_label.items() if any(s_['name'] in gamecfg.C.HELPER_OPAQUE for s_ in labs)]
    while st:
        k = st.pop()
        if k in opaque:
            continue
        opaque.add(k)
        st.extend(t.key for (t, e) in an.succ.get(k, []))
        st.extend(t.key for t in an.call.get(k) or [])
    for i in P.order:
        c, cx = model.cycles(i.mn, i.mode)
        rec = dict(seg=i.seg, addr=f"{i.addr:04X}", file=i.outer['file'], line=i.outer['line'],
                   text=P.text(i).strip(), disasm=P.disasm(i), bytes=i.bytes.hex().upper(),
                   len=i.len, mn=i.mn, mode=i.mode, opname=i.opname,
                   cycles=c, cycles_extra=cx, routine=P.routine_of(i), label=P.label_of(i),
                   live_in=rf_str(an.live_in[i.key] & RF), live_out=rf_str(an.live_out[i.key] & RF),
                   known=findings.known_str(P, an.fin.get(i.key)))
        if i.inner != i.outer:
            rec['mfile'] = i.inner['file']; rec['mline'] = i.inner['line']
            rec['mtext'] = P.text(i, inner=True).strip()
        if getattr(i, 'skip', False):
            rec['pseudo'] = True        # an EQUB &2C BIT-skip or a hidden RTS
        if i.opvolatile:
            rec['smc'] = 'operand'
        if i.volatile:
            rec['smc'] = 'opcode'
        if getattr(i, 'variant', False):
            rec['variant'] = True      # an opcode toggled between two instructions of one shape
        if i.key in an.entries:
            rec['entry'] = an.entries[i.key]
        # transfer targets ("seg:ADDR"): JSR callees, JMP / taken-branch destinations
        tg = []
        if i.mn == 'JSR':
            tg = [t_.key for t_ in an.call.get(i.key) or []]
        elif i.mn == 'JMP' or i.mode == 'rel':
            tg = [t_.key for (t_, e) in an.succ.get(i.key, []) if e is None or e[2]]
        if tg:
            rec['targets'] = [f"{s}:{a_:04X}" for s, a_ in tg]
        elif i.mn in ('JSR', 'JMP') or i.mode == 'rel':
            rec['targets'] = []      # unresolved (indirect, MOS, patched)
        if R is not None:
            rec['ranges_run'] = True
            rec['ranges'] = rstate(P, R, by, nodes, i)
            if rec['ranges'] is None and i.key in opaque:
                rec['ranges_run'] = False      # an opaque helper's body (play_sound): not interpreted, not "unreached"
                rec['opaque'] = True
        rec['ann'] = ann_text(rec)
        recs.append(rec)
    opaque_keys = {k for k in opaque if R is not None and k not in R.reached}
    meta = dict(root=a.root, build=a.build, n=len(recs), notes=an.notes + rnotes,
                timings=T, ranges=R is not None,
                ranges_sound=bool(R is not None and getattr(R, 'converged', False)),
                head=_git_head(a.root))
    # every source line that assembled to anything (code, data, SKIP): windows.py marks the others
    asm = collections.defaultdict(set)
    for (k, pc, n, f, l, sf, sl, ep) in P.grecs:
        asm[f].add(l); asm[sf].add(sl)
    meta['assembled'] = {f: sorted(v) for f, v in asm.items()}
    with open(os.path.join(out, 'insns.json'), 'w') as fh:
        json.dump(dict(meta=meta, insns=recs), fh)
    # annotated sources
    byline = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in recs:
        byline[r['file']][r['line']].append(r)
    W = 64
    for fid, lines in byline.items():
        text = P.src.lines.get(fid)
        if text is None:
            continue
        o = []
        if text and text[-1] == '':
            text = text[:-1]          # (the file's final newline)
        for n, t in enumerate(text, 1):
            t = t.rstrip('\r')
            rs = lines.get(n)
            if not rs:
                o.append(' ' * W + ' | ' + t if t.strip() else '')
                continue
            if len(rs) == 1:
                ann = rs[0]['ann']
            elif len(rs) <= 4:
                ann = ' ‖ '.join(f"[{r['disasm']}] {r['ann']}" for r in rs)
            else:
                # a FOR loop / macro expanding to many instructions: the first and a count
                ann = f"[x{len(rs)}: {rs[0]['disasm']} ...] {rs[0]['ann']}"
            o.append(f"{ann:<{W}} | {t}")
        with open(os.path.join(out, 'annotated', os.path.basename(fid) + '.txt'), 'w') as fh:
            fh.write('\n'.join(o) + '\n')
    # findings
    F.sort(key=lambda f: (-f['bytes'], f['file'], f['line']))
    with open(os.path.join(out, 'findings.json'), 'w') as fh:
        json.dump(F, fh, indent=1)
    with open(os.path.join(out, 'findings.md'), 'w') as fh:
        fh.write('# Dataflow findings (tools/grind, beebgame dataflow.py rules)\n\n'
                 'Each holds on every modelled path (see README: model/assumptions); '
                 'each is a candidate to check and gate.\n\n')
        for f in F:
            fh.write(f"- **{f['cat']}** {f['file']}:{f['line']} `{f['insn']}` (-{f['bytes']} B, "
                     f"-{f['cycles']} cyc) in {f['routine']}: {f['detail']}  \n  evidence: {f['evidence']}\n")
    # summary
    with open(os.path.join(out, 'summary.md'), 'w') as fh:
        fh.write(f"# Grind analysis summary\n\nroot {a.root} ({meta['head']}), build {a.build}\n\n")
        segc = collections.Counter(r['seg'] for r in recs)
        segb = collections.Counter()
        for r in recs:
            segb[r['seg']] += r['len']
        fh.write('| segment | instructions | code bytes |\n|---|---:|---:|\n')
        for s in ('low', 'cold', 'bank', 'BOOT'):
            if segc[s]:
                fh.write(f"| {s} | {segc[s]} | {segb[s]} |\n")
        fh.write('\n## Model notes\n\n' + ''.join(f'- {n}\n' for n in an.notes + rnotes))
        nm = lambda a_: P.name(a_, 'low')
        if getattr(an, 'isr_rw_names', None):
            fh.write(f"\n## The interrupt (main/low.6502 lw_irq), exactly\n\nIt may run between any two instructions. "
                     f"It reads {', '.join(nm(a_) for a_ in an.isr_rw_names[0])} and writes {', '.join(nm(a_) for a_ in an.isr_rw_names[1])} "
                     f"(and I/O: reads &FE00, writes ROMSEL &FE05); A X Y and the flags come back as they were. Its call, PF_FRAME "
                     f"(the playfield bank, which calls the sprite bank's field itself), touches no game memory, no zero page and no "
                     f"main RAM but the stack (below the foreground's stack pointer) and the screen (&3000-&7FFF). So: the bytes read "
                     f"are live everywhere, the bytes written are never constants, and nothing else of the game's is affected by it.\n")
        fh.write(CONSERVATIVE)
        mosn = [P.insns[k] for k in sorted(an.mos | an.mosjmp, key=lambda k: P.insns[k].idx)]
        fh.write("\n## Calls out of the analysed program\n\n" + ''.join(
            f"- {P.where(i)} `{P.disasm(i)}` ({i.seg}): " + ("another bank's entry or the gateway (reads A X Y; may change A X Y and every flag; no game memory but cur_bank)" if i.tseg == 'ENG' else "the OS (the loader only)") + "\n" for i in mosn))
        fh.write(f"\n## Opcode toggles (analysed as either instruction of the pair)\n\n" + ''.join(f"- {P.where(P.insns[k])} `{P.disasm(P.insns[k])}`\n" for k in an.variants))
        fh.write('\n## Unresolved exits (everything live there; the range analysis stops)\n\n')
        for k in sorted(an.unk, key=lambda k: P.insns[k].idx):
            i = P.insns[k]
            fh.write(f"- {P.where(i)} `{P.disasm(i)}` ({P.routine_of(i)})\n")
        fh.write('\n## Routines whose summary is unknown (callers assume they read and clobber everything)\n\n')
        for k, w in sorted(an.sum_why.items(), key=lambda kv: P.insns[kv[0]].idx):
            if w:
                fh.write(f"- {P.label_of(P.insns[k]) or P.where(P.insns[k])} ({k[0]}): {w}\n")
        fh.write('\n## Self-modified instructions (operand unknown)\n\n')
        for i in P.order:
            if i.opvolatile or i.volatile:
                fh.write(f"- {P.where(i)} `{P.disasm(i)}`{' (opcode)' if i.volatile else ''}\n")
        if R is not None:
            fh.write('\n## Stores through pointers the range analysis could not bound '
                     '(assumed not to hit a tracked byte)\n\n')
            for k, c in sorted(R.ptr_unknown.items(), key=lambda x: P.insns[x[0]].idx):
                i = P.insns[k]
                fh.write(f"- {P.where(i)} `{P.disasm(i)}` ({P.routine_of(i)})\n")
            ur = [i for i in P.order if i.key not in R.reached and i.key not in opaque_keys]
            fh.write(f"\n## Opaque helpers\n\n{len(opaque_keys)} instructions are the bodies of {', '.join(gamecfg.C.HELPER_OPAQUE)} "
                     f"and what only they reach: liveness and constants are computed there, value ranges are not (their callers "
                     f"use the contract in min_config.py: A X Y preserved, N Z C V and any memory clobbered).\n")
            fh.write(f"\n## Range coverage\n\n{len(P.order) - len(ur)} of {len(P.order)} "
                     f"instructions reached.  Unreached (first 400):\n\n")
            for i in ur[:400]:
                fh.write(f"- {P.where(i)} `{P.disasm(i)}` ({P.routine_of(i)})\n")
    log(f"-> {out}/insns.json, annotated/, findings.md, summary.md")


def _git_head(root):
    try:
        h = subprocess.run(['git', '-C', root, 'rev-parse', '--short', 'HEAD'], capture_output=True,
                           text=True).stdout.strip()
        d = subprocess.run(['git', '-C', root, 'status', '--porcelain', 'min'], capture_output=True,
                           text=True).stdout.strip()
        return h + (' +uncommitted src changes' if d else '')
    except Exception:
        return '?'


if __name__ == '__main__':
    main()
