#!/usr/bin/env python3
"""profann.py NAME OUTDIR: the assembled listings of tree-NAME with prof.sh's figures on every instruction (bench/profan.py NAME first: it makes the sums): 2 MHz cycles a loop and
executions a loop, in the worst windows and in the random ones.  An instruction is put to the bank whose image holds its bytes at its address (the hot and spr banks share a listing).
Out: OUTDIR/{game,hot,tile,spr,main}.txt, with the labels, and OUTDIR/routines.txt: by label, dearest first."""
import sys, os, re, json, numpy as np
R = '/Users/ebenupton/exile/port4'; N, O = sys.argv[1:3]; T = f'{R}/build/stage/bench/tree-{N}/build'; D = f'{R}/build/stage/bench/prof-{N}'; os.makedirs(O, exist_ok=True)
S = {}
for k in ('worst', 'rand'): S[k] = (np.load(f'{D}/sum-{k}.npy'), np.load(f'{D}/meta-{k}.npy')[0])
def rd(p): return open(p, 'rb').read() if os.path.exists(p) else b''
IMG = {4: rd(T + '/min/e/GAME.rom') or rd(T + '/min/e/GAME.bin'), 5: rd(T + '/min/e/SP.bin') or rd(T + '/sp/SP.bin'), 6: rd(T + '/min/e/PF.bin') or rd(T + '/pf/PF.bin'), 7: rd(T + '/min/e/AUX.bin') or rd(T + '/pf/AUX.bin')}
NM = {4: 'game', 5: 'hot', 6: 'tile', 7: 'spr'}; out = {k: [] for k in ('game', 'hot', 'tile', 'spr', 'main')}; rt = {}; used = set(); prov = {}
g = f'{R}/build/stage/grind/insns.json'
if os.path.exists(g):
    for r in json.load(open(g))['insns']: prov[(int(r['addr'], 16), r['bytes'][:2])] = (r['file'], r['line'], r['live_out'])
def fig(slot, pc):
    k = slot << 16 | pc; return [S[w][0][k, j] / S[w][1] / (8 if j == 0 else 1) for w in ('worst', 'rand') for j in (0, 1)]
LS = [('min/e/compile.txt', (4,)), ('sp/compile.txt', (5, 7)), ('pf/compile.txt', (6, 7)), ('pf/aux.txt', (7,)), ('pf/auxt.txt', (7,))]
for f, slots in LS:
    if not os.path.exists(f'{T}/{f}'): continue
    lab = []; cur = {}
    for l in open(f'{T}/{f}', encoding='latin-1'):
        m = re.match(r'^\.(\w+)', l)
        if m: lab.append(m[1]); continue
        m = re.match(r'^\s+([0-9A-F]{4})\s+((?:[0-9A-F]{2} )+)\s*([A-Z]{3}\b.*)$', l)
        if not m: continue
        pc = int(m[1], 16); b = bytes(int(x, 16) for x in m[2].split()); cand = [s for s in slots if IMG[s][pc - 0x8000:pc - 0x8000 + 1] == b[:1]] if pc >= 0x8000 else [None]
        if not cand: lab = []; continue
        s = max(cand, key=lambda s: (IMG[s][pc - 0x8000:pc - 0x8000 + len(b)] == b, S['worst'][0][s << 16 | pc, 1])) if cand[0] is not None else None
        if s is None:   # main memory: whatever bank was in
            v = np.zeros(4)
            for q in range(16): v += np.array(fig(q, pc))
            nm = 'main'; key = (0, pc)
        else: v = np.array(fig(s, pc)); nm = NM[s]; key = (s, pc)
        for x in lab: out[nm].append(f'.{x}'); cur[nm] = x
        lab = []
        if key in used: v = v * 0
        used.add(key); pv = prov.get((pc, '%02X' % b[0])) if nm in ('game', 'main') and f.startswith('min') else None
        out[nm].append(f'{pc:04X} {m[3].strip():24.24s} {v[0]:8.1f} {v[1]:8.2f} | {v[2]:8.1f} {v[3]:8.2f}' + (f'   {pv[0]}:{pv[1]} live after: {pv[2]}' if pv else ''))
        r = rt.setdefault((nm, cur.get(nm, '?')), np.zeros(4)); r += v
for k, v in out.items(): open(f'{O}/{k}.txt', 'w').write('address, instruction, WORST windows: cycles a loop, executions a loop | RANDOM windows: the same\n' + '\n'.join(v) + '\n')
tot = [sum(S[w][0][:, 0]) / 8 / S[w][1] for w in ('worst', 'rand')]; got = sum(rt.values())
with open(f'{O}/routines.txt', 'w') as h:
    h.write(f'cycles a loop, worst windows / random: all code {tot[0]:.0f} / {tot[1]:.0f}; matched to a listed instruction {got[0]:.0f} / {got[2]:.0f}\nbank, label, worst: cycles, entries-worth of executions | random\n')
    for (a, b), v in sorted(rt.items(), key=lambda x: -x[1][0]): h.write(f'{a:5s} {b:34s} {v[0]:9.0f} {v[1]:9.1f} | {v[2]:9.0f} {v[3]:9.1f}\n')
print(open(f'{O}/routines.txt').read()[:3500])
