#!/usr/bin/env python3
"""streams.py -- split the tagged Exile source into its areas, check the rules between
them, and write the per-container copies and the stubs the layout assembles.

    python3 game/streams.py SRC OUTDIR [GLUE...]

The source (tile/mapsrc/exile.6502) is Tom Seddon's disassembly of Exile, in its order, with
`; Area: X` tags.  A tag is sticky: it applies to every block from the next one on,
until the next tag.  A block runs from a named label at brace depth 0 (not an L/M
label) to the next; the comment lines before a label go with it.  Areas:

    low     main RAM, visible with either bank paged: the shared state, the IRQ and
            what it touches, the stubs' callees' callers that must see both banks
    hot     the hot bank (HBANK, paged whenever game code runs)
    cold    the cold bank (CBANK)
    elkhot  data in the hot bank on the Electron (KERN=1), in main RAM (low) otherwise: game state only
            hot-side code uses, kept at its place for the BBC Micro reference
    hot0    hot-side code or data in the hot bank's first page (&8000-&80FF, KERN=1; else hot): that
            page is zero in the banks that plot (cold, kernel), whose plotter reads past the screen
    lowcold cold code assembled in main RAM (KERN=1; else cold): rarely run, with the cold bank paged,
            named as cold code is (NAME_C) and reached as it is (stubs from the hot side)
    lowhot  hot-side code assembled in main RAM (in either build: the BBC Micro's has room): rarely run, it runs with the hot
            bank paged as hot code does (no stubs between them), at main RAM's speed
    kern    the kernel bank (KBANK) with KERN=1 in the environment (the Electron build): rarely
            run hot-side routines, reached only by calls (stubs JSR toK / JSR NAME_K / JMP toH;
            out of it xk_NAME: JSR toH / JSR NAME / JMP toK); it sees low and common only, and
            never the cold bank.  Without KERN it is cold.
    common  emitted once, placed at the same address in both banks: read-only data and
            leaf code that both banks use
    none    not assembled (the original's loader, its saves and its address checks)

Naming.  The hot side (hot, low, common) uses every label by its own name.  In the cold
copy every cold label is renamed NAME_C, and a cold reference to a hot label that is a
call, a jump or an address becomes xh_NAME, a stub that pages the hot bank, calls NAME
and pages the cold bank back.  A hot-side reference to a cold label names its stub,
which has the label's own name (JSR toC / JSR NAME_C / JMP toH).  A line marked
`; port: direct` refers to cold labels by their real (_C) address instead (the handler
table's offsets, the dispatch's base).  A line marked `; port: ok` is exempt from the
checks (reviewed by hand).

Checks: no branch across areas; no fall-through from a block into one of another area;
the hot side never reads or writes cold data, and the cold side never hot data (low and
common are visible to all); common refers only to common and low; low code refers to
banked code or data only on `port: ok` lines.  Writes: build/streams.txt (the blocks
and their areas), build/xrefs.json (every reference, for the profiler's tools).
"""
import json
import os
import re
import sys

AREAS = ('low', 'hot', 'cold', 'common', 'none', 'kern', 'lowhot', 'hot0', 'elkhot', 'lowcold', 'kernlo')
KERN = os.environ.get('KERN', '0') == '1'
AREAMAP = dict(x.split('=') for x in os.environ.get('AREAMAP', '').split(',') if x)   # (min: areas folded together)
FLAT = os.environ.get('FLAT') == '1'   # (min, hot: the Electron's bank and main memory are both always addressable: low and common code may refer to the cold area's data)
OVERFLOW = set(open(os.environ['OVERFLOW']).read().split()) if os.environ.get('OVERFLOW') and os.path.exists(os.environ['OVERFLOW']) else set()
BANKED = set(open(os.environ['BANKED']).read().split()) if os.environ.get('BANKED') and os.path.exists(os.environ['BANKED']) else set()   # (min, section 77)
SHARED_CK = {'sprite_data', 'sprite_data_align'}   # cold data the kernel bank holds a copy of, at the same address
BRANCH = {'BCC', 'BCS', 'BEQ', 'BNE', 'BMI', 'BPL', 'BVC', 'BVS', 'BRA'}
WRITE = {'STA', 'STX', 'STY', 'STZ', 'INC', 'DEC', 'ASL', 'LSR', 'ROL', 'ROR', 'TSB', 'TRB'}
MNEM = set('''ADC AND ASL BCC BCS BEQ BIT BMI BNE BPL BRK BVC BVS CLC CLD CLI CLV CMP CPX CPY
DEC DEX DEY EOR INC INX INY JMP JSR LDA LDX LDY LSR NOP ORA PHA PHP PLA PLP ROL ROR RTI RTS
SBC SEC SED SEI STA STX STY TAX TAY TSX TXA TXS TYA'''.split())
ENDS = {'RTS', 'RTI', 'JMP'}
KEYWORDS = {'LO', 'HI', 'A', 'X', 'Y', 'P', 'SQR', 'AND', 'OR', 'EOR', 'DIV', 'MOD', 'NOT', 'TRUE', 'FALSE'}
DIRECTIVES = {'equb', 'equw', 'equd', 'equs', 'skip', 'align', 'org', 'save', 'print', 'guard',
              'clear', 'include', 'incbin', 'copyblock', 'error', 'if', 'elif', 'else', 'endif',
              'mapchar', 'putfile', 'putbasic', 'for', 'next', 'macro', 'endmacro'}
