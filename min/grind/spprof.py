#!/usr/bin/env python3
"""spprof.py DIR [SLOT] [COMPILE.txt] [MIN]: elkx's per-(slot, PC) profile (DIR/pcprof.bin, DIR/ctx.json: prof-cmp.mjs) of one bank,
summed between the labels of its assembly listing: 2 MHz cycles a loop and executions a loop of each label's
stretch.  SLOT 5 the sprite bank (default; build/sp/compile.txt), 6 the playfield (build/pf/compile.txt)."""
import sys, json, array, re
D = sys.argv[1]; slot = int(sys.argv[2]) if len(sys.argv) > 2 else 5
lst = sys.argv[3] if len(sys.argv) > 3 else {5: 'build/sp/compile.txt', 6: 'build/pf/compile.txt'}[slot]
least = float(sys.argv[4]) if len(sys.argv) > 4 else 20
L = json.load(open(D + '/ctx.json'))['loops']
a = array.array('Q'); a.frombytes(open(D + '/pcprof.bin', 'rb').read())
labs = sorted({(int(x, 16), n) for n, x in re.findall(r'^\.(\w+)\n\s+([0-9A-F]{4})', open(lst).read(), re.M)})
out = []; tot = 0
for i, (ad, n) in enumerate(labs):
    e = labs[i + 1][0] if i + 1 < len(labs) else 0xC000
    t = sum(a[2 * ((slot << 16) | pc)] for pc in range(ad, e)) / 8.0; x = a[2 * ((slot << 16) | ad) + 1]
    tot += t
    if t: out.append((t / L, x / L, n, ad))
for t, x, n, ad in out:
    if t >= least: print(f"  {t:8.0f} {x:7.2f}  &{ad:04X} {n}")
print(f"  {tot / L:8.0f}          slot {slot} in all (cycles a loop, at least {least:g} shown)")
