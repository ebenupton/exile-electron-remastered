#!/usr/bin/env python3
"""tan.py: the worst-ten bench's reading of an instruction trace (elkx-w10's `itr`, with the marks w10cmds.py asks for).
As a module: X = Trace(TREE, DUMP, TRACEFILE); X.split() -> the loop's cycles by class; X.fields() -> a row a field.
As a program: tan.py TREE DUMP TRACE OUTDIR ID "SCENE"  writes OUTDIR/{symbols.txt, trace-annot.txt, summary-by-routine.txt, split.json, README.md}.

Classes (every instruction of the loop is in exactly one):
  fg.game   foreground (interrupt depth 0), code in the game bank
  fg.main   foreground, code in main memory (the game's cold pass and cold glue: 1 MHz)
  fg.spr    foreground, the spr bank (plot logic, map lookup, vw_make's long way)
  fg.hot    foreground, the hot bank (records built, the loop's start) but for the wait's spin
  fg.other  foreground, the tile bank, the OS
  fg.wait   foreground, the hot bank's wait for the tail's drawing: the spin `sd_w: LDA D_c,X / BNE sd_w` (PC in sd_w .. sw_x - 1)
  tail.draw interrupt, from the fetch of sp_exec at that depth to that interrupt's RTI: the executor, the line loops, the sheet
  tail.tick ... the part of it in the sound driver (snd*.6502, sndg.6502, sndk.6502)
  pf.tail   interrupt, under the stub's JSR PF_TAIL (the playfield's own tail: a step's edge work)
  unit.job / unit.part / unit.snd / unit.kbd   interrupt, the frame's fixed-time units by what ran: a line-loop job (hot bank kb_job ..
            kb_slot), the particles' unit (spr bank pa.6502 and its thunk), a sound tick's item (sndk.6502), the keyboard's read
  slot.pad  interrupt, the slots' own code and burn in the hot bank (kb_slot .. kp_tend): dispatch, pads, idle units' time
  frame     interrupt, everything else: the OS's entry, the stub, the tile bank's frame (elkgame's engine, the playfield's slot, the water)
  irq.entry the 7 bus cycles of each interrupt's entry"""
import sys, os, re, json, bisect, collections
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import symtab
FIELD = 40000   # a field: 312.5 lines of 128 2 MHz cycles (312 and 313 lines in turn)
ORDER = ['fg.game', 'fg.main', 'fg.spr', 'fg.hot', 'fg.other', 'fg.wait', 'tail.draw', 'tail.tick', 'pf.tail', 'unit.job', 'unit.part', 'unit.snd', 'unit.kbd', 'slot.pad', 'frame', 'irq.entry']
GROUPS = [('logic', ['fg.game', 'fg.main', 'fg.spr', 'fg.hot', 'fg.other']), ('wait', ['fg.wait']), ('tail', ['tail.draw', 'tail.tick']),
          ('frame+slots', ['pf.tail', 'unit.job', 'unit.part', 'unit.snd', 'unit.kbd', 'slot.pad', 'frame', 'irq.entry'])]
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
def typenames():
    T = {}
    try:
        on = False
        for ln in open(ROOT + '/game/orig.6502'):
            if 'stack objects:' in ln: on = True; continue
            if on:
                m = re.match(r'^;;\s+(?:\d+:)?&([0-9a-f]{2})\s+&\w\w\s+&\w\w\s+&?\w{4}\s+(\(null function\)|\S+)\s+(.*)$', ln)
                if m: T[int(m.group(1), 16)] = m.group(3).strip()
                elif ln.startswith(';; #'): break
    except Exception: pass
    return T
