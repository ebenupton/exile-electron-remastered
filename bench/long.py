#!/usr/bin/env python3
"""long.py NAME [REF...] (REF: fin13 fin12): the long loops, set by set: windows, B2, B4, the playthrough in pieces, B1 (the whole recording: the same game in every build).  The longest, how many of 10 fields or more, the own worst 1%: none may be worse
than either reference's (the coordinator, 2026-12-24: 45 stalls of 11 to 30 fields on B1 were hidden by windows 15% better).  Teleports are left out: the loops with an sp_init in them or in the one before (i.bin), and everywhere those over 60 fields.
like (2026-12-25): B2's scenes on the measuring build (bench/likeset.sh), the same game in every build: in the others a faster build plays another course (72209: one's man falls down the shaft, the other's
stays on the ledge), so that a set WORSE there is to be looked at in this one.  The pieces have no reference set: their longest and count are held to the references' on B1.  "LONG PASS", exit 0."""
import sys, os, numpy as np
B = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/'; sys.path.insert(0, B + '../../../bench'); from flick import bl
N = sys.argv[1]; REF = sys.argv[2:] or ['fin13', 'fin12']
def loops(d):
    out = []
    for l in sorted(os.listdir(d)):
        f = f'{d}/{l}/fields.bin'
        if not os.path.isfile(f) or not os.path.getsize(f): continue
        a = np.fromfile(f, '<u2').astype(int); g, i = bl(f'{d}/{l}/g.bin', 1), bl(f'{d}/{l}/i.bin', 1); k = np.ones(len(a), bool); k[:3] = False   # (the restored start's first loops)
        if g is not None and i is not None and len(i[0]):
            G = g[0].astype(np.int64); m = min(len(a), len(G) - 1); w = np.round(np.diff(G) / 319500).astype(int)[:m]
            j = np.searchsorted(G, i[0].astype(np.int64)) - 1                                       # the loop each sp_init is in; fields.bin's loop is found by its length
            best = min(range(-2, 3), key=lambda s: np.abs(a[max(0, s):max(0, s) + m - 4] - w[max(0, -s):max(0, -s) + m - 4][:len(a[max(0, s):max(0, s) + m - 4])]).sum() if m > 10 else abs(s))
            for q in j: k[max(0, q + best):q + best + 2] = False
        k[1:][a[:-1] > 60] = False                                                                  # (the loop after a stop: its tail, 89 + 35 fields for 126)
        out += [(int(x), f'{l}:{n}') for n, x in enumerate(a) if k[n] and x <= 60]
    return out
def b1(n):
    f = f'{B}b1-{n}/fields.bin'
    if not os.path.isfile(f): return None
    return [(int(x), f'B1:{i}') for i, x in enumerate(np.fromfile(f, '<u2')) if x <= 60]
def fig(L): v = np.sort([x for x, _ in L])[::-1]; return int(v[0]), int((v >= 10).sum()), float(v[:max(1, len(v) // 100)].mean()), len(v)
def get(n, s):
    if s == 'B1': return b1(n)
    for d in {'windows': (f'w-{n}',), 'B2': (f'b2-{n}-log', f'b2-{n}'), 'B4': (f'b4-{n}-log', f'b4-{n}'), 'pieces': (f'pc-{n}',), 'like': (f'lk-{n}',)}[s]:
        if os.path.isdir(B + d): return loops(B + d)
def shared(s):                      # windows, B2: the loops that N and each reference play alike (bench/same.py): their figures, N's and the reference's
    import same; out = []
    for r in REF:
        a, b = ({'windows': 'w-%s', 'B2': 'b2-%s-log'}[s] % x for x in (r, N)); X, Y = [], []
        if not (os.path.isdir(B + a) and os.path.isdir(B + b)): continue
        for l in sorted(x for x in os.listdir(B + a) if x.isdigit()):
            try: (f, p), (g, q) = same.rd(a, l), same.rd(b, l)
            except Exception: continue
            m = min(len(f), len(g)); d = np.flatnonzero((p[:m] != q[:m]).any(1)); m = int(d[0]) if len(d) else m; c = (f[3:m] <= 60) & (g[3:m] <= 60); c[1:] &= c[:-1]; X.append(f[3:m][c]); Y.append(g[3:m][c])
        x, y = ([(int(v), '') for v in np.concatenate(z)] for z in (X, Y)); out.append((r, fig(y), fig(x)))
    return out
SEEN = {'72209': 'the fall down the shaft, which no earlier build plays: the same fall given to all three from loop 244 (NOTES 2026-12-25): 26 loops in 335 fields, the most 16 (fin13), 267, 17 (fin24), 258, 15 (E90)'}
bad = 0; miss = []; rb1 = [fig(x) for x in map(b1, REF) if x]
for s in ('windows', 'B2', 'B4', 'pieces', 'B1', 'like'):
    L = get(N, s)
    if not L: miss.append(s); continue
    a = fig(L); R = [fig(x) for x in (get(r, s) for r in REF) if x]; note = ''
    if R: lim = (min(r[0] for r in R), min(r[1] for r in R), min(r[2] for r in R)); ok = a[0] <= lim[0] and a[1] <= lim[1] and a[2] <= lim[2] + 0.005
    else: lim = (min(r[0] for r in rb1), min(r[1] for r in rb1), None); ok = a[0] <= lim[0] and a[1] <= lim[1]; note = " (B1's)"
    if not ok and s in ('windows', 'B2'):      # another course: judged by the loops both play, and every loop over the limit outside them must have been looked at (SEEN)
        q = shared(s); ok = bool(q) and all(u[0] <= v[0] and u[1] <= v[1] and u[2] <= v[2] + 0.005 for r, u, v in q); new = sorted({w.split(':')[0] for x, w in L if x > lim[0]} - set(SEEN)); ok = ok and not new
        note += ' (the shared course: ' + '; '.join(f'{u[3]} loops, longest {u[0]} ({v[0]}), 10 or more {u[1]} ({v[1]}), worst 1% {u[2]:.2f} ({v[2]:.2f} {r})' for r, u, v in q) + (f'; not looked at: {new}' if new else '; over the limit elsewhere: ' + str(sorted({w.split(":")[0] for x, w in L if x > lim[0]}))) + ')'
    bad += not ok; print(f"{s:8s} {a[3]:6d} loops: longest {a[0]:3d} ({lim[0]}), of 10 or more {a[1]:4d} ({lim[1]}), own worst 1% {a[2]:.2f}" + (f" ({lim[2]:.2f}, {100 * (a[2] / lim[2] - 1):+.1f}%)" if lim[2] else '') + f"{note}  {'ok' if ok else 'WORSE'}   " + ' '.join(f'{x}@{w}' for x, w in sorted(L, reverse=True)[:5]))
print(('LONG PASS' if not bad and not miss else 'LONG FAIL') + (f': {bad} sets worse' if bad else '') + (f'; no set: {miss}' if miss else '')); sys.exit(bool(bad or miss))
