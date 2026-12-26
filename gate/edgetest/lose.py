#!/usr/bin/env python3
"""lose.py QUANTA SEED: (E101) fields lost by force: the long slot is given that many quanta of 20 cycles too many (1,997 a field) at its first drawing after field 2000, so long the interrupts are off; then the window's line in every
field, and its picture.  Run in the tree under test, with an emulator that knows `et LOSE' (mkelkx-et.sh).  LOSE PASS: at its place again, the picture right, within the fields lost and six more, and the view not jumped"""
import sys, os
Q, SD = int(sys.argv[1]), sys.argv[2]; N = 2160; sys.argv = ['etrun.py', '--seed', SD, '--particles', '0.5', '--fields', str(N), '--tag', f'lose-{Q}-{SD}']; sys.path.insert(0, 'gate/edgetest')
import etlib; o = etlib.read_fields; P = []
def rf(b):
    for r in o(b): P.append((r.disp_field, r.pal_line, r.exit_line, r.disp_bad, r.bord_lit)); yield r
etlib.read_fields = rf; i0 = etlib.Emu.__init__
def ini(s, tag, sc, n, **k): i0(s, tag, sc, n, precmds=(f'et LOSE={2000:x}_{Q:x}',), **k)
etlib.Emu.__init__ = ini
import etrun, io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    try: etrun.main()
    except SystemExit: pass
import json; J = json.load(open(f'{etlib.O}/runs/lose-{Q}-{SD}/summary.json'))      # (the oracle's own list: the scenario's jumps, which have no window for six fields or so, are not in it; 200 at the most)
bad = [p for p in J.get('late', []) if p[0] >= 2000]
none = sum(p[1] < 0 for p in bad); k = Q / 1996.8; a = bad[0][0] if bad else 2000; z = bad[-1][0] if bad else 2000; late = J.get('disp_bad_fields', 0) + J.get('border_lit_fields', 0) - sum((p[3] > 0) + (p[4] > 0) for p in J.get('late', []))
ok = bad and z - a <= k + 6 and z < P[-1][0] - 40 and late <= 0 and J.get('late_fields', 0) < 200
print(f'{k:5.2f} fields lost: {len(bad)} not at their place (no window {none}, lines out {len(bad) - none}), over {z - a + 1}; after them {late} with the picture wrong; jumps {J["jumps"]}; LOSE {"PASS" if ok else "FAIL"}'); sys.exit(not ok)
