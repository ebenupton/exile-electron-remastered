#!/usr/bin/env python3
"""mkprofile.py [GRIND]: elkx's per-(slot, PC) profile of the Electron build (GRIND/pcprof.bin) and its call
contexts (GRIND/ctx.json), both from prof.mjs, with GRIND/insns.json (analyse.py: which PCs are which
instructions) -> GRIND/profile.json (what windows.py reads) and GRIND/profile.md (the totals, the top routines,
the measured cost of each kind of instruction).

Unit: 2 MHz cycles (0.5 us; elkx counts 1/16 us) per game loop; executions per game loop.  An instruction's time
is from its first cycle to the next instruction's: all of the Electron's 1 MHz stretching is in it, and, for an
instruction an interrupt arrived in, the 7 cycles of the interrupt's entry (about 5 a loop in all, spread about).
profile.json: {build, loops, fields_per_loop, totals {...}, scenarios {flight {iterations, cycles_per_iteration,
pcs {"<area>:<PC>": cycles over the run}, execs {...}}}} with area = low / cold / bank (model.py's segments)."""
import sys, os, json, array, collections
G = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'build', 'stage', 'grind')
J = json.load(open(G + '/insns.json')); C = json.load(open(G + '/ctx.json'))
a = array.array('Q'); a.frombytes(open(G + '/pcprof.bin', 'rb').read())
loops, fields = C['loops'], C['fields']
GMB, SPB, PFB = 4, 5, 6
FIELD = 312 * 64 * 2 + 64     # 2 MHz cycles a field (312.5 lines of 64 us)
cyc = collections.Counter(); ex = collections.Counter(); other = collections.Counter(); tot = 0.0
for idx in range(0, len(a), 2):
    t = a[idx]
    if not t and not a[idx + 1]:
        continue
    k = idx // 2; slot, pc = k >> 16, k & 0xFFFF
    c = t / 8.0; tot += c
    if pc < 0x8000:
        key = ('M', pc)
    elif pc >= 0xC000:
        key = ('MOS', pc)
    else:
        key = ({GMB: 'bank', SPB: 'SP', PFB: 'PF'}.get(slot, f'slot{slot}'), pc)
    cyc[key] += c; ex[key] += a[idx + 1]
insn = {}
for r in J['insns']:
    insn[('M' if r['seg'] in ('low', 'cold', 'BOOT') else 'bank', int(r['addr'], 16))] = r
pcs, execs = {}, {}
area = collections.Counter(); unm = collections.Counter()
low_irq = None
labs = {r['label']: int(r['addr'], 16) for r in J['insns'] if r.get('label')}
IRQ0, IRQ1 = labs['lw_irq'], labs['pf_start']        # the stub: lw_irq up to (not including) pf_start
for key, c in cyc.items():
    r = insn.get(key)
    if r is None:
        unm[key[0]] += c
        continue
    k = f"{r['seg']}:{r['addr']}"
    pcs[k] = round(c, 1); execs[k] = ex[key]
    r['_c'] = c / loops; r['_e'] = ex[key] / loops
    if r['seg'] == 'low':
        area['low: the interrupt stub' if IRQ0 <= key[1] < IRQ1 else 'low: foreground (pf_start, the keyboard read)'] += c
    elif r['seg'] == 'BOOT':
        area['loader'] += c
    elif r['file'] == 'game/gfx.6502':
        area['bank: drawing layer (game/gfx.6502)'] += c
    else:
        area[{'bank': 'bank: game code (game/exile.6502)', 'cold': 'cold: game code in main RAM'}[r['seg']]] += c
