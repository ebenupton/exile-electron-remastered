"""etscen.py -- the edge-thrash test's scenario: seeded, deterministic; one Rec a game loop (etlib.Rec: the camera, the
loop's leading delay, and per object slot its state, its delay (the game's logic time before its plot), particles).

Camera (the window's target: top-left byte column and line), in segments of 8-120 loops, by mode:
  still    the target held
  osc      out and back: the target alternates between a base and base + (1-3 columns, 0 or +-2..8 lines), every 1-2 loops
  walk     random steps of -3..3 columns and -24..24 lines a loop, reversing often
  diag     a steady diagonal (1-2 columns and 2-12 lines a loop)
  vfast    pure vertical, 6-32 lines a loop (the playfield's double step when more than 8 lines behind)
  vosc     vertical out and back: the target alternates between a base and base + 6-32 lines, every 1-2 loops (not in the default mix)
  hfast    pure horizontal, 2-8 columns a loop
  jump     one loop: a target 9-40 columns or 33-200 lines away (the game's jump), then another mode
Objects (6-16 slots, re-dealt at each segment): each slot a behaviour:
  edge     placed against one of the target's edges or corners (straddling it, just inside or just outside: -24..+24
           pixels across a side edge, -24..+24 lines at the top or bottom), moving with the camera, jittered
  static   fixed in the world where an edge of the target was when dealt (it stays unchanged for loops on end)
  mover    a steady velocity, bounced inside the target's surround
  blink    static, invisible every few loops (appears, disappears)
and at random: the sprite, palette or flipping changed; the state held unchanged for 1-6 loops; particles asked for
at the object's place.  Sprites: the 86 the game draws (hot/sprites/sprite-combos.json: the sprite bank keeps sheet images for
these only), with the largest (16 x 24 and more) often; the hot pairs (sprite, palette) a third of the time, the game's own
(sprite, palette) combinations a third, any palette the rest; mirrored both ways.
Options (keyword): pool='bigsheet' (only the largest sprites, in palettes no hot pair has: sheet images, the longest plots),
edges=[...] (the edges the 'edge' objects are put against), still=True (the control: the camera never moves, never jumps), modes=[...] (the camera modes allowed),
region=(c0, c1, l0, l1) (the target's bounds), nobj=(lo, hi)."""
import random
from etlib import Rec, IW, IH, SPRJ
HOT = [(0, 62), (1, 62), (2, 62), (3, 62), (4, 62), (5, 62), (6, 62), (7, 62), (8, 45), (10, 45), (11, 45), (13, 45), (23, 16), (74, 11),
       (89, 53), (90, 53), (91, 53), (92, 53), (113, 33), (113, 53), (113, 82), (113, 99)]
