#!/usr/bin/env python3
"""memaudit.py take SET SCENE | see SET...: bench/audset.sh's runs.  take: SCENE's profile and memory reduced: the instructions run (pc.npy: packed bits by slot and address) and the bytes unlike the image (diff.npy: place, value), and the big files taken away.  see: all scenes together: every byte of code or constant data that a run left changed"""
import sys, os, numpy as np
B = ('PF.bin', 'SP.bin', 'GAME.rom', 'AUX.bin'); SL = (6, 5, 4, 7)
def image(T, disc=False):          # what the loader leaves (0-7FFF main, then the banks); known: which bytes come from the image
    e = T + '/build/min/e/'; im, kn = np.zeros(0x18000, 'u1'), np.zeros(0x18000, bool); import re
    S = {a: int(b) for a, b in re.findall(r"'(\w+)':(\d+)L?", open(e + 'symbols.txt').read())}
    def put(a, d, k=True): d = np.frombuffer(d, 'u1'); im[a:a + len(d)] = d; kn[a:a + len(d)] = k
    lo = open(e + 'LOW.bin', 'rb').read(); put(S['low_start'], lo); put(S['snd_a_start'], open(e + 'SND.bin', 'rb').read()); put(S['snd_b_start'], open(e + 'SND1.bin', 'rb').read()); put(0x300, open(e + 'P3.bin', 'rb').read())
    for i, f in enumerate(B): put(0x8000 + 0x4000 * i, open(e + ('AUXD.bin' if disc and f == 'AUX.bin' else f), 'rb').read()[:0x4000])
    if disc: kn[0x14000 + 0x3000:0x14000 + 0x3020] = kn[0x14000 + 0x3400:0x14000 + 0x38E0] = False      # (the Supervisor's state, the position: main/ui.6502 AUX_CTL, AUX_P)
    return im, kn, S
if __name__ == '__main__' and sys.argv[1] == 'take':
    S, l = sys.argv[2:4]; D = f'{S}/{l}/'; m = np.fromfile(D + 'mem.bin', 'u1')
    if len(m) != 0x18000: print('no memory', l); sys.exit(1)
    im, kn, _ = image(open(S + '/tree').read().strip(), 'aud-disc' in S); d = np.flatnonzero((m != im) & kn); np.save(D + 'diff.npy', np.stack([d, m[d]]).astype('u4')); p = np.fromfile(D + 'prof.bin', '<u8').reshape(-1, 2) if os.path.exists(D + 'prof.bin') else np.zeros((1 << 20, 2), 'u8'); np.save(D + 'pc.npy', np.packbits(p[:, 1] > 0))      # (no profile: the disc's session: judged by the stores the other runs know)
    for f in ('mem.bin', 'prof.bin'): os.path.exists(D + f) and os.remove(D + f)
