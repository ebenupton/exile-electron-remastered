#!/usr/bin/env python3
"""w10tab.py NAME [PREV]: the ten loops' table from w10one.sh's runs (build/stage/an-worst/w10-NAME/NN) -> stdout and
w10-NAME/result.json; with PREV the differences (from w10-PREV/result.json, else bench/worst10/ref-PREV.json)."""
import sys, os, json
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))   # the repository
W = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, W); import tan
R = ROOT; A = R + '/build/stage/an-worst'; NAME = sys.argv[1]; PREV = sys.argv[2] if len(sys.argv) > 2 else None
OUT = os.environ.get('W10OUT', f'{A}/w10-{NAME}'); T = f'{R}/build/stage/bench/tree-{NAME}'
DEAD = [int(l.split()[0].split(':')[0], 16) for l in open(ROOT + '/gate/dead-scratch.txt') if l[:1] not in '#\n']   # (docs/audits/dead-scratch.md)
def tnread(f, n):
    """the TN run's cb at main_loop: record k holds what ran from fetch k - 1 to fetch k -> the foreground's nominal cycles and instructions of iteration n"""
    d = open(f, 'rb').read(); p = 0; k = 0
    while p + 14 <= len(d):
        m = int.from_bytes(d[p + 12:p + 14], 'little'); p += 14; r = {}
        for q in range(m):
            e = d[p + 10 * q:p + 10 * q + 10]; r[e[0]] = (int.from_bytes(e[2:6], 'little'), int.from_bytes(e[6:10], 'little'))
        p += 10 * m
        if k == n + 1: return r.get(0, (0, 0))
        k += 1
    return None
res = {}
for ln in open(W + '/list.txt'):
    if ln.startswith('#') or not ln.strip(): continue
    f = ln.split(None, 5); NN, ident, L, N, tag = f[0], f[1], int(f[2]), int(f[3]), f[4]
    O = f'{OUT}/{NN}'; r = dict(id=ident, tag=tag)
    try:
        X = tan.Trace(T, O + '/dump.bin', O + '/trace.txt'); s = X.summary(); c = s['classes']
        import hashlib, re as _re
        _g = {m.group(1): int(m.group(2)) for m in _re.finditer(r"'(\w+)':(\d+)L?", open(T + '/build/min/e/symbols.txt').read())}; _d = X.dump; _a = _g['background_strip_cache_sprite'] - 0x8000
        _zp = bytearray(_d[:0xE0])
        for _k in (0x26, 0x6a, 0x6b, 0x67, 0x68, 0x8f, 0x90, 0x9b, 0x9c, 0x7d, 0x81, 0xa5, 0x4c, 0x4d, 0x4e, 0x57, 0x5e, 0x58, 0x59, 0x5a, 0x5b, 0x5c, 0x5d, 0x5f, 0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x66, *DEAD): _zp[_k] = 0   # (the bytes the gates except: stack pointers, pointers' pages, the plot's scratch)
        _blk = bytearray(_d[0x8000 + _a:0x8000 + _a + 0x383]); _gt = _g['game_time'] - 0x8000 - _a
        _blk[_gt:_gt + 4] = b'\0\0\0\0'   # (game_time counts real time: not the game's state; the gates leave it out too)
        r['state'] = hashlib.md5(bytes(_blk) + bytes(_zp)).hexdigest()[:8]   # (the game's state at the loop's start: the block and zero page)
        r.update(cycles=s['cycles'], fields=s['fields_crossed'], irqs=s['irqs'], logic=s['groups']['logic'], wait=s['groups']['wait'], tail=s['groups']['tail'], frame=s['groups']['frame+slots'],
                 pftail=c.get('pf.tail', 0), units=sum(c.get(k, 0) for k in ('unit.job', 'unit.part', 'unit.snd', 'unit.kbd', 'slot.pad')), logic_1mhz=s['logic_stretch'], classes=c)
    except Exception as e: r['error'] = repr(e)
    try:
        t = tnread(O + '/tn.cb', N); r['tn'] = t[0] if t else None; r['tn_instr'] = t[1] if t else None
    except Exception as e: r['tn'] = None
    res[NN] = r
