#!/usr/bin/env python3
"""profan.py NAME [TOP]: sums prof.sh's per-(slot, PC) profiles of the 108 windows (prof - prof0: from the fourth loop on) into
build/stage/bench/prof-NAME/sum-{rand,worst}.npy (and deletes the 16 MB dumps), then prints 2 MHz cycles a loop by context and routine."""
import sys, os, re, numpy as np
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))   # the repository
BS = ROOT + '/build/stage/bench'; H = ROOT + '/bench'
N = sys.argv[1]; TOP = int(sys.argv[2]) if len(sys.argv) > 2 else 45; D = f'{BS}/prof-{N}'; T = open(D + '/tree').read().strip()
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())} if os.path.exists(p) else {}
def wins(kind): return [tuple(map(int, e.split(':'))) for e in open(f'{H}/win-{kind}.txt').read().split()]
S = {}
for kind in ('rand', 'worst'):
    f = f'{D}/sum-{kind}.npy'
    if not os.path.exists(f):
        tot = np.zeros((16 * 65536, 2), np.float64); loops = 0; fields = 0
        for L, n in wins(kind):
            d = f'{D}/{L}'
            if not os.path.exists(d + '/prof.bin'): continue
            a = np.fromfile(d + '/prof.bin', '<u8').reshape(-1, 2).astype(np.float64); b = np.fromfile(d + '/prof0.bin', '<u8').reshape(-1, 2).astype(np.float64)
            tot += a - b; fl = np.fromfile(d + '/fields.bin', '<u2'); loops += len(fl) - 3; fields += fl[3:].sum()
        np.save(f, tot); np.save(f'{D}/meta-{kind}.npy', np.array([loops, fields]))
        for L, n in wins(kind):
            for x in ('prof.bin', 'prof0.bin'):
                if os.path.exists(f'{D}/{L}/{x}'): os.remove(f'{D}/{L}/{x}')
    S[kind] = (np.load(f), np.load(f'{D}/meta-{kind}.npy'))
G = sy(T + '/build/min/e/symbols.txt'); SP = sy(T + '/build/sp/symbols.txt'); PF = sy(T + '/build/pf/symbols.txt'); AX = sy(T + '/build/pf/aux-symbols.txt')
def table(sym, lo, hi):
    v = sorted((a, n) for n, a in sym.items() if lo <= a < hi and not re.match(r'^([LM][0-9A-F]{4})$', n))
    out = []; last = None
    for a, n in v:
        if a != last: out.append((a, n)); last = a
    return out
import bisect
def labs(fs): return {m.group(1) for f in fs for m in re.finditer(r'^\.(\w+)', open(ROOT + '/' + f, encoding='latin-1').read(), re.M)}
AXL = labs(['spr/ax.6502', 'spr/pa.6502', 'spr/axth.6502', 'spr/path.6502', 'spr/pl.6502'])
ENG = {m.group(1): int(m.group(2), 16) for m in re.finditer(r'^(\w+)\s*=\s*&([0-9A-Fa-f]+)', open(T + '/build/pf/engine.6502').read(), re.M)} if os.path.exists(T + '/build/pf/engine.6502') else {}
TB = {'main': table({**SP, **G}, 0, 0x8000), 4: table(G, 0x8000, 0xC000), 5: table({k: v for k, v in SP.items() if k not in AXL}, 0x8000, 0xC000), 6: table({**{'eng_' + k: v for k, v in ENG.items()}, **PF}, 0x8000, 0xC000), 7: table({**AX, **{k: v for k, v in SP.items() if k in AXL}}, 0x8000, 0xC000)}
NM = {4: 'game', 5: 'hot(SP)', 6: 'tile(PF)', 7: 'spr(AUX)'}
def name(slot, pc):
    if pc >= 0xC000: return ('MOS', 'MOS')
    key = 'main' if pc < 0x8000 else slot
    tb = TB.get(key)
    if not tb: return (str(key), '?')
    i = bisect.bisect_right(tb, (pc, '~')) - 1
    return ('main' if key == 'main' else NM.get(slot, str(slot)), tb[i][1] if i >= 0 else '?')
def agg(tot):
    nz = np.nonzero(tot[:, 0])[0]; reg = {}; rt = {}
    for k in nz:
        slot, pc = k >> 16, k & 0xFFFF; r, n = name(slot, pc); c = tot[k, 0] / 8.0
        if r == 'main': r = 'main<%s' % ('0500' if pc < 0x500 else '2800 cold' if pc < 0x2800 else '3000')
        reg[r] = reg.get(r, 0) + c; rt[(r, n)] = rt.get((r, n), 0) + c
    return reg, rt
R = {k: agg(S[k][0]) for k in S}
print(f"{N}: loops rand {S['rand'][1][0]:.0f} ({S['rand'][1][1] / S['rand'][1][0]:.3f} fields a loop), worst {S['worst'][1][0]:.0f} ({S['worst'][1][1] / S['worst'][1][0]:.3f})")
print("cycles a loop by context:            rand     worst")
keys = sorted(set(R['rand'][0]) | set(R['worst'][0]), key=lambda k: -R['worst'][0].get(k, 0))
for k in keys: print(f"  {k:28s} {R['rand'][0].get(k, 0) / S['rand'][1][0]:9.0f} {R['worst'][0].get(k, 0) / S['worst'][1][0]:9.0f}")
print(f"  {'total':28s} {sum(R['rand'][0].values()) / S['rand'][1][0]:9.0f} {sum(R['worst'][0].values()) / S['worst'][1][0]:9.0f}")
print("top routines (by worst windows):")
keys = sorted(set(R['rand'][1]) | set(R['worst'][1]), key=lambda k: -R['worst'][1].get(k, 0))[:TOP]
for k in keys: print(f"  {k[0]:10s} {k[1]:30s} {R['rand'][1].get(k, 0) / S['rand'][1][0]:9.0f} {R['worst'][1].get(k, 0) / S['worst'][1][0]:9.0f}")