class Trace:
    def __init__(self, tree, dump, trace):
        self.tree = tree; self.tab = symtab.load(tree, dump); self.dump = open(dump, 'rb').read()
        self.G = sy(tree + '/build/min/e/symbols.txt'); self.S = sy(tree + '/build/sp/symbols.txt')
        self.BK = {k: int(v, 16) for k, v in re.findall(r'^(\w+) = &([0-9A-Fa-f]+)', open(tree + '/build/min/e/banks.6502').read(), re.M)}
        cyc, pc, bank, dep, c, b, s, S, op, txt = [], [], [], [], [], [], [], [], [], []
        self.marks = []; self.fieldmarks = []; self.irqs = []
        for ln in open(trace):
            if ln[0] == '#':
                f = ln.split()
                if f[1] == 'm': self.marks.append((f[2], int(f[3]), [bytes.fromhex(x) for x in f[4:]], len(cyc)))
                elif f[1] == 'field': self.fieldmarks.append((int(f[2]), int(f[5]), len(cyc)))
                continue
            f = ln.split(); i = len(f) - 1; kv = {}
            while '=' in f[i]: k, v = f[i].split('='); kv[k] = v; i -= 1
            p = int(f[1], 16); bk = int(kv['B'], 16); irq = f[2] == 'IRQ'
            if irq: self.irqs.append((len(cyc), int(kv['v']), int(kv['h'])))
            cyc.append(int(f[0])); pc.append(p); bank.append('I' if irq else symtab.bankof(p, bk)); dep.append(int(kv['I'])); c.append(int(kv['c'])); b.append(int(kv.get('b', 0))); s.append(int(kv['s']))
            S.append(int(kv['S'], 16) if 'S' in kv else 0); op.append(0 if irq else int(f[2], 16)); txt.append(ln.rstrip('\n'))
        self.cyc, self.pc, self.bank, self.dep, self.c, self.b, self.s, self.stk, self.op, self.txt = cyc, pc, bank, dep, c, b, s, S, op, txt
        self.n = len(cyc); self.t0 = cyc[0]; self.t1 = cyc[-1] + c[-1]
        self._classify(); self._routines()
    def fileof(self, bank, pc):
        x = self.tab.find(bank, pc); return os.path.basename(x[2]) if x else ''
    def _classify(self):
        S, G = self.S, self.G; cls = [None] * self.n
        sdw, swx = S.get('sd_w', -1), S.get('sw_x', -1); kbj, kbs, kpe = S.get('kb_job', -1), S.get('kb_slot', -1), S.get('kp_tend', -1)
        spx = S['sp_exec']; pft = self.BK.get('PF_TAIL', -1); kbd = (G.get('lw_kbd', -1), G.get('lw_kbd', -1) + 0x60)
        fcache = {}
        def fo(b, p):
            k = (b, p)
            if k not in fcache: fcache[k] = self.fileof(b, p)
            return fcache[k]
        SND = ('snd.6502', 'sndc.6502', 'sndl.6502', 'sndz.6502', 'sndg.6502', 'sndk.6502')
        ph = {}; pfS = {}   # per depth: 'frame' / 'tail'; the S at PF_TAIL's entry
        pd = 0
        for i in range(self.n):
            d, p, b = self.dep[i], self.pc[i], self.bank[i]
            if d > pd:
                for q in range(pd + 1, d + 1): ph[q] = 'frame'; pfS.pop(q, None)
            pd = d
            if b == 'I': cls[i] = 'irq.entry'; continue
            if d == 0:
                if b == '5' and sdw <= p < swx: cls[i] = 'fg.wait'
                else: cls[i] = {'4': 'fg.game', 'M': 'fg.main', '7': 'fg.spr', '5': 'fg.hot'}.get(b, 'fg.other')
                continue
            if b == '5' and p == spx: ph[d] = 'tail'
            if b == '6' and p == pft and ph[d] == 'frame': pfS[d] = self.stk[i]
            if d in pfS and self.stk[i] >= pfS[d] + 2: del pfS[d]
            if ph[d] == 'tail':
                cls[i] = 'tail.tick' if fo(b, p) in SND else 'tail.draw'
            elif d in pfS: cls[i] = 'pf.tail'
            else:
                f = fo(b, p)
                if b == '5' and kbj <= p < kbs: cls[i] = 'unit.job'
                elif b == '5' and kbs <= p < kpe: cls[i] = 'slot.pad'
                elif b == '7' and f in ('pa.6502', 'path.6502', 'papads.6502'): cls[i] = 'unit.part'
                elif f == 'sndk.6502': cls[i] = 'unit.snd'
                elif b == 'M' and kbd[0] <= p < kbd[1] and kbd[0] >= 0: cls[i] = 'unit.kbd'
                else: cls[i] = 'frame'
        self.cls = cls
    def _routines(self):
        tg = collections.defaultdict(set); tg[self.bank[0]].add(self.pc[0])
        for i in range(self.n - 1):
            o = self.op[i]; nb, npc = self.bank[i + 1], self.pc[i + 1]
            if nb == 'I':
                if i + 2 < self.n: tg[self.bank[i + 2]].add(self.pc[i + 2])
                continue
            if self.bank[i] == 'I': continue
            if o == 0x20: tg[nb].add(npc)
            elif o in (0x4C, 0x6C) and (nb != self.bank[i] or o == 0x6C or abs(npc - self.pc[i]) > 256): tg[nb].add(npc)   # (a far jump in the same bank: another routine's code, as a rule)
        self.rt = {b: sorted(v) for b, v in tg.items()}
        self._rn = {}
    def routine(self, bank, pc):
        l = self.rt.get(bank)
        if not l: return f'{bank}:{pc:04X}'
        i = bisect.bisect_right(l, pc) - 1
        if i < 0: x = self.tab.find(bank, pc); return x[0] if x else f'{bank}:{pc:04X}'
        a = l[i]; k = (bank, a)
        if k not in self._rn:
            x = self.tab.find(bank, a); self._rn[k] = (x[0] if x[1] == 0 else f'{x[0]}+{x[1]}') if x else f'{a:04X}'
        return self._rn[k]
    def label(self, bank, pc):
        x = self.tab.find(bank, pc)
        if not x: return f'{bank}:{pc:04X}', ''
        return (x[0] if x[1] == 0 else f'{x[0]}+{x[1]}'), x[2]
    # ---- figures
    def split(self, a=0, z=None):
        z = self.n if z is None else z; d = collections.Counter()
        for i in range(a, z): d[self.cls[i]] += self.c[i]
        return d
    def nfields(self): return len(self.fieldmarks) - (1 if self.fieldmarks and self.fieldmarks[0][2] == 0 else 0)
    def summary(self):
        d = self.split(); g = {n: sum(d[k] for k in ks) for n, ks in GROUPS}
        return dict(cycles=self.t1 - self.t0, fields_crossed=self.nfields(), irqs=len(self.irqs), fields_exact=round((self.t1 - self.t0) / FIELD, 2), groups=g, classes={k: d[k] for k in ORDER if d[k]},
                    logic_stretch=sum(self.c[i] - self.b[i] for i in range(self.n) if self.cls[i].startswith('fg.') and self.cls[i] != 'fg.wait'))
    def markers(self):
        """unit and event marker PCs: name -> (bank, pc)"""
        M = {}
        for n, tag in (('kj_go', 'line job'), ('kp_step', 'particle step'), ('kt_make', 'particle made'), ('kt_o2', 'request opened'), ('ku_new', 'pass begun'), ('kt_none', 'nothing due'), ('sk_item', 'sound item'), ('kp_kbc', 'keyboard read')):
            x = self.tab.addr(n)
            if x: M[(str(x[0]), x[1])] = tag
        return M
    def fields(self):
        """rows: (start index, end index, v, h, split, ops, units, window)"""
        cuts = [0] + [i for i, v, h in self.irqs if i > 0] + [self.n]; cuts = sorted(set(cuts)); MK = self.markers(); rows = []
        irqat = {i: (v, h) for i, v, h in self.irqs}
        for a, z in zip(cuts[:-1], cuts[1:]):
            u = collections.Counter()
            for i in range(a, z):
                t = MK.get((self.bank[i], self.pc[i]))
                if t and self.dep[i] > 0: u[t] += 1
            rows.append(dict(a=a, z=z, irq=irqat.get(a), split=self.split(a, z), units=u, cycles=sum(self.c[a:z]), depth=max(self.dep[a:z])))
        return rows
    def ops(self):
        """the tail's ops from the marks xs (xe_slot) and xe (xr_7): slot, records, cycles, whether a display end came between"""
        out = []; cur = None
        for tag, cy, it, idx in self.marks:
            if tag == 'xs':
                k, e, xb = it[0][0], it[1][0], it[2][0]; Rn, Rf, Rhc, Rh = it[3], it[4], it[5], it[6]
                def rec(q): return None if Rn[q] == 0 else (Rn[q], Rhc[q], 'hot' if Rf[q] & 0x80 else 'sheet')
                cur = dict(slot=k, start=cy, i0=idx, off=rec(e), on=rec(e ^ 1), xb=xb, done=False)
                out.append(cur)
            elif tag == 'xe' and cur is not None and not cur['done']:
                cur['end'] = cy; cur['i1'] = idx; cur['done'] = True
                d0 = self.dep[cur['i0']] if cur['i0'] < self.n else 1
                cur['cycles'] = sum(self.c[i] for i in range(cur['i0'], min(idx, self.n)) if self.dep[i] == d0)
                cur['torn'] = any(cur['i0'] < i <= idx for i, v, h in self.irqs)
        for o in out:
            if not o['done']:
                d0 = self.dep[o['i0']] if o['i0'] < self.n else 1
                o['cycles'] = sum(self.c[i] for i in range(o['i0'], self.n) if self.dep[i] == d0); o['torn'] = any(o['i0'] < i for i, v, h in self.irqs); o['i1'] = self.n
        return out
