"""fxcap.py WHICH OUTDIR: every effect of Exile alone, captured from the emulated Electron (elkx sndlog, rendered by
render_ula.py), one after another, 260 fields apart, by writing the effect's two envelopes into the sound engine's
tables as play_sound would for a sound at distance 0 (the game's own play_sound made inert: its 'too far' test always
taken), in a game left standing with no keys.
  WHICH = ours: the port (sfx tree TREE, default s3), channel 3 (play_sound) or 0 (play_sound2), the effect's data
  WHICH = elk:  the Electron original (disc/elk-orig/Exile_Elk.uef, its demo version), its own data for the effect
         (elk-orig-map.json: the same call site in its code), the channel its play_sound would pick when idle (3)."""
import sys, os, re, json
sys.path.insert(0, os.path.dirname(__file__))
from elk import Elk
import render_ula
S = os.path.dirname(os.path.abspath(__file__))   # (the effects' list, effects.json: the stage's sfx/effects.json)
GAP = 260
def syms(p): return {m[1]: int(m[2]) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
eff = json.load(open(f'{S}/effects.json'))
which, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
only = [int(x) for x in sys.argv[3].split(',')] if len(sys.argv) > 3 else list(range(len(eff)))
if which == 'ours':
    T = os.environ['TREEDIR'] + '/build/min/e'; d = syms(f'{T}/symbols.txt')   # (st: the tree by its path)
    e = Elk(); e.cmd('boot 2.5')
    e.cmd(f'rom 6 0 {T}/PF.bin'); e.cmd(f'rom 5 0 {T}/SP.bin'); e.cmd(f'rom 4 0 {T}/GAME.rom'); e.cmd(f'rom 7 0 {T}/AUX.bin')
    BK = out + '/bk.bin'; open(BK, 'wb').write(bytes([6, 5, 4, 7]))
    e.cmd(f'ram 1d00 {T}/LOWIMG'); e.cmd('ram %x %s/LOADER.bin' % (d['ld_start'], T)); e.cmd('ram %x %s' % (d['ld_bank'], BK))
    e.cmd('type CALL&%X\\n' % d['ld_go']); e.cmd('fields 400')
    g = open(f'{T}/GAME.rom', 'rb').read(); a = d['play_sound'] - 0x8000
    k = g.index(bytes([0xC9, 0x10, 0xB0]), a); assert k - a < 40
    e.cmd('romw 4 %x c900' % (0x8000 + k))           # play_sound's distance test: always 'too far'
    def poke(addr, b): e.cmd(('romw 4 %x %s' if addr >= 0x8000 else 'ramw %x %s') % (addr, bytes(b).hex()))   # (TK: the tables are in main memory)
    T_ = dict(tidx=d['sound_channel_table_indexes'], dur=d['sound_duration'], dlow=d['sound_duration_low'], cnt=d['sound_channel_counters'],
              c4=d['sound_data_11c4'], dist=d['sound_channel_distances'])
    flag = None
else:
    e = Elk(os.environ.get('ELKORIG', os.path.join(S, '..', '..', '..', 'disc', 'elk-orig', 'Exile_Elk.uef')))   # (the original's tape: not in this repository)
    e.cmd('boot 3'); e.cmd('type CHAIN""\\n'); e.cmd('fields 5000')
    e.cmd('key d2 1'); e.cmd('fields 20'); e.cmd('key 31 1'); e.cmd('fields 50'); e.cmd('key 31 0'); e.cmd('fields 20'); e.cmd('key d2 0')
    e.cmd('fields 9000'); e.cmd('ramw 73e9 01'); e.cmd('type XYZ\\n'); e.cmd('fields 3000')   # the protection: one wrong word -> the demo version
    assert e.mem(0x1505, 2) == bytes([0xC9, 0x10]), e.mem(0x1500, 8).hex()
    e.cmd('ramw 1505 c900')                           # its play_sound's distance test: always 'too far'
    def poke(addr, b): e.cmd('ramw %x %s' % (addr, bytes(b).hex()))
    T_ = dict(tidx=0x1267, dur=0x125f, dlow=0x127f, cnt=0x126f, c4=0x1277, dist=0x128f)
    flag = 0x1297
    emap = json.load(open(f'{S}/elk-orig-map.json'))
e.cmd(f'sndlog {out}/snd.log')
e.cmd('fields 100')
if which == 'ours': e.cmd('ramw e3 5a')   # (port4: the pseudo-random byte set, so that the noises' dividers do not depend on how many ticks the start took)
starts = []
f0 = int(e.cmd('regs').split()[8])
for i in only:
    ef = eff[i]; e2 = ef['entry'] == 'play_sound2'; data = ef['data']
    if which == 'elk':
        hx, ent, _ = emap[str(i)]; data = list(bytes.fromhex(hx)); e2 = ent == 'play_sound2'
    x = 0 if (e2 and which == 'ours') else 3
    fnow = int(e.cmd('regs').split()[8]); starts.append((i, fnow))
    for h, b0, b1 in ((0, data[0], data[1]), (4, data[2], data[3])):
        poke(T_['tidx'] + x + h, [b0]); poke(T_['dur'] + x + h, [b1 & 0xF0]); poke(T_['cnt'] + x + h, [0]); poke(T_['c4'] + x + h, [0])
        poke(T_['dlow'] + x + h, [b1 & 0x0F])
    poke(T_['dist'] + x, [0])
    if which == 'ours': e.cmd('ramw f9 08')   # (port4 E8: the tick scans the channels only while this is set: play_sound sets it)
    if flag: poke(flag + x, [0x80 if e2 else 0])
    e.cmd(f'fields {GAP}')
e.cmd('sndlog -')
json.dump(starts, open(f'{out}/starts.json', 'w'))
ev = render_ula.load(f'{out}/snd.log')
for i, f in starts:
    x = render_ula.render(ev, (f - 2) * render_ula.FIELD_US, (f + GAP - 10) * render_ula.FIELD_US)
    render_ula.to_wav(x, f'{out}/fx{i:02d}.wav')
print(which, 'effects', len(starts), '->', out)
