#!/usr/bin/env python3
"""uiflow.py BUILD SHOTS (the stage's o5-aux/tools/uiflow.py; sv stage: ui/tests/uiflow.py with the overlay's screens): the disc from SHIFT+BREAK to the game and back, in real time, with the checks of section 51 and a picture
of each screen (drawn from main memory: tools/render.py; the game's from elkx's dump: tools/eshot.py), into SHOTS:
  1 the loader's banks (four found: shown)          2 the title (the original's picture, MODE 5)
  3 the options ("Default")                          4 the game (F0)
  5 SHIFT+f9 (the real keys): the options, "Unsaved" 6 F5: "Save Filename?"   7 "Drive?"   8 saved: File :"SAVED"
  9 F7: "Default"   10 F4: "Load Filename?"   11 loaded: File :"SAVED"   12 F3: the catalogue   13 F1 Status, F2 See position, F6 Score Breakdown (sv: the overlay), each back to the options
  (and F2 straight after SHIFT+f9: SVA loaded again after the game has used AUX_OS)
  14 F0 again: the game from the loaded position
Exit 0 when every check passes."""
import sys, os, shutil, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from elk import Elk, syms, UI, REPO
B, O = sys.argv[1], sys.argv[2]; os.makedirs(O, exist_ok=True); S = syms(B)
shutil.copy(B + '/exile-min.ssd', O + '/ui.ssd')
e = Elk(disc=O + '/ui.ssd', exe=os.environ.get('UIEXE')); fails = []; n = [0]
def check(c, what): print(('ok   ' if c else 'FAIL ') + what); (None if c else fails.append(what))
def shot(name, mode='-', pal=None):
    m = e.mem(0, 0x8000); f = '%s/%02d-%s' % (O, n[0], name); n[0] += 1
    open(f + '.bin', 'wb').write(m); subprocess.run(['python3', UI + '/render.py', f + '.bin', f + '.png', str(mode)] + ([pal] if pal else [])); os.remove(f + '.bin'); return m
def gshot(name):
    f = '%s/%02d-%s' % (O, n[0], name); n[0] += 1; e.cmd('screen %s.ppm' % f); subprocess.run(['python3', UI + '/eshot.py', f + '.ppm', f + '.png']); os.remove(f + '.ppm')
def keys(t, secs): e.cmd('type ' + t); e.cmd('boot %g' % secs)
def ovscreen(k, name):
    keys(k, 14); m = shot(name, 2); lit = sum(1 for a in range(0x3000 + 7 * 640, 0x3000 + 27 * 640) if m[a])
    check(m[0x355] == 2 and lit > 300, 'F%s: the overlay\'s screen (MODE 2, %d bytes lit)' % (k, lit))
    keys(' ', 10); m = shot(name + '-back', 2)
    check(m[0x3000 + 7 * 640 + 64:0x3000 + 7 * 640 + 64 + 512] == bar and m[0x70:0x75] == bytes(zb) + b'\x01', 'F%s then SPACE: the options again, zero page &70-&74 kept' % k)