# ---- the scene, from the dump at the loop's start
def scene(X):
    G, S = X.G, X.S; d = X.dump; ram = d[:0x8000]; rom = lambda b, a, n=1: d[0x8000 + 0x4000 * (b - 4) + (a - 0x8000):0x8000 + 0x4000 * (b - 4) + (a - 0x8000) + n]
    TN = typenames(); L = []
    g = lambda n, k: rom(4, G['object_stack_' + n] + k)[0]
    Rn, Db = rom(5, S['R_n'], 32), rom(5, S['D_b'], 16); Rhc, Rf = rom(5, S['R_hc'], 32), rom(5, S['R_f'], 32)
    px = X.BK['PF_X']; pv = rom(6, px, 4); wx, wy = pv[0] | pv[1] << 8, pv[2] | pv[3] << 8
    tg = ram[G['lw_tg']:G['lw_tg'] + 4]; tx, ty = tg[0] | tg[1] << 8, tg[2] | tg[3] << 8
    objs = []
    for k in range(16):
        y = g('y', k)
        if y == 0 and k: continue
        t = g('type', k); e = 2 * k + Db[k]; onscr = Rn[e] != 0
        objs.append(dict(slot=k, type=t, name=TN.get(t, '?'), x=g('x', k) + g('x_low', k) / 256, y=y + g('y_low', k) / 256, sprite=g('sprite', k), flags=g('flags', k), drawn=(Rn[e], Rhc[e], 'hot' if Rf[e] & 0x80 else 'sheet') if onscr else None))
    kb = X.tab.addr('kp_n'); kpn = rom(int(kb[0]), kb[1])[0] if kb and kb[0] != 'M' else 255
    wl = ram[0x2f08:0x2f10]
    return dict(objs=objs, window=(wx, wy), target=(tx, ty), particles=(kpn + 1) & 255, water=wl.hex(), quake=ram[0x2f12], flash=ram[0x2f11], types=TN)
