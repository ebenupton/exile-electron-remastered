#!/usr/bin/env python3
"""mkfeat.py TREE DUMP OUTDIR [CBDIR]: the emulator commands (OUTDIR/cmds.txt, for prun.sh) for the survey runs: cycles by bucket at every
process_keys (cb -> OUTDIR/cb.bin; the bucket map and its names in CBDIR (default OUTDIR): cbmap.bin, cbnames.json), the engine's
state at every process_keys (blog 0 -> st.bin: the shared page &2F00-&2F7F, the tile bank's window PF_X (16 bytes), the particles'
last index kp_n), the ops' starts and ends (blog 1, 2 -> s.bin, e.bin: as bench/mkblog.py's) and the publishes (blog 3 -> p.bin).
Buckets: the game's code by address chunk (game bank 128 bytes, main memory's cold pass 256), the engine's by source file (tile/pf.6502
by 256 bytes), with the wait's spin (sd_w), the line jobs and the slots' code apart."""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import symtab
T, D, O = sys.argv[1:4]; CB = sys.argv[4] if len(sys.argv) > 4 else O
tab = symtab.load(T, D)
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
S = sy(T + '/build/sp/symbols.txt'); G = sy(T + '/build/min/e/symbols.txt'); h = lambda n: '%x' % n
if not os.path.exists(f'{CB}/cbmap.bin'):
    names = {0: 'unknown', 254: 'os', 255: 'irq-entry'}; ids = {}
    def bid(n):
        if n not in ids: ids[n] = len(ids) + 1; names[ids[n]] = n; assert ids[n] < 254, 'too many buckets'
        return ids[n]
    mp = bytearray(16 * 65536)
    def name(bank, a):
        x = tab.find(bank, a)
        if x is None: return f'{bank}.unlabelled'
        n, off, f = x; f = f.replace('build/min/e/', '').replace('.6502', '')
        if bank == '4':
            if f.startswith('exile-'): return 'game:%04X' % (a & ~255)
            return 'gameglue.' + f.split('/')[-1]
        if bank == 'M':
            if a < 0x100: return 'M.zp'
            if f.startswith('exile-'): return 'cold:%04X' % (a & ~511)
            return 'M.' + f.split('/')[-1]
        if bank == '5':
            if S['sd_w'] <= a < S['sw_x']: return 'hot.wait-spin'
            if 'kb_job' in S and S['kb_job'] <= a < S['kb_slot']: return 'hot.linejob'
            if 'kb_slot' in S and S['kb_slot'] <= a < S.get('kp_tend', S['kb_slot'] + 0x200): return 'hot.slots'
            if f.endswith('dx'): return 'hot.dx:%04X' % (a & ~1023)
            return 'hot.' + f.split('/')[-1]
        if bank == '6':
            if 'ek' in f: return 'tile.ek'
            if f.endswith('pf'): return 'tile.pf:%04X' % (a & ~511)
            return 'tile.' + f.split('/')[-1]
        if bank == '7':
            if f.endswith('pa'): return 'spr.pa:%04X' % (a & ~1023)
            return 'spr.' + f.split('/')[-1]
        return 'unknown'
    for a in range(0x8000): mp[a] = bid(name('M', a))
    for a in range(0xC000, 0x10000): mp[a] = 254
    for b in (4, 5, 6, 7):
        for a in range(0x8000, 0xC000): mp[(b << 16) | a] = bid(name(str(b), a))
    os.makedirs(CB, exist_ok=True); open(f'{CB}/cbmap.bin', 'wb').write(mp); json.dump(names, open(f'{CB}/cbnames.json', 'w'))
kb = tab.addr('kp_n'); kpn = f"{kb[0]}:{h(kb[1])}:1" if kb and kb[0] != 'M' else "r:0:1"
PFX = int(re.search(r'PF_X = &(\w+)', open(T + '/build/min/e/banks.6502').read()).group(1), 16)
L = [f"cb {O}/cb.bin {CB}/cbmap.bin 4 {h(G['process_keys'])} {h(S['sp_exec'])}:5",
     f"blog 0 {O}/st.bin 4 {h(G['process_keys'])} r:2f00:80,6:{h(PFX)}:10,{kpn}",
     f"blog 1 {O}/s.bin 5 {h(S['xe_slot'])} 5:{h(S['xe_k'])}:1,r:2f02:1,r:fb:1",
     f"blog 2 {O}/e.bin 5 {h(S['xr_7'])} 5:{h(S['xe_k'])}:1,r:2f02:1",
     f"blog 3 {O}/p.bin 5 {h(S['dw_mark'])} r:aa:1,5:{h(S['D_c'])}:10"]
open(f'{O}/cmds.txt', 'w').write("\n".join(L) + "\n")
