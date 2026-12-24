#!/usr/bin/env python3
"""leakrun.py OUT [N]: the leak test's disc booted on elkx-g (the card's paging latch) under each guess of what a write shows (ELKLEAK, ELKNOALIAS), the first N addresses (3): OUT/GUESS-n.png"""
import os, subprocess, sys
R = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../..'); O = os.path.abspath(sys.argv[1]); N = int(sys.argv[2]) if len(sys.argv) > 2 else 3; os.makedirs(O, exist_ok=True)
src = open(R + '/gate/h/elkrun.mjs').read(); ROMS = R + '/build/min/stage/ui/roms'; ROMS = ROMS if os.path.isdir(ROMS) else '/Users/ebenupton/exile/port/build/min/stage/ui/roms'
for g, e in (('none', {}), ('own', {'ELKLEAK': 'own'}), ('base', {'ELKLEAK': 'base'}), ('noalias', {'ELKLEAK': 'own', 'ELKNOALIAS': '1'})):
    p = subprocess.Popen([R + '/build/stage/glitch/elkx-g', ROMS], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**os.environ, 'ELKSD128': '1', 'ELKDISC': R + '/dist/debug/exile-leaktest.ssd', **e})
    def cmd(c):
        p.stdin.write(c + '\n'); p.stdin.flush()
        while 1:
            l = p.stdout.readline()
            if not l: sys.exit('the emulator ended')
            if l.startswith(('@ok', '@err')): return l.strip()
            if not l.startswith('@'): print(l.strip()[:150])
    cmd('shiftbreak'); cmd('boot 9')
    for n in range(N):
        cmd(f'screen {O}/{g}-{n}.ppm'); cmd('key 08 1'); cmd('fields 8'); cmd('key 08 0'); cmd('boot 1.5')
    p.stdin.close(); p.kill()
from PIL import Image
sw = lambda m: Image.merge('RGB', m.split()[::-1])      # (elkx's screen: bit 0 of a pixel is blue)
ims = [sw(Image.open(f'{O}/{g}-{n}.ppm').crop((0, 0, 640, 256)).resize((640, 512))) for g in ('none', 'own', 'base', 'noalias') for n in range(N)]
w = Image.new('RGB', (N * 650, 4 * 520), (90, 90, 90))
for i, m in enumerate(ims): w.paste(m, (650 * (i % N), 520 * (i // N)))
w.save(O + '/all.png')
