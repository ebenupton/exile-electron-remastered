#!/usr/bin/env python3
"""viewflow.py NAME: tree-NAME's disc from SHIFT+BREAK, by the real keys: the view moved up three squares, then a pause and its end, a save and F0 (the game goes on), a new game (F7), and the saved one loaded: the player's offset, the window and
the game's own camera after each.  VIEWFLOW PASS, exit 0"""
import sys, os, re, shutil; sys.path.insert(0, '/Users/ebenupton/exile/port/build/min/stage/ui/tests'); from elk import Elk, syms
N = sys.argv[1]; R = os.path.dirname(os.path.abspath(__file__)) + '/../build/stage/bench/'; T = f'{R}tree-{N}/build'; O = f'{R}vf-{N}'; os.makedirs(O, exist_ok=True); shutil.copy(T + '/min/e/exile-min.ssd', O + '/v.ssd')
S = syms(T + '/min/e'); P = {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(T + '/pf/symbols.txt').read())}; e = Elk(disc=O + '/v.ssd'); bad = []; w16 = lambda b, i: b[i] | b[i + 1] << 8
def keys(t, s): e.cmd('type ' + t); e.cmd(f'boot {s}')
def tap(k, down=.25, after=.6): e.cmd(f'key {k:x} 1'); e.cmd(f'boot {down}'); e.cmd(f'key {k:x} 0'); e.cmd(f'boot {after}')
def f9(): e.cmd('key d8 1'); e.cmd('key 41 1'); e.cmd('boot 1'); e.cmd('key 41 0'); e.cmd('key d8 0'); e.cmd('boot 14')
s8 = lambda v: v - 256 if v > 127 else v
def look(what):
    p = e.romm(zb[0], P['pf_x'], 2) + e.romm(zb[0], P['pf_y'], 2); t = e.mem(0xC7, 4); g = lambda n, k=1: e.romm(zb[2], S[n], k) if S[n] >= 0x8000 else e.mem(S[n], k)
    v = dict(window=(w16(p, 0), w16(p, 2)), camera=(w16(t, 0) >> 5, w16(t, 2) >> 3), offset=(s8(g('scroll_offset_x')[0]), s8(g('scroll_offset_y')[0])), time=int.from_bytes(g('game_time', 4), 'little')); print(f'{what:44s}', v); return v
def check(c, what):
    print(('  ok   ' if c else '  FAIL ') + what); bad.extend([] if c else [what])
near = lambda a, b, x=4, y=24: abs(a[0] - b[0]) <= x and abs(a[1] - b[1]) <= y
e.cmd('shiftbreak'); e.cmd('boot 6'); zb = list(e.mem(0x70, 4)); assert len(set(zb)) == 4; e.cmd('boot 30'); e.cmd('bp %x %d' % (S['process_keys'], zb[2])); e.cmd('type 0'); r = e.cmd('run 2000'); assert r.startswith('@hit'), r
e.cmd('bp 0 99'); e.cmd('boot 6'); a = look('a new game'); check(near(a['window'], a['camera']) and a['offset'] == (0, 0), 'the window is at the game\'s camera')
for i in range(3): tap(0x22)
e.cmd('boot 3'); b = look('the view key up, three times'); check(b['offset'] == (0, -3), 'three squares asked for'); check(near((b['window'][0] - a['window'][0], b['window'][1] - a['window'][1]), (0, -96)), 'the window went three squares up')
tap(0x02, .4, 1.5); c = look('paused'); e.cmd('boot 3'); d = look('three seconds on'); check(c['time'] == d['time'], 'the game stands'); check(c['window'] == d['window'], 'so does the window')
tap(0x02, .4, 3); d = look('and on again'); check(d['time'] != c['time'], 'the game runs'); check(near(d['window'], b['window']) and d['offset'] == b['offset'], 'the view as it was')
f9(); keys('5', 3); keys('VIEW\\n', 3); keys('\\n', 10); keys('0', 20); d = look('saved, and on (F0)'); check(near(d['window'], b['window']) and d['offset'] == b['offset'], 'the view as it was')
f9(); keys('7', 8); keys('0', 20); d = look('a new game (F7, F0)'); check(near(d['window'], a['window']) and d['offset'] == (0, 0), 'its own view, not the last one\'s')
f9(); keys('4', 3); keys('VIEW\\n', 3); keys('\\n', 10); keys('0', 20); d = look('the saved one loaded (F4, F0)'); check(near(d['window'], b['window']) and d['offset'] == b['offset'], 'the view as it was saved')
tap(0x12); tap(0x12); tap(0x12); e.cmd('boot 3'); d = look('the view key down, three times'); check((near(d['window'], a['window']) or near(d['window'], d['camera'])) and d['offset'] == (0, 0), 'back at the game\'s camera')
os.makedirs(R + f'aud-disc-{N}/{N}', exist_ok=True); open(R + f'aud-disc-{N}/tree', 'w').write(os.path.abspath(R + f'tree-{N}')); open(R + f'aud-disc-{N}/{N}/mem.bin', 'wb').write(b''.join(e.mem(a, 0x1000) for a in range(0, 0x8000, 0x1000)) + b''.join(e.romm(b, a, 0x1000) for b in zb for a in range(0x8000, 0xC000, 0x1000)))      # (gate/memaudit.py)
e.quit(); print('VIEWFLOW PASS' if not bad else f'VIEWFLOW FAIL: {len(bad)}'); sys.exit(bool(bad))