LMLABEL = re.compile(r'^([LM][0-9A-F]{4}|p_[A-Za-z_0-9]+)$')   # p_: the port's local labels (no new block)
IDENT = re.compile(r'[A-Za-z_][A-Za-z_0-9]*')


def strip_comment(s):
    out, q = [], False
    for ch in s:
        if ch == '"':
            q = not q
        if ch == ';' and not q:
            break
        out.append(ch)
    return ''.join(out)


def split_colons(s):
    parts, cur, q = [], [], False
    for ch in s:
        if ch == '"':
            q = not q
        if ch == ':' and not q:
            parts.append(''.join(cur))
            cur = []
        else:
            cur.append(ch)
    parts.append(''.join(cur))
    return parts


def idents(expr):
    expr = re.sub(r'"[^"]*"', '', expr)
    expr = re.sub(r'[&$][0-9A-Fa-f]+', '', expr)
    expr = re.sub(r'%[01]+', '', expr)
    return [m.group(0) for m in IDENT.finditer(expr)
            if m.group(0).upper() not in KEYWORDS and not m.group(0).upper().startswith('P%')]


class Stmt:
    __slots__ = ('line', 'label', 'op', 'arg', 'eq', 'kind')

    def __init__(self, line):
        self.line, self.label, self.op, self.arg, self.eq, self.kind = line, None, None, '', None, None


def parse(path):
    raw = open(path).read().split('\n')
    n = len(raw)
    live = [True] * n          # False: dropped by the SRAM=1 resolution
    # resolve IF SRAM / IF SRAM=0 ... ELSE ... ENDIF (multi-line), SRAM = 1
    stack = []
    for i, l in enumerate(raw):
        s = strip_comment(l).strip()
        u = s.upper()
        if re.match(r'^IF\b', u) and 'ENDIF' not in u:
            cond = u[2:].strip()
            if cond in ('SRAM', 'SRAM=0', 'SRAM<>0', 'SRAM=1'):
                val = cond in ('SRAM', 'SRAM<>0', 'SRAM=1')
                stack.append(['sram', val, val])
                live[i] = False
            else:
                stack.append(['other', True, True])
            continue
        if stack and stack[-1][0] == 'sram':
            if u == 'ELSE':
                stack[-1][2] = not stack[-1][1]
                live[i] = False
                continue
            if u == 'ENDIF':
                stack.pop()
                live[i] = False
                continue
        elif stack and u == 'ENDIF':
            stack.pop()
        if any(fr[0] == 'sram' and not fr[2] for fr in stack):
            live[i] = False
    assert not stack, 'unbalanced IF'
    return raw, live


