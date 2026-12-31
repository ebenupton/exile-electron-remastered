#!/usr/bin/env python3
"""bftest.py (E42, E43: the pool): hot/bf.6502's bf_get and the spr bank's ax_bf on a bare 6502 (py65), the two banks as the built disc has them, paging and all: every sprite marked
for the buffers, in palettes of every colour, both ways round, both alignments: the buffer's bytes must be mksp's hot image exactly, the bytes round it
unchanged; asked again: found, not filled; with records and jobs holding the buffers: another one, or none.  Prints the cycles of a fill (nominal, 2 MHz)."""
import sys, os, re
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, R + '/hot'); sys.argv = ['mksp.py', 'none']
import mksp as K
from py65.devices.mpu6502 import MPU
sy = lambda f: {m[1]: int(m[2]) for m in re.finditer(r"'([\w.]+)':(\d+)L?", open(f).read())}
TR = os.environ.get('TREE', R); Y = sy(TR + '/build/sp/symbols.txt'); Y.update(AX_BANK=0x2F00, TH_CUR=0x401, TH_SPB=0x403, this_object_palette=0x73); hot = open(TR + '/build/sp/SP.bin', 'rb').read(); aux = open(TR + '/build/min/e/AUX.bin', 'rb').read()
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
    global waits, RACE
    while c.pc != 0x6000 and c.pc != Y['q_fd']:
        if c.pc == Y['sd_wt']:      # (pool A) the wait for a tail: what one would do: the op of slot X drawn, the jobs done; Z = 1, and back
            waits += 1; H[h('D_c') + c.x] = 0; H[h('jq_n')] = 0; H[h('q_rd')] = H[h('q_wr')]; c.p |= 2; lo, hi = M[0x100 + ((c.sp + 1) & 255)], M[0x100 + ((c.sp + 2) & 255)]; c.sp = (c.sp + 2) & 255; c.pc = (lo | hi << 8) + 1; continue
        if RACE and c.pc == Y['bg_w']: H[h('jq_n')] = 0; H[h('jq_rd')] = H[h('jq_wr')]; RACE = 0      # (E96: a tail that comes between the look and the question: the jobs done)
        q9 = c.pc == Y['bg_n0'] + 9; y9 = c.y; c.step(); assert c.processorCycles - n < 200000
        if q9: BOTH.append((y9, c.pc == Y['bg_w']))
    assert M.bk == 5 and M[Y['TH_CUR']] == 5; return c.processorCycles - n
bad = n = waits = 0; cyc = []; BOTH = []; RACE = 0
def ask(s, p, ac, odd, x=4):
    M[Y['this_object_palette']] = p; H[h('q_c0')] = 0; H[h('q_ri')] = x; H[h('q_odd')] = 16 * odd; H[h('q_ud')] = 0
    call(Y['q_locate'], y=s, a=ac); assert not H[h('q_hot')]; t = call(Y['bf_get'], x=x); a = None if c.p & 1 else H[h('R_cpl') + x] | H[h('R_cph') + x] << 8; H[h('R_cpl') + x] ^= 255; return a, t      # (the record's address spoilt: a held place is then not one to be sent back; four() puts it right)
inh = {(s, p, ac) for s, p, ac, _ in K.hot}
POOL = H[h('bk_h')] << 8; assert not POOL & 255
for s in [s for s in K.sprs if K.bfok(s) or K.bflarge(s)]:
    for p in (0x10, 0x34, 0x3E, 0x00, 0x7B, 0xC5, 0xE9, 0xAF):
        for ac in (0, 1):
            if (s, p, ac) in inh: continue
            for odd in (0, 1):
                b4 = bytes(H); a, t = ask(s, p, ac, odd); r = b''.join(bytes(c) for c in [K.hotrect(s, p, ac, odd)]); n += 1; cyc.append((t, len(r)))
                if a is None or bytes(H[a - 0x8000:a - 0x8000 + len(r)]) != r: bad += 1; print('WRONG', hex(s), hex(p), ac, odd); continue
                q = a & 0xFF00; e = [i for i in range(0x4000) if H[i] != b4[i] and not a - 0x8000 <= i < a - 0x8000 + len(r) and 0x0520 <= i < 0x25A0 and not (K.bflarge(s) and 544 <= i + 0x8000 - POOL < 610)]      # (E49: a large one's line table: hot/ln.6502 ln_mk)
                if e: bad += 1; print('OUTSIDE', hex(s), [hex(i) for i in e[:4]])
                a2, t2 = ask(s, p, ac, odd)
                if a2 != a or t2 > 400: bad += 1; print('NOT FOUND AGAIN', hex(s), t2)
                if a < POOL or a + len(r) > POOL + 544: bad += 1; print('NOT IN THE POOL', hex(s))
                hh = len(K.full(s))
                if any((a + c) >> 8 != (a + c + hh - 1) >> 8 for c in range(0, len(r), hh)): bad += 1; print('A COLUMN ACROSS A PAGE', hex(s))