# ---- contexts: a path is mark>mark>...; time is exclusive (the innermost mark's)
ctx = {k: v[0] for k, v in C['ctx'].items()}
def csum(pred): return sum(v for k, v in ctx.items() if pred(k.split('>')))
irq_all = csum(lambda p: 'irq' in p)
T = collections.OrderedDict()
T['fields per loop'] = fields / loops
T['cycles per field'] = FIELD
T['all cycles per loop (profile)'] = tot / loops
T['all cycles per loop (fields x cycles per field)'] = fields * FIELD / loops
T['interrupt: all'] = irq_all / loops
T['interrupt: pf_frame (the playfield: slot, window, tail; the sprite kernels in its slots and the sprite bank\'s field)'] = csum(lambda p: 'irq' in p and p[-1] == 'pf_frame') / loops
T['interrupt: the stub itself (low)'] = csum(lambda p: p[-1] == 'irq') / loops
T['interrupt: the OS entry (&FFxx to JMP (IRQ1V))'] = sum(c for k, c in cyc.items() if k[0] == 'MOS') / loops
fg = tot - irq_all - sum(c for k, c in cyc.items() if k[0] == 'MOS')
T['foreground: all'] = fg / loops
for n in ('bank: game code (game/exile.6502)', 'bank: drawing layer (game/gfx.6502)', 'cold: game code in main RAM',
          'low: foreground (pf_start, the keyboard read)'):
    T['foreground: ' + n] = area[n] / loops
inc = lambda *ns: (lambda p: 'irq' not in p and all(n in p for n in ns))
# (gf_put calls the gateway itself now: its context is its own bank instructions, counted with the drawing layer, plus
# the gateway and the sprite bank; where it still goes through sp_call, that context)
_gp = sum(r.get('_c', 0) for r in J['insns'] if r['seg'] == 'bank' and labs.get('gf_put', 1 << 20) <= int(r['addr'], 16) < labs.get('gf_sync', 0))   # (section 20: gf_put is gone)
T['foreground: sprite bank: sp_draw, through the gateway (records made; waits for room on its ring)'] = \
    csum(lambda p: inc('gf_put', 'sp_call')(p) and p[-1] == 'sp_call') / loops + max(0.0, csum(lambda p: 'irq' not in p and p[-1] == 'gf_put') / loops - _gp)
T['foreground: sprite bank: sp_sync, through the gateway (WAITING for the kernels to draw every record)'] = csum(lambda p: inc('gf_sync', 'sp_call')(p) and p[-1] == 'sp_call') / loops
T['foreground: sprite bank: sp_init (jumps)'] = csum(lambda p: p == ['sp_call']) / loops
T['foreground: playfield bank: pf_target (the seek)'] = csum(lambda p: 'irq' not in p and p[-1] == 'pf_target') / loops
T['foreground: playfield bank: pf_init (jumps; interrupts off)'] = csum(lambda p: 'irq' not in p and p[-1] == 'pf_init') / loops
T['foreground: playfield bank: pf_link'] = csum(lambda p: 'irq' not in p and p[-1] == 'pf_link') / loops
def rng(l0, l1):
    if l0 not in labs or l1 not in labs: return 0.0   # (section 20: the waits are gone)
    lo, hi = labs[l0], labs[l1]
    return sum(r.get('_c', 0) for r in J['insns'] if r['seg'] == 'bank' and lo <= int(r['addr'], 16) < hi)
