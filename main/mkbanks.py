#!/usr/bin/env python3
"""mkbanks.py PF.bin SP.bin OUTDIR: the two banks' images copied to OUTDIR, and OUTDIR/banks.6502: the addresses the
game's low code needs that are not fixed entries.  PF_X (pf_x, then pf_y: the window's place, 4 bytes) is read from
the image: the entry at &8006 (pf_seekx) is JMP to `STX pf_tgx`, and pf_tgx is 5 bytes on from pf_x (tile/pf.6502's
variables: pf_x, pf_y, pf_req, pf_tgx, pf_tgy); pf_seeky's stores must agree.  If a symbols file is given (4th
argument) and has pf_x, it must agree too."""
import os, sys, re, shutil, os
pf, sp, out = sys.argv[1:4]
d = open(pf, 'rb').read(); s = open(sp, 'rb').read()
assert len(d) == 16384 and len(s) == 16384
def jmp(img, a):
    assert img[a - 0x8000] == 0x4C, hex(a); return img[a - 0x7FFF] | img[a - 0x7FFE] << 8
for a in (0x8000, 0x8003, 0x8006, 0x8009, 0x800C): jmp(d, a)
for a in (0x8000, 0x8003, 0x8009): jmp(s, a)
sx = jmp(d, 0x8006) - 0x8000; assert d[sx] == 0x8E, 'pf_seekx is not STX abs'
tgx = d[sx + 1] | d[sx + 2] << 8
sy = jmp(d, 0x8009) - 0x8000; assert d[sy] == 0x8A and d[sy + 3] == 0x8D and (d[sy + 4] | d[sy + 5] << 8) == tgx + 2, 'pf_seeky does not store pf_tgy after pf_tgx'
pfx = tgx - 5
if len(sys.argv) > 4 and os.path.exists(sys.argv[4]):
    m = re.search(r"'pf_x':(\d+)", open(sys.argv[4]).read())
    if m: assert int(m.group(1)) == pfx, f'symbols say pf_x = &{int(m.group(1)):04X}, the image &{pfx:04X}'
