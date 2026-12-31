"""gate/enter/keys.py SCENE OUT (gate/enter.sh): 300 loops of keys (39 bytes a loop: bit 7 down, bit 6 down the loop before).  pan1: the view keys only: RIGHT, LEFT by turns every 40 loops (one square each);
pan2, pan3: two, three squares each way (three taps, 4 loops apart); walkr/walkl/flyr/flyl/creepr: bench/motion.py's, with the same pans on top"""
import os, sys, importlib.util
sp = importlib.util.spec_from_file_location('m', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'bench', 'motion.py')); m = importlib.util.module_from_spec(sp); _a = sys.argv; sys.argv = ['m', 'list']
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): sp.loader.exec_module(m)
sys.argv = _a
sc, out = sys.argv[1], sys.argv[2]; b = bytearray(39 * 302); VL, VR = 15, 16
def tap(k, l): b[39 * l + k] |= 0x80; b[39 * (l + 1) + k] |= 0x40
mv = sc.split('+')[0]
if mv in m.SC:
    for k, a, z in m.SC[mv]:
        for l in range(a, z):
            for q in ([0x23, 0x24] if k == m.U else [k]): b[39 * l + q] |= 0x80; b[39 * (l + 1) + q] |= 0x40
if 'pan' in sc:
    n = 3 if 'pan3' in sc else 2 if 'pan2' in sc else 1
    for i, l in enumerate(range(20, 290, 40)):
        for j in range(n): tap(VR if i % 2 == 0 else VL, l + 4 * j)
open(out, 'wb').write(b)