w_seek = rng('gd_l', 'gd_c'); w_sync = T['foreground: sprite bank: sp_sync, through the gateway (WAITING for the kernels to draw every record)']
T['waiting: for the window to arrive (gfx gb_l: polls lw_arr)'] = w_seek
T['waiting: sp_sync'] = w_sync
T['waiting: all'] = w_seek + w_sync
T['foreground: working (all but waiting)'] = T['foreground: all'] - T['waiting: all']
T['  of which the drawing layer less its wait loop'] = area['bank: drawing layer (game/gfx.6502)'] / loops - w_seek
nirq = C['ctx'].get('irq', [0, 0])[1] or fields
T['fields with an interrupt, per loop (the rest: pf_init at a jump, interrupts off)'] = nirq / loops
T['interrupt cycles per field that has one'] = (irq_all + sum(c for k, c in cyc.items() if k[0] == 'MOS')) / nirq
T['foreground cycles per field (cycles per field less the interrupt)'] = FIELD - (irq_all + sum(c for k, c in cyc.items() if k[0] == 'MOS')) / nirq
T['by PC, other than the game: ' + ', '.join(f'{k} {v / loops:.0f}' for k, v in sorted(unm.items())) + ' (PF, SP: those banks, interrupt and foreground together)'] = sum(unm.values()) / loops
# ---- routines.  In game/exile.6502 a routine is a block of game/streams.py (a named label to the next: the unit
# min/pickcold.py moves between the bank and cold); in gfx.6502 and low.6502 the entries listed here
import re, bisect
ST = os.path.join(G, 'port', 'build', 'min', 'e', 'streams.txt')
blk = []
for l in open(ST):
    m = re.match(r'\s*\d+\s+(\d+)-\s*(\d+)\s+(\w+)\s+(code|data)\s+(falls)?\s*(.*)$', l)
    if m and m.group(6).split():
        blk.append((int(m.group(1)), int(m.group(2)), m.group(6).split()[0], m.group(3)))
blk.sort(); bstart = [b_[0] for b_ in blk]
ENT = {'game/gfx.6502': ('min_start', 'gfx_want', 'gfx_sync', 'gs_jump', 'gf_dbl', 'gf_take', 'gf_put', 'gf_sync', 'gf_in'),
       'main/low.6502': ('lw_irq', 'pf_start', 'kb_read')}
entl = {f: sorted((next(r['line'] for r in J['insns'] if r.get('label') == n and r['file'] == f), n) for n in ns if any(r.get('label') == n and r['file'] == f for r in J['insns'])) for f, ns in ENT.items()}   # (section 20: names that are gone are skipped)
def routine(r):
    if r['file'] == 'game/exile.6502':
        k = bisect.bisect_right(bstart, r['line']) - 1
        if k >= 0 and r['line'] <= blk[k][1]:
            return blk[k][2]
        return r['routine']
    e = entl.get(r['file'])
    if e:
        k = bisect.bisect_right([x[0] for x in e], r['line']) - 1
        return e[max(k, 0)][1]
    return r['routine']
R = collections.defaultdict(lambda: dict(c=0.0, b=0, e=0.0, seg=None, file=None, line=None, nom=0.0))
for r in J['insns']:
    if r['seg'] == 'BOOT':
        continue
    nm = routine(r)
    q = R[(r['seg'], nm)]
    q['c'] += r.get('_c', 0); q['b'] += 0 if r.get('pseudo') else r['len']; q['seg'] = r['seg']
    q['nom'] += r.get('_e', 0) * r['cycles']
    if q['file'] is None or r['line'] < q['line']:
        q['file'], q['line'] = r['file'], r['line']
        q['e'] = r.get('_e', 0)            # entries: executions of its first instruction
rout = sorted(([k[1], v] for k, v in R.items()), key=lambda t: -t[1]['c'])
game = [t for t in rout if t[1]['seg'] in ('bank', 'cold')]
# ---- the exchange rate: what a byte of the bank costs.  A byte is freed by moving the cheapest bank code to cold
# (main RAM: every cycle of an instruction there is a 1 MHz access).  Moving a block costs its measured cycles
# times (COLDK - 1), COLDK = cold's measured / the bank's measured cost of the same instruction mix
# ---- the measured cost of instruction forms: by area, mnemonic class, mode and where the operand is
def where(r):
    if r['mode'] in ('imp', 'acc', 'imm', 'rel'):
        return ''
    o = int(r['bytes'][2:4], 16) | (int(r['bytes'][4:6], 16) << 8 if r['len'] == 3 else 0)
    if r['mode'] in ('zp', 'zpx', 'zpy', 'inx', 'iny'):
        return 'zp'
    return 'bank' if 0x8000 <= o < 0xC000 else 'io' if o >= 0xFC00 else 'main'
