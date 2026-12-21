#!/usr/bin/env python3
"""n1pic.py RUNDIR FIELD OUT.png: the displayed frames (the emulator's own picture, not the ring) of FIELD - 1, FIELD and
FIELD + 1, side by side, the window's expected rectangle drawn grey: for a field displayed late (class N1)."""
import json, sys, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etlib as L, etscen
from PIL import Image

def frame(path):
    d = open(path, 'rb').read(); px = np.frombuffer(d[-1024 * 313 * 3:], np.uint8).reshape(313, 1024, 3)
    return px.copy()

def main():
    d, F, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    a = json.load(open(f'{d}/args.json'))
    sc = etscen.Scenario(a['seed'], still=a['still'], modes=a['modes'].split(',') if a['modes'] else None, objmodes=a['objmodes'].split(',') if a['objmodes'] else None,
                         nobj=tuple(map(int, a['nobj'].split(','))), delay=tuple(map(int, a['delay'].split(','))), bigdelay=a['bigdelay'], particles=a['particles'],
                         pool=a.get('pool', 'all'), edges=a['edges'].split(',') if a.get('edges') else None)
    em = L.Emu(f'n1{os.getpid()}', sc, F - 155, stlog=False)      # (the first record is field 156: stop at the snapshot of field F)
    last = None
    for r in em.fields(): last = r.field
    em.reply(); em.reply(); em.cmd('et ON=0')
    tmp = f'{L.O}/tmp/n1-{os.getpid()}'
    em.cmd(f'screen {tmp}-a.ppm')                                      # (the frame completed last: F - 1)
    em.cmd('fields 1'); em.cmd(f'screen {tmp}-b.ppm')                  # F
    em.cmd('fields 1'); em.cmd(f'screen {tmp}-c.ppm')                  # F + 1
    print(em.cmd('timing'))
    em.p.kill()
    ims = []
    for q in 'abc':
        px = frame(f'{tmp}-{q}.ppm')[0:200:1, 0:700]
        px = px[:, :, ::-1].copy()                                     # (the dump's red and blue are swapped)
        px[29, 127:127 + 448] = 128; px[158, 127:127 + 448] = 128; px[29:159, 126] = 128; px[29:159, 127 + 448] = 128
        ims.append(np.repeat(px, 2, axis=0)); os.unlink(f'{tmp}-{q}.ppm')
    gap = np.full((ims[0].shape[0], 8, 3), 64, np.uint8)
    Image.fromarray(np.concatenate([ims[0], gap, ims[1], gap, ims[2]], 1)).save(out)
    print(f'{out}: frames {last - 1}, {last}, {last + 1} (the last snapshot was field {last})')

if __name__ == '__main__': main()
