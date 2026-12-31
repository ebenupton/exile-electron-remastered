"""elk.py: a small driver for elkx (ui stage): Elk(disc=None, env) -> .cmd(line) -> reply line; .hex(cmd) -> bytes.
(The stage's ui/tests/elk.py: the emulator emu/build/elkx-fs (emu/variants/build.sh fs) and emu/build/roms; UI: this directory.)"""
import subprocess, os, re
UI = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.normpath(os.path.join(UI, '..', '..'))
class Elk:
    def __init__(self, disc=None, exe=None, roms=None, env=None):
        e = dict(os.environ); e.update(env or {})
        if disc: e['ELKDISC'] = disc
        else: e.pop('ELKDISC', None)
        self.p = subprocess.Popen([exe or REPO + '/emu/build/elkx-fs', roms or REPO + '/emu/build/roms'],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=e, bufsize=1)
    def cmd(self, l):
        self.p.stdin.write(l + '\n'); self.p.stdin.flush()
        while True:
            r = self.p.stdout.readline()
            if not r: raise RuntimeError('elkx ended at: ' + l)
            if r.startswith('@'): return r.strip()
    def hex(self, l): return bytes.fromhex(self.cmd(l).split(' ', 1)[1] if ' ' in self.cmd_last(l) else '')
    def cmd_last(self, l): self._r = self.cmd(l); return self._r
    def mem(self, a, n): r = self.cmd('mem %x %x' % (a, n)); return bytes.fromhex(r.split(' ', 1)[1])
    def romm(self, s, a, n): r = self.cmd('romm %d %x %x' % (s, a, n)); return bytes.fromhex(r.split(' ', 1)[1])
    def snap(self, a, n): r = self.cmd('snap %x %x' % (a, n)); return bytes.fromhex(r.split(' ', 1)[1])
    def snapr(self, a, n): r = self.cmd('snapr %x %x' % (a, n)); return bytes.fromhex(r.split(' ', 1)[1])
    def quit(self):
        try: self.cmd('quit')
        except Exception: pass
        self.p.wait()
def syms(build):
    return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(build + '/symbols.txt').read())}
