#!/usr/bin/env python3
"""ratio.py INSNS PROFILE [STUB]: the bytes-for-cycles exchange rate per bank.
A bank's byte is worth what it costs to free one: evict the rarely-entered routines to the kernel
bank behind a cross-bank stub (STUB cycles per entry).  Sorting routines by entries/loop*STUB/bytes
gives the eviction supply curve; the rate at N bytes freed is the marginal price there."""
import json, sys, collections
I = json.load(open(sys.argv[1]))['insns']; P = json.load(open(sys.argv[2]))['scenarios']['flight']
STUB = float(sys.argv[3]) if len(sys.argv) > 3 else 100.0
N = P['iterations']; EX = {k: v / N for k, v in P['execs'].items()}; CY = {k: v / N for k, v in P['pcs'].items()}
R = collections.defaultdict(lambda: dict(b=0, ent=0.0, cyc=0.0, seg=None, first=None))
for i in I:
    r = R[(i['seg'], i['routine'])]; r['seg'] = i['seg']; r['b'] += i['len']
    k2 = f"{'M' if i['seg']=='main' else i['seg']}:{int(i['addr'],16):04X}"
    r['cyc'] += CY.get(k2, 0)
    if i['label'] == i['routine'] and r['first'] is None: r['first'] = k2; r['ent'] = EX.get(k2, 0)
for seg in ('H', 'C'):
    rs = sorted(((v['ent'] * STUB / v['b'], n[1], v) for n, v in R.items() if v['seg'] == seg and v['b'] >= 8), key=lambda t: t[0])
    tot = 0; print(f"== bank {seg}: routines by eviction price (cycles/loop per byte, stub {STUB:.0f})")
    marks = [128, 256, 512, 1024, 2048]
    for pr, n, v in rs:
        tot += v['b']
        while marks and tot >= marks[0]: print(f"   -- {marks.pop(0)} bytes freed at price {pr:.4f}"); 
        if pr < 0.5 and tot < 2600: print(f"{pr:9.4f} {v['b']:5d} {tot:6d} ent {v['ent']:8.3f} cyc {v['cyc']:9.0f}  {n}")
