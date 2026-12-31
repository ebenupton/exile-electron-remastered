"""elk.py: drive sfx's elkx over its pipe (one command a line, answers start '@')."""
import os, subprocess
ELKX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'emu', 'build', 'elkx-snd')   # (emu/variants/build.sh snd: the stage's sfx/elkx/elkx)
class Elk:
    def __init__(s, media=None, elkx=ELKX):
        args = [elkx, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../emu/build/roms')] + ([media] if media else [])
        s.p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    def cmd(s, l):
        s.p.stdin.write(l + '\n'); s.p.stdin.flush()
        while True:
            r = s.p.stdout.readline()
            if not r: raise RuntimeError('elkx died at ' + l)
            if r.startswith('@'): return r.strip()
    def mem(s, a, n): return bytes.fromhex(s.cmd(f'mem {a:x} {n:x}')[3:])
    def close(s): s.p.stdin.close(); s.p.wait()