def fmt_split(d):
    return ", ".join(f"{k} {d[k]:,}" for k in ORDER if d.get(k))
def main():
    tree, dump, trace, out, ident = sys.argv[1:6]; scn = sys.argv[6] if len(sys.argv) > 6 else ''
    X = Trace(tree, dump, trace); os.makedirs(out, exist_ok=True); tab = X.tab
    # symbols
    with open(out + '/symbols.txt', 'w') as o:
        o.write("# BANK ADDR LABEL SOURCE\n# bank M = main memory &0000-&7FFF (1 MHz); 4 = game bank; 5 = hot bank; 6 = tile bank; 7 = spr bank (B= in the trace);\n# PC &C000-&FFFF is the OS ROM (no labels).  Labels ek.* are elkgame's engine (tile bank &8000-&8CAC).\n")
        for b, a, n, f in tab.rows: o.write(f"{b} {a:04X} {n} {f}\n")
    # annotated trace
    with open(out + '/trace-annot.txt', 'w') as o:
        mk = collections.defaultdict(list)
        for tag, cy, it, idx in X.marks: mk[idx].append(f"# m {tag} {cy} " + " ".join(x.hex() for x in it))
        fm = {idx: (f, cy) for f, cy, idx in X.fieldmarks}
        for i in range(X.n):
            if i in fm: o.write(f"# field {fm[i][0]} at cycle {fm[i][1]}\n")
            for m in mk.get(i, ()): o.write(m + "\n")
            if X.bank[i] == 'I': o.write(f"{X.txt[i]:<86} ; ---- interrupt entry ({X.cls[i]})\n"); continue
            lb, f = X.label(X.bank[i], X.pc[i])
            o.write(f"{X.txt[i]:<86} ; {X.bank[i]}:{lb:<28} {X.cls[i]:<10} {f}\n")
    # summary by routine
    R = collections.defaultdict(lambda: [0, 0, 0, 0]); Lb = collections.defaultdict(lambda: [0, 0, 0, 0])
    for i in range(X.n):
        if X.bank[i] == 'I': k = (X.cls[i], 'I', '(interrupt entry)')
        else: k = (X.cls[i], X.bank[i], X.routine(X.bank[i], X.pc[i]))
        r = R[k]; r[0] += X.c[i]; r[1] += 1; r[2] += X.s[i]; r[3] += X.c[i] - X.b[i]
        if X.bank[i] != 'I':
            x = tab.find(X.bank[i], X.pc[i]); k2 = (X.cls[i], X.bank[i], x[0] if x else '?'); r = Lb[k2]; r[0] += X.c[i]; r[1] += 1; r[2] += X.s[i]; r[3] += X.c[i] - X.b[i]
    tot = X.t1 - X.t0; sp = X.split()
    with open(out + '/summary-by-routine.txt', 'w') as o:
        o.write(f"{ident}: cycles and instructions by routine and context; the loop is {tot:,} 2 MHz cycles ({tot / FIELD:.2f} fields)\n")
        o.write("columns: class | bank | routine | cycles | % of the loop | instructions | 1 MHz bus cycles (main-memory and &FCxx-&FExx accesses) | cycles the 1 MHz clock cost (c - b)\n")
        o.write("bank M: the code itself is in main memory (every fetch at 1 MHz); for bank code the 1 MHz columns are its main-memory data accesses (zero page, stack, screen, shared bytes).\n")
        o.write("routine: the nearest entry at or below the PC among the addresses this trace enters by JSR, by a JMP from another bank, an indirect JMP, a JMP of more than 256 bytes, or from an interrupt.\n\n")
        o.write("== by class\n")
        for k in ORDER:
            if sp[k]:
                idx = [i for i in range(X.n) if X.cls[i] == k]
                o.write(f"{k:<10} {sp[k]:>9,} {100 * sp[k] / tot:6.2f}%  {len(idx):>7,} instr  1MHz bus {sum(X.s[i] for i in idx):>7,}  stretch {sum(X.c[i] - X.b[i] for i in idx):>7,}\n")
        for title, D in (("== by routine (class, bank, routine), heaviest first", R), ("== by label (class, bank, nearest label), heaviest first, 0.05% of the loop or more", Lb)):
            o.write(f"\n{title}\n")
            for k, r in sorted(D.items(), key=lambda kv: -kv[1][0]):
                if D is Lb and r[0] < 0.0005 * tot: continue
                o.write(f"{k[0]:<10} {k[1]} {k[2]:<44} {r[0]:>9,} {100 * r[0] / tot:6.2f}% {r[1]:>7,} {r[2]:>7,} {r[3]:>7,}\n")
    # split.json, README
    sm = X.summary(); sc = scene(X); ops = X.ops(); rows = X.fields()
    json.dump(dict(id=ident, scene=scn, **sm), open(out + '/split.json', 'w'), indent=1)
    TNm = sc['types']
    with open(out + '/README.md', 'w') as o:
        o.write(f"# {ident}: {scn}\n\n")
        o.write(f"One game loop of the final build (tree-fin7), real time, from the fetch of `main_loop` to the next: **{tot:,} cycles = {tot / FIELD:.2f} fields** ({sm['fields_crossed']} field boundaries crossed, {sm['irqs']} display-end interrupts taken).\n\n")
        o.write("## Scene (the state at the loop's start)\n\n")
        man = sc['objs'][0]
        o.write(f"- The man: square ({man['x']:.2f}, {man['y']:.2f}), sprite &{man['sprite']:02X}.\n")
        o.write(f"- Window (byte column, line): {sc['window'][0]}, {sc['window'][1]}; target {sc['target'][0]}, {sc['target'][1]}"
                + (" (at its target)" if sc['window'] == sc['target'] else f" (seeking: {sc['target'][0] - sc['window'][0]:+d} columns, {sc['target'][1] - sc['window'][1]:+d} lines)") + ".\n")
        o.write(f"- Particles alive: {sc['particles']}. Water levels (WL_*, &2F08): {sc['water']}. Earthquake flag &2F12 = &{sc['quake']:02X}, flash &2F11 = &{sc['flash']:02X}.\n")
        o.write("- Objects by slot (type, square x, y; what the screen holds of it: byte columns x lines, hot or sheet image):\n\n| slot | type | object | x | y | sprite | on screen |\n|---|---|---|---|---|---|---|\n")
        for ob in sc['objs']:
            dr = f"{ob['drawn'][0]} x {ob['drawn'][1]} {ob['drawn'][2]}" if ob['drawn'] else "-"
            o.write(f"| {ob['slot']} | &{ob['type']:02X} | {ob['name']} | {ob['x']:.2f} | {ob['y']:.2f} | &{ob['sprite']:02X} | {dr} |\n")
        o.write("\n## The cycle split\n\n| class | cycles | % |\n|---|---|---|\n")
        for n, ks in GROUPS:
            o.write(f"| **{n}** | **{sm['groups'][n]:,}** | **{100 * sm['groups'][n] / tot:.1f}** |\n")
            for k in ks:
                if sp[k]: o.write(f"| {k} | {sp[k]:,} | {100 * sp[k] / tot:.1f} |\n")
        o.write(f"\nOf the foreground logic's cycles {sm['logic_stretch']:,} are what the 1 MHz clock cost (cycles less bus cycles: main-memory code and data).\n")
        o.write("\n## Field by field\n\nA row runs from one display-end interrupt's entry to the next (the first row: from the loop's start). v/h: the raster place of the entry.\n\n")
        o.write("| row | from cycle | cycles | logic | wait | frame+slots | pf tail | tail tick | tail draw | units (interrupt context) | tail's ops begun |\n|---|---|---|---|---|---|---|---|---|---|---|\n")
        tname = {ob['slot']: ob['name'] for ob in sc['objs']}
        for r, row in enumerate(rows):
            d = row['split']; lg = sum(d[k] for k in GROUPS[0][1]); fr = sum(d[k] for k in GROUPS[3][1]) - d['pf.tail']
            un = ", ".join(f"{v} {k}" for k, v in sorted(row['units'].items())) or "-"
            def rs(q): return "-" if q is None else f"{q[0]}x{q[1]} {q[2]}"
            oo = "; ".join(f"slot {p['slot']} ({tname.get(p['slot'], '?')}): off {rs(p['off'])}, on {rs(p['on'])}, {p['cycles']:,} cycles" + (" (a display end came during it)" if p.get('torn') else "") for p in ops if row['a'] <= p['i0'] < row['z']) or "-"
            o.write(f"| {r} | {X.cyc[row['a']] - X.t0:,}{'' if row['irq'] is None else ' (v=%d h=%d)' % row['irq']}{' nested' if row['irq'] is not None and X.dep[row['a']] > 1 else ''} | {row['cycles']:,} | {lg:,} | {d['fg.wait']:,} | {fr:,} | {d['pf.tail']:,} | {d['tail.tick']:,} | {d['tail.draw']:,} | {un} | {oo} |\n")
        pubs = [it[0][0] for tag, cy, it, idx in X.marks if tag == 'pub']
        wm = [(cy, it[0]) for tag, cy, it, idx in X.marks if tag == 'win']
        o.write(f"\nPublishes in the loop (`dw_mark`, slots in order): {', '.join(map(str, pubs)) or 'none'}.\n")
        if wm:
            ws = []
            for cy, v in wm:
                p = (v[0] | v[1] << 8, v[2] | v[3] << 8)
                if not ws or ws[-1] != p: ws.append(p)
            o.write(f"\nThe window at each display end (byte column, line; changes only): {' -> '.join('%d,%d' % p for p in ws)}.\n")
        o.write("\n## Files\n\n- `trace.txt`: one line an instruction: `CYCLE PC BYTES A= X= Y= S= P= B= I= c= b= s=` (CYCLE: 2 MHz cycles since power-on at the fetch; registers before the instruction; B: the bank paged (the last write to &FE05); I: interrupt nest depth; c: cycles taken, 1 MHz stretches included; b: bus cycles; s: 1 MHz bus cycles). Interrupt entries are `FFFE IRQ` lines (v, h: the raster). `# field N` lines: the display's line 0. `# m TAG CYCLE HEX...` lines: memory at marked places (`xs` at `xe_slot`: xe_k, xe_d, xb, R_n, R_f, R_hc, R_h, D_b; `xe` at `xr_7`: xe_k; `pub` at `dw_mark`: the slot; `win` at `lw_irq`: PF_X's 16 bytes).\n")
        o.write("- `trace-annot.txt`: the same with `; bank:label+offset class source-file` on each line.\n- `symbols.txt`: `BANK ADDR LABEL SOURCE`: bank M main memory (1 MHz), 4 game, 5 hot, 6 tile, 7 spr.\n- `summary-by-routine.txt`: cycles, instructions and 1 MHz figures by class, by routine and by label.\n- `split.json`: the figures above.\n- `dump.bin`: main memory (32K) then slots 4-7 (16K each) at the loop's start.\n")
if __name__ == '__main__': main()
