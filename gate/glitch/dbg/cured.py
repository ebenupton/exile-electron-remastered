#!/usr/bin/env python3
"""cured.py: fin24 with E81 and nothing else (the display start's pair written as soon as it is known) -> dist/debug/exile-fin24-cured.ssd; build/stage/bench/tree-fin24c"""
import os, subprocess, sys, shutil
R = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../..'); D = R + '/build/stage/glitch/dt'; os.chdir(D)
for f in ('tile/ek/src/frame.s', 'tile/ek/src/display.s', 'tile/mkpf.py', 'tile/pf.6502', 'main/low2.6502', 'game/exile.6502', 'main/loader.6502', 'main/boot.6502', 'hot/dx.6502', 'common/ipc.6502'):
    open(f, 'wb').write(subprocess.check_output(['git', '-C', R, 'show', 'fin24:' + f]).replace(R.encode(), D.encode()))
def sh(c):
    r = subprocess.run(c, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); r.returncode and sys.exit(r.stdout.decode('latin-1')[-1500:])
    return subprocess.check_output('md5 -q build/min/e/exile-min.ssd', shell=True).decode().strip()
m = sh('./build.sh'); print('as it is:', m); assert m == '6937a863dcf9423d5dba7e8140a6facd'; a = open('build/min/e/PF.bin', 'rb').read()
s = open('tile/ek/src/display.s').read(); p = s.index("	lda	#Y0\n	sec\n	sbc	wy\n	and	#7\n	lsr	a\n	tax\n	lda	TOPMODE,x\n"); b = s.index("	lda	tmp\n	ldy	tmp+1\n	.else\nsetup_frame:", p); top = s[p:b]
t = s[:p] + s[b:]; d = t.index("	; the lead-in, by wx & 7:"); t = t[:d] + "	.if	PF\n	sta	ULA_SA_L\n	lda	fe03v\n	sta	ULA_SA_H\n" + top + "	.endif\n" + t[d:]; t = t.replace("ula_apply:\n	lda	fe02v\n	sta	ULA_SA_L\n	lda	fe03v\n	sta	ULA_SA_H\n", "ula_apply:\n	lda	fe02v\n", 1); open('tile/ek/src/display.s', 'w').write(t)
print('cured:', sh('./build.sh')); c = open('build/min/e/PF.bin', 'rb').read(); print(sum(x != y for x, y in zip(a, c)), 'bytes of the tile bank changed')
T = R + '/build/stage/bench/tree-fin24c'; os.makedirs(T + '/build/min', exist_ok=True)
for q in ('min/e', 'sp', 'pf'): os.path.exists(f'{T}/build/{q}') or shutil.copytree('build/' + q, f'{T}/build/{q}')
shutil.copyfile('build/min/e/exile-min.ssd', R + '/dist/debug/exile-fin24-cured.ssd')
