#!/usr/bin/env python3
"""mk.py: the glitch recorder's disc: fin24's own sources (build/stage/glitch/dt: git archive fin24; gate/glitch/dbg/mk.sh makes it) with dbg.6502's bank beside them -> dist/debug/exile-recorder.ssd.  What is changed in fin24: the two reads of the timer in the delay after the display's writes (as long as before),
a jump at the window's exit and one at the loop's start, the tail's time 20 units less (the recorder's own), a fifth bank asked for and loaded"""
import os, re, subprocess, sys
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(H + '/../../..'); D = R + '/build/stage/glitch/dt'; os.chdir(D)
def ed(f, *ab):
    s = subprocess.check_output(['git', '-C', R, 'show', 'fin24:' + f]).decode('latin-1').replace(R, D)
    for a, b in ab: assert s.count(a) == 1, (f, a, s.count(a)); s = s.replace(a, b)
    open(f, 'w', encoding='latin-1').write(s)
ASM = subprocess.run(['sh', os.path.join(R, 'tools', 'beebasm-path.sh')], capture_output=True, text=True, check=True).stdout.strip()
def sh(c, **k):
    r = subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **k); o = r.stdout.decode('latin-1')
    if r.returncode: print(o[-2500:]); sys.exit('FAILED: ' + c)
    return o
sym = lambda f: {m[1]: int(m[2]) for m in re.finditer(r"'(\w+)':(\d+)L?", open(f).read())}
REM = int(os.environ.get('REM', '10')); E768 = int(os.environ.get('E768', '9835'))
DBC = 0xBEEC; DBT = DBC + 17      # (the tile bank's free bytes after tile/jump.6502)
ed('tile/ek/src/frame.s', ('ft_short:	DELAY	CAL_PFREM\n', f'ft_short:	jmp	${DBC:04X}			; (the recorder: the time just after the display\'s writes: tile/pf.6502)\n	PADN	{REM}\n'))
ed('tile/mkpf.py', ("'frame_tail', ", "'frame_tail', 'ft_short', "))
ed('tile/pf.6502', ('INCLUDE "tile/jump.6502"\n', f"""INCLUDE "tile/jump.6502"
ASSERT P% = &{DBC:04X}
    LDX &FCB5
    LDA &FCB4
    STX &{DBT + 1:04X}
    STA &{DBT:04X}
    NOP                         \\ (the delay as long as it was: the lock where fin24 has it)
    NOP
    JMP ENG_FT_SHORT + 3
    EQUW 0
"""))
OLD = ('', ''); s = subprocess.check_output(['git', '-C', R, 'show', 'fin24:tile/ek/src/display.s']).decode()
a = s.index("	lda	#Y0\n	sec\n	sbc	wy\n	and	#7\n	lsr	a\n	tax\n	lda	TOPMODE,x\n"); b = s.index("	lda	tmp\n	ldy	tmp+1\n	.else\nsetup_frame:", a); top = s[a:b]
def display(cure):
    t = s
    if cure:
        t = s[:a] + s[b:]; d = t.index("	; the lead-in, by wx & 7:"); t = t[:d] + "	.if	PF\n	sta	ULA_SA_L\n	lda	fe03v\n	sta	ULA_SA_H\n" + top + "	.endif\n" + t[d:]
        t = t.replace("ula_apply:\n	lda	fe02v\n	sta	ULA_SA_L\n	lda	fe03v\n	sta	ULA_SA_H\n", "ula_apply:\n	lda	fe02v\n", 1)
    open('tile/ek/src/display.s', 'w').write(t)
ed('main/low2.6502', ('    JMP PF_AFT  ', '    JMP &0371   '))
ed('game/exile.6502', ('IF MIN:JSR gfx_sync:ENDIF ', 'IF MIN:JSR &012F:ENDIF    '))
ed('main/loader.6502', ('    JMP game_entry\n', '''    LDX #7                      \\ (the recorder's bank: by its sign)
.ld_db
    DEX
    BMI ld_dg
    STX &FE05
    LDA &BFFF
    CMP #&DB
    BNE ld_db
    JSR &8006
.ld_dg
    LDA lw_gm
    STA &FE05
    JMP game_entry
'''))
ed('main/boot.6502', ('    LDX #3                      \\ AUX, GAME, SP, PF: each', '    LDX #4                      \\ the recorder, AUX, GAME, SP, PF: each'), ('    LDA lm_t\n    CMP #4\n    BCS bt_load\n', '    LDA lm_t\n    CMP #5\n    BCS bt_load\n'),
   ('EQUB LO(bt_f0), LO(bt_f1), LO(bt_f2), LO(bt_f4)\n', 'EQUB LO(bt_f0), LO(bt_f1), LO(bt_f2), LO(bt_f4), LO(bt_f5)\n'), ('EQUB HI(bt_f0), HI(bt_f1), HI(bt_f2), HI(bt_f4)\n', 'EQUB HI(bt_f0), HI(bt_f1), HI(bt_f2), HI(bt_f4), HI(bt_f5)\n'),
   ('bt_n2 - bt_txt, bt_n3 - bt_txt\n', 'bt_n2 - bt_txt, bt_n3 - bt_txt, bt_n4 - bt_txt\n'), ('.bt_super   EQUS', '.bt_f5      EQUS "LOAD DBG 1D00", 13\n.bt_super   EQUS'),
   ('.bt_n3      EQUS " map", &FF\n', '.bt_n3      EQUS " map", &FF\n.bt_n4      EQUS " recorder", &FF\n'), ('EQUS "EXILE for the Acorn Electron"', 'EQUS "EXILE fin24 + GLITCH RECORDER"'), ('"Exile needs four sideways', '"This disc needs five sideways'))
