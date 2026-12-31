#!/usr/bin/env python3
"""start.py SET SHOWN...: gate/glitch/start.sh's verdict (TREE= the build's name).  Every pair of writes that changes the start: how far the nearest taking of it is before and after the pair (us), for the latest and the earliest place a ULA may take it.  In the band, 10 us either side of a taking or across it:
the ordinary write of every field: a fault, always.  A jump's (its pair is written again a line later by tile/jsync.6502 pj_go: told by the instructions, not by the line), or anybody else's: allowed only if BOTH hold (the coordinator's ruling, 2026-12-25), each tried in the emulator for that very event:
  1. the field that begins at that taking is dark, every pixel of it as displayed (313 lines of 1,024), with the start taken as the old value, the new one, and both torn pairs (four runs, the start forced);
  2. no byte of the start is written within 10 us of the next taking, and the first field with anything lit after it is shown from the start the program wrote.
How many used the exception, and each one, is printed.  The MOS's own mode changes (instructions from &C000 on, the disc's session alone) are listed, and fail if their field or the next is lit.  SHOWN: sets made by a ULA that takes it early: fields shown from another start than written"""
import sys, os, re, time, subprocess, collections; from margin import rows
R = os.path.dirname(os.path.abspath(__file__)) + '/../..'; L = (768, 832, 1023); G = 160      # (ticks of 1/16 us: 10 us)
S = sys.argv[1].rstrip('/'); TREE = os.environ.get('TREE', ''); LOOPS = os.environ.get('LOOPS', '900'); bad = 0; fr = {0: [1e9, 1e9, 0], 1: [1e9, 1e9, 0]}; ot = collections.Counter(); notes = []; EV = []
T = f'{R}/build/stage/bench/tree-{TREE}'; PJ = {int(m[2]) for m in re.finditer(r"'(pj_go)':(\d+)L?", open(T + '/build/pf/symbols.txt').read())}; PJ = {a + o for a in PJ for o in (6, 12)}      # (pj_go: JSR, LDA, STA &FE02 at +6, LDA, STA &FE03 at +12)
addr = lambda a, b: (b & 63) << 9 | (a & 0xE0) << 1
def log(d):
    W, F = [], {}
    for x in open(d + '/w.txt'):
        x = x.split()
        if x[0] == 'W': W.append(tuple(map(int, x[1:])) + ((-1,) if len(x) == 7 else ()))
        elif x[0] == 'F': F[int(x[1])] = int(x[3])
    return W, F
def variants(l, first, old, new):          # the four starts, each in a run of its own: the lit pixels of field `first`
    V = {'the old start': old, 'the new one': new, 'torn, &FE02 new': (new[0], old[1]), 'torn, &FE03 new': (old[0], new[1])}; base = [x for x in open(f'{S}/{l}/cmds.txt').read().split('\n') if x.split(' ')[0] in ('fault', 'inject')]; P = {}
    for k, (a, b) in V.items():
        O = f'{S}/{l}/f{first}-{addr(a, b):04x}'
        if not os.path.exists(O + '/w.txt') or not os.path.exists(O + '/ok'):
            while subprocess.run(['bash', '-c', f'. {R}/bench/env.sh; [ "$(emu 1)" != 0 ]']).returncode: time.sleep(1)
            P[O] = subprocess.Popen(['bash', '-c', f'. {R}/bench/env.sh; EG=elkx-s ELKLATCH=1023 {R}/gate/glitch/run.sh $(cd {S}/{l} && pwd)/f{first}-{addr(a, b):04x} {os.path.abspath(T)} $R/bench/pos-b2 {l.split("-")[0]} {LOOPS} "$@"; rm -f {O}/trace; touch {O}/ok', 'x'] + base + [f'force {first - 1} {addr(a, b):x}']); time.sleep(.5)
    for q in P.values(): q.wait()
    r = {}
    for k, (a, b) in V.items():
        O = f'{S}/{l}/f{first}-{addr(a, b):04x}'; F = log(O)[1]; g = {int(x.split()[0]): int(x.split()[15]) for x in open(O + '/g.txt') if len(x.split()) == 18}; r[k] = (F.get(first), g.get(first) in (addr(a, b), 0xffff))      # (lit; the forced start was the one shown, or nothing was fetched)
    return r