def cls(mn):
    if mn in ('ASL', 'LSR', 'ROL', 'ROR', 'INC', 'DEC'): return 'RMW (INC/DEC/shift)'
    if mn in ('STA', 'STX', 'STY'): return 'store'
    if mn in ('JSR', 'RTS', 'JMP', 'PHA', 'PLA', 'PHP', 'PLP'): return mn
    return 'read (LDA/ADC/CMP/BIT..)'
F = collections.defaultdict(lambda: [0.0, 0.0, 0.0])
for r in J['insns']:
    e = r.get('_e', 0)
    if not e or r.get('pseudo') or r['seg'] not in ('bank', 'cold'):
        continue
    if r['mode'] == 'rel':
        k = (r['seg'], 'branch (taken or not)', 'rel', '')
    elif r['mode'] in ('imp', 'acc') and r['mn'] not in ('RTS', 'PHA', 'PLA', 'PHP', 'PLP'):
        k = (r['seg'], 'implied (TAX, INX, CLC, ASL A..)', 'imp', '')
    else:
        k = (r['seg'], cls(r['mn']), r['mode'], where(r))
    F[k][0] += e; F[k][1] += r['_c']; F[k][2] += e * r['cycles']
# cold's slowdown: over the instructions cold runs, measured / what the bank would take (the bank's measured cost
# of that form, from F)
bankf = {(k[1], k[2], k[3]): v[1] / v[0] for k, v in F.items() if k[0] == 'bank'}
num = den = 0.0
for k, v in F.items():
    if k[0] == 'cold' and (k[1], k[2], k[3]) in bankf:
        num += v[1]; den += v[0] * bankf[(k[1], k[2], k[3])]
COLDK = num / den if den else 2.0
# the supply of bank bytes: bank code blocks of game/exile.6502 by the cycles a loop a byte moving them would cost
sup = sorted(((v['c'] * (COLDK - 1) / v['b'], n, v) for n, v in game if v['seg'] == 'bank' and v['file'] == 'game/exile.6502' and v['b'] >= 4), key=lambda t: t[0])
marks, cum, curve = [64, 128, 256, 512, 1024, 2048], 0, []
for pr, n, v in sup:
    cum += v['b']
    while marks and cum >= marks[0]:
        curve.append((marks.pop(0), pr))
# the other way: cold blocks by what moving them into the bank would save a byte
dem = sorted(((v['c'] * (1 - 1 / COLDK) / v['b'], n, v) for n, v in game if v['seg'] == 'cold' and v['b'] >= 4), key=lambda t: -t[0])
dcurve, cum, sv = [], 0, 0.0
marks = [64, 128, 256, 512, 1024, 1536, 2048, 3072]
for pr, n, v in dem:
    cum += v['b']; sv += v['c'] * (1 - 1 / COLDK)
    while marks and cum >= marks[0]:
        dcurve.append((marks.pop(0), pr, sv))
# the best split of game/exile.6502's code between the bank's present code bytes and cold, by cycles a byte (blocks
# that must move together, and the rule that nothing entered once a loop is cold, are not applied: an estimate)
XS = [v for n, v in game if v['file'] == 'game/exile.6502' and v['b'] > 0]
cap = sum(v['b'] for v in XS if v['seg'] == 'bank'); now_c = sum(v['c'] for v in XS); best = 0.0; used = 0
for v in sorted(XS, key=lambda v: -(v['c'] / (COLDK if v['seg'] == 'cold' else 1)) / v['b']):
    bc = v['c'] / (COLDK if v['seg'] == 'cold' else 1)
    if used + v['b'] <= cap:
        used += v['b']; best += bc
    else:
        best += bc * COLDK