import os
# (ETBIG=game: half the objects are the large images as the game has them: the giant wall &39 in &0C, the maggot machine &47 in its own two colours and its explosion's eight, the right way up;
# ETBIG=other: the same two in any palette, half of them upside down: the game has none of these (NOTES.md, 26 Dec), and their charges are not made for them)
BIGF = os.environ.get('ETBIG')
LARGE = (0x23, 0x24, 0x39, 0x47)
GAMEBIG = [(0x39, 0x0C)] * 4 + [(0x47, p) for p in (0x52, 0x62, 0, 1, 2, 3, 16, 17, 18, 19)]
import json as _j
_SC = _j.load(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', '..', 'hot', 'sprites', 'sprite-combos.json')))
SPRITES = list(_SC['sprites'])             # (the sprites the game draws: the sprite bank keeps a sheet image only for these: hot/mksp.py)
COMBOS = [(c[0], c[1]) for c in _SC['combos'] if c[0] in SPRITES and c[1] < 128]   # (sprite, palette) as the game uses them (not those with a top-bit colour: see PALS)
PALS = sorted({p for _, p in COMBOS if p < 128})   # (a palette's high nibble 8-15 gives image bytes a top bit, which the plotter treats as background: the game uses none)
BIG = [s for s in SPRITES if (IW[s] >> 4) + 1 >= 14 and (IH[s] >> 3) + 1 >= 24]
PKINDS = [0, 11, 22, 33, 44, 66, 77, 88]
REGION = (1152, 1352, 2368, 2752)   # the target's top-left: byte columns, lines (squares x 144-176, y 74-90 of the map)

def sz(s): return (IW[s] >> 4) + 1, (IH[s] >> 3) + 1

class Scenario:
    def __init__(self, seed, still=False, modes=None, region=REGION, nobj=(6, 16), objmodes=None, delay=(20, 400), bigdelay=0.04, particles=0.04, pool='all', edges=None):
        self.r = random.Random(seed); self.still = still; self.region = region; self.nobj = nobj; self.objmodes = objmodes or ['edge', 'edge', 'static', 'mover', 'blink']
        self.modes = modes or ['still', 'osc', 'osc', 'walk', 'walk', 'diag', 'vfast', 'hfast', 'jump']
        self.delay = delay; self.bigdelay = bigdelay; self.particles = particles; self.pool = pool; self.edges = edges or ['L', 'R', 'T', 'B', 'TL', 'TR', 'BL', 'BR', 'L', 'R']
        r = self.r; c0, c1, l0, l1 = region
        self.col = r.randint(c0, c1); self.line = r.randint(l0, l1) & ~1
        self.seg = 0; self.mode = 'still'; self.loop = 0; self.objs = []; self.n = 0
    def clamp(self):
        c0, c1, l0, l1 = self.region
        if self.col < c0: self.col = c0 + (c0 - self.col)
        if self.col > c1: self.col = c1 - (self.col - c1)
        if self.line < l0: self.line = l0 + (l0 - self.line)
        if self.line > l1: self.line = l1 - (self.line - l1)
        self.col = max(c0, min(c1, self.col)); self.line = max(l0, min(l1, self.line)) & ~1
    def newseg(self):
        r = self.r; self.seg = r.randint(8, 120)
        self.mode = 'still' if self.still else r.choice(self.modes)
        self.base = (self.col, self.line); self.ph = 0
        self.od = (r.choice([-3, -2, -1, 1, 2, 3]), r.choice([0, 0, 0, -8, -4, -2, 2, 4, 8])); self.oper = r.choice([1, 1, 2])
        self.v = (r.choice([-2, -1, 1, 2]), r.choice([-12, -8, -6, -4, -2, 2, 4, 6, 8, 12]))
        self.vy = r.choice([-1, 1]) * r.randint(3, 16) * 2; self.vx = r.choice([-1, 1]) * r.randint(2, 8)
        lo, hi = self.nobj; self.n = r.randint(lo, hi)
        self.objs = [self.newobj(k) for k in range(self.n)]
    def big(self, o):
        r = self.r; o['big'] = 1
        if BIGF == 'game': o['s'], o['p'] = r.choice(GAMEBIG); o['flip'] = r.choice([0, 0x80])
        else: o['s'] = r.choice([0x39, 0x47]); o['p'] = r.randrange(128); o['flip'] = r.choice([0, 0x40, 0x80, 0xC0])
    def newobj(self, k):
        r = self.r; m = r.choice(self.objmodes)
        u = r.random()
        if self.pool == 'bigsheet':     # (the largest images, from the sheet: palettes no hot pair has: the longest plots)
            s = r.choice(BIG); p = r.choice([q for q in PALS if (s, q) not in HOT])
        elif u < 0.33: s, p = r.choice(HOT)
        elif u < 0.66: s, p = r.choice(COMBOS)
        else: s = r.choice(BIG) if r.random() < 0.5 else r.choice(SPRITES); p = r.choice(PALS) if r.random() < 0.8 else r.randrange(128)
        o = dict(m=m, s=s, p=p, flip=r.choice([0, 0x40, 0x80, 0xC0]), hold=0, inv=False, last=None)
        if BIGF and (k % 2 == 0 or s in LARGE): self.big(o)
        w, h = sz(s)
        o['edge'] = r.choice(self.edges)
        o['ox'] = r.randint(-24, 24); o['oy'] = r.randint(-24, 24)
        o['wx'], o['wy'] = self.edgepos(o)
        o['vx'] = r.choice([-6, -3, -1, 1, 3, 6]); o['vy'] = r.choice([-6, -2, 2, 6])
        o['blinkp'] = r.randint(2, 6)
        return o
    def edgepos(self, o):
        """world pixel / line of the object's top-left, against the target's edge"""
        s = o['s']; w, h = sz(s); X = self.col * 2; Y = self.line; e = o['edge']
        cx = X + 56 + o['ox'] - w // 2; cy = Y + 64 + o['oy'] - h // 2
        if 'L' in e: cx = X + o['ox'] - w // 2
        if 'R' in e: cx = X + 112 + o['ox'] - w // 2
        if 'T' in e: cy = Y + o['oy'] - h // 2
        if 'B' in e: cy = Y + 128 + o['oy'] - h // 2
        if e in ('L', 'R'): cy = Y + self.r.randint(-h, 128)
        if e in ('T', 'B'): cx = X + self.r.randint(-w, 112)
        return cx, cy
    def step_camera(self):
        r = self.r; m = self.mode
        if m == 'osc':
            self.ph += 1
            if (self.ph // self.oper) % 2: self.col, self.line = self.base[0] + self.od[0], self.base[1] + self.od[1]
            else: self.col, self.line = self.base
        elif m == 'vosc':               # (vertical out and back: base and base + vy lines, every 1-2 loops; no new random draws)
            self.ph += 1
            if (self.ph // self.oper) % 2: self.col, self.line = self.base[0], self.base[1] + self.vy
            else: self.col, self.line = self.base
        elif m == 'walk':
            self.col += r.randint(-3, 3); self.line += r.choice([-24, -16, -8, -4, -2, 0, 0, 2, 4, 8, 16, 24])
        elif m == 'diag':
            self.col += self.v[0]; self.line += self.v[1]
        elif m == 'vfast':
            self.line += self.vy
            if r.random() < 0.1: self.vy = -self.vy
        elif m == 'hfast':
            self.col += self.vx
            if r.random() < 0.1: self.vx = -self.vx
        elif m == 'jump':
            if r.random() < 0.5: self.col += r.choice([-1, 1]) * r.randint(9, 40)
            else: self.line += r.choice([-1, 1]) * r.randint(33, 200)
            self.mode = 'still'
        self.clamp()
    def step_obj(self, o):
        r = self.r
        if o['hold'] > 0: o['hold'] -= 1; return
        m = o['m']
        if m == 'edge':
            if r.random() < 0.3: o['ox'] += r.randint(-3, 3); o['oy'] += r.randint(-3, 3)
            o['ox'] = max(-28, min(28, o['ox'])); o['oy'] = max(-28, min(28, o['oy']))
            w, h = sz(o['s']); X = self.col * 2; Y = self.line; e = o['edge']
            if 'L' in e: o['wx'] = X + o['ox'] - w // 2
            if 'R' in e: o['wx'] = X + 112 + o['ox'] - w // 2
            if 'T' in e: o['wy'] = Y + o['oy'] - h // 2
            if 'B' in e: o['wy'] = Y + 128 + o['oy'] - h // 2
        elif m == 'mover':
            o['wx'] += o['vx']; o['wy'] += o['vy']
            X = self.col * 2; Y = self.line
            if o['wx'] < X - 40 or o['wx'] > X + 140: o['vx'] = -o['vx']
            if o['wy'] < Y - 50 or o['wy'] > Y + 160: o['vy'] = -o['vy']
        elif m == 'blink':
            if r.randrange(o['blinkp']) == 0: o['inv'] = not o['inv']
        if o.get('big'):
            if r.random() < 0.06: self.big(o)
            if m != 'blink' and r.random() < 0.01: o['inv'] = True
            elif o['inv'] and m != 'blink' and r.random() < 0.3: o['inv'] = False
            return
        if r.random() < 0.04: o['flip'] = r.choice([0, 0x40, 0x80, 0xC0])
        if r.random() < 0.02 and self.pool != 'bigsheet':
            if r.random() < 0.4: o['s'], o['p'] = r.choice(HOT)
            else: o['s'] = r.choice(BIG) if r.random() < 0.3 else r.choice(SPRITES)
        if r.random() < 0.01: o['p'] = r.choice(PALS)
        if BIGF and o['s'] in LARGE: self.big(o)
        if r.random() < 0.08: o['hold'] = r.randint(1, 6)
        if m != 'blink' and r.random() < 0.01: o['inv'] = True
        elif o['inv'] and m != 'blink' and r.random() < 0.3: o['inv'] = False
    def __iter__(self): return self
    def __next__(self):
        r = self.r
        if self.seg <= 0: self.newseg()
        self.seg -= 1; self.loop += 1
        self.step_camera()
        rec = Rec(); rec.cam = (self.col & 2047, self.line & 8191); rec.kbreq = 1
        rec.dly = r.randint(0, 300) if r.random() > self.bigdelay else r.randint(800, 4000)
        rec.objs = []
        for o in self.objs:
            self.step_obj(o)
            px = o['wx'] & 0xFFF; ln = o['wy'] & 0x1FFF
            d = dict(ctl=(o['flip'] & 0xC0) | (1 if o['inv'] else 0), xl=(px & 15) << 4, x=(px >> 4) & 255, yl=(ln & 31) << 3, y=(ln >> 5) & 255, s=o['s'], p=o['p'])
            d['dly'] = r.randint(*self.delay) if r.random() > self.bigdelay else r.randint(1000, 4000)
            if r.random() < self.particles and not o['inv']:
                d['ctl'] |= 2; d['pk'] = r.choice(PKINDS); d['pn'] = r.randint(1, 8); d['pa'] = r.randrange(256)
            rec.objs.append(d)
        return rec