def listing(T, im):          # where instructions lie, by the assemblers' listings checked against the image: start -> length; and labels
    import re, bisect; ins = {}; lab = [[] for _ in range(5)]
    reg = lambda pc, s: pc if pc < 0x8000 else 0x8000 + 0x4000 * s + pc - 0x8000
    for f, sl in (('min/e/compile.txt', (2,)), ('sp/compile.txt', (1, 3)), ('pf/compile.txt', (0,)), ('pf/aux.txt', (3,)), ('pf/auxt.txt', (3,))):
        p = f'{T}/build/{f}'
        if not os.path.exists(p): continue
        blk = []; w = []; end = None          # (2026-12-25: a run of lines one after another in memory is judged whole, and goes to the bank whose bytes it is: a line alone went to every bank with the same first byte there, and a hot label named places in AUX: fin35's E96 moved those labels, and two known places came up as new)
        def close():
            if not blk: return
            sc = {s: np.mean([bool(reg(pc, s) + len(b) <= len(im) and (im[reg(pc, s):reg(pc, s) + len(b)] == b).all()) for pc, b, _, _ in blk]) for s in (sl if blk[0][0] >= 0x8000 else (0,))}; top = max(sc.values())
            for s in [s for s, v in sc.items() if v == top and v > .5]:
                k = 0 if blk[0][0] < 0x8000 else s + 1
                for pc, b, isop, names in blk:
                    a = reg(pc, s)
                    for x in names: lab[k].append((a, x))
                    if isop and im[a] == b[0]: ins[a] = len(b)
            blk.clear()
        for l in open(p, encoding='latin-1'):
            m = re.match(r'^\.(\w+)', l)
            if m: w.append(m[1]); continue
            m = re.match(r'^\s+([0-9A-F]{4})\s+((?:[0-9A-F]{2} ?)+)\s*(.*)$', l)
            if not m: continue
            pc = int(m[1], 16); b = np.array([int(x, 16) for x in m[2].split()], 'u1')
            if pc >= 0xC000: w = []; continue
            if pc != end: close()
            blk.append((pc, b, re.match(r'[A-Z]{3}\b', m[3]) is not None, w)); w = []; end = pc + len(b)
        close()
    for x in lab: x.sort()
    return ins, lab