T['cold code entered at least once a loop: blocks'] = sum(1 for n, v in game if v['seg'] == 'cold' and v['e'] >= 0.9)
T['cold code entered at least once a loop: bytes'] = sum(v['b'] for n, v in game if v['seg'] == 'cold' and v['e'] >= 0.9)
T['cold code entered at least once a loop: cycles a loop'] = sum(v['c'] for n, v in game if v['seg'] == 'cold' and v['e'] >= 0.9)
T['bank code (game/exile.6502) never run in this profile: bytes'] = sum(v['b'] for n, v in game if v['seg'] == 'bank' and v['file'] == 'game/exile.6502' and v['c'] == 0)
T['estimate: cycles a loop saved by the best split of the code between the bank and cold (same bank bytes)'] = now_c - best
# ---- zero page (and the stack): what the 1 MHz memory costs the bank's code, by address
ZT = collections.defaultdict(lambda: [0.0, 0.0, 0.0, set()])
stack_tax = 0.0
for r in J['insns']:
    e = r.get('_e', 0)
    if not e or r['seg'] != 'bank' or r.get('pseudo'):
        continue
    extra = r['_c'] - e * r['cycles']
    if r['mn'] in ('JSR', 'RTS', 'PHA', 'PLA', 'PHP', 'PLP'):
        stack_tax += extra
    elif r['mode'] in ('zp', 'zpx', 'zpy', 'iny', 'inx'):
        z = ZT[(int(r['bytes'][2:4], 16), (r.get('opname') or '').split('+')[0])]
        z[0] += e; z[1] += extra; z[3].add(r['mode'])
ztax = sum(v[1] for v in ZT.values())
T['bank code: cycles a loop lost to zero page being 1 MHz (measured less nominal, zp-addressed instructions)'] = ztax
T['bank code: cycles a loop lost to the stack being 1 MHz (JSR RTS PHA PLA PHP PLP)'] = stack_tax
T['cold: measured cost / what the same instructions would cost in the bank'] = COLDK
json.dump(dict(build=C.get('build'), disc='min', loops=loops, fields=fields, fields_per_loop=fields / loops, totals=T,
               fields_hist=C.get('fields_hist'), state_differs=C.get('state_differs'),
               routines=[dict(name=n, area=v['seg'], file=v['file'], line=v['line'], bytes=v['b'], cycles_per_loop=round(v['c'], 2), entries_per_loop=round(v['e'], 3)) for n, v in rout],
               cold_slowdown=COLDK, bank_byte_supply=curve, bank_byte_demand=dcurve,
               forms=[dict(area=k[0], kind=k[1], mode=k[2], operand=k[3], execs_per_loop=round(v[0], 2), measured=round(v[1] / v[0], 3), nominal=round(v[2] / v[0], 3)) for k, v in F.items()],
               scenarios=dict(flight=dict(iterations=loops, cycles_per_iteration=tot / loops, pcs=pcs, execs=execs))),
          open(G + '/profile.json', 'w'))
