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
print(f"game bank: {gb[0]} of {gb[1]} bytes used, {gb[2]} free below the thunks (the SUBSQ=1 build needs 24 of them, the VWM=1 build fewer)")
print(f"tile bank: the engine &8000-&8CAC, the playfield &{pf[0]}-&{pf[1]}; from there to its last page {pf[2]} (mostly in use: the stub's half page, the palette index, the line tails, the tail's entry, the water's pages; the free rows are below) and {pf[3]} before pf_target")
print(f"hot bank: code and data to &{sb[0]}, {sb[1]} + {sb[2]} bytes free (and the gap before the loops' page: &{S['cu_3'] + 9:04X}-&82FF); hot images {hot[0]} of {hot[1]} pairs, {hot[2]} bytes; timed code &{S['kp_tbeg']:04X}-&{S['kp_tend']:04X}")
print(f"spr bank: map lookup &8000-&8A66; sheet loop &8A67-, colour tables &8C00, sheet &8D00-&{S.get('ax_dend', 0):04X}; particles &9800-&{S['pa_end']:04X}; plot logic and vw_make's part &{ax[0]}-&{ax[1]}; {ax[2]} bytes free to &AFFF; UI &B000-&BEDF")
print(f"main memory: low &{G['low_start']:04X}-&{G['low_end']:04X}; cold area &{G['cold_start']:04X}-&{G['cold_x_end']:04X} and glue to &{S['sp_init']:04X}: {cf} bytes free; the hot bank's start-up code &{S['sp_init']:04X}-; the stub &{G['lw_ix']:04X}-&{G['low2_end']:04X}; the square memo &{G['mm_x']:04X}-&2EFF; shared bytes &2F00-&2FFF")

# ---- the free rows in all, worked out here from the build itself.  A free row is what is left before a place that is fixed: the bytes back from it
# that no listing line assembles into and that are zeros in the image the disc carries.  FIXED names those places (a new one: add it); elkgame's
# padding, and gaps under four bytes, are not counted.
E_ = R + '/build/min/e/'
def lines(path, first=None, last=None):
    """the addresses a listing's lines assemble into, from the line matching FIRST to the one matching LAST"""
    cov = set(); on = first is None
    for l in open(path, encoding='latin-1'):
        if not on and re.match(first, l): on = True
        if last and on and re.match(last, l): break
        if on:
            m = re.match(r'^\s{5}([0-9A-F]{4})\s{3}((?:[0-9A-F]{2} )*[0-9A-F]{2})', l)
            if m: a = int(m.group(1), 16); cov.update(range(a, a + len(m.group(2).split())))
    return cov
M_, H_, T_, A_ = E_ + 'compile.txt', R + '/build/sp/compile.txt', R + '/build/pf/compile.txt', R + '/build/pf/aux.txt'
sav = lambda f: r"^Saving file '" + re.escape(f) + "'"
elk = {a for l in open(R + '/tile/ek/build/pfw/elk.map') for m in [re.match(r'^\w+\s+00([0-9A-F]{4})\s+00([0-9A-F]{4})\s+00[0-9A-F]{4}', l)] if m for a in range(int(m[1], 16), int(m[2], 16) + 1)}
B_ = dict(game=(E_ + 'GAME.rom', 0x8000, 0xC000, lines(M_, r'^\.game_start', sav('build/min/e/LOW.bin'))),
          tile=(E_ + 'PF.bin', 0x8000, 0xC000, lines(T_) | elk | lines(M_, sav('build/min/e/GAME.bin'), sav('build/min/e/PFAFT.bin'))),
          spr=(E_ + 'AUX.bin', 0x8000, 0xC000, lines(A_) | lines(H_, sav('build/sp/SPLOW2.bin')) | lines(M_, sav('build/min/e/PFAFT.bin'), sav('build/min/e/AUXUI.bin'))),
          hot=(E_ + 'SP.bin', 0x8000, 0xC000, lines(H_, None, sav('build/sp/SP.bin'))),
          main=(E_ + 'LOW.bin', G['low_start'], G['cold_end'], lines(M_, None, r'^\.game_start') | lines(H_, sav('build/sp/SP.bin'), sav('build/sp/SPLOW2.bin'))))
IP = {m[1]: int(m[2], 16) for m in re.finditer(r'^(\w+)\s*=\s*&([0-9A-F]+)', open(R + '/common/ipc.6502').read(), re.M)}
MEMO = int(re.search(r'^MEMO_ORG = &(\w+)', open(R + '/main/layout.6502').read(), re.M)[1], 16)
FIXED = dict(game=[('the thunks', IP['TH_SPDRAW'])],
             tile=[('pf_target', P['pf_target']), ("the stub's half page", IP['PF_AFT']), ('the palette index', IP['PF_AFT'] + 0x80)],
             spr=[('the colour tables', S.get('a_ctp', 0x8C00)), ('the particles', IP['PA_LO']), ('the UI', IP['PA_HI']), ("the way out's copier", G['AUX_CP'] if 'AUX_CP' in G else 0xB200), ('the saved position', G['AUX_P'] if 'AUX_P' in G else 0xB400), ('the default position', 0xBA00), ('TH_MAP', IP['TH_MAP']), ('the thunks', IP['TH_SPDRAW'])],
             hot=[('the timed code', S['kp_tbeg']), ('the thunks TH_PA', IP['TH_PA']), ('the gates', IP['IPC'] - 121 if 'GATE6' not in S else S['GATE6'])],
             main=[('snd_w1', G['snd_w1']), ('the cold area', G['cold_start']), ("the hot bank's start-up code", IP['SPLOW_ORG']), ('the stub', IP['LOW2_ORG']), ('the square memo', MEMO)])
print('free rows in all, from this build (no listing line assembles into them; zeros on the disc):')
for b, (f, lo, hi, cov) in B_.items():
    d = open(f, 'rb').read(); out = []
    for nm, end in FIXED[b]:
        a = end
        while a > lo and (a - 1 not in cov or b == 'main') and d[a - 1 - lo] == 0: a -= 1     # (main/layout.6502 writes main memory's free bytes out as zeros)
        if end - a >= 4: out.append((a, end - a, nm))
    print(f"  {b}: {sum(n for _, n, _ in out)}" + (' = ' + ', '.join(f'{n} at &{a:04X} (before {nm})' for a, n, nm in out) if out else ''))
