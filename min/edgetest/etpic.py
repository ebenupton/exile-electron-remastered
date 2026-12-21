#!/usr/bin/env python3
"""etpic.py RUNDIR FIELD ADDR[,ADDR...] OUT.png [AFTER]: replay a run to FIELD + AFTER (default 4) and draw three panels: the
field before FIELD, FIELD (the bytes wrong), FIELD + AFTER; the crop is 24 byte columns and 64 lines about the addresses'
places at FIELD (mkpng.py draws: window edge grey, the given bytes outlined orange, undisplayed ring dimmed)."""
import json, sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etlib as L, etscen, mkpng
from PIL import Image

def main():
    d, F, addrs, out = sys.argv[1], int(sys.argv[2]), [int(a, 16) for a in sys.argv[3].split(',')], sys.argv[4]
    after = int(sys.argv[5]) if len(sys.argv) > 5 else 4
    a = json.load(open(f'{d}/args.json'))
    sc = etscen.Scenario(a['seed'], still=a['still'], modes=a['modes'].split(',') if a['modes'] else None, objmodes=a['objmodes'].split(',') if a['objmodes'] else None,
                         nobj=tuple(map(int, a['nobj'].split(','))), delay=tuple(map(int, a['delay'].split(','))), bigdelay=a['bigdelay'], particles=a['particles'],
                         pool=a.get('pool', 'all'), edges=a['edges'].split(',') if a.get('edges') else None)
    em = L.Emu(f'pic{os.getpid()}', sc, F + after + 1, stlog=False)
    ring = np.zeros(0x5000, np.uint8); keep = {}
    for r in em.fields():
        ring[r.delta['a'].astype(np.int64) - 0x3000] = r.delta['v']
        if r.field in (F - 1, F, F + after):
            v = L.fvars(r); keep[r.field] = (ring.copy(), v['pf_x'], v['pf_y'], v['pa0'])
        if r.field >= F + after: break
    em.p.kill()
    rg, x, y, pa = keep[F]
    pos = []
    for q in addrs:
        rel = (q - 0x3000 - (pa - 0x3000)) % 0x5000
        if rel > 0x5000 - 576 * 8: rel -= 0x5000
        dr = rel // 576; rem = rel % 576; dc = rem // 8
        if dc >= 64: dc -= 72; dr += 1          # (a gap cell near the window's left edge: the row below's left margin)
        pos.append((dc, (y >> 3) * 8 + dr * 8 + rem % 8 - y))
    cx = int(np.median([p[0] for p in pos])); cy = int(np.median([p[1] for p in pos]))
    c0 = max(-8, min(cx - 12, 64 - 24)); l0 = max(-16, min(cy - 32, 144 - 64))
    ims = [mkpng.render(*keep[f], set(addrs), c0, c0 + 24, l0, l0 + 64) for f in (F - 1, F, F + after)]
    gap = np.full((ims[0].shape[0], 4, 3), 64, np.uint8)
    im = np.concatenate([ims[0], gap, ims[1], gap, ims[2]], 1)
    Image.fromarray(im).resize((im.shape[1] * 3, im.shape[0] * 3), Image.NEAREST).save(out)
    print(f'{out}: fields {F - 1}, {F}, {F + after}; crop byte columns {c0}..{c0 + 23}, lines {l0}..{l0 + 63} of the window at field {F} ({x},{y})')

if __name__ == '__main__': main()
