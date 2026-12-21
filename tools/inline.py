#!/usr/bin/env python3
"""inline.py SRC XREFS OUT [--skip FILE] [--other FILE...] -- inline every routine that has a
single caller.

A JSR and its RTS cost 19 cycles on the Electron (the stack is main RAM, at 1 MHz), 12 on
the BBC Micro.  This pass moves the body of each routine that is called from exactly one
place to that place: the source stays Tom Seddon's disassembly in its order; the build
assembles the output (build/exile-inl.6502), which tools/streams.py then splits.

A routine NAME is inlined when all of this holds:
  - NAME is referenced once in all the sources (SRC and the --other files), by a `JSR NAME`
    alone on its line, in the same area as NAME (XREFS: tools/streams.py's blocks of SRC);
  - its body, from the label to the RTS that closes it (every branch and JMP inside it
    resolved), has no conditional assembly, data or equates, no JMP or branch to outside
    it, no RTI, BRK, TSX or TXS (a saved stack pointer returns to the saver's caller: see
    restore_stack_pointer), and as many pulls as pushes;
  - no label inside the body is referenced from outside it (other code often borrows a
    routine's RTS);
  - nothing falls into the routine: the statement before it is an RTS or a JMP (not data: an
    `equb $2C` skips into what follows it, and code follows a call's inline data);
  - the label is at brace depth 0 and is defined once; it is not one the harness or the
    tools use by name (they break on labels: KEEP), and not in the --skip file.

In the output the JSR line becomes the body.  The routine's last RTS goes (a label on it
stays, so branches to it now fall out of the body); any other RTS becomes a JMP to the
end.  `; Area:` tags stay where they were.  Writes OUT and OUT.map (the inlined routines
and their output line ranges, for --skip decisions when a branch no longer reaches).
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from streams import strip_comment, split_colons, idents, MNEM, BRANCH, LMLABEL  # noqa: E402

DATA = {'equb', 'equw', 'equd', 'equs', 'skip', 'align', 'incbin'}
COND = {'if', 'elif', 'else', 'endif', 'for', 'next', 'macro', 'endmacro'}
KEEP_FILES = ('harness', 'tools')


def keep_names(root):
    """Labels the harness and the tools use by name."""
    names = set()
    for d in KEEP_FILES:
        p = os.path.join(root, d)
        for f in sorted(os.listdir(p)) if os.path.isdir(p) else []:
            q = os.path.join(p, f)
            if os.path.isfile(q) and f.endswith(('.mjs', '.py')):
                t = open(q, errors='replace').read()
                names.update(re.findall(r'\b(?:P|PB|PC|O|S|e\.P|C\.P)\.([A-Za-z_][A-Za-z_0-9]*)', t))
                names.update(re.findall(r'[\'"]([a-z_][A-Za-z_0-9]{3,})[\'"]', t))
    return names


class Line:
    __slots__ = ('text', 'stmts', 'opens', 'closes', 'cond', 'tag')


def parse_line(text):
    ln = Line()
    ln.text, ln.stmts, ln.opens, ln.closes, ln.cond = text, [], 0, 0, False
    ln.tag = bool(re.match(r'^\s*;+\s*Area:', text))
    for part in split_colons(strip_comment(text)):
        p = part.strip()
        if not p:
            continue
        if p == '{':
            ln.opens += 1
            continue
        if p == '}':
            ln.closes += 1
            continue
        label = op = None
        arg = ''
        m = re.match(r'^\.([A-Za-z_][A-Za-z_0-9]*)\s*(.*)$', p)
        if m:
            label, p = m.group(1), m.group(2).strip()
        if p:
            me = re.match(r'^([A-Za-z_][A-Za-z_0-9]*)\s*=\s*(.+)$', p)
            if me and me.group(1).upper() not in MNEM:
                op, arg = '=', p
            else:
                w = p.split(None, 1)
                op, arg = w[0], (w[1].strip() if len(w) > 1 else '')
                if op.lower() in COND:
                    ln.cond = True
        ln.stmts.append((label, op, arg))
    return ln


WHY = {}
ONLY = set(os.environ['INLINE_ONLY'].split()) if os.environ.get('INLINE_ONLY') is not None else None   # (for bisecting)


def analyse(lines, others, area_of_label, keep, skip, start_at):
    """Find one routine to inline: (name, body start, body end, call line), or None."""
    n = len(lines)
    depth = [0] * (n + 1)
    for i, ln in enumerate(lines):
        depth[i + 1] = depth[i] + ln.opens - ln.closes
    defs = {}
    for i, ln in enumerate(lines):
        for label, op, arg in ln.stmts:
            if label:
                defs.setdefault(label, []).append(i)
    refs = {}                                  # name -> [(line, op, arg)]
    for i, ln in enumerate(lines):
        for label, op, arg in ln.stmts:
            if op:
                for nm in set(idents(arg)):
                    refs.setdefault(nm, []).append((i, op, arg))
    for nm in others:
        refs.setdefault(nm, []).append((-1, '?', '?'))

    def bare_rts(i):
        code = [st for st in lines[i].stmts if st[1]]
        return len(code) == 1 and code[0][1].upper() == 'RTS' and not lines[i].cond

    def area_at(i):
        j = i
        while j >= 0:
            for label, op, arg in lines[j].stmts:
                if label and label in area_of_label:
                    return area_of_label[label]
            j -= 1
        return None

    for name in sorted(defs, key=lambda k: defs[k][0]):
        if len(defs[name]) != 1 or name in keep or name in skip or name.startswith('p_'):
            continue
        if ONLY is not None and name not in ONLY:
            continue
        s = defs[name][0]
        if s < start_at or depth[s] != 0:
            continue
        r = refs.get(name, [])
        if len(r) != 1:
            continue
        ci, cop, carg = r[0]
        if ci < 0 or cop.upper() != 'JSR' or carg.strip() != name:
            continue
        cl = lines[ci]
        if len(cl.stmts) != 1 or cl.stmts[0][0] or cl.opens or cl.closes:
            WHY[name] = ''
            continue
        # the label must start its line's code (other labels on earlier lines are fine)
        if lines[s].stmts[0][0] != name:
            WHY[name] = 'the label must start its lines code (other labels on earlier lines are fine)'
            continue
        # nothing falls in: the statement before is RTS, JMP, RTI or data
        j = s - 1
        prev = None
        while j >= 0:
            if lines[j].cond:
                prev = ('?', 'cond')
                break
            code = [st for st in lines[j].stmts if st[1]]
            if code:
                prev = code[-1]
                break
            j -= 1
        if not prev or prev[1].upper() not in ('RTS', 'JMP', 'RTI'):   # (not data: `equb $2C` skips into what follows, and code follows a call's inline data)
            WHY[name] = 'nothing falls in: the statement before is RTS, JMP, RTI or data'
            continue
        # the body: to the RTS with no branch pending beyond it
        end, far, ok, bal, calls = None, s, True, 0, []
        i = s
        while i < n and ok:
            ln = lines[i]
            if ln.cond or ln.tag and False:
                ok = False
                break
            for label, op, arg in ln.stmts:
                if not op:
                    WHY[name] = 'the body: to the RTS with no branch pending beyond it'
                    continue
                u = op.upper()
                if op == '=' or op.lower() in DATA or u in ('RTI', 'BRK', 'TSX', 'TXS') or u not in MNEM:
                    ok = False
                    break
                if u in ('PHA', 'PHP'):
                    bal += 1
                if u in ('PLA', 'PLP'):
                    bal -= 1
                if u in BRANCH or u == 'JMP':
                    t = arg.strip()
                    if not re.match(r'^[A-Za-z_][A-Za-z_0-9]*$', t) or len(defs.get(t, [])) != 1:
                        ok = False
                        break
                    tl = defs[t][0]
                    if u == 'JMP':
                        continue                # classified once the end is known
                    if bare_rts(tl) and not (s <= tl <= i):
                        continue                # a borrowed RTS elsewhere: becomes a branch to the end
                    if tl < s:
                        ok = False
                        break
                    far = max(far, tl)
                if u == 'JSR':
                    jt = defs.get(arg.strip(), [])
                    if arg.strip() == name or (len(jt) == 1 and jt[0] >= s):
                        calls.append(jt[0] if jt else s)   # a call into the body itself?

            if not ok:
                break
            code = [st for st in ln.stmts if st[1]]
            if code and code[-1][1].upper() == 'RTS' and far <= i:
                end = i
                break
            if code and code[-1][1].upper() == 'JMP' and far <= i:
                end = i                         # ends by a jump: a tail call if it leaves the body
                break
            i += 1
        if not ok or end is None or bal != 0:
            WHY[name] = 'the body: to the RTS with no branch pending beyond it'
            continue
        if any(s <= c <= end for c in calls):
            WHY[name] = 'calls a label inside itself (which returns by the RTS that would go)'
            continue
        # the body's last statement leaves it (RTS, or a JMP out of it: a tail call)
        last = [st for st in lines[end].stmts if st[1]][-1]
        if last[1].upper() == 'JMP' and s <= defs[last[2].strip()][0] <= end:
            WHY[name] = 'ends in a jump back into itself'
            continue
        # a JMP must be the last statement of its line too
        if any(st[1] and st[1].upper() == 'JMP' and st is not lines[i].stmts[-1]
               for i in range(s, end + 1) for st in lines[i].stmts):
            WHY[name] = 'a JMP not last on its line'
            continue
        # a branch that left the body (to a borrowed RTS) must still be outside it


        # an RTS must be the last statement of its line (so it can be dropped or replaced)
        if any(st[1] and st[1].upper() == 'RTS' and st is not lines[i].stmts[-1]
               for i in range(s, end + 1) for st in lines[i].stmts):
            WHY[name] = 'an RTS must be the last statement of its line (so it can be dropped or replaced)'
            continue
        # a brace opened in the body closes just after it
        e = end
        if depth[end + 1] != 0:
            j = end + 1
            while j < n and not lines[j].stmts and not lines[j].closes and not lines[j].opens and not lines[j].cond:
                j += 1
            if j < n and lines[j].closes and not lines[j].stmts and depth[j + 1] == 0:
                e = j
            else:
                WHY[name] = 'a brace opened in the body closes just after it'
                continue
        if s <= ci <= e:
            WHY[name] = 'a brace opened in the body closes just after it'
            continue
        # no label of the body is used outside it
        leak = False
        for i in range(s, e + 1):
            for label, op, arg in lines[i].stmts:
                if label and label != name:
                    if len(defs[label]) != 1 or any(not (s <= ri <= e) for ri, _, _ in refs.get(label, [])):
                        leak = True
        if leak:
            WHY[name] = 'no label of the body is used outside it'
            continue
        # same area
        a1, a2 = area_of_label.get(name) or area_at(s), area_at(ci)
        if not a1 or a1 != a2 or a1 == 'none':
            WHY[name] = 'same area'
            continue
        return name, s, e, end, ci, {k: v[0] for k, v in defs.items() if len(v) == 1}
    return None


def clone(lines, name):
    """Replace each lone `JSR name` by the routine's body, braced.  The body runs from the label to
    the first RTS that no forward branch passes; it may hold only instructions (no data, IFs,
    stack pointer moves), branches inside itself, and JMPs or JSRs to anywhere but itself."""
    defs = {}
    for i, ln in enumerate(lines):
        for label, op, arg in ln.stmts:
            if label:
                defs.setdefault(label, []).append(i)
    if len(defs.get(name, [])) != 1:
        raise SystemExit(f'inline: clone {name}: not defined once')
    s = defs[name][0]
    end, far, i = None, s, s
    inner = set()
    while i < len(lines):
        ln = lines[i]
        if ln.cond:
            raise SystemExit(f'inline: clone {name}: conditional assembly in its body')
        for label, op, arg in ln.stmts:
            if label:
                inner.add(label)
            if not op:
                continue
            u = op.upper()
            if u not in MNEM or u in ('RTI', 'BRK', 'TSX', 'TXS', 'PHA', 'PLA', 'PHP', 'PLP'):
                raise SystemExit(f'inline: clone {name}: {op} in its body')
            if u in BRANCH:
                t = arg.strip()
                tl = [k for k in defs.get(t, []) if k >= s]
                if not tl:
                    raise SystemExit(f'inline: clone {name}: branch out of its body')
                far = max(far, min(tl))
        code = [st for st in ln.stmts if st[1]]
        if code and code[-1][1].upper() == 'RTS' and far <= i:
            end = i
            break
        i += 1
    if end is None:
        raise SystemExit(f'inline: clone {name}: no end')
    used = set()
    for k in range(s, end + 1):
        for label, op, arg in lines[k].stmts:
            if op:
                used.update(idents(arg))
    body = []
    for k in range(s, end + 1):
        ln = lines[k]
        if ln.tag or (ln.opens and not ln.stmts) or (ln.closes and not ln.stmts):
            continue                            # (the routine's own braces: the clone has its own)
        t = strip_comment(ln.text)
        m = re.match(r'^\.([A-Za-z_][A-Za-z_0-9]*)\s*(.*)$', t.strip())
        if m and m.group(1) not in used:
            t = '    ' + m.group(2)             # a label nothing in the body uses (the routine's name)
        code = [st for st in ln.stmts if st[1]]
        if code and code[-1][1].upper() == 'RTS':
            t = re.sub(r'\bRTS\b\s*$', '' if k == end else 'JMP p_clone_end', t.rstrip(), flags=re.I)
        if t.strip():
            body.append(t.rstrip())
    n = 0
    for k, ln in enumerate(lines):
        if len(ln.stmts) == 1 and not ln.stmts[0][0] and ln.stmts[0][1] and ln.stmts[0][1].upper() == 'JSR' \
                and ln.stmts[0][2].strip() == name and not (s <= k <= end) and not ln.opens and not ln.closes:
            ind = re.match(r'^\s*', ln.text).group(0)
            text = [f'{ind}{{                               ; a clone of {name} (tools/inline.py), was: {ln.text.strip()}'] + body
            if any('p_clone_end' in b for b in body):
                text.append('.p_clone_end')
            text.append(f'{ind}}}')
            ln.text = '\n'.join(text)
            n += 1
    # re-split the multi-line replacements
    flat = []
    for ln in lines:
        flat.extend(parse_line(t) for t in ln.text.split('\n'))
    lines[:] = flat
    return n


def main():
    args = sys.argv[1:]
    src, xrefs, out = args[0], args[1], args[2]
    skip, others, long_file, clones = set(), set(), None, []
    i = 3
    while i < len(args):
        if args[i] == '--skip':
            if os.path.exists(args[i + 1]):
                skip.update(open(args[i + 1]).read().split())
            i += 2
        elif args[i] == '--clone':
            if os.path.exists(args[i + 1]):
                clones = [w for l in open(args[i + 1]) for w in re.sub(r'#.*', '', l).split()]
            i += 2
        elif args[i] == '--long':
            long_file = args[i + 1]
            i += 2
        elif args[i] == '--other':
            t = open(args[i + 1]).read()
            others.update(idents(re.sub(r'[\\;].*', '', t)))
            i += 2
        else:
            raise SystemExit('inline: ' + args[i])
    raw = open(src).read().split('\n')
    head = next(k for k, l in enumerate(raw) if re.match(r'^\s*org\s+base_address', l, re.I))
    blocks = json.load(open(xrefs))['blocks']
    area_of_label = {}
    for b in blocks:
        for k in range(b['start'], b['end']):
            for label, op, arg in parse_line(raw[k]).stmts:
                if label:
                    area_of_label[label] = b['area']
    keep = keep_names(os.path.dirname(os.path.dirname(os.path.abspath(src))))
    lines = [parse_line(l) for l in raw]
    done = []
    while True:
        f = analyse(lines, others, area_of_label, keep, skip, head + 1)
        if not f:
            break
        name, s, e, end, ci, where = f
        body = []
        endlabel = f'p_{name}_end'
        used_end = False
        for k in range(s, e + 1):
            ln = lines[k]
            if ln.tag:
                continue
            t = ln.text
            code = [st for st in ln.stmts if st[1]]
            extra = None
            if code and code[-1][1].upper() == 'JMP' and not (s <= where[code[-1][2].strip()] <= end):
                # a tail call: the callee's RTS now returns here
                m = re.match(r'^(.*?)\bJMP\b(.*)$', strip_comment(t), re.I)
                t = m.group(1) + 'JSR' + m.group(2) + ' ' + t[len(strip_comment(t)):]
                if k != end:
                    extra = re.match(r'^\s*', t).group(0) + 'JMP ' + endlabel
                    used_end = True
            elif code and code[-1][1].upper() in BRANCH and not (s <= where[code[-1][2].strip()] <= end):
                # a branch to an RTS borrowed from elsewhere: to the end
                cs = strip_comment(t)
                j = cs.rindex(code[-1][2].strip())
                t = cs[:j] + endlabel + cs[j + len(code[-1][2].strip()):] + ' ' + t[len(cs):]
                used_end = True
            if code and code[-1][1].upper() == 'RTS':
                # drop the RTS (the body's last) or make it a jump to the end
                m = re.match(r'^(.*?)\bRTS\b(.*)$', strip_comment(t), re.I)
                pre, cm = m.group(1), t[len(strip_comment(t)):]
                if k == end:
                    t = (pre.rstrip() + ' ' + cm).rstrip() if pre.strip() else ''
                    if not pre.strip() and cm.strip():
                        t = '    ' + cm.strip()
                else:
                    t = pre + 'JMP ' + endlabel + ' ' + cm
                    used_end = True
            body.append(t)
            if extra:
                body.append(extra)
        ind = re.match(r'^\s*', lines[ci].text).group(0)
        new = [f'{ind}; Inlined here (tools/inline.py): {name}, the one caller of it: {lines[ci].text.strip()}'] + body
        if used_end:
            new.append('.' + endlabel)
        new.append(f'{ind}; (end of {name})')
        new_lines = [parse_line(t) for t in new]
        tags = [lines[k] for k in range(s, e + 1) if lines[k].tag]
        gone = [parse_line(f'; ({name}: inlined at its one caller)')] + tags
        if ci < s:
            lines = lines[:ci] + new_lines + lines[ci + 1:s] + gone + lines[e + 1:]
        else:
            lines = lines[:s] + gone + lines[e + 1:ci] + new_lines + lines[ci + 1:]
        done.append(name)
    # clones: each routine named in the clone file is copied to every lone `JSR NAME`, in braces
    # (its inner labels local).  It stays where it is, for its other entries and tail calls.
    ncl = 0
    for name in clones:
        ncl += clone(lines, name)
    if clones:
        lines = [parse_line(l.text) for l in lines]
        print(f'inline: {ncl} calls replaced by clones of {" ".join(clones)}')
    # branches that no longer reach (src/inline-long.txt, kept by tools/inlfix.py): each becomes
    # the opposite branch over a JMP.  A key is LABEL+N: the Nth line after the label's.
    longs = set(open(long_file).read().split()) if long_file and os.path.exists(long_file) else set()
    INV = {'BCC': 'BCS', 'BCS': 'BCC', 'BEQ': 'BNE', 'BNE': 'BEQ', 'BMI': 'BPL', 'BPL': 'BMI', 'BVC': 'BVS', 'BVS': 'BVC'}
    if longs:
        outl, last, cnt, nl = [], None, 0, 0
        for l in lines:
            for label, op, arg in l.stmts:
                if label:
                    last, cnt = label, -1
            cnt += 1
            key = f'{last}+{cnt}'
            code = [st for st in l.stmts if st[1]]
            if key in longs and len(code) == 1 and code[0][1].upper() in INV and not code[0][0]:
                ind = re.match(r'^\s*', l.text).group(0)
                nl += 1
                outl.append(parse_line(f'{ind}{INV[code[0][1].upper()]} p_long_{nl}          ; (tools/inline.py: was {l.text.strip()}: out of reach)'))
                outl.append(parse_line(f'.p_longj_{nl}'))
                outl.append(parse_line(f'{ind}JMP {code[0][2].strip()}'))
                outl.append(parse_line(f'.p_long_{nl}'))
            else:
                outl.append(l)
        lines = outl
        print(f'inline: {nl} branches made branch-over-JMP')
    open(out, 'w').write('\n'.join(l.text for l in lines))
    # the map: each inlined routine's output line range
    pos = {}
    for k, l in enumerate(lines):
        m = re.match(r'^\s*; Inlined here \(tools/inline.py\): (\w+),', l.text)
        if m:
            pos[m.group(1)] = k + 1
    open(out + '.map', 'w').write(''.join(f'{pos.get(nm, 0)} {nm}\n' for nm in done))
    print(f'inline: {len(done)} routines inlined at their one caller')
    if os.environ.get('INLINE_WHY'):
        for k, v in sorted(WHY.items()):
            print(f'  not {k}: {v}')


if __name__ == '__main__':
    main()
