#!/usr/bin/env python3
"""mkleak.py: the leak test's disc: dist/debug/exile-leaktest.ssd: !BOOT runs LEAK (dbg/leak.6502)"""
import os, subprocess, sys
R = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../..'); os.chdir(R); os.makedirs('build/stage/leak', exist_ok=True)
ASM = subprocess.run(['sh', os.path.join(R, 'tools', 'beebasm-path.sh')], capture_output=True, text=True, check=True).stdout.strip()
r = subprocess.run(f'"{ASM}" -i gate/glitch/dbg/leak.6502', shell=True, capture_output=True, text=True); print((r.stdout + r.stderr)[-900:]); r.returncode and sys.exit(1)
src = open('main/mkgame.py').read(); ns = {}; i = src.index('def ssd('); exec(src[i:src.index("ld = open(", i)], ns)
img = ns['ssd']([('!BOOT', b'*RUN LEAK\r', 0, 0), ('LEAK', open('build/stage/leak/LEAK', 'rb').read(), 0x1D00, 0x1D00)], 'LEAKTEST'); open('dist/debug/exile-leaktest.ssd', 'wb').write(img); print(len(img), 'bytes; boot option', img[256 + 6] >> 4)
