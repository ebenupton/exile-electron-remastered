#!/usr/bin/env python3
"""fieldacct.py TREE TRACE [CYCLE]: the field of a big op, accounted for: from an instruction trace (bench/worst10's `itr`), every cycle between the window's exit (the display-end stub's PF_AFT, main/lwaft.6502) and the
next display end, in order: a row for each stretch of one routine; the op's own cycles by what they do (bytes written, blank bytes, columns, cell rows, set-up, queueing)."""
import re, sys, bisect, collections
T, F = sys.argv[1], sys.argv[2]; want = int(sys.argv[3]) if len(sys.argv) > 3 else None
sy = lambda p: {m[1]: int(m[2]) for m in re.finditer(r"'([\w.]+)':(\d+)L?", open(p).read())}
G, S, P = sy(T + '/build/min/e/symbols.txt'), sy(T + '/build/sp/symbols.txt'), sy(T + '/build/pf/symbols.txt')
tab = {5: sorted((v, k) for k, v in S.items() if 0x8000 <= v < 0xC000), 4: sorted((v, k) for k, v in G.items() if 0x8000 <= v < 0xC000), 6: sorted([(v, k) for k, v in P.items() if 0x8000 <= v < 0xC000] + [(G['pfa'], 'pfa')]), 0: sorted((v, k) for k, v in list(G.items()) + list(S.items()) if v < 0x3000)}
def nm(b, p):
    t = tab[0 if p < 0x8000 else b if b in tab else 6]; i = bisect.bisect(t, (p, '~')) - 1; return t[i][1] if i >= 0 else '?'
I = []; marks = []; fields = []
for ln in open(F):
    f = ln.split()
    if ln[0] == '#':
        if f[1] == 'm' and f[2] == 'xs': marks.append((int(f[3]), int(f[4], 16), int(f[6], 16), bytes.fromhex(f[7])))
        continue
    kv = dict(x.split('=') for x in f if '=' in x); I.append((int(f[0]), int(f[1], 16), int(kv['B'], 16), f[2], int(kv['c']), int(kv['I'])))
C = [i[0] for i in I]; pfa = [k for k, i in enumerate(I) if i[1] == G['pfa'] and i[2] == 6]; irq = [k for k, i in enumerate(I) if i[3] == 'IRQ']
ops = [m for m in marks if any(n >= 8 for n in m[3])]; print('large ops at', [(m[0], 'slot', m[1], 'xb', m[2]) for m in ops])
m = next((x for x in ops if x[0] == want), ops[0]); a = max(k for k in pfa if C[k] <= m[0]); e = min([k for k in irq if C[k] > C[a] + 3000] + [len(I) - 1]); st = {S['qu_st'], S['qd_st']}
x0 = bisect.bisect_left(C, m[0]); w = [k for k in range(a, len(I)) if I[k][1] in st and I[k][2] == 5]; end = next(k for k in range(x0, len(I)) if I[k][1] == S['xr_7'] and I[k][2] == 5 and I[k][5] == I[x0][5])
fw = next(k for k in w if k >= x0); lw = max(k for k in w if k < end); T0 = C[a]
def rows(i, j):
    o = []; 
    for k in range(i, j):
        q = (I[k][2] if I[k][1] >= 0x8000 else 0, nm(I[k][2], I[k][1]))
        if o and o[-1][0] == q: o[-1][1] += I[k][4]
        else: o.append([q, I[k][4], C[k] - T0])
    return o
print(f'window exit (pfa) at 0; the op (xe_slot) at {m[0] - T0}, its first write at {C[fw] - T0}, its last at {C[lw] - T0}, its end (xr_7) at {C[end] - T0}; display end at {C[e] - T0}')
print('\nfrom the exit to the first write:'); BN = {0: 'main', 4: 'game', 5: 'hot', 6: 'tile', 7: 'spr'}
for (b, n), c, t in rows(a, fw): print(f'  {t:6d} {BN[b]:5s} {n:14s} {c:5d}')
print('\nthe op, xe_slot to xr_7, by what it does:'); g = collections.Counter(); cnt = collections.Counter(); r = lambda lo, hi: range(S[lo], S[hi])
for k in range(x0, end):
    c0, p, b, o, c, d = I[k]
    if d != I[x0][5] or b != 5 and p >= 0x8000: g['interrupted (a display end)'] += c; continue
    if p in r('qu_ld', 'qu_s') or p in r('qd_ld', 'qd_s'): z = 'bytes: read, test, write'
    elif p in range(S['qu_s'], S['qu_s'] + 3) or p in range(S['qd_s'], S['qd_s'] + 4): z = 'bytes: the loop (DEY, BPL)'
    elif p in r('qu_y', 'qu_ld') or p in range(S['qu_s'] + 3, S['qd_y']) or p in r('qd_y', 'qd_ld') or p in range(S['qd_s'] + 4, S['qh_nc']): z = 'columns: the step'
    elif p in r('qg_u', 'pm_mg'): z = 'queueing jobs (qg_u, qg_c)'
    elif S['qn_q'] <= p < S['qn_d']: z = 'queueing jobs (qn_q)'
    elif p in r('qh_nc', 'ct_p') or p in range(S['qu_nx'], S['x_span']): z = 'cell rows: the step and operands'
    else: z = 'images: set-up and cuts (' + nm(5, p) + ')'
    g[z] += c
    if p in (S['qu_ld'], S['qd_ld']): cnt['bytes gone over'] += 1
    if p in st: cnt['bytes written'] += 1
    if p in (S['qu_y'], S['qd_y']): cnt['columns'] += 1
for z, c in g.most_common(): print(f'  {c:6d}  {z}')
print('  counts:', dict(cnt), '| all', sum(c for z, c in g.items() if 'interrupted' not in z)); print('\nfrom the last write to display end:')
for (b, n), c, t in rows(lw, e): print(f'  {t:6d} {BN[b]:5s} {n:14s} {c:5d}') if C[lw] < C[e] else None
