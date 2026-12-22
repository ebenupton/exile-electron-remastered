#!/usr/bin/env python3
"""mapreport.py: the banks' and main memory's use, from the last build's logs and symbols (for docs/memory-map.md and the report)"""
import re, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def sy(p): return {m.group(1): int(m.group(2)) for m in re.finditer(r"'(\w+)':(\d+)L?", open(p).read())}
G = sy(R + '/build/min/e/symbols.txt'); S = sy(R + '/build/sp/symbols.txt'); P = sy(R + '/build/pf/symbols.txt')
def grab(p, pat):
    m = re.findall(pat, open(p, encoding='latin-1').read()); return m[-1] if m else '?'
gb = grab(R + '/build/b-min.log', r'bank &8000-&\w+: (\d+) bytes of (\d+) \((\d+) free\)')
cf = grab(R + '/build/min/e/compile.txt', r'cold free\s*(\d+)')
sb = grab(R + '/build/sp/compile.txt', r'sprite bank&\w+ -&(\w+)\s+free\s*(\d+) and\s*(\d+)')
ax = grab(R + '/build/sp/compile.txt', r'plot logic&(\w+) -&(\w+)\s+free\s*(\d+)')
pf = grab(R + '/build/pf/compile.txt', r'playfield bank&(\w+) -&(\w+)\s+free\s*(\d+) and\s*(\d+)')
hot = grab(R + '/build/b-sp.log', r'mksp: (\d+) hot images of (\d+) pairs \((\d+) bytes\)')
print(f"game bank: {gb[0]} of {gb[1]} bytes used, {gb[2]} free below the thunks (the VWM=1 / SUBSQ=1 builds use 12 more)")
print(f"tile bank: the engine &8000-&8CAC, the playfield &{pf[0]}-&{pf[1]}; largest spans {pf[2]} (NOT free: it holds the line tails, the tail's entry, the water's pages, eq_rnd, the map thunk) and {pf[3]}")
print(f"hot bank: code and data to &{sb[0]}, {sb[1]} + {sb[2]} bytes free (and the gap before the loops' page: &{S['cu_3'] + 9:04X}-&82FF); hot images {hot[0]} of {hot[1]} pairs, {hot[2]} bytes; timed code &{S['kp_tbeg']:04X}-&{S['kp_tend']:04X}")
print(f"spr bank: map lookup &8000-&8A66; sheet loop &8A67-, colour tables &8C00, sheet &8D00-&{S.get('ax_dend', 0):04X}; particles &9800-&{S['pa_end']:04X}; plot logic and vw_make's part &{ax[0]}-&{ax[1]}; {ax[2]} bytes free to &AFFF; UI &B000-&BEDF")
print(f"main memory: low &{G['low_start']:04X}-&{G['low_end']:04X}; cold area &{G['cold_start']:04X}-&{G['cold_x_end']:04X} and glue to &{S['sp_init']:04X}: {cf} bytes free; the hot bank's start-up code &{S['sp_init']:04X}-; the stub &{G['lw_ix']:04X}-&{G['low2_end']:04X}; the square memo &{G['mm_x']:04X}-&2EFF; shared bytes &2F00-&2FFF")

# The figures above are the build's own messages: for hot, spr and main they are the LARGEST free run, and the tile bank's first is a
# span that is in use.  The audit of 2026-12-22 (docs/explainer-memory: gen.py, check.txt: every free row zeros on the disc and no
# listing line assembling into it) gives the totals; they are printed here from its check file, which is of the build it was made on.
ck = R + '/docs/explainer-memory/check.txt'
if os.path.exists(ck):
    print("free rows in all (docs/explainer-memory/check.txt, the audit's build):")
    for l in open(ck):
        if re.search(r'free (rows|\d+ =)|all free rows', l): print('  ' + l.strip()[5:])