with open(G + '/profile.md', 'w') as fh:
    fh.write(f"# Profile of the minimal port's Electron build\n\n{loops} game loops of the recorded game ({C.get('build')}), {fields} fields; "
             f"state at the end {'DIFFERS from' if C.get('state_differs') else 'identical to'} the oracle's.  Unit: 2 MHz cycles per game loop.\n\n"
             f"Fields a loop, how many loops took each: {', '.join(f'{k}: {v}' for k, v in sorted(C.get('fields_hist', {}).items(), key=lambda kv: int(kv[0])))}\n\n"
             "| | per loop |\n|---|---:|\n")
    for k, v in T.items():
        fh.write(f"| {k} | {v:,.3f} |\n" if v < 100 else f"| {k} | {v:,.0f} |\n")
    fh.write("\n## Game routines by cycles per loop (their own instructions, not their callees'; a routine of game/exile.6502 is a "
             "block of game/streams.py, the unit that moves between the bank and cold)\n\n"
             "| # | routine | area | source | code bytes | cycles/loop | entries/loop |\n|---:|---|---|---|---:|---:|---:|\n")
    for n, (nm, v) in enumerate(game[:60], 1):
        fh.write(f"| {n} | {nm} | {v['seg']} | {v['file']}:{v['line']} | {v['b']} | {v['c']:.1f} | {v['e']:.2f} |\n")
    fh.write("\n## low (main/low.6502) by entry\n\n| routine | bytes | cycles/loop | entries/loop |\n|---|---:|---:|---:|\n")
    for nm, v in rout:
        if v['seg'] == 'low':
            fh.write(f"| {nm} | {v['b']} | {v['c']:.1f} | {v['e']:.2f} |\n")
    fh.write(f"\n## Cold blocks that run most (cold costs {COLDK:.2f} x the bank; `saving` = cycles a loop saved by moving the block "
             "into the bank, per byte it would take there)\n\n| routine | source | bytes | cycles/loop | entries/loop | saving/byte |\n|---|---|---:|---:|---:|---:|\n")
    for pr, nm, v in dem[:40]:
        fh.write(f"| {nm} | {v['file']}:{v['line']} | {v['b']} | {v['c']:.1f} | {v['e']:.3f} | {pr:.3f} |\n")
    fh.write("\nDemand curve (what a freed bank byte is worth: the saving of the next cold block it lets in): "
             + '; '.join(f"the first {b_} bytes: {p_:.3f} cycles/loop a byte at the margin, {s_:.0f} cycles/loop in all" for b_, p_, s_ in dcurve) + "\n")
    fh.write(f"\n## The bank's cheapest code (what a bank byte costs: the cycles a loop lost by moving the block to cold, per byte freed)\n\n"
             f"Supply curve (this profile's loops only: min/pickcold.py uses the whole recorded game, and blocks that branch or fall into each other move together): "
             + ', '.join(f"{b_} bytes at {p_:.4f} cycles/loop a byte" for b_, p_ in curve) + "\n\n| routine | source | bytes | cycles/loop | entries/loop | cost/byte | bytes so far |\n|---|---|---:|---:|---:|---:|---:|\n")
    cum = 0
    for pr, nm, v in sup:
        cum += v['b']
        if cum > 1500:
            break
        fh.write(f"| {nm} | {v['file']}:{v['line']} | {v['b']} | {v['c']:.2f} | {v['e']:.3f} | {pr:.4f} | {cum} |\n")
    fh.write(f"\n## Zero page by what its 1 MHz costs the bank's code (measured less nominal cycles, per loop; {ztax:.0f} in all; the stack {stack_tax:.0f})\n\n"
             "| address | name | accesses/loop | cycles/loop lost | modes | gate |\n|---|---|---:|---:|---|---|\n")
    EXC = {0x26, 0x6a, 0x6b, 0x67, 0x68, 0x8f, 0x90, 0x9b, 0x9c}
    for (ad, nm), v in sorted(ZT.items(), key=lambda kv: -kv[1][1])[:60]:
        fh.write(f"| &{ad:02X} | {nm} | {v[0]:.1f} | {v[1]:.1f} | {' '.join(sorted(v[3]))} | {'not compared' if ad in EXC else 'compared' if ad < 0xE0 else 'not compared (&E0-&FF)'} |\n")
    fh.write("\n## Measured cost of instruction forms (cycles per execution, averaged over the run; nominal = the 6502's count without "
             "page crossings or taken branches)\n\n| area | kind | mode | operand in | executions/loop | measured | nominal |\n|---|---|---|---|---:|---:|---:|\n")
    for k, v in sorted(F.items(), key=lambda kv: (kv[0][0], -kv[1][0])):
        if v[0] >= 1:
            fh.write(f"| {k[0]} | {k[1]} | {k[2]} | {k[3]} | {v[0]:.1f} | {v[1] / v[0]:.2f} | {v[2] / v[0]:.2f} |\n")
print(f"profile: {loops} loops, {fields / loops:.3f} fields a loop; per loop: " + ', '.join(f"{k.split(':')[0] if k.startswith(('foreground: all', 'interrupt: all', 'waiting: all')) else ''}{v:,.0f}" for k, v in T.items() if k in ('foreground: all', 'interrupt: all', 'waiting: all')) + f" (foreground, interrupt, waiting) -> {G}/profile.json, profile.md")
