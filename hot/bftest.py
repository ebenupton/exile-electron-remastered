#!/usr/bin/env python3
"""bftest.py (E42): hot/bf.6502's bf_get and the spr bank's ax_bf on a bare 6502 (py65), the two banks as the built disc has them, paging and all: every sprite marked
for the buffers, in palettes of every colour, both ways round, both alignments: the buffer's bytes must be mksp's hot image exactly, the bytes round it
unchanged; asked again: found, not filled; with records and jobs holding the buffers: another one, or none.  Prints the cycles of a fill (nominal, 2 MHz)."""
import sys, os, re
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, R + '/hot'); sys.argv = ['mksp.py', 'none']
import mksp as K
from py65.devices.mpu6502 import MPU
sy = lambda f: {m[1]: int(m[2]) for m in re.finditer(r"'([\w.]+)':(\d+)L?", open(f).read())}
Y = sy(R + '/build/sp/symbols.txt'); Y.update(AX_BANK=0x2F00, TH_CUR=0x401, TH_SPB=0x403, this_object_palette=0x73); hot = open(R + '/build/sp/SP.bin', 'rb').read(); aux = open(R + '/build/min/e/AUX.bin', 'rb').read()
class Mem(list):
    bk = 5
    def __getitem__(s, a):
        if isinstance(a, slice): return list.__getitem__(s, a)
        return s.b[s.bk][a - 0x8000] if 0x8000 <= a < 0xC000 else list.__getitem__(s, a)
    def __setitem__(s, a, v):
        if a == 0xFE05: s.bk = v
        elif 0x8000 <= a < 0xC000: s.b[s.bk][a - 0x8000] = v
        else: list.__setitem__(s, a, v)
M = Mem([0] * 65536); M.b = {5: bytearray(hot), 7: bytearray(aux)}
M[Y['AX_BANK']] = 7; M[Y['TH_SPB']] = 5; M[Y['TH_CUR']] = 5; c = MPU(memory=M)
H = M.b[5]; h = lambda n: Y[n] - 0x8000
for i in range(16): H[h('ct_a') + i] = 0xFF      # (as sp_init leaves them)
def call(pc, x=0, y=0, a=0):
    c.sp = 0xF0; M[0x1F1] = 0xFF; M[0x1F2] = 0x5F; c.sp = 0xF0; c.pc = pc; c.x, c.y, c.a = x, y, a; n = c.processorCycles
    while c.pc != 0x6000:
        c.step(); assert c.processorCycles - n < 200000
    assert M.bk == 5 and M[Y['TH_CUR']] == 5; return c.processorCycles - n
bad = n = 0; cyc = []
def ask(s, p, ac, odd, x=4):
    M[Y['this_object_palette']] = p; H[h('q_c0')] = 0; H[h('q_ri')] = x; H[h('q_odd')] = 16 * odd; H[h('q_ud')] = 0
    call(Y['q_locate'], y=s, a=ac); assert not H[h('q_hot')]; t = call(Y['bf_get'], x=x); return None if c.p & 1 else H[h('q_b') + 4] | H[h('q_b') + 5] << 8, t
inh = {(s, p, ac) for s, p, ac, _ in K.hot}
for s in [s for s in K.sprs if K.bfok(s)]:
    for p in (0x10, 0x34, 0x3E, 0x00, 0x7B, 0xC5, 0xE9, 0xAF):
        for ac in (0, 1):
            if (s, p, ac) in inh: continue
            for odd in (0, 1):
                b4 = bytes(H); a, t = ask(s, p, ac, odd); r = K.hotrect(s, p, ac, odd); n += 1; cyc.append((t, len(r)))
                if a is None or bytes(H[a - 0x8000:a - 0x8000 + len(r)]) != r: bad += 1; print('WRONG', hex(s), hex(p), ac, odd); continue
                q = a & 0xFF00; e = [i for i in range(0x4000) if H[i] != b4[i] and not a - 0x8000 <= i < a - 0x8000 + len(r) and 0x0520 <= i < 0x25A0]
                if e: bad += 1; print('OUTSIDE', hex(s), [hex(i) for i in e[:4]])
                a2, t2 = ask(s, p, ac, odd)
                if a2 != a or t2 > 400: bad += 1; print('NOT FOUND AGAIN', hex(s), t2)
# held buffers
S = [s for s in K.sprs if K.bfok(s)]; got = []
for i in range(K.BF_N + 1):
    a, _ = ask(S[i], 0xD7, 0, 0, x=2 * i); got.append(a); H[h('R_n') + 2 * i] = 3
if None in got[:-1] or len(set(got[:-1])) != K.BF_N or got[-1] is not None: bad += 1; print('HOLD', got)
H[h('R_n') + 2] = 0; H[h('jq_n')] = 1; H[h('jq_rd')] = 2; H[h('jq_wr')] = 3; H[h('jq_ih') + 2] = got[1] >> 8
if ask(S[5], 0xD7, 0, 0, x=20)[0] is not None: bad += 1; print('A JOB\'S BUFFER TAKEN')
H[h('jq_n')] = 0
if ask(S[5], 0xD7, 0, 0, x=20)[0] != got[1]: bad += 1; print('FREED BUFFER NOT TAKEN')
print(f'bftest: {n} fills, {bad} wrong; cycles a fill {min(cyc)[0]} to {max(cyc)[0]} ({sum(t for t, _ in cyc) / sum(b for _, b in cyc):.1f} a byte)'); sys.exit(bad > 0)