def text(m, s): return s.encode() in m      # (MODE 6's characters are not in memory as text: used for the OSFILE names only)
title = open(REPO + '/main/ui/title.bin', 'rb').read()   # (the stage's tree-m/min/ui/title.bin: the same bytes)
bar = open(REPO + '/build/data/menu-bar.bin', 'rb').read()   # (the stage's ui/bbc/menu.bin, &2800-&29FF: the original's title bar; check/data)
e.cmd('shiftbreak'); e.cmd('boot 6')
m = shot('banks', 6); zb = list(m[0x70:0x74]); check(len(set(zb)) == 4, 'the loader found four banks: %s' % zb)
e.cmd('boot 18'); m = shot('title', 5, '0,5,4,7'); check(m[0x5800:0x8000] == title and m[0x355] == 5, 'the title: MODE 5, the original\'s picture')
e.cmd('boot 12'); m = shot('options', 2); check(m[0x355] == 2 and m[0x3000 + 7 * 640 + 64:0x3000 + 7 * 640 + 64 + 512] == bar, 'the options: MODE 2, the original\'s title bar')
e.cmd('bp %x %d' % (S['process_keys'], zb[2])); e.cmd('type 0'); r = e.cmd('run 2000'); check(r.startswith('@hit'), 'F0: the game reaches process_keys (%s)' % r)
e.cmd('bp 0 99'); e.cmd('boot 6'); gshot('game')
e.cmd('key d8 1'); e.cmd('key 41 1'); e.cmd('boot 1'); e.cmd('key 41 0'); e.cmd('key d8 0')        # SHIFT+9: f9
e.cmd('boot 14'); m = shot('unsaved', 2); check(m[0x355] == 2, 'SHIFT+f9: back in the options')
ax = zb[3]; ctl = e.romm(ax, 0xB000, 0x20); check(ctl[2] == 1 and ctl[1] == 1, 'SHIFT+f9: the position kept, "Unsaved" (state %d kind %d)' % (ctl[2], ctl[1]))
ovscreen('2', 'see-position-unsaved')
keys('5', 3); shot('save-prompt', 2); keys('SAVED\\n', 3); shot('save-drive', 2); keys('\\n', 10); m = shot('saved', 2)
ctl = e.romm(ax, 0xB000, 0x20); check(ctl[2] == 3 and ctl[0x10:0x15] == b'SAVED', 'F5: saved (state %d, name %r)' % (ctl[2], bytes(ctl[0x10:0x18])))
keys('7', 8); shot('default', 2); ctl = e.romm(ax, 0xB000, 0x20); check(ctl[2] == 0, 'F7: the default position')
keys('4', 3); shot('load-prompt', 2); keys('SAVED\\n', 3); keys('\\n', 10); shot('loaded', 2)
ctl = e.romm(ax, 0xB000, 0x20); check(ctl[2] == 2, 'F4: loaded (state %d)' % ctl[2])
keys('3', 3); keys('\\n', 6); m = shot('catalogue', 6); check(m[0x355] == 6, 'F3: the catalogue (MODE 6)'); keys('\\n', 8)
ovscreen('1', 'status'); ovscreen('2', 'see-position'); ovscreen('6', 'score-breakdown')
SVAX = [None]
if os.environ.get('SECOND'): A0 = open(B + '/AUXD.bin', 'rb').read(); c = e.romm(zb[3], 0x8D00, 0xB00); SVAX[0] = sum(1 for a, b in zip(c, A0[0x0D00:0x1800]) if a != b)
e.cmd('bp %x %d' % (S['process_keys'], zb[2])); e.cmd('type 0'); r = e.cmd('run 3000'); check(r.startswith('@hit'), 'F0: the loaded position runs (%s)' % r)
e.cmd('bp 0 99'); e.cmd('boot 6'); gshot('game-loaded')
AXI = open(B + '/AUXD.bin', 'rb').read()
def coldok(what):                       # (o5) AUX's cold area (&8A67-&97FF) as the disc's AUX image has it
    c = e.romm(ax, 0x8D00, 0x9800 - 0x8D00); check(bytes(c) == AXI[0x0D00:0x1800], what + ': AUX\'s sheet (&8D00-&97FF) as the disc\'s (%d bytes differ)' % sum(1 for a, b in zip(c, AXI[0x0D00:0x1800]) if a != b))
    if what.startswith('F0 after'): s0 = SVAX[0]; check(s0 is not None and s0 > 1000, 'the overlay had written over it before F0 (%s bytes differed)' % s0)
if os.environ.get('SECOND'):           # (o5) a second SHIFT+f9 in the session, the overlay again, F0 again
    if any(AXI[0x0A67:0x1800]): coldok('F0 after the overlay')
    e.cmd('key d8 1'); e.cmd('key 41 1'); e.cmd('boot 1'); e.cmd('key 41 0'); e.cmd('key d8 0')
    e.cmd('boot 14'); m = shot('unsaved2', 2); check(m[0x355] == 2 and m[0x70:0x74] == bytes(zb), 'a second SHIFT+f9: back in the options, zero page &70-&73 kept')
    ctl = e.romm(ax, 0xB000, 0x20); check(ctl[2] == 1, 'a second SHIFT+f9: "Unsaved" (state %d)' % ctl[2])
    ovscreen('2', 'see-position-2')
    e.cmd('bp %x %d' % (S['process_keys'], zb[2])); e.cmd('type 0'); r = e.cmd('run 3000'); check(r.startswith('@hit'), 'F0 a third time: the game runs (%s)' % r)
    e.cmd('bp 0 99'); e.cmd('boot 6'); gshot('game-3')
    if os.path.exists(B + '/AUXD.bin') and any(AXI[0x0A67:0x1800]): coldok('F0 a third time')
e.quit()
sys.path.insert(0, UI); from posfile import from_ssd, check as pcheck
p, r = pcheck(from_ssd(open(O + '/ui.ssd', 'rb').read(), 'SAVED')); check(all(r.values()) and r['len'] == 0x500, 'the file SAVED: %s' % r)
print('uiflow:', 'PASS' if not fails else 'FAIL (%d)' % len(fails)); sys.exit(1 if fails else 0)