json.dump(res, open(f'{OUT}/result.json', 'w'), indent=1)
prev = None
if PREV:
    for p in (f'{A}/w10-{PREV}/result.json', f'{W}/ref-{PREV}.json'):
        if os.path.exists(p): prev = json.load(open(p)); break
    if prev is None: print(f'no results for {PREV}')
def n(v): return '-' if v is None else f'{v:,}'
print(f"worst10 on tree-{NAME}" + (f" against {PREV}" if prev else "") + ": THE loop of each (main_loop to main_loop), real time; cycles are 2 MHz cycles; a field is 40,000")
print("fields: field boundaries crossed (and cycles / 40,000).  logic: foreground but the wait.  wait: the spin at sd_w.  tail: sp_exec to its RTI.")
print("frame+slots: the rest of the interrupt (of which pf tail: under PF_TAIL; units: the slots' units and pads).  TN logic: the foreground's nominal")
print("cycles (bus cycles + 1 for each 1 MHz one) of the same loop number on tree-NAMEv with the TN emulator: comparable across builds exactly.\n")
hd = f"{'id':<4}{'scene':<26}{'fields':>12}{'cycles':>10}{'logic':>9}{'wait':>8}{'tail':>9}{'frame+slots':>12}{'(pf tail':>10}{'units)':>9}{'TN logic':>10}"
print(hd)
tot = dict(cycles=0, logic=0, wait=0, tail=0, frame=0, tn=0, fields=0); ptot = dict(tot); same = 0
for NN, r in res.items():
    if 'error' in r: print(f"{NN:<4}{r['tag']:<26} ERROR {r['error']}"); continue
    print(f"{NN:<4}{r['tag']:<26}{r['fields']:>5} ({r['cycles'] / 40000:5.2f}){r['cycles']:>10,}{r['logic']:>9,}{r['wait']:>8,}{r['tail']:>9,}{r['frame']:>12,}{r['pftail']:>10,}{r['units']:>9,}{n(r['tn']):>10}")
    for k in tot: tot[k] += r.get(k) or 0
    if prev and NN in prev and 'error' not in prev[NN]:
        p = prev[NN]; d = lambda k: (r.get(k) or 0) - (p.get(k) or 0)
        print(f"{'':<4}{'  ' + PREV + ' -> ' + NAME:<26}{d('fields'):>+5} ({d('cycles') / 40000:+5.2f}){d('cycles'):>+10,}{d('logic'):>+9,}{d('wait'):>+8,}{d('tail'):>+9,}{d('frame'):>+12,}{d('pftail'):>+10,}{d('units'):>+9,}{(format(d('tn'), '+,') if r.get('tn') and p.get('tn') else '-'):>10}")
        if r.get('state') == p.get('state'): same += 1
        if r.get('state') != p.get('state'): print(f"{'':<4}{'  (the game state at the loop start differs from ' + PREV + chr(39) + 's: not the same loop of the same game)'}")
        for k in ptot: ptot[k] += p.get(k) or 0
print(f"{'sum':<30}{tot['fields']:>5} ({tot['cycles'] / 40000:5.1f}){tot['cycles']:>10,}{tot['logic']:>9,}{tot['wait']:>8,}{tot['tail']:>9,}{tot['frame']:>12,}{'':>19}{tot['tn']:>10,}")
if prev:
    pc = lambda k: f"{100 * (tot[k] - ptot[k]) / ptot[k]:+.2f}%" if ptot[k] else '-'
    print(f"{'sum, ' + PREV:<30}{ptot['fields']:>5} ({ptot['cycles'] / 40000:5.1f}){ptot['cycles']:>10,}{ptot['logic']:>9,}{ptot['wait']:>8,}{ptot['tail']:>9,}{ptot['frame']:>12,}{'':>19}{ptot['tn']:>10,}")
    print(f"the game's state at THE loop's start (block and zero page, but game_time and the gates' excepted bytes) is {PREV}'s in {same} of {len(res)} loops")
    print(f"{'change':<30}{tot['fields'] - ptot['fields']:>+5} {pc('fields'):>8}{pc('cycles'):>10}{pc('logic'):>9}{'':>8}{pc('tail'):>9}{pc('frame'):>12}{'':>19}{pc('tn'):>10}")
