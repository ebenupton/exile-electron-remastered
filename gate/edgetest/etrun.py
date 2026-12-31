#!/usr/bin/env python3
"""etrun.py: run the edge-thrash test.
  python3 gate/edgetest/etrun.py --seed N --fields F [--tag T] [--still] [--modes osc,walk,...] [--objmodes edge,static,...]
         [--nobj LO,HI] [--delay LO,HI] [--bigdelay P] [--particles P] [--minutes M]
Writes build/min/edgetest/runs/TAG/: summary.json, episodes.jsonl, fields.csv, dumps/*.npz, args.json.
--minutes M: stop after M minutes of wall-clock time (whichever comes first)."""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etlib as L, etscen, etoracle

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, default=1); ap.add_argument('--fields', type=int, default=5000); ap.add_argument('--tag', default=None)
    ap.add_argument('--still', action='store_true'); ap.add_argument('--modes', default=None); ap.add_argument('--objmodes', default=None)
    ap.add_argument('--nobj', default='6,16'); ap.add_argument('--delay', default='10,200'); ap.add_argument('--bigdelay', type=float, default=0.04)
    ap.add_argument('--particles', type=float, default=0.04); ap.add_argument('--minutes', type=float, default=0); ap.add_argument('--ndump', type=int, default=6)
    ap.add_argument('--pool', default='all'); ap.add_argument('--edges', default=None)
    a = ap.parse_args()
    tag = a.tag or f's{a.seed}'
    out = f'{L.O}/runs/{tag}'; os.makedirs(out, exist_ok=True)
    json.dump(vars(a), open(f'{out}/args.json', 'w'))
    sc = etscen.Scenario(a.seed, still=a.still, modes=a.modes.split(',') if a.modes else None, objmodes=a.objmodes.split(',') if a.objmodes else None,
                         nobj=tuple(map(int, a.nobj.split(','))), delay=tuple(map(int, a.delay.split(','))), bigdelay=a.bigdelay, particles=a.particles, pool=a.pool, edges=a.edges.split(',') if a.edges else None)
    em = L.Emu(tag, sc, a.fields); orc = etoracle.Oracle(em, out, ndump=a.ndump)
    t0 = time.time(); n = 0; stopped = False
    for r in em.fields():
        orc.field(r); n += 1
        if n % 20000 == 0:
            s = orc.stats; print(f'{tag}: field {r.field} loop {orc.loop}: {s["checked"]} checked; W {orc.regbad["W"]} H {orc.regbad["H"]} G {orc.regbad["G"]} g {orc.regbad["g"]}; episodes {orc.nep}; {n / (time.time() - t0):.0f} fields/s', flush=True)
        if a.minutes and time.time() - t0 > 60 * a.minutes and not stopped:
            stopped = True; break
    if stopped:
        em.p.kill(); res = 'stopped (time)'
    else: res = em.finish()
    s = orc.finish(); s['result'] = res; s['ledger'] = getattr(em, 'ledger', ''); s['wall_s'] = time.time() - t0; s['loops'] = orc.loop + 1
    json.dump(s, open(f'{out}/summary.json', 'w'), indent=1)
    print(f'{tag}: {res}; {n} fields ({s.get("checked", 0)} checked), {orc.loop + 1} loops in {s["wall_s"]:.0f} s; bad bytes by region {dict(orc.regbad)}; episodes {orc.nep}; '
          f'ideal-only bytes {s.get("ideal_only_bytes", 0)}; border lit fields {s.get("border_lit_fields", 0)}; display mismatched fields {s.get("disp_bad_fields", 0)}')
    print(json.dumps({k: v for k, v in s.items() if k != 'regbad'}))

if __name__ == '__main__': main()