ed('hot/dx.6502', *[(f'{n} = {v} ', f'{n} = {v - 20} ') for n, v in (('XB_ID ', 165), ('XB_ST ', 147), ('XB_YF ', 136), ('XB_SQ ', 101), ('XB_S4 ', 56), ('XB_TV ', 28))], ('ASSERT XB_NT = 192 ', 'ASSERT XB_NT = 172 '), ('XB_HD  = 190', 'XB_HD  = 170'))
ed('common/ipc.6502', ('XB_NT   = 192 ', 'XB_NT   = 172 '))
display(1); sh('./build.sh'); PC = open('build/min/e/PF.bin', 'rb').read()
display(0); out = sh('./build.sh'); PO = open('build/min/e/PF.bin', 'rb').read(); print(out.strip().split('\n')[-1])
dif = [i for i in range(0x4000) if PC[i] != PO[i]]; print(len(dif), 'bytes of the tile bank differ with the cure, &%04X to &%04X' % (0x8000 + dif[0], 0x8000 + dif[-1])); assert len(dif) < 256
G, S, P = sym('build/min/e/symbols.txt'), sym('build/sp/symbols.txt'), sym('build/pf/symbols.txt'); E = {m[1]: int(m[2], 16) for m in re.finditer(r'^(ENG_\w+) = &(\w+)', open('build/pf/engine.6502').read(), re.M)}
lbl = {}; 
for l in open('tile/ek/build/pfw/elk.lbl'):
    q = l.split()
    if len(q) == 3: lbl[q[2].lstrip('.')] = int(q[1], 16)
SP = open('build/min/e/SP.bin', 'rb').read(); k = S['xm_id'] - 0x8000; assert SP[k] == 0xA9, SP[k:k + 6].hex(); assert S['xm_id'] and SP[k + 2] == 0xA0
os.makedirs('build/dbg', exist_ok=True); I = open('common/ipc.6502', encoding='latin-1').read(); ipc = lambda n: int(re.search(rf'^{n}\s*=\s*&(\w+)', I, re.M)[1], 16)
B = {m[1]: int(m[2], 16) for m in re.finditer(r'^(\w+) = &(\w+)', open('build/min/e/banks.6502').read(), re.M)}
v = dict(lw_pf_a=G['lw_pf'], lw_gm_a=G['lw_gm'], lw_sp_a=G['lw_sp'], gfx_sync=G['gfx_sync'], gf_up=G['gf_up'], snd_susp=int('E0', 16), PF_AFT=ipc('PF_AFT'), LW_PRE=ipc('LW_PRE'), PQ_LOOP=ipc('PQ_LOOP'), KB_PK=ipc('KB_PK'), KB_BUF=ipc('KB_BUF'), pw_p8=P['pw_p8'], dbt=DBT,
         pf_x=P['pf_x'], pf_y=P['pf_y'], pf_job=P['pf_job'], pf_tv=P['pf_tv'], pf_hold=P['pf_hold'], ENG_FE02V=E['ENG_FE02V'], ENG_FE03V=E['ENG_FE03V'], ENG_FPAR=E['ENG_FPAR'], QIMM=S['xm_id'] + 1, QVAL=SP[k + 1], E768=E768)
for n in ('pf_x', 'pf_y', 'pf_job', 'pf_tv', 'pf_hold', 'ENG_FE02V', 'ENG_FE03V', 'ENG_FPAR'): assert 0x8AD9 <= v[n] < 0x8AD9 + 34, (n, hex(v[n]))
open('build/dbg/syms.6502', 'w').write(''.join(f'{n} = &{x:04X}\n' for n, x in v.items()) + f'CN = {len(dif)}\n')
tab = lambda n, x: ''.join(('.' + n if not i else '') + ' EQUB ' + ', '.join(f'&{y:02X}' for y in x[i:i + 24]) + '\n' for i in range(0, len(x), 24))
open('build/dbg/cure.6502', 'w').write(tab('c_l', [(0x8000 + i) & 255 for i in dif]) + tab('c_h', [(0x8000 + i) >> 8 for i in dif]) + tab('c_o', [PO[i] for i in dif]) + tab('c_n', [PC[i] for i in dif]))
open('build/dbg/dbg.6502', 'w').write(open(H + '/dbg.6502').read()); print(sh(f'"{ASM}" -i build/dbg/dbg.6502 -v | grep recorder').strip())
sh(f'"{ASM}" -i build/dbg/dbg.6502 -d 2>/dev/null | grep "^\\[{{" > build/dbg/symbols.txt')
# the disc: the build's own, its files in their order, with DBG
d = open('build/min/e/exile-min.ssd', 'rb').read(); fs = []
for i in range(d[256 + 5] // 8):
    e = 8 + 8 * i; c = d[256 + e:256 + e + 8]; ln = c[4] | c[5] << 8 | (c[6] >> 4 & 3) << 16; st = c[7] | (c[6] & 3) << 8; fs.append((st, d[e:e + 7].decode().strip(), d[st * 256:st * 256 + ln], c[0] | c[1] << 8, c[2] | c[3] << 8))
fs = [(n, b_, l, x) for _, n, b_, l, x in sorted(fs)] + [('DBG', open('build/dbg/DBG.bin', 'rb').read(), 0x1D00, 0x1D00)]
src = open('main/mkgame.py').read(); ns = {}; i = src.index('def ssd('); exec(src[i:src.index("ld = open(", i)], ns); img = ns['ssd'](fs, 'EXILEREC')
os.makedirs(R + '/dist/debug', exist_ok=True); open(R + '/dist/debug/exile-recorder.ssd', 'wb').write(img); print('dist/debug/exile-recorder.ssd', len(img), 'bytes; files', [f[0] for f in fs])
