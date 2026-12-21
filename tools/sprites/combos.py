#!/usr/bin/env python3
"""combos.py: every (sprite, palette) an object can be plotted with, by conservative static analysis of
src/exile.6502.  The sites that write an object's sprite or palette are listed here with what they can
write (read from the source by hand); tools/sprites/reach.py says which object types' handlers can reach
each (every branch both ways).  Writes docs/sprite-combos.md and build/sprite-combos.json."""
import json, re, sys, collections, os
sys.argv = [sys.argv[0], 'src/exile.6502']
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import reach as R
L = R.L
def equb(label, n):
    out = []; i = R.labels[label] + 1
    while len(out) < n:
        l = re.sub(r';.*', '', L[i]); i += 1
        m = re.match(r'\s*equb\s+(.*)', l, re.I)
        if m: out += [int(v.strip().replace('$', '').replace('&', ''), 16) for v in m.group(1).split(',') if v.strip()]
    return out[:n]
SPR = equb('object_sprite_lookup', 101); PAL = [p & 0x7F for p in equb('object_palette_lookup', 101)]
names = {}
for l in L[700:850]:
    m = re.match(r';;\s+(?:\d:)?&([0-9a-f]{2})\s+&\w\w &\w\w\s+&\w{4}\s+\S+\s+(.*)$', l)
    if m: names[int(m.group(1), 16)] = m.group(2).strip()
# how each type dies: the handler table's high byte, bits 7 and 6
a = R.labels['object_handler_table_h']; hi = [l for l in L[a + 1:a + 400] if re.match(r'\s*equb\b', l)][:R.NB + 101]; assert len(hi) == R.NB + 101
klass = {t: (2 if '(1<<7)' in hi[R.NB + t] else 0) | (1 if '(1<<6)' in hi[R.NB + t] else 0) for t in range(101)}
Rch = {t: R.reach(R.first_ins(R.labels[h])) for t, h in R.handlers.items()}
at = lambda line, t: (line - 1) in Rch[t]
def check(line, text): assert text in L[line - 1], (line, L[line - 1])
# ---- the sites (line numbers of src/exile.6502 as it stands: each is checked against its text)
for line, text in ((12626, 'STA this_object_palette'), (13336, 'STA this_object_palette'), (15146, 'STA this_object_palette'), (15235, 'STX this_object_palette'),
                   (16421, 'STA this_object_palette'), (16737, 'STA this_object_palette'), (16897, 'STA object_stack_palette,X'), (16967, 'STY this_object_palette'),
                   (17119, 'STA this_object_palette'), (17184, 'STA this_object_palette'), (17192, 'STA this_object_palette'), (17196, 'STA this_object_palette'),
                   (17208, 'STA this_object_palette'), (17488, 'STA this_object_palette'), (15208, 'JMP change_sprite'), (15549, 'JMP change_sprite'),
                   (15652, 'JMP L3293'), (15890, 'JSR change_sprite'), (17428, 'JSR change_sprite'), (13388, 'JMP convert_object_keeping_palette'),
                   (14993, 'JSR convert_object_keeping_palette'), (14934, 'STA this_object_type'), (15803, 'JSR convert_object_keeping_palette'), (16029, 'JSR convert_object_keeping_palette'),
                   (16211, 'STA this_object_sprite')): check(line, text)
door = equb('door_palettes', 8); beam = equb('teleport_beam_palettes', 4); fire = equb('fireball_palettes', 8); suck = equb('sucker_palettes', 9)
EXPL = [0x00, 0x01, 0x02, 0x03, 0x10, 0x11, 0x12, 0x13]            # timer_2 AND &13
why = collections.defaultdict(set)
def sprites(t):
    s = {SPR[t]}
    for line, offs in ((15208, range(4)), (15549, range(6)), (15652, range(3)), (15890, range(4)), (17428, range(3))):
        if at(line, t): s |= {SPR[t] + o for o in offs}
    if at(13388, t) or at(16029, t): s |= set(range(8))            # the humanoid's eight
    if at(14993, t): s |= set(range(0x6C, 0x71))                   # lightning: &6C + |extra| (0-4)
    if at(15803, t): s |= set(range(0x64, 0x6A))                   # imps: &64-&66 walking, &67/&68, &69
    if at(16211, t): s |= set(range(0x1C, 0x20))                   # red slime: &1C + 0-3
    return s
