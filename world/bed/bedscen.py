"""bedscen.py -- the sprite test bed's scenario (from min/edgetest/etscen.py, whose camera modes, object behaviours and sprite
pools it keeps): seeded and deterministic, one Rec a game loop.  Added for the bed:
  regions    the camera works in one of several regions of the world (REGIONS: each harvested, bedharvest.py), and now and
             then jumps to another (the game's jump: pf_start)
  follow     a camera mode: object 0 is a player (the player's images, sprites 0-7 in palette 62: hot; or the largest sheet
             images) flying about with momentum, turning, now and then teleporting (a jump of 9-60 columns or 33-200 lines,
             the camera following it there); the camera keeps it in a box in the window's middle, as a game does
  teleport   an object behaviour: held, then gone to another place in or around the window (or off the screen and back)
  seq        each slot's requests are numbered (1-255): a new number whenever the slot's state changes (the frame oracle's
             contract: the driver's bd_cur, the drawing system's bd_done)
  load       'max': no logic time (every delay 0) and every object changing every loop: the drawing's throughput"""
import random
from bedlib import Rec, IW, IH, SPRJ
import json as _j
HOT = [(0, 62), (1, 62), (2, 62), (3, 62), (4, 62), (5, 62), (6, 62), (7, 62), (8, 45), (10, 45), (11, 45), (13, 45), (23, 16), (74, 11),
       (89, 53), (90, 53), (91, 53), (92, 53), (113, 33), (113, 53), (113, 82), (113, 99)]
PLAYER = [(s, 62) for s in range(8)]
_SC = _j.load(open('/Users/ebenupton/exile/port4/build/sprite-combos.json'))
SPRITES = list(_SC['sprites'])
COMBOS = [(c[0], c[1]) for c in _SC['combos'] if c[0] in SPRITES and c[1] < 128]
PALS = sorted({p for _, p in COMBOS if p < 128})
BIG = [s for s in SPRITES if (IW[s] >> 4) + 1 >= 14 and (IH[s] >> 3) + 1 >= 24]
PKINDS = [0, 11, 22, 33, 44, 66, 77, 88]
# the camera's regions: the target's top-left (byte columns c0-c1, lines l0-l1); bedharvest.py harvests each with its surround
REGIONS = [(1152, 1352, 2368, 2752),    # the edge test's (squares x 144-176, y 74-90): cave walls and open space
           (1024, 1224, 3840, 4224),    # half open
           (640, 840, 5632, 6016),      # with water (colour 4)
           (1408, 1608, 2560, 2944)]    # half open

def sz(s): return (IW[s] >> 4) + 1, (IH[s] >> 3) + 1

