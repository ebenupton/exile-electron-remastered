#!/usr/bin/env python3
"""mkorig.py: the original game assembled from its own source (game/orig.6502, Tom Seddon's disassembly of Superior
Software's Exile, untouched) into build/orig/: B.MAIN (the main image, &0100-&60FF), B.INTRO and symbols.txt.
The sprite bank's builder takes the original's sprite sheet and tables from there (hot/sprites/spdata.py).
Usage: python3 hot/sprites/mkorig.py    (BEEBASM: the assembler, default build/tools/beebasm, else tools/beebasm, else beebasm)"""
import os, shutil, subprocess, sys
R = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
def assembler():
    for c in (os.environ.get('BEEBASM'), os.path.join(R, 'build', 'tools', 'beebasm'), os.path.join(R, 'tools', 'beebasm'), shutil.which('beebasm')):
        if c and os.path.isfile(os.path.join(R, c) if not os.path.isabs(c) else c):
            return os.path.join(R, c) if not os.path.isabs(c) else c
    sys.exit('mkorig.py: no beebasm (build it first: make tools)')
O = os.path.join(R, 'build', 'orig'); os.makedirs(O, exist_ok=True)
A = [assembler(), '-i', os.path.join(R, 'game', 'orig.6502'), '-D', 'SRAM=0']
subprocess.run(A + ['-v'], cwd=O, check=True, stdout=open(os.path.join(O, 'listing.txt'), 'w'), stderr=subprocess.STDOUT)
sym = subprocess.run(A + ['-d'], cwd=O, check=True, capture_output=True, text=True).stdout
open(os.path.join(O, 'symbols.txt'), 'w').write(''.join(l + '\n' for l in sym.split('\n') if l.startswith('[{')))
assert os.path.getsize(os.path.join(O, 'B.MAIN')) == 0x6000