def palettes(t):
    p = {PAL[t]: 'the type\'s own'}
    def add(v, w): p.setdefault(v & 0xFF, w)
    if at(12626, t) or at(17192, t): add(PAL[t] ^ 0x30, 'flash when damaged / signalling (EOR &30)')
    if t <= 0x1F: add(PAL[t] ^ 0x3B, 'a nest\'s child (EOR &3B)')
    if at(13336, t):
        base = [0x33, 0x3E] if t == 0 else [PAL[t]]
        for b in base + ([PAL[t] ^ 0x3B] if t <= 0x1F else []): add(b, 'suit / own'); add(b ^ 0x0B, 'damaged (EOR &0B)')
    if at(15146, t):
        for v in range(0x80): add(v, 'coronium: random (timers >> 1)')
    if at(15235, t): add(0x3C, 'yellow ball'); add(0x39, 'yellow ball')
    if at(16421, t): add(0x4B, 'chatter singing')
    if at(16737, t):
        for v in fire: add(v, 'fireball flicker')
    if at(16967, t): add(0x34, 'thruster on'); add(0x00, 'thruster off')
    if at(17119, t):
        for v in door: add(v, 'door'); add(v & 0x0F, 'door (locked: low nibble only)')
    if at(17184, t):
        for v in beam: add(v, 'colour cycle')
    if at(17488, t):
        for v in EXPL: add(v, 'explosion flicker (timer AND &13)')
    if at(17208, t):
        for v in suck: add(v >> 1, 'deadly sucker')
    return p
combos = collections.defaultdict(dict)            # (sprite, palette) -> {type: why}
for t in range(101):
    S = sprites(t); P = palettes(t)
    for s in S:
        for p, w in P.items(): combos[(s, p)][t] = w
        if klass[t] & 1 or t == 0 or at(14934, t):                # dies as an explosion (classes &40, &C0): the type becomes &44 with the sprite
            for p in EXPL: combos[(s, p)].setdefault(0x44, f'explosion of type &{t:02X} (timer AND &13)')   # it had; the palette flickers
# the stack as the game starts
st_s = equb('object_stack_sprite', 16); st_t = equb('object_stack_type', 16)
a = R.labels['object_stack_palette']; st_p = [int(v.replace('$', ''), 16) for v in re.search(r'equb\s+(.*)', L[a + 3]).group(1).split(',')]
for s, p, t in zip(st_s, st_p, st_t):
    if (t & 0x7F) <= 0x64: combos[(s, p)].setdefault(t & 0x7F, 'the start-up stack')
# ---- colours: which palettes draw alike (objects are plotted with the pair's top two bits masked off)
ptv = open('world/ptv.bin', 'rb').read(); pvv = open('world/pvv.bin', 'rb').read()
def colours(p):
    v = pvv[p & 15] & 0x3F; return (v & 0x55, (v & 0xAA) >> 1, ptv[p >> 4] & 0x55)
