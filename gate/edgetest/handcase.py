#!/usr/bin/env python3
"""handcase.py: the oracle's validation, part 2b: hand-made cases with a known answer.
 A  an object straddling the window's right edge, unchanged throughout; the window steps 3 columns right once and stays:
    IDEAL differs from the screen (the columns that entered show the map) until the object's next plot, DESIGN never does.
 B  the same with the object straddling the left edge and the window stepping 3 columns left.
 C  a pure vertical case: an object straddling the bottom edge; the window steps 16 lines down once and stays (rows come
    from the held rows already drawn: IDEAL and DESIGN both match throughout, the view's 18 rows covering it).
For each: fields checked, DESIGN wrong bytes (must be 0), fields where IDEAL alone differed and the last such field, the
object's plots."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etlib as L, etoracle
from etlib import Rec
C0, LN0 = 1200, 2400

def scen(case):
    s, p = 57, 19                                   # (a 16 x 32 sheet image the game draws, in one of its palettes)
    def rec(col, line, obj):
        r = Rec(); r.cam = (col, line); r.kbreq = 1; r.dly = 300; r.objs = [obj]; return r
    if case == 'A': px, ln, mv = (C0 + 52) * 2, LN0 + 40, (3, 0)
    elif case == 'B': px, ln, mv = (C0 - 4) * 2 + 1, LN0 + 40, (-3, 0)
    else: px, ln, mv = (C0 + 20) * 2, LN0 + 112, (0, 16)
    obj = dict(ctl=0, xl=(px & 15) << 4, x=px >> 4, yl=(ln & 31) << 3, y=ln >> 5, s=s, p=p, dly=50)
    for k in range(60): yield rec(C0, LN0, obj)
    while True: yield rec(C0 + mv[0], LN0 + mv[1], obj)

def main():
    for case in 'ABC':
        em = L.Emu(f'hand{case}', scen(case), 700); out = f'{L.O}/runs/hand{case}'; orc = etoracle.Oracle(em, out, ndump=0)
        io = []; moved = None
        for r in em.fields():
            before = orc.stats['ideal_only_bytes']; orc.field(r)
            if orc.stats['ideal_only_bytes'] > before: io.append(r.field)
            v = L.fvars(r)
            if moved is None and (v['pf_x'], v['pf_y']) != (C0, LN0) and r.field > orc.check_from: moved = r.field
        em.finish(); s = orc.finish()
        print(f'case {case}: {s.get("checked", 0)} fields checked; DESIGN wrong bytes {sum(s["regbad"].values())}; the window first moved at field {moved}; '
              f'IDEAL alone differed in {len(io)} fields ({io[0] if io else "-"}..{io[-1] if io else "-"}); plots {s.get("plots", 0)}, skips {s.get("skips", 0)}')

if __name__ == '__main__': main()