STO = {0x8D: 3, 0x8E: 3, 0x8C: 3, 0xCE: 3, 0xEE: 3, 0x0E: 3, 0x4E: 3, 0x2E: 3, 0x6E: 3, 0x9D: 4, 0x99: 4, 0xDE: 4, 0xFE: 4, 0x1E: 4, 0x5E: 4, 0x3E: 4, 0x7E: 4}
if __name__ == '__main__' and sys.argv[1] == 'see':
    import collections, bisect
    T = open(sys.argv[2] + '/tree').read().strip(); im, kn, S = image(T); ins, lab = listing(T, im); body = {}
    for a, n in ins.items():
        for k in range(n): body[a + k] = (a, k)
    ch = collections.defaultdict(set); wh = collections.defaultdict(list); run = np.zeros(1 << 20, bool); n = 0
    for s in [q for q in sys.argv[2:] if q != '-v']:
        for l in sorted(os.listdir(s)):
            if not os.path.exists(f'{s}/{l}/diff.npy'): continue
            n += 1; d = np.load(f'{s}/{l}/diff.npy'); run |= np.unpackbits(np.load(f'{s}/{l}/pc.npy')).astype(bool)[:1 << 20]
            for a, v in d.T: ch[int(a)].add(int(v)); wh[int(a)].append(l)
    reg = lambda a: 0 if a < 0x8000 else (a - 0x8000) // 0x4000 + 1; adr = lambda a: a if a < 0x8000 else 0x8000 + (a - 0x8000) % 0x4000; nm = ('main', 'tile', 'hot', 'game', 'spr')
    def label(a): L = lab[reg(a)]; i = bisect.bisect_right(L, (a, '~')) - 1; return L[i][1] + (f'+{a - L[i][0]}' if a > L[i][0] else '') if i >= 0 else '?'
    ex = {}; ix = collections.defaultdict(list)           # the stores that were run: to one place; indexed
    for sl in range(16):
        k = SL.index(sl) if sl in SL else None
        for pc in np.flatnonzero(run[sl << 16:(sl + 1) << 16]):
            pc = int(pc); a = pc if pc < 0x8000 else (0x8000 + 0x4000 * k + pc - 0x8000 if k is not None and pc < 0xC000 else None)
            if a is None or im[a] not in STO: continue
            t = int(im[a + 1]) | int(im[a + 2]) << 8; ks = range(4) if pc < 0x8000 and t >= 0x8000 else [k]
            for q in ks:
                if t >= 0xC000 or (t >= 0x8000 and q is None): continue
                g = t if t < 0x8000 else 0x8000 + 0x4000 * q + t - 0x8000; (ex.setdefault(g, []).append(a) if STO[int(im[a])] == 3 else ix[g].append(a))
    G = collections.defaultdict(list)
    for a in sorted(ch):
        kind = 'OPCODE' if a in body and body[a][1] == 0 else 'operand' if a in body else 'data'; why = 'exact' if a in ex else None
        if not why:
            c = [(a - b, b) for b in range(max(0, a - 255), a + 1) if b in ix]; c = [x for x in c if reg(x[1]) == reg(a)]; why = ('indexed by ' + '/'.join(sorted({label(ix[x[1]][0]) for x in c})[:3]) + f' from {label(min(c)[1])}, +{min(c)[0]}') if c else 'NO STORE KNOWN'
        L = label(a); G[nm[reg(a)], kind, L.split('+')[0], why].append(a)
    print(f'{n} scenes; {int(run.sum())} instructions run; {len(ch)} bytes of the image left changed in some run')
    sel = [(k, v) for k, v in G.items() if k[1] == 'OPCODE' or (k[1] == 'operand' and k[3] != 'exact') or (k[1] == 'data' and 'NO STORE' in k[3])]
    c = collections.Counter((k[0], k[1], 'exact' if k[3] == 'exact' else 'indexed' if k[3].startswith('indexed') else 'no store known') for k, v in G.items() for _ in v); [print('  ', *k, v) for k, v in sorted(c.items())]
    cross = collections.defaultdict(list)        # data changed by an indexed store aimed at another label: P89's own sign
    for (m_, kd, L, why), v in G.items():
        if kd == 'data' and why.startswith('indexed'):
            for a in v:
                bs = {label(b).split('+')[0] for b in range(max(0, a - 255), a + 1) if b in ix and reg(b) == reg(a)}
                if S['background_strip_cache_sprite'] <= adr(a) < S['background_strip_cache_sprite'] + 0x383 and m_ == 'game': continue        # (the game's own state)
                if L not in bs: cross[m_, L, '/'.join(sorted(bs)[:3])].append(a)
    print('data changed that only stores aimed at another label could have reached:'); [print('   ', k[0], k[1], [f'{adr(a):04X}' for a in v[:4]], len(v), 'aimed at', k[2], '| scenes', len(wh[v[0]])) for k, v in sorted(cross.items())]
    print('to be looked at: code changed by no store to that very byte, opcodes changed, data with no store known:')
    KEY = lambda a, k: f'{k[0]} {k[1]} {label(a)}'; OKF = os.path.dirname(os.path.abspath(__file__)) + '/memaudit.ok'; keys = {KEY(a, k): a for k, v in sel for a in v if k[1] != 'data'} | {f'{m_} aimed-elsewhere {L} by {b}': v[0] for (m_, L, b), v in cross.items()} | {f'{k[0]} nostore {k[2]}': v[0] for k, v in sel if k[1] == 'data'}
    if os.environ.get('BLESS'): open(OKF, 'w').write('\n'.join(sorted(keys)) + '\n')
    ok = set(open(OKF).read().split('\n')) if os.path.exists(OKF) else set(); fam = tuple(x[:-1] for x in ok if x.endswith('*')); new = sorted(k for k in keys if k not in ok and not (fam and k.startswith(fam))); print(f'MEMAUDIT {"PASS" if n and not new else "FAIL"}: {n} runs, {len(keys)} changes of the kinds that have to be known, {len(new)} not known (gate/memaudit.ok)'); [print('    not known:', k, f'{adr(keys[k]):04X}') for k in new[:20]]
    if '-v' not in sys.argv and not os.environ.get('BLESS'): sys.exit(bool(new) or not n)
    for k, v in sorted(sel): print('  ', k[0], k[1], k[2], [f'{adr(a):04X}' for a in v[:6]], len(v), k[3], '| values', [f'{x:02x}' for x in sorted(ch[v[0]])[:5]], '| scenes', len(wh[v[0]]), wh[v[0]][0])