# held buffers
def clear():
    for i in range(4): H[h('bk_s') + i] = 0xFF
    for i in range(32): H[h('R_n') + i] = 0; H[h('R_k') + i] = 0
    H[h('jq_n')] = 0; H[h('bf_i')] = 0
def hold(x, on=3): H[h('R_n') + x] = on
def chk(c, t):
    global bad
    if not c: bad += 1; print('WRONG:', t)
S = [s for s in K.sprs if K.bfok(s) and s != 0x17]; B, P = 0x39, [q[1] for q in K.U if q[0] == 0x39][0]
def four(wait=()):      # four medium images held by slots 0-3; those in wait have an op waiting
    clear(); g = []
    for i in range(4): g.append(ask(S[i], 0xD7, 0, 0, x=2 * i)[0]); hold(2 * i); H[h('R_cpl') + 2 * i] = (g[-1] or 0) & 255; H[h('R_cph') + 2 * i] = (g[-1] or 0) >> 8; H[h('R_f') + 2 * i] = 0x80; H[h('D_lp') + i] = i + 1; H[h('D_l') + i] = 2 * i; H[h('D_c') + i] = int(i in wait)
    H[h('W_own')] = 9; chk(None not in g and len(set(g)) == 4, f'four places {g}'); return g
g = four(); a = ask(S[4], 0xD7, 0, 0, x=18)[0]; back = [i for i in range(4) if H[h('D_l') + i] != 2 * i]
chk(a in g and back == [g.index(a)] and waits == 0, f'four standing: one is sent back and its place taken {a} {back}')
for i in back: x = H[h('D_l') + i]; chk(x == 2 * i + 1 and H[h('R_n') + x] == 3 and H[h('R_n') + 2 * i] == 0 and H[h('R_f') + x] < 0x80 and H[h('R_k') + x] < 0x90, f'the record sent back is a sheet record {x}')
g = four((0, 1, 3)); a = ask(S[4], 0xD7, 0, 0, x=18)[0]; chk(a == g[2] and waits == 0, 'only the one that stands still gives its place')
g = four((0, 1, 2, 3)); H[h('q_rd')] = 0; H[h('q_wr')] = 1; H[h('D_q')] = 2; a = ask(S[4], 0xD7, 0, 0, x=18)[0]; chk(a in g and waits > 0, f'all waiting: the oldest is waited for {waits}'); H[h('q_rd')] = H[h('q_wr')] = 0
waits = 0; g = four()
for k in range(4): H[h('jq_ih') + 2 + k] = g[k] >> 8
H[h('jq_n')] = 4; H[h('jq_rd')] = 2; H[h('jq_wr')] = 6; a = ask(S[4], 0xD7, 0, 0, x=18)[0]; chk(a in g and waits == 1, f'pages with queued jobs: the jobs are waited for {waits}')
clear()
for i in range(16): H[h('D_c') + i] = 0
# the boulder: each alignment its page; with a medium image held in the page: none; a medium image never into its page while it is held, and gone from the keys once one is
for odd in (0, 1):
    clear(); a, t = ask(B, P, 0, odd, x=0); chk(a == POOL + 256 * odd, 'the boulder\'s page'); hold(0); m = [ask(S[i], 0xD7, 0, 0, x=2 * i + 2)[0] for i in range(3) if not hold(2 * i + 2, 0) and True]
    chk(all(v is None or v >> 8 != a >> 8 for v in m), 'a medium image in a held boulder\'s page')
    clear(); ask(B, P, 0, odd, x=0); hold(0); g = []
    for i in range(3): g.append(ask(S[i], 0xD7, 0, 0, x=2 * i + 2)[0]); hold(2 * i + 2)
    chk(g[2] is None and None not in g[:2] and all(v >> 8 == (POOL >> 8) + 1 - odd for v in g[:2]), f'two medium images beside a held boulder {g}')
    chk(ask(B, P, 0, 1 - odd, x=30)[0] is None, 'the boulder over held medium images'); hold(0, 0)
    g = [ask(S[i], 0xD7, 0, 0, x=2 * i + 2)[0] for i in range(3, 5) if hold(2 * i + 2, 0) is None]; hold(8); hold(10)
    a2, t2 = ask(B, P, 0, odd, x=0); chk(a2 is None or t2 > 5000, 'the boulder found though its page was used'); 
