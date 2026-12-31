#!/usr/bin/env python3
"""coldhandlers.py PROFILED NOW : the object handlers whose entry is in main memory in tree-NOW (a snapshot), with the bytes of the blocks their
entry is tied to (tools/climb.py's clusters, tree-PROFILED's profile), calls a loop in the windows, and the 1 MHz clock's extra cycles a call: measured
over all the group's calls in the windows, else at most: every instruction of the cluster once."""
import sys, re, json
prof, now = sys.argv[1:3]; sys.argv = ['climb.py', prof, 'none']; R = __file__.rsplit('/tools/', 1)[0]
src_ = open(R + '/tools/climb.py').read().replace('__file__', repr(R + '/tools/climb.py')); exec(src_.split("if __name__ == '__main__':")[0])
N = {m[1]: int(m[2]) for m in re.finditer(r"'(\w+)':(\d+)L?", open(f'{R}/build/stage/bench/tree-{now}/build/min/e/symbols.txt').read())}
hs = sorted(set(re.findall(r'LO\((handle_\w+|\w+)\)', open(R + '/game/exile.6502', encoding='latin-1').read())) & set(N)); rows = []; seen = {}
own = {n: k for k, b in enumerate(B) for n in b['names']}; cof = {k: c for c in cl for k in c['blocks']}
for h in hs:
    if not h.startswith('handle_') or N[h] >= 0x8000 or h not in own: continue
    c = cof.get(own[h]);
    if c is None: continue
    a = names[own[h]]; e = EX[:, ix[S[h]]] / NL if h in S else 0 * NL; ran = e.sum() > 0
    stat = 0.
    for k in c['blocks']:
        p, n = order[k]; q = p
        while q < p + n:
            op = mem(q); b2 = mem(q + 2) if LEN[op] == 3 else 0xFF; sl = slow(op, 0, b2); stat += 2 * BUS[op] - (BUS[op] + 1.5 * sl if sl else BUS[op]); q += LEN[op]
    rows.append((id(c), h, c['bytes'], e[KD == 'worst'].mean(), e[KD == 'rand'].mean(), (c['pen'] * NL).sum() / (e * NL).sum() if ran else None, stat, (c['pen'] * NL).sum()))
g = {}
for r in rows: g.setdefault(r[0], []).append(r)
for k, q in g.items(): w = sum((EX[:, ix[S[r[1]]]]).sum() for r in q if r[1] in S); g[k] = [r + (w,) for r in q]
print('| handlers (one linked group a row) | bytes | calls a loop, worst / random windows | extra cycles a call |\n|---|---|---|---|')
tb = 0
for q in sorted(g.values(), key=lambda q: -q[0][2]):
    tb += q[0][2]; w = sum(r[3] for r in q); d = sum(r[4] for r in q); m = [r for r in q if r[5] is not None]
    calls = sum((r[3] + r[4]) for r in q); cost = f"{min(q[0][7] / q[0][8], q[0][6]):.0f}" if m else f"at most {q[0][6]:.0f} (never ran)"
    print(f"| {', '.join('`' + r[1] + '`' for r in q)} | {q[0][2]} | {w:.3f} / {d:.3f} | {cost} |")
print(f'\n{len(rows)} handler entries in {len(g)} groups, {tb} bytes.')