def build(src, out, glue=()):
    raw, live = parse(src)
    n = len(raw)
    head = next(i for i, l in enumerate(raw) if re.match(r'^\s*org\s+base_address', l, re.I))
    # ---- statements, scopes, tags -------------------------------------------------------
    stmts = []                 # per line: list of Stmt
    scope_of = [0] * n         # scope id of each line
    tag_at = {}
    scopes = [None]            # parent of each scope
    cur = 0
    pragmas = {}
    for i, l in enumerate(raw):
        m = re.match(r'^\s*;+\s*Area:\s*(\w+)', l)
        if m:
            assert m.group(1) in AREAS, (i + 1, l)
            tag_at[i] = m.group(1)
        pm = re.search(r';\s*port:\s*(\w+)', l)
        if pm:
            pragmas[i] = pm.group(1)
        st = []
        if live[i] and i > head:
            s = strip_comment(l)
            for part in split_colons(s):
                p = part.strip()
                if not p:
                    continue
                if p == '{':
                    scopes.append(cur)
                    cur = len(scopes) - 1
                    continue
                if p == '}':
                    cur = scopes[cur]
                    continue
                x = Stmt(i)
                mm = re.match(r'^\.([A-Za-z_][A-Za-z_0-9]*)\s*(.*)$', p)
                if mm:
                    x.label = mm.group(1)
                    p = mm.group(2).strip()
                if p:
                    me = re.match(r'^([A-Za-z_][A-Za-z_0-9]*)\s*=\s*(.+)$', p)
                    if me and me.group(1).upper() not in MNEM:
                        x.eq = (me.group(1), me.group(2).strip())
                    else:
                        w = p.split(None, 1)
                        x.op = w[0]
                        x.arg = w[1].strip() if len(w) > 1 else ''
                st.append(x)
        scope_of[i] = cur
        stmts.append(st)
    # ---- blocks ----------------------------------------------------------------------------
    # a block starts at the first comment/blank line before a depth-0 named label
    starts = []
    depth0 = [scope_of[i] == 0 for i in range(n)]
    for i in range(head + 1, n):
        for x in stmts[i]:
            if x.label and not LMLABEL.match(x.label) and depth0[i] and scope_of[i] == 0:
                starts.append(i)
                break
    # pull each start back over preceding comment/blank lines (not over code)
    real = []
    prev_end = head + 1
    for s in starts:
        j = s
        while j - 1 >= prev_end and not stmts[j - 1] and (
                not raw[j - 1].strip() or raw[j - 1].strip().startswith(';') or not live[j - 1]):
            j -= 1
        real.append(j)
        prev_end = s + 1
    # merge starts with no statements between (consecutive labels)
    blocks = []
    for k, s in enumerate(real):
        e = real[k + 1] if k + 1 < len(real) else n
        blocks.append([s, e])
    merged = []
    for b in blocks:
        has = any(x.op or x.eq for i in range(b[0], b[1]) for x in stmts[i])
        if merged and not merged[-1][2]:
            merged[-1][1] = b[1]
            merged[-1][2] = has
        else:
            merged.append([b[0], b[1], has])
    blocks = [(s, e) for s, e, _ in merged]
    # areas: sticky tags (a tag line inside a block applies from that block on)
    area = []
    kernlo = set()             # kern blocks the kernel bank holds below the sprite sheet (exile-kernlo)
    cur_area = None
    for s, e in blocks:
        for i in range(s, e):
            if i in tag_at:
                cur_area = tag_at[i]
        assert cur_area, f'block at line {s + 1} has no area'
        lo = cur_area == 'kernlo'
        if lo:
            kernlo.add(len(area))
        cur_area = AREAMAP.get(cur_area, cur_area)
        this_area = cur_area
        if OVERFLOW or BANKED:      # (min: blocks named in the OVERFLOW file go to lowhot: the minimal port's cold area, in main RAM)
            nm0 = next((x.label for i in range(s, e) for x in stmts[i] if x.label and not LMLABEL.match(x.label) and scope_of[i] == 0), None)
            if nm0 in OVERFLOW and cur_area != 'none':
                cur_area = 'lowhot'
            elif nm0 in BANKED and cur_area == 'lowhot':   # (min, plan section 77: blocks the source tags lowhot, named in the BANKED file, go to the bank)
                cur_area = 'hot'
        area.append('cold' if cur_area in ('kern', 'kernlo') and not KERN else 'kern' if cur_area == 'kernlo' else 'hot' if cur_area == 'hot0' and not KERN else ('hot' if KERN else 'low') if cur_area == 'elkhot' else 'cold' if cur_area == 'lowcold' and not KERN else cur_area)
        cur_area = this_area
    blk_of = [None] * n
    for k, (s, e) in enumerate(blocks):
        for i in range(s, e):
            blk_of[i] = k
    # ---- definitions ---------------------------------------------------------------------
    defs = {}                   # (scope, name) -> (block, line, kind)
    consts = {}                 # global constants (equates with no label on the right)
    for i in range(head + 1, n):
        for x in stmts[i]:
            sc = scope_of[i]
            if x.label:
                defs[(sc, x.label)] = (blk_of[i], i, 'label')
            if x.eq:
                defs[(sc, x.eq[0])] = (blk_of[i], i, 'eq')
    # config equates (before org base_address) are global constants
    for g in glue:                       # the port's own files: their labels are low, direct
        for l in open(g):
            mg = re.match(r'^\.([A-Za-z_][A-Za-z_0-9]*)', l)
            if mg:
                consts[mg.group(1)] = 'glue'
            mg = re.match(r'^\s*([A-Za-z_][A-Za-z_0-9]*)\s*=', strip_comment(l))
            if mg:
                consts[mg.group(1)] = 'glue'
    for i in range(0, head):
        s = strip_comment(raw[i])
        for part in split_colons(s):
            me = re.match(r'^\s*([A-Za-z_][A-Za-z_0-9]*)\s*=\s*(.+)$', part)
            if me:
                consts[me.group(1)] = me.group(2)

    def resolve(name, sc):
        while True:
            if (sc, name) in defs:
                return (sc, name)
            if sc == 0:
                return None
            sc = scopes[sc]
    # an equate whose right side names no label is a constant (global, config)
    def is_const_eq(key, seen=()):
        b, i, kind = defs[key]
        if kind != 'eq':
            return False
        rhs = next(x.eq[1] for x in stmts[i] if x.eq and x.eq[0] == key[1])
        for nm in idents(rhs):
            if nm in consts:
                continue
            r = resolve(nm, key[0])
            if r is None:
                continue
            if r in seen or not is_const_eq(r, seen + (key,)):
                return False
        return True
    const_eqs = {k for k in defs if is_const_eq(k)}
    # ---- block kinds and fall-through ---------------------------------------------------
    is_code = []
    falls = []
    lab_lines = {}              # block -> lines that define a label (docs/minimal-port-plan.md section 20: p_lb4)
    for key, (b, i, kind) in defs.items():
        if kind == 'label': lab_lines.setdefault(b, []).append(i)
    for k, (s, e) in enumerate(blocks):
        ops = [x for i in range(s, e) for x in stmts[i] if x.op]
        code = any(x.op.upper() in MNEM for x in ops)
        is_code.append(code)
        ins = [x for x in ops if x.op.upper() in MNEM or x.op.lower() in ('equb',)]
        last = ins[-1] if ins else None
        if last is None or not code:
            falls.append(False)
        else:
            u = last.op.upper()
            # a label after the block's last statement (e.g. after its JMP, nothing but comments after it) is an entry
            # that falls into the next block
            li = max(i for i in range(s, e) if any(x.op and x.op.upper() not in ('IF', 'ELSE', 'ELIF', 'ENDIF') for x in stmts[i]))
            falls.append(not (u in ENDS) or any(i > li for i in lab_lines.get(k, ())))
    # ---- references ----------------------------------------------------------------------
    refs = []                   # (line, from_block, kind, target key, name)
    offcalls = {}               # line -> (name, offset): a call or jump to NAME+k (a hidden entry point)
    errors = []
    for i in range(head + 1, n):
        for x in stmts[i]:
            if x.op is None and x.eq is None:
                continue
            sc = scope_of[i]
            if x.eq:
                exprs, kinds = [x.eq[1]], ['alias']
            else:
                u = x.op.upper()
                if u in MNEM:
                    a = x.arg
                    if u in BRANCH:
                        kind = 'branch'
                    elif u == 'JSR':
                        kind = 'call'
                    elif u == 'JMP':
                        kind = 'jumpi' if a.startswith('(') else 'jump'
                    elif a.startswith('#'):
                        kind = 'addr'
                    elif u in WRITE and a and a.upper() != 'A':
                        kind = 'write'
                    else:
                        kind = 'data'
                    exprs, kinds = [a], [kind]
                    mo = re.match(r'^\s*([A-Za-z_][A-Za-z_0-9]*)\s*([-+])\s*(\$?[0-9A-Fa-f]+|\d+)\s*$', a)
                    if kind in ('call', 'jump') and mo:
                        k = int(mo.group(3)[1:], 16) if mo.group(3).startswith('$') else int(mo.group(3))
                        offcalls[i] = (mo.group(1), k if mo.group(2) == '+' else -k)
                elif x.op.lower() in ('equb', 'equw', 'equd'):
                    exprs, kinds = [x.arg], ['addr']
                elif x.op.lower() in ('skip', 'align'):
                    exprs, kinds = [x.arg], ['const']
                else:
                    exprs, kinds = [], []
            for ex, kind in zip(exprs, kinds):
                for nm in idents(ex):
                    if nm in consts:
                        continue
                    r = resolve(nm, sc)
                    if r is None:
                        errors.append(f'{i + 1}: unknown name {nm}')
                        continue
                    refs.append((i, blk_of[i], kind, r, nm))
    blk_first = {}
    for (sc_, nm_), (b_, i_, k_) in defs.items():
        pass
    for k_, (s_, e_) in enumerate(blocks):
        for i_ in range(s_, e_):
            for x_ in stmts[i_]:
                if x_.label and k_ not in blk_first and scope_of[i_] == 0:
                    blk_first[k_] = x_.label
    def B_names0(k):
        return blk_first.get(k)
    # ---- the rules ------------------------------------------------------------------------
    side = {'hot': 'H', 'low': 'H', 'common': 'H', 'cold': 'C', 'none': None, 'kern': 'K', 'lowhot': 'H', 'hot0': 'H', 'lowcold': 'C'}
    stubs_c, stubs_h = set(), set()     # cold labels the hot side calls; hot labels cold calls
    stubs_k, stubs_hk = set(), set()    # kern labels the hot side calls; hot labels kern calls
    stubs_ck, stubs_kc = set(), set()   # kern labels cold calls; cold labels kern calls
    off_c, off_h = set(), set()         # (key, offset): stubs for calls to NAME+k across the banks
    xrefs = []
    for (i, fb, kind, key, nm) in refs:
        tb = defs[key][0]
        if key in const_eqs or kind == 'const':
            continue
        fa, ta = area[fb], area[tb]
        xrefs.append({'line': i + 1, 'from': fa, 'to': ta, 'kind': kind, 'name': nm,
                      'fblk': fb, 'tblk': tb})
        if fa == ta or fa == 'none':
            continue
        ok = pragmas.get(i) in ('ok', 'direct')
        tcode = is_code[tb]
        where = f'{i + 1}: {fa} {kind} {nm} ({ta})'
        if ta == 'none':
            errors.append(where + ': refers to an unassembled block')
            continue
        if kind == 'branch':
            errors.append(where + ': branch across areas')
            continue
        if ta in ('low', 'common'):
            if fa == 'common' and ta != 'common' and ta != 'low':
                errors.append(where)
            continue
        if fa == 'common' and not (FLAT and not tcode):
            errors.append(where + ': common code may refer only to common and low')
            continue
        if fa == 'low' and is_code[fb] and not ok and not (FLAT and not tcode):
            errors.append(where + ': low code refers to banked code or data')
            continue
        # hot side <-> cold
        if side[fa] == side[ta]:
            # low data -> hot (or hot -> low handled above)
            continue
        if 'K' in (side[fa], side[ta]):
            if 'C' in (side[fa], side[ta]):
                if fa == 'kern' and not tcode and B_names0(tb) in SHARED_CK:
                    continue
                if kind in ('call', 'jump') and not (offcalls.get(i) and offcalls[i][1]):
                    (stubs_ck if ta == 'kern' else stubs_kc).add(key)   # (lowcold is cold here)
                else:
                    errors.append(where + ': kern and cold refer to each other only by calls')
            elif kind in ('call', 'jump') or (kind in ('addr', 'alias') and tcode):
                if ok and pragmas.get(i) == 'direct':
                    continue
                if offcalls.get(i) and offcalls[i][1]:
                    errors.append(where + ': hidden entry point across kern')
                else:
                    (stubs_k if ta == 'kern' else stubs_hk).add(key)
            elif not ok:
                errors.append(where + ': data across banks (kern)')
            continue
        if kind in ('call', 'jump') or (kind in ('addr', 'alias') and tcode):
            if ok and pragmas.get(i) == 'direct':
                continue
            off = offcalls.get(i)
            if off and off[0] == nm and off[1]:
                (off_c if ta in ('cold', 'lowcold') else off_h).add((key, off[1]))
            elif ta in ('cold', 'lowcold'):
                stubs_c.add(key)
            else:
                stubs_h.add(key)
            continue
        if not ok:
            errors.append(where + ': data across banks')
    # fall-through across areas
    for k in range(len(blocks) - 1):
        if falls[k] and area[k] == area[k + 1] == 'kern' and (k in kernlo) != (k + 1 in kernlo) and pragmas.get(blocks[k][1] - 1) != 'ok':
            errors.append(f'{blocks[k][0] + 1}: block falls through between kern and kernlo (line {blocks[k + 1][0] + 1})')
        if falls[k] and area[k] != area[k + 1] and area[k] != 'none':
            s = blocks[k][0]
            if pragmas.get(blocks[k][1] - 1) != 'ok':
                errors.append(f'{s + 1}: block falls through from {area[k]} into {area[k + 1]} '
                              f'(line {blocks[k + 1][0] + 1})')
    # ---- the copies ----------------------------------------------------------------------
    os.makedirs(out, exist_ok=True)
    cold_names = {key for key, (b, i, kind) in defs.items() if area[b] in ('cold', 'lowcold') and key not in const_eqs}
    kern_names = {key for key, (b, i, kind) in defs.items() if area[b] == 'kern' and key not in const_eqs}

    def rename_line(i, l, mode):
        """mode 'cold': cold labels -> _C, hot targets of calls/jumps/code addresses -> xh_."""
        code = l
        cm = ''
        k = None
        q = False
        for j, ch in enumerate(l):
            if ch == '"':
                q = not q
            if ch == ';' and not q:
                k = j
                break
        if k is not None:
            code, cm = l[:k], l[k:]
        sc = scope_of[i]
        direct = pragmas.get(i) == 'direct'
        # which names on this line are hot targets that need the xh_ stub
        xh = set()
        xck = set()
        if mode == 'cold':
            for (li, fb, kind, key, nm) in refs_by_line.get(i, []):
                if key in stubs_h_keys and kind in ('call', 'jump', 'addr', 'alias') and area[defs[key][0]] not in ('cold', 'lowcold'):
                    xh.add(nm)
                if key in stubs_ck and kind in ('call', 'jump'):
                    xck.add(nm)
        if mode == 'kern':
            for (li, fb, kind, key, nm) in refs_by_line.get(i, []):
                if key in stubs_kc and kind in ('call', 'jump'):
                    xck.add(nm)
        if mode == 'kern':
            for (li, fb, kind, key, nm) in refs_by_line.get(i, []):
                if key in stubs_hk and kind in ('call', 'jump', 'addr', 'alias') and area[defs[key][0]] != 'kern':
                    xh.add(nm)

        oc = offcalls.get(i)
        if oc and oc[1]:
            r0 = resolve(oc[0], sc)
            tgt_cold = r0 in cold_names
            if mode == 'cold' and not tgt_cold and r0 is not None and area[defs[r0][0]] == 'hot':
                stub = f'xh_{oc[0]}_{"p" if oc[1] > 0 else "m"}{abs(oc[1])}'
                code = re.sub(r'\b' + oc[0] + r'\s*[-+]\s*(\$?[0-9A-Fa-f]+|\d+)', stub, code, count=1)
                return code + cm
            if mode == 'hotside' and tgt_cold and not direct:
                stub = f'{oc[0]}_{"p" if oc[1] > 0 else "m"}{abs(oc[1])}'
                code = re.sub(r'\b' + oc[0] + r'\s*[-+]\s*(\$?[0-9A-Fa-f]+|\d+)', stub, code, count=1)
                return code + cm

        def sub(m):
            nm = m.group(0)
            st, en = m.span()
            if st > 0 and code[st - 1] in '&$%':
                return nm
            if nm in consts or nm.upper() in KEYWORDS:
                return nm
            r = resolve(nm, sc)
            if r is None or r in const_eqs:
                return nm
            if mode == 'cold':
                if nm in xck:
                    return 'xck_' + nm
                if r in cold_names:
                    return nm + '_C'
                if nm in xh:
                    return 'xh_' + nm
                return nm
            if mode == 'kern':
                if nm in xck:
                    return 'xkc_' + nm
                if r in cold_names and blk_first.get(defs[r][0]) in SHARED_CK:
                    return nm + '_C'
                if r in kern_names:
                    return nm + '_K'
                if nm in xh:
                    return 'xk_' + nm
                return nm
            if mode == 'hotside':
                if direct and r in cold_names:
                    return nm + '_C'
                if direct and r in kern_names:
                    return nm + '_K'
                return nm
            return nm
        # leave strings and hex literals alone
        parts = re.split(r'("[^"]*")', code)
        res = []
        for p in parts:
            if p.startswith('"'):
                res.append(p)
            else:
                res.append(re.sub(r'(?<![&$%0-9A-Za-z_])[A-Za-z_][A-Za-z_0-9]*', sub, p))
        return ''.join(res) + cm

    refs_by_line = {}
    for r in refs:
        refs_by_line.setdefault(r[0], []).append(r)
    stubs_h_keys = stubs_h

    def emit(name, want, mode, lo=None):
        lines = []
        for i in range(n):
            l = raw[i]
            if i <= head or not live[i] or blk_of[i] is None or area[blk_of[i]] not in want or (
                    lo is not None and (blk_of[i] in kernlo) != lo):
                lines.append('')
                continue
            s = strip_comment(l).strip()
            if re.match(r'^(org|save|guard|clear|print)\b', s, re.I) or re.match(r'^if\b.*P%', s, re.I):
                lines.append('')
                continue
            # constant equates go to the config copy only
            if any(x.eq and (scope_of[i], x.eq[0]) in const_eqs for x in stmts[i]):
                lines.append('')
                continue
            lines.append(rename_line(i, l, mode))
        open(os.path.join(out, f'exile-{name}.6502'), 'w').write('\n'.join(lines) + '\n')
    # config: the source's head (constants), SRAM fixed at 1, and the body's constants
    cfg = ['SRAM=' + os.environ.get('SRAM', '1')] + raw[:head]
    for key in sorted(const_eqs, key=lambda k: defs[k][1]):
        i = defs[key][1]
        x = next(x for x in stmts[i] if x.eq and x.eq[0] == key[1])
        cfg.append(f'{x.eq[0]}={x.eq[1]}')
    open(os.path.join(out, 'exile-config.6502'), 'w').write('\n'.join(cfg) + '\n')
    emit('low', {'low'}, 'hotside')
    emit('hot', {'hot'}, 'hotside')
    emit('common', {'common'}, 'hotside')
    emit('cold', {'cold'}, 'cold')
    emit('lowcold', {'lowcold'}, 'cold')
    emit('kern', {'kern'}, 'kern', False)
    emit('kernlo', {'kern'}, 'kern', True)
    emit('lowhot', {'lowhot'}, 'hotside')
    emit('hot0', {'hot0'}, 'hotside')
    # ---- the stubs -----------------------------------------------------------------------
    S = ['; generated by game/streams.py -- do not edit', '; stubs into the cold bank (the hot side calls NAME)']
    for key in sorted(stubs_c, key=lambda k: defs[k][1]):
        nm = key[1]
        S += [f'.{nm}', '    JSR toC', f'    JSR {nm}_C', '    JMP toH']
    S += ['', '; stubs out of the cold bank (cold calls xh_NAME)']
    for key in sorted(stubs_h, key=lambda k: defs[k][1]):
        nm = key[1]
        S += [f'.xh_{nm}', '    JSR toH', f'    JSR {nm}', '    JMP toC']
    S += ['', '; stubs into the kernel bank (the hot side calls NAME)']
    for key in sorted(stubs_k, key=lambda k: defs[k][1]):
        nm = key[1]
        S += [f'.{nm}', '    JSR toK', f'    JSR {nm}_K', '    JMP toH']
    S += ['', '; stubs out of the kernel bank (kern calls xk_NAME)']
    for key in sorted(stubs_hk, key=lambda k: defs[k][1]):
        nm = key[1]
        S += [f'.xk_{nm}', '    JSR toH', f'    JSR {nm}', '    JMP toK']
    S += ['', '; stubs between the cold and kernel banks (cold calls xck_NAME, kern calls xkc_NAME)']
    for key in sorted(stubs_ck, key=lambda k: defs[k][1]):
        nm = key[1]
        S += [f'.xck_{nm}', '    JSR toK', f'    JSR {nm}_K', '    JMP toC']
    for key in sorted(stubs_kc, key=lambda k: defs[k][1]):
        nm = key[1]
        S += [f'.xkc_{nm}', '    JSR toC', f'    JSR {nm}_C', '    JMP toK']
    S += ['', '; stubs for calls to hidden entry points (NAME+k) across the banks']
    for key, off in sorted(off_c, key=lambda t: (defs[t[0]][1], t[1])):
        nm = key[1]; tag = ('p' if off > 0 else 'm') + str(abs(off))
        S += [f'.{nm}_{tag}', '    JSR toC', f'    JSR {nm}_C{off:+d}', '    JMP toH']
    for key, off in sorted(off_h, key=lambda t: (defs[t[0]][1], t[1])):
        nm = key[1]; tag = ('p' if off > 0 else 'm') + str(abs(off))
        S += [f'.xh_{nm}_{tag}', '    JSR toH', f'    JSR {nm}{off:+d}', '    JMP toC']
    # the busiest stubs go to the common area (KERN builds; gate/oracle/stubs-common.txt, tools/stubregs.py):
    # the bank switch inline, through a register that is dead there (or PHP/glue_a: 'P')
    SC = ['; generated by game/streams.py -- far-call stubs in the common area (gate/oracle/stubs-common.txt)']
    cfgp = os.path.join(os.path.dirname(os.path.abspath(src)), 'stubs-common.txt')
    if not os.path.exists(cfgp):
        cfgp = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'gate', 'oracle', 'stubs-common.txt')
    want = {}
    if KERN and os.path.exists(cfgp):
        for l in open(cfgp):
            l = l.split(';')[0].split()
            if len(l) >= 3:
                want[l[0]] = (l[1], l[2])
    def page(bank, r):
        if r == 'P':
            return ['    PHP', '    STA glue_a', f'    LDA #{bank}', '    STA &F4', '    STA ROMSEL_REG', '    LDA glue_a', '    PLP']
        return [f'    LD{r} #{bank}', f'    ST{r} &F4', f'    ST{r} ROMSEL_REG']
    used_tails = set()
    keep, moved = [], {}
    cur = None
    for l in S:
        if l.startswith('.') and l[1:] in want:
            cur = l[1:]; moved[cur] = []; continue
        if cur is not None and l.startswith('    '):
            moved[cur].append(l.strip()); continue
        cur = None
        keep.append(l)
    for nm, body in moved.items():
        ent, ret = want[nm]
        call = next(b for b in body if b.startswith('JSR') and not b.startswith('JSR to'))
        into = 'CBANK' if 'toC' in body[0] else ('KBANK' if 'toK' in body[0] else 'HBANK')
        back = {'JMP toH': 'HBANK', 'JMP toC': 'CBANK', 'JMP toK': 'KBANK'}[body[-1]]
        SC += [f'.{nm}'] + page(into, ent) + [f'    {call}']
        if ret == 'P':
            SC += [f'    JMP ret_P_{back}']; used_tails.add(back)
        else:
            SC += page(back, ret) + ['    RTS']
    for back in sorted(used_tails):
        SC += [f'.ret_P_{back}'] + page(back, 'P') + ['    RTS']
    open(os.path.join(out, 'exile-stubs.6502'), 'w').write('\n'.join(keep) + '\n')
    open(os.path.join(out, 'exile-stubsc.6502'), 'w').write('\n'.join(SC) + '\n')
    # ---- reports -------------------------------------------------------------------------
    with open(os.path.join(out, 'streams.txt'), 'w') as f:
        for k, (s, e) in enumerate(blocks):
            names = [x.label for i in range(s, e) for x in stmts[i] if x.label and not LMLABEL.match(x.label) and scope_of[i] == 0]
            f.write(f'{k:4d} {s + 1:6d}-{e:6d} {area[k]:6s} {"code" if is_code[k] else "data"} '
                    f'{"falls" if falls[k] else "     "} {" ".join(names[:4])}\n')
    json.dump({'blocks': [{'start': s + 1, 'end': e, 'area': area[k], 'code': is_code[k], 'falls': falls[k],
                           'names': [x.label for i in range(s, e) for x in stmts[i] if x.label]}
                          for k, (s, e) in enumerate(blocks)],
               'refs': xrefs}, open(os.path.join(out, 'xrefs.json'), 'w'))
    print(f'streams: {len(blocks)} blocks; ' + ', '.join(f'{a} {area.count(a)}' for a in AREAS)
          + f'; stubs: {len(stubs_c) + len(off_c)} into cold, {len(stubs_h) + len(off_h)} out of cold'
          + f', {len(stubs_k)} into kern, {len(stubs_hk)} out of kern')
    if errors:
        print(f'streams: {len(errors)} errors')
        for e in errors[:400]:
            print('  ' + e)
        return 1
    return 0


if __name__ == '__main__':
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    sys.exit(build(sys.argv[1], sys.argv[2], sys.argv[3:]))