clear(); ask(0x17, 0x01, 0, 1, x=0); hold(0); a = ask(0x17, 0x02, 0, 1, x=2)[0]; hold(2); chk(a is not None and a & 255 == 7 and ask(0x17, 0x03, 0, 1, x=4)[0] is None, 'the 133-byte explosion in a second place')
clear(); a, _ = ask(B, P, 0, 1, x=0); H[h('bk_s') + 2] = 0xFF; H[h('jq_n')] = 1; H[h('jq_rd')] = 2; H[h('jq_wr')] = 3; H[h('jq_ih') + 2] = (POOL >> 8) + 2
waits = 0; chk(ask(B, P, 0, 1, x=0)[0] is not None and waits == 1, 'the odd boulder filled over a job reading its last column, not waited for')
# (E68) a medium image held in the first page (one of two ops waiting: it cannot be sent back): the even boulder goes to the second page, whole, marked as that page's; found again there; with both pages held: none
clear(); H[h('bf_i')] = 2; m0 = ask(S[0], 0xD7, 0, 0, x=2)[0]; hold(2); H[h('W_own')] = 1; chk(m0 is not None and m0 >> 8 == POOL >> 8, 'a medium image in the first page')
a, t = ask(B, P, 0, 0, x=0); r = b''.join(bytes(c) for c in [K.hotrect(B, P, 0, 0)]); chk(a == POOL + 256 and H[h('R_k')] == 0x86 and bytes(H[a - 0x8000:a - 0x8000 + len(r)]) == r, f'the even boulder in the second page {a}')
hold(0); a2, t2 = ask(B, P, 0, 0, x=6); chk(a2 == a and t2 < 400, f'found again there {a2} {t2}'); hold(6); H[h('D_c') + 0] = 0; chk(ask(S[1], 0xD7, 0, 0, x=8)[0] is not None and bytes(H[a - 0x8000:a - 0x8000 + len(r)]) == r, 'a medium image after it leaves it whole')
# (2026-12-25, gate/paths.py: bg_n0's test, was the second page the one just refused?) a large image, either alignment, with both pages held by images whose ops wait (none can be sent back): nothing, at once if nothing can be waited for, and the pages as they were; the test seen to go both ways
for odd in (0, 1):
    clear(); H[h('bf_i')] = 0; g = [ask(S[i], 0xD7, 0, 0, x=2 * i + 2)[0] for i in range(4) if hold(2 * i + 2, 0) is None and (hold(2 * i) if i else True) is not False]; hold(8); chk(None not in g and {v >> 8 for v in g} == {POOL >> 8, (POOL >> 8) + 1}, f'four medium images, both pages {g}'); H[h('W_own')] = 9; H[h('q_rd')] = H[h('q_wr')] = 0
    BOTH.clear(); b4 = bytes(H[POOL - 0x8000:POOL - 0x8000 + 512]); a, t = ask(B, P, 0, odd, x=0); chk(a is None and bytes(H[POOL - 0x8000:POOL - 0x8000 + 512]) == b4 and t < 20000, f'the boulder, both pages held: {a} {t}')
    chk(BOTH and BOTH[-1][1] and BOTH[-1][0] >= 2 and (odd or (len(BOTH) == 2 and not BOTH[0][1] and BOTH[0][0] < 2)), f"bg_n0's test, odd {odd}: {BOTH}"); print(f'  a large image, both pages held, odd {odd}: refused after {t} cycles; (Y, gives up): {BOTH}')
# (E96) the last look found every page read by a queued job, and a tail does the jobs before bf_get asks whether anything waits: it must look again, not take the sheet (fin34 and before: the sheet)
waits = 0; g = four()
for k in range(4): H[h('jq_ih') + 2 + k] = g[k] >> 8
H[h('jq_n')] = 4; H[h('jq_rd')] = 2; H[h('jq_wr')] = 6; RACE = 1; a = ask(S[4], 0xD7, 0, 0, x=18)[0]; chk(a in g and not RACE, f'the jobs done between the look and the question: {a}')
print(f'bftest: {n} fills, {bad} wrong; cycles a fill {min(cyc)[0]} to {max(cyc)[0]} ({sum(t for t, _ in cyc) / sum(b for _, b in cyc):.1f} a byte)'); sys.exit(bad > 0)