assert d[0x3FDB:] == s[0x3FDB:], 'the thunks (common/ipc.6502) differ between the playfield and sprite banks'
# (wa) the fourth bank (spr/aux.6502: the playfield's map lookup), beside the playfield's image (AUX.bin), or AUXBIN: its copy of the
# map lookup's thunk (TH_MAP, 16 bytes) must be the playfield bank's
auxf = os.environ.get('AUXBIN') or os.path.join(os.path.dirname(pf), 'AUX.bin')
xa = open(auxf, 'rb').read(); THM = int(re.search(r'TH_MAP\s*=\s*&(\w+)', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common', 'ipc.6502')).read()).group(1), 16)
assert xa[THM - 0x8000:THM - 0x8000 + 14] == d[THM - 0x8000:THM - 0x8000 + 14], 'the map lookup\'s thunk (TH_MAP) differs between the playfield bank and the fourth'
# pf_frame: JSR the engine's frame; JSR pf_tail; LDX pf_job; LDA pf_tv; ORA pf_busy; TAY; LDA pf_spb; BMI; SEC; JSR IPC; JMP pf_fr2
# (pf_fr2: LDA pf_done; ORA pf_ep; LDX pf_req).  The game's copy of the image has the JSR pf_tail pointed at low's
# lw_tail (main/low.6502: at LW_TAIL), which calls the tail itself when there is anything for it to do: read here are
# the tail's address and the variables lw_tail looks at.  The durable image is not changed.
LW_TAIL = 0x040C
w = lambda a: d[a - 0x8000] | d[a - 0x7FFF] << 8
fr = jmp(d, 0x8003); b = lambda a: d[a - 0x8000]
assert b(fr) == 0x20 and b(fr + 3) == 0x20 and b(fr + 6) == 0xAE and b(fr + 9) == 0xAD and b(fr + 12) == 0x0D and b(fr + 15) == 0xA8 and b(fr + 16) == 0xAD and b(fr + 19) == 0x30 and b(fr + 21) == 0x38 and b(fr + 22) == 0x20 and b(fr + 25) == 0x4C, 'pf_frame is not as main/mkbanks.py expects'
tail, job, busy, fr2 = w(fr + 4), w(fr + 7), w(fr + 13), w(fr + 26)
assert b(fr2) == 0xAD and b(fr2 + 3) == 0x0D and b(fr2 + 6) == 0xAE and w(fr2 + 7) == pfx + 4, 'pf_fr2 is not as main/mkbanks.py expects'
done = w(fr2 + 1); req = w(fr2 + 7)
# (eq, plan section 63: pf_frame's JSR is to pt_qe, the earthquake's test: LDA QK_EQ; ORA eq_m; BNE; JMP pf_tail.  The stub calls pt_qe
# (PF_TAIL); pf_nf is read from pf_tail itself)
ptail = w(tail + 9) if b(tail) == 0xAD and b(tail + 3) == 0x0D and b(tail + 6) == 0xD0 and b(tail + 8) == 0x4C else tail
assert b(ptail) == 0xAD, 'pf_tail does not begin LDA pf_nf'
nf = w(ptail + 1)
if len(sys.argv) > 4 and os.path.exists(sys.argv[4]):
    t = open(sys.argv[4]).read()
    for n, v in (('pf_tv', w(fr + 10)), ('pf_fr_end', fr + 6), ('pf_tail', ptail), ('pt_qe', tail), ('pf_job', job), ('pf_busy', busy), ('pf_done', done), ('pf_req', req), ('pf_nf', nf)):
        m = re.search(rf"'{n}':(\d+)", t)
        if m: assert int(m.group(1)) == v, f'symbols say {n} = &{int(m.group(1)):04X}, the image &{v:04X}'
os.makedirs(out, exist_ok=True)
tv = w(fr + 10)
# (port4: the map's 1,024 bytes are the fourth bank's alone: the game reads them there (game/exile.6502 rd_map).  AUX_MAPD: their address
# (the map lookup's map_data, build/pf/aux-symbols.txt beside the playfield's symbols); the bytes must be the source's map_data_bytes)
_as = os.path.join(os.path.dirname(sys.argv[4]) if len(sys.argv) > 4 else 'build/pf', 'aux-symbols.txt')
mapd = int(re.search(r"'map_data':(\d+)", open(_as).read()).group(1))
_g0 = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'game', 'exile.6502'), encoding='latin-1').read()
_g0 = _g0[_g0.index('.map_data_bytes'):]; _g0 = _g0[:_g0.index('\n.', 20)]
_mb = bytes(int(x, 16) for l in _g0.split('\n') if l.strip().startswith('equb') for x in re.findall(r'\$([0-9A-Fa-f]{2})', l.split(';')[0]))
assert len(_mb) == 1024 and xa[mapd - 0x8000:mapd - 0x8000 + 1024] == _mb, 'the fourth bank\'s map_data is not the game\'s map_data_bytes'
# (section 27, worklist item 36: in the game's copy the call is a JMP (lw_tail comes back by JMP pf_fr_end, or drops only
# the stub's return when the tail is left out), and the frame's closing JMP pf_fr2 is an RTS: nothing reads its result)
# (section 32: low's stub calls the engine's frame itself (PF_FIRQ: pf_frame's first JSR's operand), then the tail, then pf_fr_end:
# only the closing RTS is written into the game's copy now)
dd = bytearray(d); dd[fr + 25 - 0x8000] = 0x60; firq = w(fr + 1)
# (E86, the leak byte: main/page3.6502) the game's copy only: the tail's choice of a column step, and the earthquake's of any, go by lk_t; the column job's end, three cycles that did nothing, goes by lk_c: the strip's buffer's byte that would be stored at &7E07
# cleared, 24 cycles, two units off what the slot has left.  lk_c lies over pt_sl, which goes to main memory (LK_S, main/page3.6502).  (Not over pf_burn: the first field of a start is run before the banks are linked)
Y = {m[1]: int(m[2]) for m in re.finditer(r"'([\w.]+)':(\d+)L?", open(sys.argv[4]).read())}; EN = {m[1]: int(m[2], 16) for m in re.finditer(r'^(ENG_\w+) = &(\w+)', open(os.path.join(os.path.dirname(sys.argv[4]), 'engine.6502')).read(), re.M)}
LK_T = int(re.search(r'^LK_T\s*=\s*&(\w+)', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common', 'ipc.6502'), encoding='latin-1').read(), re.M)[1], 16)
def put(at, was, now): o = at - 0x8000; assert was is None or bytes(dd[o:o + len(was)]) == bytes(was), (hex(at), dd[o:o + 8].hex()); dd[o:o + len(now)] = bytes(now)
lo = lambda x: x & 255; hi = lambda x: x >> 8
sj = [0x8D, lo(job), hi(job)]; h2 = Y['pt_h2'] + 3; put(h2, [0x4C, lo(Y['pt_jb']), hi(Y['pt_jb'])], [0x4C, lo(LK_T), hi(LK_T)]); pg = Y['pq_g']; k = next(i for i in range(pg, pg + 24) if bytes(dd[i - 0x8000:i - 0x7FFD]) == bytes(sj)); put(k, sj, [0x20, lo(LK_T), hi(LK_T)])
LK_S = int(re.search(r'^LK_S\s*=\s*&(\w+)', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common', 'ipc.6502'), encoding='latin-1').read(), re.M)[1], 16)
LK_Q = int(re.search(r'^LK_Q\s*=\s*&(\w+)', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common', 'ipc.6502'), encoding='latin-1').read(), re.M)[1], 16); fl = Y['pf_fill']; put(Y['pt_ff'], [0x20, lo(fl), hi(fl)] * 2, [0x20, lo(LK_Q), hi(LK_Q)])      # (E87: main/snd.6502 lk_q)
bc, lc = Y['pf_bcol'], Y['pt_sl']; vo = Y['pt_vo']; put(vo, [0x20, lo(lc), hi(lc)], [0x20, lo(LK_S), hi(LK_S)]); put(bc, [0x4C, lo(bc + 3), hi(bc + 3)], [0x4C, lo(lc), hi(lc)]); HB = EN['ENG_HBUF0']; assert lo(HB) == 0 and hi(HB) == hi(HB + 175)
code = [0xAD, lo(Y['cz_a'] + 1), hi(Y['cz_a'] + 1), 0x18, 0x69, 0xFF, 0xAA, 0xA9, 0, 0x9D, lo(HB), hi(HB), 0xEA, 0xEA, 0x4C, lo(bc + 3), hi(bc + 3)]; assert dd[lc + 19 - 0x8000] == 0x60 and len(code) <= 20 and hi(lc) == hi(lc + len(code)); put(lc, None, code); lko = lc + 5
o = next(i for i in range(15) if dd[Y['pl_al'] + i - 0x8000] | dd[Y['pl_ah'] + i - 0x8000] << 8 == Y['pf_ucol'] + 1); u = dd[Y['pf_ucol'] + 1 - 0x8000]; x = dd[Y['pl_x'] + o - 0x8000]; assert (u ^ x) >= 2; dd[Y['pl_x'] + o - 0x8000] = u ^ ((u ^ x) - 2)
open(f'{out}/PF.bin', 'wb').write(dd); shutil.copyfile(sp, f'{out}/SP.bin')
# (o5, study 5) AUX gets the sprite bank's cold path (spr/ax.6502): the sheet, its loop and colour tables at &8A67-&97FF (AXC.bin), the
# colour tables' maker and palettes at &B900-&B9FF (AXB.bin), and the thunks TH_AX (&BEE0-&BF12) byte for byte as the sprite bank's
xa = bytearray(xa) + bytes(0x4000 - len(xa)); sd = os.path.dirname(sp)
axc = open(os.path.join(sd, 'AXC.bin'), 'rb').read(); axb = open(os.path.join(sd, 'AXB.bin'), 'rb').read()
# (pa) and the particles (spr/pa.6502: PAX.bin, &9800-&AFFF) and their thunks TH_PA (&BF35-&BF66, spr/path.6502) byte for byte as the sprite bank's
_ipc = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common', 'ipc.6502')).read(); _g = lambda n: int(re.search(rf'^{n}\s*=\s*&(\w+)', _ipc, re.M).group(1), 16)
tpa = _g('TH_PA'); tpe = tpa + 58; pax = open(os.path.join(sd, 'PAX.bin'), 'rb').read() if os.path.exists(os.path.join(sd, 'PAX.bin')) else b''
for lo, data in ((0x8A67, axc), (0xB900, axb), (0xBEE0, s[0x3EE0:0x3F1F]), (0xBFDB, s[0x3FDB:0x4000])) + (((0x9800, pax), (tpa, s[tpa - 0x8000:tpe - 0x8000])) if pax else ()):
    assert not any(xa[lo - 0x8000:lo - 0x8000 + len(data)]), f'AUX at &{lo:04X} is not free for the cold path'
    xa[lo - 0x8000:lo - 0x8000 + len(data)] = data
assert len(axc) == 0x9800 - 0x8A67 and len(axb) == 0x100 and (not pax or (len(pax) == 0x1800 and tpa >= 0xBF35))
open(f'{out}/AUX.bin', 'wb').write(xa)
rw = [s[0xF8 + 2 * k] | s[0xF9 + 2 * k] << 8 for k in range(4)]   # (the sprite bank's sp_rw at &80F6: the up-down hot loop's restart (&80F6), the upright one's (its LDA; BMI 8 on, STA 10 on), the sheet loop's BMI and STA, its restart: low's lw_iq)
qd = s[0xF6] | s[0xF7] << 8
assert all(0x8000 <= a < 0xC000 for a in rw) and xa[rw[1] - 0x8003] == 0x59 and xa[rw[2] - 0x8000] == 0x99 and xa[rw[3] - 0x8000] == 0xBD, 'the sprite bank has no sp_rw at &80F6 (o5: the sheet loop\'s in AUX)'
b_ = lambda a: s[a - 0x8000]
assert b_(rw[0]) == 0xB9 and b_(rw[0] + 3) == 0xF0 and b_(rw[0] + 5) == 0x59 and b_(rw[0] + 8) in (0x30, 0x10) and b_(rw[0] + 10) == 0x99, 'the upright hot loop is not LDA abs,Y : BEQ : EOR abs,Y : BMI (BPL: section 50) : STA abs,Y'
assert b_(qd) == 0xBD and b_(qd + 3) == 0xF0 and b_(qd + 5) == 0x59 and b_(qd + 8) in (0x30, 0x10) and b_(qd + 10) == 0x99, 'the up-down hot loop is not LDA abs,X : BEQ : EOR abs,Y : BMI : STA abs,Y'
assert xa[rw[1] - 0x8000] in (0x30, 0x10) and xa[rw[1] - 0x7FFE] == 0x99 and rw[2] == rw[1] + 2, 'the sheet loop (AUX) is not EOR abs,Y : BMI : STA abs,Y'
assert len({rw[0] >> 8, (rw[0] + 10) >> 8, qd >> 8, (qd + 10) >> 8}) == 1, 'the hot line loops are not in one page (low2.6502 lw_iq compares one high byte)'
assert len({rw[1] >> 8, rw[2] >> 8, rw[3] >> 8}) == 1, 'the sheet loop (AUX) is not in one page (low2.6502 lw_iq compares one high byte)'
import re as _re; spiq = int(_re.search(r"'sp_iq':(\d+)", open(os.path.join(sd, 'symbols.txt')).read())[1])      # (E49) the hot bank's restart of an interrupted screen byte
open(f'{out}/banks.6502', 'w').write(f'\\ generated by main/mkbanks.py from {pf}\nTL_JOB = &{job:04X}\nTL_PA0 = &{EN["ENG_PA0"]:04X}\nTL_EOL = &{Y["cj_eol"]:04X}\nTL_EOH = &{Y["cj_eoh"]:04X}\nTL_LKO = &{lko:04X}\nTL_FAR = &{Y["pt_far"]:04X}\nTL_FY = &{Y["pt_fy"]:04X}\nTL_FILL = &{Y["pf_fill"]:04X}\nTL_T2 = &{Y["pf_t"] + 2:04X}\nTL_LAST = &{Y["pf_last"]:04X}\nAUX_MAPD = &{mapd:04X}\nSP_QK = &{rw[0]:04X}\nSP_QD = &{qd:04X}\nSP_IQ = &{spiq:04X}\nSP_QE = &{rw[1]:04X}\nSP_QS = &{rw[2]:04X}\nSP_QC = &{rw[3]:04X}\nPF_X = &{pfx:04X}\nLW_TAIL = &{LW_TAIL:04X}\nPF_TAIL = &{tail:04X}\nPF_NF = &{nf:04X}\nPF_JOB = &{job:04X}\nPF_BUSY = &{busy:04X}\nPF_DONE = &{done:04X}\nPF_REQ = &{req:04X}\nPF_TV = &{tv:04X}\nPF_FREND = &{fr + 6:04X}\nPF_FIRQ = &{firq:04X}\n' + ''.join(f'PF_HOLD = &{int(m.group(1)):04X}\n' for m in [re.search(r"'pf_hold':(\d+)", open(sys.argv[4]).read())] if m) + ''.join(f'PF_LAST = &{int(m.group(1)):04X}\n' for m in [re.search(r"'pf_last':(\d+)", open(sys.argv[4]).read())] if m) + (lambda m: f'PF_FL = &{int(m.group(1)):04X}\n' if m else 'PF_FL = &0000\n')(re.search(r"'pf_fl':(\d+)", open(sys.argv[4]).read())) + (lambda m: f'PF_PWFX = &{int(m.group(1)):04X}\n' if m else 'PF_PWFX = &2F13\n')(re.search(r"'pw_fx':(\d+)", open(sys.argv[4]).read())) + ''.join(f'PF_ENGWX = &{m.group(1)}\n' for m in [re.search(r"^ENG_WX = &([0-9A-F]+)", open(os.path.join(os.path.dirname(sys.argv[4]), 'engine.6502')).read(), re.M)] if m))   # (fx: the engine's wx, which the stub sets for the shudder)
print(f'banks: pf_x at &{pfx:04X}; pf_tail at &{tail:04X}; the engine\'s frame at &{firq:04X}: low\'s stub calls them itself')
