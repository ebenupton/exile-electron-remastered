#!/usr/bin/env python3
"""flatten.py SRC OUT FLAG=VAL ...: resolve beebasm IF/ELIF/ELSE/ENDIF blocks whose conditions use only
the given flags (and literals); other conditionals are left as they are.  One-line IF ...:...:ENDIF is left."""
import re, sys
src, out = sys.argv[1], sys.argv[2]
flags = {k: int(v) for k, v in (a.split('=') for a in sys.argv[3:])}
def ev(expr):
    e = expr.split(';')[0].split('\\')[0].strip()
    names = set(re.findall(r'[A-Za-z_][A-Za-z_0-9%]*', e)) - {'AND', 'OR', 'NOT'}
    if not names or not names <= set(flags): return None
    py = re.sub(r'\bAND\b', ' and ', e); py = re.sub(r'\bOR\b', ' or ', py); py = re.sub(r'\bNOT\b', ' not ', py)
    py = py.replace('<>', '!=').replace('=', '==').replace('!==', '!=').replace('<==', '<=').replace('>==', '>=')
    return bool(eval(py, {}, flags))
res = []; stack = []        # entries: [known, taken_already, emitting, parent_emitting]
for line in open(src, encoding='latin-1'):
    m = re.match(r'^\s*(IF|ELIF|ELSE|ENDIF)\b(.*)$', line.rstrip('\n'))
    emitting = all(s[2] for s in stack)
    if m:
        kw, rest = m.group(1), m.group(2)
        if kw == 'IF':
            if re.search(r':\s*ENDIF\b', rest):          # one-liner
                if emitting: res.append(line)
                continue
            v = ev(rest) if emitting else False
            if not emitting: stack.append([True, True, False]); continue
            if v is None: stack.append([False, False, True]); res.append(line)
            else: stack.append([True, v, v])
            continue
        top = stack[-1]; outer = all(s[2] for s in stack[:-1])
        if kw == 'ELIF':
            if not top[0]:
                if outer: res.append(line)
                continue
            if top[1]: top[2] = False
            else:
                v = ev(rest)
                if v is None:               # the rest of the chain is not known: it becomes an IF of its own
                    if outer: res.append(line.replace('ELIF', 'IF', 1))
                    top[0] = False; top[1] = False; top[2] = True
                else:
                    top[1] = v; top[2] = v
            continue
        if kw == 'ELSE':
            if re.search(r':', rest) and not top[0]:
                if outer: res.append(line)
                continue
            if not top[0]:
                if outer: res.append(line)
                continue
            top[2] = not top[1]; top[1] = True
            continue
        if kw == 'ENDIF':
            stack.pop()
            if not top[0] and outer: res.append(line)
            continue
    if emitting: res.append(line)
assert not stack
open(out, 'w', encoding='latin-1').write(''.join(res))
print(len(res), 'lines')
