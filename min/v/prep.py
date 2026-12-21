#!/usr/bin/env python3
"""prep.py: build/stdb/exile.6502 = src/exile.6502 flattened to the unmodified standard Model B configuration,
then the area-tag fixes min/exile.6502 got, then the behaviour fixes found by the comparison (min/v/fixes.py)."""
import subprocess, sys, os, importlib.util
R = os.path.dirname(os.path.abspath(__file__)) + '/../..'
out = sys.argv[1] if len(sys.argv) > 1 else R + '/build/stdb/exile.6502'
flags = (sys.argv[2:] or 'SRAM=0 ELK=0 KQ=0 DEFERRED=0 NARROW=0 PISO=0 NOSOUND=0 SYNCKEYS=0 SQVERIFY=0 TESTBED=0 KPSTAT=0 KQFL=0 NOPART=0'.split())
subprocess.check_call(['python3', R + '/min/flatten.py', R + '/src/exile.6502', out] + flags)
t = open(out, encoding='latin-1').read()
def rep(a, b, n=1, must=True):
    global t
    if t.count(a) != n:
        if must: raise SystemExit(f'prep: {t.count(a)} of {a!r}')
        print('prep: skipped', repr(a[:50])); return
    t = t.replace(a, b)
# area tags (as min/exile.6502)
rep('\n.main_begin\n', '\n; Area: common\n.main_begin\n')
rep('.L12A3\n    JMP leave_interrupt\n; Area: low\n.irq_routine', '; Area: low\n.irq_not_via\n    JMP leave_interrupt\n.irq_routine')
rep('BPL L12A3 ;', 'BPL irq_not_via ;')
rep('\n.push_palette_register_data\n    LDY #$10\n.L3E11\n    LDA palette_register_updating,Y ; palette_register_data\n    STA $FE21 ; video ULA palette register\n    DEY\n    BNE L3E11\n    RTS\n',
    '\n; Area: low\n.push_palette_register_data\n    LDY #$10\n.L3E11\n    LDA palette_register_updating,Y ; palette_register_data\n    STA $FE21 ; video ULA palette register\n    DEY\n    BNE L3E11\n    RTS\n; Area: hot\n')
rep('\n    equb $F3,$97,$52,$4A; (unused?)\n', '\n')
spec = importlib.util.spec_from_file_location('fixes', os.path.dirname(os.path.abspath(__file__)) + '/fixes.py'); fx = importlib.util.module_from_spec(spec); spec.loader.exec_module(fx)
for name, a, b, *opt in fx.FIXES:
    if name in os.environ.get('NOFIX', '').split(',') or (name == 'SHIP' and 'NARROW=1' in flags): continue
    rep(a, b, 1, not opt); print('fix:', name)
open(out, 'w', encoding='latin-1').write(t)
if 'FID92' not in os.environ.get('NOFIX', '').split(','):   # plan section 92: the reads of code as data and the stray types' dispatch (min/v/fid92.py)
    subprocess.check_call(['python3', os.path.dirname(os.path.abspath(__file__)) + '/fid92.py', '-'], env=dict(os.environ, FIX92_FILE=out), stdout=subprocess.DEVNULL); print('fix: FID92')
