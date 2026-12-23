#!/usr/bin/env python3
"""zpcheck.py GRIND ENTRY[,ENTRY] ADDR[,ADDR...]: for zero-page bytes (hex) that a skipped call of ENTRY leaves
stale: (1) is the byte read before it is written on some path from ENTRY (then a later call would read the stale
value); (2) which instructions that may read it are NOT reachable from ENTRY (they would read it after a skip).
From insns.json: zp and zp,X / zp,Y operands (an indexed operand may touch any byte from its base up), (zp),Y
pointers.  A JSR's callee is followed; after it the byte is taken as still unwritten (pessimistic)."""
import sys, json, collections
G, ents, addrs = sys.argv[1], sys.argv[2].split(','), [int(x, 16) for x in sys.argv[3].split(',')]
I = [r for r in json.load(open(G + '/insns.json'))['insns'] if r['seg'] != 'BOOT']
by = {f"{r['seg']}:{r['addr']}": r for r in I}
order = sorted(I, key=lambda r: (r['seg'], int(r['addr'], 16)))
nxt = {}
for a, b in zip(order, order[1:]):
    if a['seg'] == b['seg'] and int(a['addr'], 16) + a['len'] >= int(b['addr'], 16): nxt[f"{a['seg']}:{a['addr']}"] = f"{b['seg']}:{b['addr']}"
STORE = {'STA', 'STX', 'STY'}; RMW = {'INC', 'DEC', 'ASL', 'LSR', 'ROL', 'ROR'}
def acc(r, b):
    """(reads b, definitely writes b)"""
    if r['mode'] not in ('zp', 'zpx', 'zpy', 'iny', 'inx') or r.get('pseudo') and r['mn'] != 'BIT': return False, False
    o = int(r['bytes'][2:4], 16)
    if r['mode'] == 'zp':
        if o != b: return False, False
        if r['mn'] in STORE: return False, True
        return True, r['mn'] in RMW
    if r['mode'] in ('iny', 'inx'): return (r['mode'] == 'iny' and b in (o, o + 1)) or r['mode'] == 'inx', False
    rg = (r.get('ranges') or {}).get('X' if r['mode'] == 'zpx' else 'Y', '?').split('≡')[0].strip()
    lo, hi = 0, 255
    try:
        if '..' in rg: lo, hi = [int(x) for x in rg.split()[0].split('..')]
        elif rg.startswith('{'):
            xs = [int(x[1:], 16) if x.startswith('$') else int(x) for x in rg.strip('{}').split(',')]
            return ((b - o) in xs and r['mn'] not in STORE), False
        elif rg.startswith('$'): lo = hi = int(rg[1:].split()[0], 16)
    except ValueError: pass
    if not (o + lo <= b <= o + hi): return False, False
    return r['mn'] not in STORE, False
def succ(k):
    r = by[k]; out = []
    if r['mn'] in ('RTS', 'RTI'): return out
    if r['mn'] == 'JMP': return [t for t in r.get('targets', [])]
    if r['mn'] == 'JSR': out += r.get('targets', [])
    elif r['mode'] == 'rel': out += r.get('targets', [])
    if k in nxt and r['mn'] != 'BRA': out.append(nxt[k])
    return out
lab = {r['label']: f"{r['seg']}:{r['addr']}" for r in I if r.get('label')}
for b in addrs:
    exposed = []; reach = set()
    for e in ents:
        seen = set(); st = [lab[e]]
        while st:
            k = st.pop()
            if k in seen or k not in by: continue
            seen.add(k); rd, wr = acc(by[k], b)
            if rd: exposed.append(by[k])
            if wr and not rd: continue
            if wr: continue
            st.extend(succ(k))
        st = [lab[e]]
        while st:
            k = st.pop()
            if k in reach or k not in by: continue
            reach.add(k); st.extend(succ(k))
    outside = [r for r in I if acc(r, b)[0] and f"{r['seg']}:{r['addr']}" not in reach]
    f = lambda rs: '; '.join(sorted({f"{r['file'].split('/')[-1]}:{r['line']} {r['text'].split(';')[0].strip()}" for r in rs})[:6]) + (f" (+{len(rs) - 6})" if len(rs) > 6 else '')
    print(f"&{b:02X}: read before written from the entry: {f(exposed) or 'never'} | readers not reachable from the entry: {f(outside) or 'none'}")
