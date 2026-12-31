#!/usr/bin/env python3
"""exemplars.py RUNDIR...: for each class (etclass.py) the earliest event (by field) over the runs, with its bytes, the plot and the
steps around it, and the commands that replay it (ettrace.py) and draw it (etpic.py) -> RUNDIR0/exemplars.json, printed."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etclass as C

def main():
    dirs = sys.argv[1:]; best = {}
    for d in dirs:
        ev = C.events(C.load(d))
        for k, es in ev.items():
            cls = k[2]; f = k[1]
            if cls not in best or f < best[cls]['field']:
                e = es[0]; c = e['ctx']; p = c.get('plot')
                best[cls] = dict(run=d, field=f, loop=e['loop'], nbytes=len(es), regs=''.join(sorted({x['reg0'] for x in es})), persist=max(x['persist'] for x in es),
                                 addrs=[hex(x['addr'])[2:] for x in es][:12], cols=sorted({x['col'] for x in es}), lines=(min(x['line'] for x in es), max(x['line'] for x in es)),
                                 window=(e['x'], e['y']), slot=p and p['slot'], plot=p, pf=(c['pf_t'], hex(c['pf_pc']), c['pf_v']), sp=(c['sp_t'], hex(c['sp_pc'])),
                                 act=[x['act'] for x in es][:6], exp=[x['exp'] for x in es][:6], steps=c.get('steps_recent'), cover=c.get('cover'))
    out = {}
    for cls, b in sorted(best.items()):
        a = ','.join(b['addrs'][:4])
        b['trace'] = f'python3 gate/edgetest/ettrace.py {b["run"]} {a} {b["field"] - 12} {b["field"] + 2}' + (f' {b["slot"]}' if b['slot'] is not None else '')
        b['pic'] = f'python3 gate/edgetest/etpic.py {b["run"]} {b["field"]} {",".join(b["addrs"])} build/min/edgetest/png/{cls}.png'
        out[cls] = b
        print(f'{cls}: {b["run"]} field {b["field"]} loop {b["loop"]}: {b["nbytes"]} bytes {b["regs"]}, persist {b["persist"]}, window {b["window"]}, slot {b["slot"]}\n   {b["trace"]}\n   {b["pic"]}')
    json.dump(out, open(f'{dirs[0]}/exemplars.json', 'w'), indent=1)

if __name__ == '__main__': main()
