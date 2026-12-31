#!/usr/bin/env python3
"""mutcheck.py: the oracle's validation, part 3: faults put in on purpose must be found.  The control (the window still,
objects thrashing) is run twice: once to learn the window's place, then with three screen bytes exclusive-ored by the
emulator (ELKXET's `et POKE`, after a field's snapshot): a byte of the displayed window where no object is, a gap cell in a
displayed row (the margin), a byte of a held but hidden row.  Each must be reported, in its region, from the next field
until the end (nothing redraws a still window's cells)."""
import sys, os, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('ELKXET', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'build', 'min', 'edgetest', 'elkx-et-new'))
import etlib as L, etscen, etoracle

def run(pokes, tag, n=1200):
    sc = etscen.Scenario(201, still=True, nobj=(2, 3))
    em = L.Emu(tag, sc, n, pokes=pokes); out = f'{L.O}/runs/{tag}'; orc = etoracle.Oracle(em, out, ndump=0)
    geo = None
    for r in em.fields():
        orc.field(r); v = L.fvars(r)
        if r.field == 400: geo = (v['pf_x'], v['pf_y'], v['pa0'])
    em.finish(); s = orc.finish()
    return geo, s, [json.loads(l) for l in open(f'{out}/episodes.jsonl')]

def main():
    geo, s0, e0 = run([], 'mut0')
    x, y, pa = geo; top = y >> 3; H = y >> 4; k = (y & 15) >> 1
    at = lambda dc, line: 0x3000 + ((pa - 0x3000 + 8 * dc + 576 * ((line >> 3) - top)) % 0x5000) + (line & 7)
    w = at(2, y + 3)                         # (the window's top left corner: the objects are dealt about the edges, but at most 3)
    g = at(60, y + 40)                       # (a gap cell of a displayed row: the right margin)
    c = x + 30; rb = 2 * H if ((c >> 3) & 7) < k else 2 * H - 2
    hrow = rb + 19 if 8 * (rb + 19) > y + 127 else rb       # (a held row outside the window's lines)
    hb = at(30, 8 * hrow + 4)
    pokes = [(600, w, 0x15), (700, g, 0x2A), (800, hb, 0x3F)]
    geo2, s1, e1 = run(pokes, 'mut1')
    print(f'mutcheck: window {geo}; unpoked run: {s0["regbad"]} ({s0["episodes"]} episodes); poked run: {s1["regbad"]}')
    for f, a, xv in pokes:
        hits = [e for e in e1 if e['addr'] == a]
        print(f'  poke &{a:04X} ^ &{xv:02X} after field {f}: ' + ('; '.join(f'reported {e["reg0"]} from field {e["first"]} to {e["last"]} ({"never cleared" if e.get("cleared") is None else "cleared " + str(e["cleared"])})' for e in hits) or 'NOT REPORTED'))
    print(f'  border light (displayed frame): {s1.get("border_lit_fields", 0)} fields (unpoked {s0.get("border_lit_fields", 0)})')

if __name__ == '__main__': main()
