#!/usr/bin/env python3
"""classdetail.py RUNDIR...: per class, from the events' birth contexts: the plot's view (columns 55/56, rows 16/18), the column
and vertical steps shown during the plot, which line loop stored the byte (the sheet loop q_st &84DD, the hot loops), the
plot's length in fields, persistence quartiles and how many events were never put right before the run ended."""
import sys, os, collections, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etclass as C
TPF = 400000

def main():
    ev = {}
    for d in sys.argv[1:]: ev.update(C.events(C.load(d)))
    by = collections.defaultdict(list)
    for k, es in ev.items(): by[k[2]].append(es)
    for cls in sorted(by):
        es = by[cls]; cw = collections.Counter(); lh = collections.Counter(); cs = collections.Counter(); vs = collections.Counter(); loop = collections.Counter(); plen = []
        pers = sorted(max(x['persist'] for x in q) for q in es); never = sum(1 for q in es if any(x.get('cleared') is None for x in q))
        for q in es:
            c = q[0]['ctx']; p = c.get('plot')
            if p:
                cw[p['clip'][1]] += 1; lh[p['clip'][3]] += 1; cs[c.get('cs')] += 1; vs[c.get('vs')] += 1
                if p.get('t_end'): plen.append((p['t_end'] - p['t0']) / TPF)
            pc = c['sp_pc']; loop['sheet' if pc in (0x84DD, 0x84DB) else 'hot' if 0x8400 <= pc < 0x84C8 else hex(pc)] += 1
        plen.sort(); q4 = lambda a, f: a[min(len(a) - 1, int(f * len(a)))] if a else None
        print(f'{cls}: {len(es)} events; view columns {dict(cw)}; view lines {dict(lh)}; column steps during the plot {dict(sorted(cs.items(), key=str))}; vertical steps {dict(sorted(vs.items(), key=str))}; '
              f'stored by {dict(loop)}; plot length in fields median {q4(plen, .5) and round(q4(plen, .5), 2)} 90% {q4(plen, .9) and round(q4(plen, .9), 2)}; persistence quartiles {q4(pers, .25)}/{q4(pers, .5)}/{q4(pers, .75)}/max {pers[-1]}; never put right {never}')

if __name__ == '__main__': main()