class Scenario:
    def __init__(self, seed, still=False, modes=None, regions=None, nobj=(6, 16), objmodes=None, delay=(20, 400), bigdelay=0.04, particles=0.04,
                 pool='all', edges=None, regjump=0.05, load='normal'):
        self.r = random.Random(seed); self.still = still; self.regions = regions or REGIONS; self.nobj = nobj
        self.objmodes = objmodes or ['edge', 'edge', 'static', 'mover', 'blink', 'teleport']
        self.modes = modes or ['still', 'osc', 'osc', 'walk', 'walk', 'diag', 'vfast', 'hfast', 'jump', 'follow', 'follow']
        self.delay = delay; self.bigdelay = bigdelay; self.particles = particles; self.pool = pool; self.edges = edges or ['L', 'R', 'T', 'B', 'TL', 'TR', 'BL', 'BR', 'L', 'R']
        self.regjump = regjump; self.load = load
        r = self.r; self.ri = r.randrange(len(self.regions)); c0, c1, l0, l1 = self.regions[self.ri]
        self.col = r.randint(c0, c1); self.line = r.randint(l0, l1) & ~1
        self.seg = 0; self.mode = 'still'; self.loop = 0; self.objs = []; self.n = 0; self.seqs = [0] * 16; self.laststate = [None] * 16
        self.player = None
    @property
    def region(self): return self.regions[self.ri]
    def clamp(self):
        c0, c1, l0, l1 = self.region
        if self.col < c0: self.col = c0 + (c0 - self.col)
        if self.col > c1: self.col = c1 - (self.col - c1)
        if self.line < l0: self.line = l0 + (l0 - self.line)
        if self.line > l1: self.line = l1 - (self.line - l1)
        self.col = max(c0, min(c1, self.col)); self.line = max(l0, min(l1, self.line)) & ~1
    def newseg(self):
        r = self.r; self.seg = r.randint(8, 120)
        if not self.still and r.random() < self.regjump:      # another region: the game's jump
            self.ri = r.randrange(len(self.regions)); c0, c1, l0, l1 = self.region
            self.col = r.randint(c0, c1); self.line = r.randint(l0, l1) & ~1
        self.mode = 'still' if self.still else r.choice(self.modes)
        self.base = (self.col, self.line); self.ph = 0
        self.od = (r.choice([-3, -2, -1, 1, 2, 3]), r.choice([0, 0, 0, -8, -4, -2, 2, 4, 8])); self.oper = r.choice([1, 1, 2])
        self.v = (r.choice([-2, -1, 1, 2]), r.choice([-12, -8, -6, -4, -2, 2, 4, 6, 8, 12]))
        self.vy = r.choice([-1, 1]) * r.randint(3, 16) * 2; self.vx = r.choice([-1, 1]) * r.randint(2, 8)
        lo, hi = self.nobj; self.n = r.randint(lo, hi)
        self.objs = [self.newobj(k) for k in range(self.n)]
        if self.mode == 'follow' and not self.objs: self.mode = 'walk'
        if self.mode == 'follow':
            o = self.objs[0]; o['m'] = 'player'
            o['s'], o['p'] = r.choice(PLAYER) if r.random() < 0.6 else (r.choice(BIG), r.choice(PALS))
            o['wx'] = self.col * 2 + 56; o['wy'] = self.line + 64; o['pvx'] = 0.0; o['pvy'] = 0.0; o['fx'] = float(o['wx']); o['fy'] = float(o['wy'])
            o['inv'] = False; o['hold'] = 0
    def newobj(self, k):
        r = self.r; m = r.choice(self.objmodes)
        u = r.random()
        if self.pool == 'bigsheet':
            s = r.choice(BIG); p = r.choice([q for q in PALS if (s, q) not in HOT])
        elif u < 0.33: s, p = r.choice(HOT)
        elif u < 0.66: s, p = r.choice(COMBOS)
        else: s = r.choice(BIG) if r.random() < 0.5 else r.choice(SPRITES); p = r.choice(PALS) if r.random() < 0.8 else r.randrange(128)
        o = dict(m=m, s=s, p=p, flip=r.choice([0, 0x40, 0x80, 0xC0]), hold=0, inv=False, last=None)
        o['edge'] = r.choice(self.edges)
        o['ox'] = r.randint(-24, 24); o['oy'] = r.randint(-24, 24)
        o['wx'], o['wy'] = self.edgepos(o)
        o['vx'] = r.choice([-6, -3, -1, 1, 3, 6]); o['vy'] = r.choice([-6, -2, 2, 6])
        o['blinkp'] = r.randint(2, 6); o['tp'] = r.randint(3, 30)
        return o
    def edgepos(self, o):
        s = o['s']; w, h = sz(s); X = self.col * 2; Y = self.line; e = o['edge']
        cx = X + 56 + o['ox'] - w // 2; cy = Y + 64 + o['oy'] - h // 2
        if 'L' in e: cx = X + o['ox'] - w // 2
        if 'R' in e: cx = X + 112 + o['ox'] - w // 2
        if 'T' in e: cy = Y + o['oy'] - h // 2
        if 'B' in e: cy = Y + 128 + o['oy'] - h // 2
        if e in ('L', 'R'): cy = Y + self.r.randint(-h, 128)
        if e in ('T', 'B'): cx = X + self.r.randint(-w, 112)
        return cx, cy
    def step_player(self, o):
        """the player: momentum, turns, now and then a teleport; the camera keeps it in the window's middle box"""
        r = self.r
        if r.random() < 0.08: o['pvx'] = r.uniform(-6, 6)
        if r.random() < 0.08: o['pvy'] = r.uniform(-14, 14)
        o['fx'] += o['pvx']; o['fy'] += o['pvy']
        c0, c1, l0, l1 = self.region
        if o['fx'] < 2 * c0 + 40 or o['fx'] > 2 * c1 + 72: o['pvx'] = -o['pvx']; o['fx'] = min(max(o['fx'], 2 * c0 + 40), 2 * c1 + 72)
        if o['fy'] < l0 + 40 or o['fy'] > l1 + 88: o['pvy'] = -o['pvy']; o['fy'] = min(max(o['fy'], l0 + 40), l1 + 88)
        if r.random() < 0.01:   # a teleport: the camera follows it there (a jump when far)
            o['fx'] = float(r.randint(2 * c0 + 40, 2 * c1 + 72)); o['fy'] = float(r.randint(l0 + 40, l1 + 88))
        if r.random() < 0.03: o['flip'] ^= 0x80
        if r.random() < 0.05 and o['s'] < 8: o['s'] = r.randrange(8)
        o['wx'] = int(o['fx']); o['wy'] = int(o['fy'])
        w, h = sz(o['s'])
        px = o['wx'] + w // 2 - 2 * self.col; py = o['wy'] + h // 2 - self.line      # where it is in the window
        if px < 36: self.col -= (36 - px + 1) // 2
        if px > 76: self.col += (px - 76 + 1) // 2
        if py < 40: self.line -= 40 - py
        if py > 88: self.line += py - 88
        self.clamp()
    def step_camera(self):
        r = self.r; m = self.mode
        if m == 'osc':
            self.ph += 1
            if (self.ph // self.oper) % 2: self.col, self.line = self.base[0] + self.od[0], self.base[1] + self.od[1]
            else: self.col, self.line = self.base
        elif m == 'vosc':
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
        elif m == 'follow': return     # (the player moves the camera: step_player)
        self.clamp()
    def step_obj(self, o):
        r = self.r
        if o['m'] == 'player': self.step_player(o); return
        if o['hold'] > 0 and self.load != 'max': o['hold'] -= 1; return
        m = o['m']
        if m == 'edge':
            if r.random() < 0.3 or self.load == 'max': o['ox'] += r.randint(-3, 3); o['oy'] += r.randint(-3, 3)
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
        elif m == 'teleport':
            o['tp'] -= 1
            if o['tp'] <= 0:
                o['tp'] = r.randint(2, 40); X = self.col * 2; Y = self.line
                if r.random() < 0.25: o['wx'] = X + r.choice([-1, 1]) * r.randint(140, 400); o['wy'] = Y + r.randint(-200, 300)   # off the screen
                else: o['wx'] = X + r.randint(-30, 130); o['wy'] = Y + r.randint(-40, 150)                                      # in or at the window
        if r.random() < 0.04: o['flip'] = r.choice([0, 0x40, 0x80, 0xC0])
        if r.random() < 0.02 and self.pool != 'bigsheet':
            if r.random() < 0.4: o['s'], o['p'] = r.choice(HOT)
            else: o['s'] = r.choice(BIG) if r.random() < 0.3 else r.choice(SPRITES)
        if r.random() < 0.01: o['p'] = r.choice(PALS)
        if r.random() < 0.08 and self.load != 'max': o['hold'] = r.randint(1, 6)
        if m not in ('blink', 'teleport') and r.random() < 0.01: o['inv'] = True
        elif o['inv'] and m != 'blink' and r.random() < 0.3: o['inv'] = False
    def __iter__(self): return self
    def __next__(self):
        r = self.r
        if self.seg <= 0: self.newseg()
        self.seg -= 1; self.loop += 1
        self.step_camera()
        for o in self.objs: self.step_obj(o)     # (the player first: it moves the camera)
        rec = Rec(); rec.cam = (self.col & 2047, self.line & 8191); rec.kbreq = 1
        mx = self.load == 'max'
        rec.dly = 0 if mx else (r.randint(0, 300) if r.random() > self.bigdelay else r.randint(800, 4000))
        rec.objs = []
        for k, o in enumerate(self.objs):
            px = o['wx'] & 0xFFF; ln = o['wy'] & 0x1FFF
            d = dict(ctl=(o['flip'] & 0xC0) | (1 if o['inv'] else 0), xl=(px & 15) << 4, x=(px >> 4) & 255, yl=(ln & 31) << 3, y=(ln >> 5) & 255, s=o['s'], p=o['p'])
            d['dly'] = 0 if mx else (r.randint(*self.delay) if r.random() > self.bigdelay else r.randint(1000, 4000))
            if r.random() < self.particles and not o['inv']:
                d['ctl'] |= 2; d['pk'] = r.choice(PKINDS); d['pn'] = r.randint(1, 8); d['pa'] = r.randrange(256)
            st = (d['ctl'] & 0xC1, d['xl'], d['x'], d['yl'], d['y'], d['s'], d['p'])
            if st != self.laststate[k]: self.seqs[k] = self.seqs[k] % 255 + 1; self.laststate[k] = st
            d['seq'] = self.seqs[k]
            rec.objs.append(d)
        for k in range(len(self.objs), 16): self.laststate[k] = None
        return rec