for l in sorted(os.listdir(S)):
    if not os.path.exists(f'{S}/{l}/w.txt') or (l != 'disc' and re.search(r'^f\d', l)): continue
    W, lit = log(f'{S}/{l}'); pre = {2: None, 3: None}; i = 0; g = {int(x.split()[0]): int(x.split()[15]) for x in open(f'{S}/{l}/g.txt') if len(x.split()) == 18} if os.path.exists(f'{S}/{l}/g.txt') else {}
    while i < len(W):
        a = W[i]; b = W[i + 1] if i + 1 < len(W) and W[i + 1][4] != a[4] and W[i + 1][0] - a[0] <= 1 else None; i += 2 if b else 1; q = [a] + ([b] if b else []); ch = any(pre[x[4]] is not None and pre[x[4]] != x[5] for x in q); was = dict(pre)
        for x in q: pre[x[4]] = x[5]
        if not ch: continue
        jump = a[6] in PJ or (i < len(W) and W[i][6] in PJ and (W[i][0] - a[0]) * 312 + W[i][2] - a[2] <= 3)
        t = [x[2] * 1024 + x[3] + (0 if x[0] == a[0] else (312 + a[1]) * 1024) for x in q]; e = (311 + a[1]) * 1024; ends = [e + h for h in L]; prev = [h - 1024 for h in L]      # this field's end; the one before
        torn = len(q) == 2 and any(t[0] < z <= t[1] for z in ends); after = min(z - max(t) for z in ends) if not torn else -1; since = min(t) - max(prev); frame = a[2] >= 300 and a[4] == 2 and not jump      # (2026-12-25: the game writes &FE02 first, every time; the MOS, in a mode change, &FE03: two of those a session on the way into the Supervisor, at any line: fin30's fell on 311)
        near = torn or abs(after) < G or min(abs(z - y) for z in ends + prev for y in t) < G
        if frame:
            m = fr[a[1]]; m[0] = min(m[0], after); m[1] = min(m[1], since); m[2] += 1
            if near: bad += 1; notes.append((l, a[0], a[2:], b and b[2:], 'torn' if torn else 'near', 'the ordinary write of a field: no exception'))
            continue
        ot['pairs'] += 1; ot["a jump's"] += jump
        if not near: continue
        ot['in the band'] += 1
        if l == 'disc' and a[6] >= 0xC000 or l == 'disc' and a[6] < 0: ot["the MOS's"] += 1; n = max((lit.get(a[0] + d, 0) for d in (0, 1)), default=0); bad += n > 0; notes.append((l, a[0], a[2:], b and b[2:], f"the MOS's, on the disc, {'dark: its field and the next, as shown' if not n else 'FAULT: %d pixels lit' % n}")); continue
        at_end = min(abs(z - y) for z in ends for y in t) < G or torn; first = a[0] + 1 if at_end else a[0]; old = (was[2], was[3]); new = (pre[2], pre[3]); tz = 0 if at_end else -1      # the field that begins at that taking
        why = []; v = variants(l, first, old, new) if None not in old else {}
        for k, (n, ok) in v.items():
            if not ok: why.append(f'{k}: not shown from it')
            elif n is None: why.append(f'{k}: the field was not logged')
            elif n: why.append(f'{k}: {n} pixels lit')
        if not v: why.append('no start before it is known')
        # 2: no write near the next taking (the end of field `first`), and the first lit field shown from the start in force
        par = next((x[1] for x in W if x[0] == first), a[1] ^ (first != a[0])); z2 = [(311 + par) * 1024 + h for h in L]; late = [x for x in W if x[0] in (first, first + 1) and min(abs(z - (x[2] * 1024 + x[3] + (0 if x[0] == first else (312 + par) * 1024))) for z in z2) < G]
        if late: why.append(f'a byte written within 10 us of the next taking: {late[0]}')
        D = f'{S}/{l}/f{first}-{addr(*new):04x}'; F2 = log(D)[1] if os.path.exists(D + '/w.txt') else {}; f1 = next((k for k in sorted(set(lit) | set(F2)) if k > first and (lit.get(k) or F2.get(k))), None); f1 = f1 if f1 is not None else next((k for k in range(first + 1, first + 40) if g.get(k, 0xffff) != 0xffff), None)
        if f1 is None: why.append('no field after it seen')
        else:
            st = dict(was); [st.__setitem__(x[4], x[5]) for x in W if (x[0], x[2] * 1024 + x[3]) < (f1, 0) and x[0] >= a[0]]; want = addr(st[2], st[3])
            if g.get(f1) != want: why.append(f'the first field after it, {f1}, is shown from &{g.get(f1, 0):04X}, not &{want:04X}')
        us = lambda y: min(((y - z) / 16 for z in ends + prev), key=abs); w = (l, a[0], f'line {a[2]} h {a[3]}, instruction &{a[6] & 0xffff:04X}', "a jump's" if jump else 'not a jump\'s', f'its bytes {us(t[0]):+.1f} and {us(t[-1]):+.1f} us from the nearest taking', f'field {first} begins there: start &{addr(*[x or 0 for x in old]):04X} -> &{addr(*new):04X}')
        if why: bad += 1; notes.append(('FAULT',) + w + tuple(why))
        else: ot['allowed: a dark field'] += 1; EV.append(w + ('dark, every pixel, from all four starts', f'the next taking clear; field {f1} shown from the start written'))
for p in (0, 1): m = fr[p]; print(f'the frame, {312 + p}-line fields: {m[2]} changes of the start; before the earliest taking (the last line\'s sync) at the least {m[0] / 16:.1f} us; after the latest one before, {m[1] / 16:.0f} us')
print('jumps, starts, mode changes:', dict(ot)); print(f'THE EXCEPTION (a dark field) was used by {len(EV)} events' + (':' if EV else ''))
for n in EV: print('  allowed:', *n, sep='; ')
for n in notes[:12]: print('  ', *n, sep='; ')
for d in sys.argv[2:]:
    n = o = 0
    for l, r in rows(d):
        for p, q in zip(r, r[1:]):
            if p[4] < 0 or p[7] < 0 or q[15] == 0xffff: continue
            n += 1; o += q[15] != ((p[7] & 63) << 9 | (p[4] & 0xE0) << 1)
    bad += o + (n < 20000); print(os.path.basename(d), f'{n} fields, {o} shown from another start than written')
print('START', 'PASS' if not bad and all(m[2] > 100 for m in fr.values()) else f'FAIL ({bad})'); sys.exit(bad > 0)