T = json.load(open('world/tiles.json')); tile_sprs = {int(k) for k in T['sprite_tile']}
import ast
Y = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open('build/elk-symbols.txt').read()))[0]; H = open('build/elk-EXH.bin', 'rb').read(); Lo = open('build/elk-EXL.bin', 'rb').read()
tab = lambda n, i: H[Y[n] - 0x8000 + i] if Y[n] >= 0x8000 else Lo[Y[n] - Y['LOW_START'] + i]
size = {s: ((tab('sprite_width_lookup', s) >> 4) + 1, (tab('sprite_height_lookup', s) >> 3) + 1) for s in range(0x7D)}
sprs = sorted({s for s, p in combos}); bys = collections.defaultdict(set); byc = collections.defaultdict(set)
for (s, p) in combos: bys[s].add(p); byc[s].add(colours(p))
rnd = {s for s in sprs if len(bys[s]) >= 0x80}
tot = len(combos); totc = sum(len(v) for v in byc.values())
bytes2 = lambda s: 2 * ((size[s][0] + 3) // 4) * size[s][1]        # screen bytes of the sprite, a byte two pixels
out = ['# Every (sprite, palette) the game can ask for: a conservative static analysis', '',
       'From `tools/sprites/combos.py` over `src/exile.6502` (the handlers\' reach by `tools/sprites/reach.py`: every branch',
       'taken both ways, every subroutine entered).  It over-counts where a value depends on data it does not follow; it',
       'does not under-count unless a write to the sprite or palette was missed (every store to them was read).', '',
       f'- **{len(sprs)} sprites** are drawn as objects ({len([s for s in sprs if s in tile_sprs])} of them are also background tiles: {" ".join(f"&{s:02X}" for s in sprs if s in tile_sprs)}).',
       f'- **{tot} (sprite, palette byte) pairs**; **{totc} distinct colourings** (palette bytes that give a sprite the same three colours are one).',
       f'- Without the coronium\'s random colour ({len(rnd)} sprites x 128 palette bytes) and the explosions\' flicker: '
       f'{len([k for k, v in combos.items() if not all(str(w).startswith(("coronium", "explosion")) for w in v.values())])} pairs.',
       f'- Screen bytes if every distinct colouring were stored expanded, one way round: {sum(bytes2(s) * len(byc[s]) for s in sprs):,}; '
       f'the {len(sprs)} sprites once: {sum(bytes2(s) for s in sprs):,}.', '',
       'Mirrors are not analysed: assume all four for every sprite.', '',
       '## What can set them', '',
       '| what | types | sprites | palettes |', '|---|---|---|---|',
       '| made, converted, pulled in from the map | all | the type\'s base | the type\'s own (bit 7 off) |',
       '| animation by velocity or timer | slimes, bullets, frogmen/worm/maggot, birds, nest dwellers | base + 0..2, ..3 or ..5 | - |',
       '| the humanoid | player, crew, triax | &00-&07 | &33/&3E (player), own; EOR &0B damaged |',
       '| imps, lightning, red slime | &29-&2D, &32, &09 | &64-&69, &6C-&70, &1C-&1F | - |',
       '| damage / signal flash | chatter, robots, turrets, gargoyle, switch, maggot machine, destinator, capsule | - | own EOR &30 |',
       '| a nest\'s child | types &00-&1F (the nest\'s data: 5 bits) | - | own EOR &3B |',
       '| doors | &3C-&3F | - | 8 door palettes, and their low nibbles |',
       '| colour cycles | grenade, hover ball, teleport beam | - | &52 &63 &35 &21 |',
       '| others | yellow ball, chatter, fireballs, thruster, deadly sucker | - | &3C &39; &4B; &10 &34; &34 &00; 9 of the sucker\'s |',
       '| coronium boulder and crystal | &55, &58 | - | **any of &00-&7F** (a timer, shifted) |',
       '| explosion | any type that dies exploding becomes type &44 with the sprite it had | every such sprite | timer AND &13: &00-&03, &10-&13 |', '',
       '## By sprite', '', '| sprite | size | palettes (colourings) | types | palette bytes |', '|---|---|---|---|---|']
for s in sprs:
    ps = sorted(bys[s]); ts = sorted({t for p in ps for t in combos[(s, p)]})
    out.append(f'| &{s:02X}{" (tile too)" if s in tile_sprs else ""} | {size[s][0]}x{size[s][1]} | {len(ps)} ({len(byc[s])}) | {" ".join(f"{t:02X}" for t in ts)} | ' + ('all &00-&7F, ' + " ".join(f"{p:02X}" for p in ps if p >= 0x80) if s in rnd else " ".join(f"{p:02X}" for p in ps)) + ' |')
open('docs/sprite-combos.md', 'w').write('\n'.join(out) + '\n')
json.dump({'sprites': sprs, 'combos': [[s, p, sorted(v)] for (s, p), v in sorted(combos.items())], 'size': {str(s): size[s] for s in sprs}}, open('build/sprite-combos.json', 'w'))
print('\n'.join(out[6:12])); print('object-only sprites never requested:', ' '.join(f'&{s:02X}' for s in range(0x7D) if s not in sprs and s not in tile_sprs))
print('largest palette sets:', sorted(((len(bys[s]), f'&{s:02X}') for s in sprs), reverse=True)[:8])
