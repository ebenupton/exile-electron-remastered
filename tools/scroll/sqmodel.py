import json, sys, itertools, collections
S = __import__('os').environ.get('CAPTDIR', '/private/tmp/claude-501/-Users-ebenupton-exile/9733fba1-65c7-48b8-a4c1-4e6a5f1d384c/scratchpad')
M = open(S + '/capt.jsonl.mem', 'rb').read()
CAP = [json.loads(l) for l in open(S + '/capt.jsonl')]
HL, WL, OA, OB, PT, PV, SD, SAND = 0x82e7, 0x826a, 0x8364, 0x83e1, 0x81be, 0x81a8, 0x9460, 0xb78

def render(z, V):
    """V: variant dict.  Returns {map (X byte, Y line): byte} for the square, unclipped."""
    spr, pal, flip, xl, yl, ox, oy = z[0x75], z[0x73], z[0x71], z[0x4f], z[0x51], z[0x53], z[0x55]
    hraw, wraw = M[HL + spr], M[WL + spr]
    h, w, a, b = hraw & 0xF8, wraw & 0xF0, M[OA + spr], M[OB + spr]
    sf = (((wraw & 1) << 7) | ((hraw & 1) << 6)) ^ flip
    xf, yf = sf & 0x80, sf & 0x40
    wp, hl = (w >> 4) + V['dw'], (h >> 3) + V['dh']
    x0 = (((a & 7) << 2) | (a >> 6)) * 4 + ((a >> 4) & 3)
    lb = ((b >> 3) & 31) + 32 * (b & 3) + V['db']
    prim = M[PT + (pal >> 4)] & 0x55
    pair = M[PV + (pal & 15)] & M[SAND]
    col = [0, pair & 0x55, (pair & 0xAA) >> 1, prim]
    X0 = ox * 16 + (xl >> 4) + V['dx']
    Y0 = oy * 32 + (yl >> 3) + V['dy']
    out = collections.defaultdict(int)
    for j in range(hl):
        for i in range(wp):
            px = x0 + i
            sb = M[SD + (lb + j) * 32 + (px >> 2)]
            k = px & 3
            hi, lo = (sb >> (7 - k)) & 1, (sb >> (3 - k)) & 1
            idx = (lo * 2 + hi) if V['swapbits'] else (hi * 2 + lo)
            c = col[idx]
            X = X0 + ((wp - 1 - i + V.get('fx', 0)) if xf else i)
            Y = Y0 + ((hl - 1 - j + V.get('fy', 0)) if yf else j)
            out[(X >> 1, Y)] |= (c << 1) if (X & 1) == 0 else c
    return out

def score(V, verbose=False):
    good = bad = 0; badl = []
    for x in CAP:
        if not x['ch']: continue
        z0 = bytes.fromhex(x['z0']); so = z0[0xb0] | z0[0xb1] << 8
        VX = z0[0xc8] * 16 + (z0[0xc7] >> 4); VY = z0[0xca] * 32 + (z0[0xc9] >> 3)
        pred = {}
        for sq in x['sq']:
            z = bytes.fromhex(sq)
            for (cx, Y), v in render(z, V).items():
                c, dy = cx - (VX >> 1), Y - VY
                if c < 0 or dy < 0 or c >= 64 or dy >= 8 * 32: continue
                addr = 0x4000 + ((so + (dy >> 3) * 512 + c * 8 + (dy & 7)) & 0x3fff)
                pred[addr] = v if (v & 0x80) else (v ^ pred.get(addr, 0))
        for addr, old, new in x['ch']:
            if pred.get(addr, 0) == new: good += 1
            else:
                bad += 1
                if len(badl) < 5: badl.append((x['loop'], hex(addr), new, pred.get(addr)))
    if verbose: print(badl)
    return good, bad

if __name__ == '__main__' and len(sys.argv) < 2:
    base = dict(dw=0, dh=0, db=0, dx=0, dy=0, swapbits=0)
    print('base', score(base, True))
    best = []
    for dx, dy, db, sw in itertools.product((-1, 0, 1), (-1, 0, 1), (-1, 0, 1), (0, 1)):
        V = dict(base, dx=dx, dy=dy, db=db, swapbits=sw)
        g, b = score(V); best.append((b, g, V))
    best.sort(key=lambda t: t[0])
    for t in best[:6]: print(t)

def byflip(V):
    st = collections.Counter()
    for x in CAP:
        if not x['ch']: continue
        z0 = bytes.fromhex(x['z0']); so = z0[0xb0] | z0[0xb1] << 8
        VX = z0[0xc8] * 16 + (z0[0xc7] >> 4); VY = z0[0xca] * 32 + (z0[0xc9] >> 3)
        ch = {a: n for a, o, n in x['ch']}
        for sq in x['sq']:
            z = bytes.fromhex(sq); spr = z[0x75]
            sf = (((M[WL + spr] & 1) << 7) | ((M[HL + spr] & 1) << 6)) ^ z[0x71]
            for (cx, Y), v in render(z, V).items():
                c, dy = cx - (VX >> 1), Y - VY
                if c < 0 or dy < 0 or c >= 64 or dy >= 256: continue
                addr = 0x4000 + ((so + (dy >> 3) * 512 + c * 8 + (dy & 7)) & 0x3fff)
                if addr in ch: st[(sf & 0xC0, ch[addr] == v)] += 1
    return sorted(st.items())

if __name__ == '__main__' and len(sys.argv) >= 2:
    import itertools
    res = []
    for fx, fy in itertools.product(range(-3, 4), range(-3, 4)):
        V = dict(dw=0, dh=0, db=0, dx=0, dy=0, swapbits=0, fx=fx, fy=fy)
        st = dict(byflip(V)); res.append((fx, fy, {k: (st.get((k, True), 0), st.get((k, False), 0)) for k in (0, 64, 128, 192)}))
    for k in (64, 128, 192):
        r = max(res, key=lambda t: t[2][k][0] / max(1, sum(t[2][k])))
        print(k, r[0], r[1], r[2][k])

def resid(V, n=12):
    out = collections.Counter(); ex = []
    for x in CAP:
        if not x['ch']: continue
        z0 = bytes.fromhex(x['z0']); so = z0[0xb0] | z0[0xb1] << 8
        VX = z0[0xc8] * 16 + (z0[0xc7] >> 4); VY = z0[0xca] * 32 + (z0[0xc9] >> 3)
        pred = {}; who = {}
        for q, sq in enumerate(x['sq']):
            z = bytes.fromhex(sq)
            for (cx, Y), v in render(z, V).items():
                c, dy = cx - (VX >> 1), Y - VY
                if c < 0 or dy < 0 or c >= 64 or dy >= 256: continue
                addr = 0x4000 + ((so + (dy >> 3) * 512 + c * 8 + (dy & 7)) & 0x3fff)
                pred[addr] = v if (v & 0x80) else (v ^ pred.get(addr, 0)); who[addr] = (q, z[0x75], z[0x71], z[0x4f], z[0x51], c, dy)
        for a, o, nw in x['ch']:
            p = pred.get(a, 0)
            if p != nw:
                w = who.get(a); out[(w[1], w[2]) if w else None] += 1
                if len(ex) < n: ex.append((x['loop'], hex(a), nw, p, w))
    return out.most_common(10), ex
