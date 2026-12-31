#!/usr/bin/env python3
"""entered.py TREE [X]: main/redraw.6502's rd_gen (rd_go with vm_fz clear: the window lags) on the 6502 model, the build's own bytes, from every way the view can have moved in a loop: up to 9 squares across and 6 down either way, by quarters of a square, from sixteen alignments.  Each square it asks for (L3767, with its handlers)
against the definition: every square of the view now that was not in the view before, once, down then across.  X: the register it is entered with (each of 0, 1, &7F, &FE, &FF without it: it must not matter).  Any store outside its own variables is an error.  "ENTERED PASS" """
import sys, os, re, itertools; R = os.path.dirname(os.path.abspath(__file__)) + '/..'; sys.path.insert(0, R + '/hot'); import bus6502 as B
T = sys.argv[1] + '/build/min/e/'; S = {a: int(b) for a, b in re.findall(r"'(\w+)':(\d+)L?", open(T + 'symbols.txt').read())}; XS = [int(sys.argv[2], 0)] if len(sys.argv) > 2 else [0, 1, 0x7F, 0xFE, 0xFF]
ex = open(R + '/game/exile.6502', encoding='latin-1').read(); zp = lambda n: S.get(n) or int(re.search(rf'^{n}\s*=\s*&(\w+)', ex, re.M)[1], 16)
base = bytearray(65536); lo = open(T + 'LOW.bin', 'rb').read(); base[S['low_start']:S['low_start'] + len(lo)] = lo; g = open(T + 'GAME.rom', 'rb').read(); base[0x8000:0xC000] = g[:0x4000]; sn = open(T + 'SND.bin', 'rb').read(); base[S['snd_a_start']:S['snd_a_start'] + len(sn)] = sn
VW, VH = base[S['rg_sz']], base[S['rg_sz'] + 2]; X, XL, D, FZ, SM = (S[n] for n in ('screen_offset_x', 'screen_offset_x_low', 'vm_ds', 'vm_fz', 'vm_sm')); sx, sy = zp('square_x'), zp('square_y'); FN = S['L3767']
ok_st = set(range(S['rg_ln'], S['rg_cj'] + 1)) | {sx, sy, zp('rd_flag') if 'rd_flag' in S or re.search(r'^rd_flag\s*=', ex, re.M) else S.get('rd_flag', 0), zp('strip_axis'), S['L378A'] + 1} | set(range(0x180, 0x200)); smc = None
bad = n = 0; first = []; stray = {}
def run(m, x):
    c = B.C(m); c.x = x; c.y = 0; c.a = m[SM]; c.s = 0xF0; m[0x1F1], m[0x1F2] = 0xFF, 0x0F; c.pc = S['rd_go']; c.wlog = []; out = []
    for _ in range(60000):
        if c.pc == 0x1000: return out, c.wlog
        if c.pc == FN: out.append((m[sx], m[sy], m[zp('rd_flag')] if zp('rd_flag') < 65536 else 0)); l, h = m[0x100 + c.s + 1], m[0x100 + c.s + 2]; c.s += 2; c.pc = (l | h << 8) + 1; continue
        c.step()
    return None, c.wlog
def span(v, w): return range(v >> 8, (v >> 8) + w + (1 if v & 255 else 0) + 1)
al = [(0, 0), (0x40, 0), (0, 0x40), (0x80, 0xC0), (0xE0, 0x08), (0x20, 0xF8), (0xFF, 0xFF), (0, 0x80)]
mv = [(a, b) for a in (0, 0x20, 0x40, 0x100, 0x140, 0x200, 0x380, 0x700, 0x900) for b in (0, 0x08, 0x40, 0x100, 0x180, 0x200, 0x400, 0x600)]
for (ax, ay), (dx, dy), sgx, sgy in itertools.product(al, mv, (1, -1), (1, -1)):
    if (dx == 0 and sgx < 0) or (dy == 0 and sgy < 0) or (dx == 0 and dy == 0): continue
    x0, y0 = 0x6400 + ax, 0x5A00 + ay; ddx, ddy = dx * sgx, dy * sgy; now = [(i, j) for j in span(y0, VH) for i in span(x0, VW)]; was = {(i, j) for j in span(y0 - ddy, VH) for i in span(x0 - ddx, VW)}; want = [q for q in now if q not in was]
    for xr in XS:
        m = bytearray(base); m[XL], m[X], m[XL + 2], m[X + 2] = x0 & 255, x0 >> 8, y0 & 255, y0 >> 8; m[D], m[D + 1], m[D + 2], m[D + 3] = ddx & 255, ddx >> 8 & 255, ddy & 255, ddy >> 8 & 255; m[FZ] = 0; m[SM] = 1
        for q in range(S['rg_ln'], S['rg_cj'] + 1): m[q] = 0x33      # (old values must not matter)
        out, wl = run(m, xr); n += 1; got = None if out is None else [(a, b) for a, b, _ in out]; w = [a for a, t in wl if a not in ok_st and not S['rd_go'] <= a < S['cold_end']]
        for a in w: stray[a] = stray.get(a, 0) + 1
        if got != want or w:
            bad += 1
            if len(first) < 4: first.append(f'moved {ddx / 256:+.2f}, {ddy / 256:+.2f} squares, X {xr}: asked for {None if got is None else len(got)} squares, {len(want)} entered; missed {[q for q in want if not got or q not in got][:4]}, not entered {[q for q in (got or []) if q not in want][:4]}')
print(f'{os.path.basename(sys.argv[1])}: {n} cases, {bad} wrong' + (f'; stores outside its own: ' + ' '.join(f'&{a:X} x{k}' for a, k in sorted(stray.items())[:8]) if stray else '')); [print('  ', f) for f in first]
print('ENTERED PASS' if not bad else 'ENTERED FAIL'); sys.exit(bad > 0)
