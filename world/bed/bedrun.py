#!/usr/bin/env python3
"""bedrun.py: run the sprite test bed (world/bed/README.md).
  BED_TAG=fg python3 world/bed/bedrun.py --seed N --fields F [--tag T] [--load max] [--modes ...] [--objmodes ...] [--nobj LO,HI]
         [--delay LO,HI] [--bigdelay P] [--particles P] [--pool all|bigsheet] [--regions 0,1,2,3] [--still] [--minutes M]
BED_TAG picks the build (mkbed.py --draw fg|irq [--tag]).  Writes build/min/stage/w1/bed/runs/TAG/: summary.json (with 'frame': the
frame oracle's tallies and the throughput), frames.csv (every wrong frame), episodes.jsonl (the edge test's DESIGN episodes),
dumps/, args.json."""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bedlib as L, bedscen, bedoracle

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--seed', type=int, default=1); ap.add_argument('--fields', type=int, default=5000); ap.add_argument('--tag', default=None)
    ap.add_argument('--still', action='store_true'); ap.add_argument('--modes', default=None); ap.add_argument('--objmodes', default=None)
    ap.add_argument('--nobj', default='6,16'); ap.add_argument('--delay', default='10,200'); ap.add_argument('--bigdelay', type=float, default=0.04)
    ap.add_argument('--particles', type=float, default=0.04); ap.add_argument('--minutes', type=float, default=0); ap.add_argument('--ndump', type=int, default=6)
    ap.add_argument('--pool', default='all'); ap.add_argument('--edges', default=None); ap.add_argument('--regions', default=None)
    ap.add_argument('--regjump', type=float, default=0.05); ap.add_argument('--load', default='normal')
    ap.add_argument('--pokes', type=int, default=0, help='the oracle\'s validation: N screen bytes exclusive-ored (seeded) at random fields')
    a = ap.parse_args()
    tag = a.tag or f'{L.TAG}-s{a.seed}'
    out = f'{L.W1}/runs/{tag}'; os.makedirs(out, exist_ok=True)
    json.dump(dict(vars(a), bed_tag=L.TAG, draw=L.DRAW, md5=L.SY['md5']), open(f'{out}/args.json', 'w'))
    regs = [bedscen.REGIONS[int(k)] for k in a.regions.split(',')] if a.regions else None
    sc = bedscen.Scenario(a.seed, still=a.still, modes=a.modes.split(',') if a.modes else None, objmodes=a.objmodes.split(',') if a.objmodes else None,
                          nobj=tuple(map(int, a.nobj.split(','))), delay=tuple(map(int, a.delay.split(','))), bigdelay=a.bigdelay, particles=a.particles,
                          pool=a.pool, edges=a.edges.split(',') if a.edges else None, regions=regs, regjump=a.regjump, load=a.load)
    import random; pr = random.Random(a.seed * 7 + 1); pokes = sorted((pr.randint(300, a.fields - 100), 0x3000 + pr.randrange(0x5000), pr.choice([0x11, 0x22, 0x44, 0x03, 0x30])) for _ in range(a.pokes))
    json.dump(pokes, open(f'{out}/pokes.json', 'w'))
    em = L.Emu(tag, sc, a.fields, pokes=pokes); orc = bedoracle.Oracle(em, out, ndump=a.ndump)
    t0 = time.time(); n = 0; stopped = False; last = None
    for r in em.fields():
        if isinstance(r, L.Pic):
            if last is not None: orc.frame(last, r)
            continue
        orc.field(r); last = r; n += 1
        if n % 20000 == 0:
            fs = orc.fstats; print(f'{tag}: field {r.field} loop {orc.loop}: {fs["frames"]} frames, {fs["wrong_frames"]} wrong; {dict(orc.fframes)}; {n / (time.time() - t0):.0f} fields/s', flush=True)
        if a.minutes and time.time() - t0 > 60 * a.minutes and not stopped:
            stopped = True; break
    if stopped: em.p.kill(); res = 'stopped (time)'
    else: res = em.finish()
    s = orc.finish(); s['result'] = res; s['wall_s'] = time.time() - t0; s['loops'] = orc.loop + 1
    json.dump(s, open(f'{out}/summary.json', 'w'), indent=1)
    F = s['frame']
    print(f'{tag} ({L.DRAW}): {res}; {n} fields, {F["frames"]} frames checked, {s["loops"]} loops, {s["wall_s"]:.0f} s')
    print(f'  wrong frames {F["wrong_frames"]} ({F["wrong_per_100k"]} per 100,000); late (N1) {F["late_frames"]} ({F.get("sslate_frames", 0)} of them read from a screen start the ULA took before it was written); map bytes unknown {F["unknown_bytes"]}')
    for c, d in F['classes'].items():
        if d['frames']: print(f'  {c:3}: {d["frames"]} frames ({d["frames_per_100k"]}/100k), {d["bytes"]} bytes, {d["episodes"]} episodes, persistence median {d["persist_median"]} p90 {d["persist_p90"]} max {d["persist_max"]} fields')
    T = F['throughput']; print(f'  throughput: {T["completed_per_field"]} requests completed a field ({T["requests_per_field"]} made), latency median {T["latency_fields_median"]} p90 {T["latency_fields_p90"]} max {T["latency_fields_max"]} fields; superseded {T["superseded"]}')
    if pokes:
        hit = {q[1] for q in pokes} & set(orc.bg_addrs); print(f'  pokes: {len(pokes)} screen bytes exclusive-ored; {len(hit)} of them seen as BG in a displayed frame; BG bytes not a poke: {len(set(orc.bg_addrs) - {q[1] for q in pokes})}')
    print(f'  DESIGN (the edge test\'s oracle on the ring): bad bytes by region {dict(orc.regbad)}; episodes {orc.nep}')

if __name__ == '__main__': main()
