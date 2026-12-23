#!/usr/bin/env python3
"""lwtest.py: low's interrupt exit (main/low.6502 lw_iq: the rewind of an interrupted screen read-modify-write) on a
bare 6502 (py65), from build/min/e (LOW image, symbols, banks.6502).  For every return address in the page that holds
both line loops (hot/loops.6502), the 64 bytes either side of it, the same low bytes in the pages either side and in
others (a page of the bank, of low, of the cold area), with the foreground's bank the sprite bank and not: the
stub's exit run to its RTI; the return address it leaves must be qu_ld (qd_ld) for the upright (up-down) hot loop's BMI or STA (+ 8, + 10)
and q_cd for the sheet loop's (q_eor + 3, q_st), else unchanged; X, Y, A (from &FC) and P as they were."""
import re, ast, os
from py65.devices.mpu6502 import MPU
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); B = f'{R}/build/min/e'
S = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{B}/symbols.txt').read()))[0]
K = {m.group(1): int(m.group(2), 16) for m in re.finditer(r'^(\w+) = &(\w+)', open(f'{B}/banks.6502').read(), re.M)}
SP = ast.literal_eval(re.sub(r'(\d+)L\b', r'\1', open(f'{R}/build/sp/symbols.txt').read()))[0]
assert K['SP_QK'] == SP['qu_ld'] and K['SP_QD'] == SP['qd_ld'] and K['SP_QE'] == SP['a_eor'] + 3 and K['SP_QS'] == SP['a_st'] and K['SP_QC'] == SP['a_cd']
AXW = {SP['a_eor'] + 3: SP['d_re'], SP['a_st']: SP['d_re']}   # (worst-ten 5: the sheet's two loops: each window's restart, ax_iq)
if 'u_re' in SP: AXW.update({SP['u_eor'] + 3: SP['u_re'], SP['u_st']: SP['u_re']})   # (o5: the sheet loop's in AUX)
low = open(f'{B}/LOW.bin', 'rb').read()
sp = open(f'{R}/build/sp/SP.bin', 'rb').read()
ax = open(f'{B}/AUX.bin', 'rb').read(); AXB = 0x2F00     # (o5: AUX, bank 7, AX_BANK: common/ipc.6502)
qc = K['SP_QC'] & 0xFF00
qk = K['SP_QK']; n = bad = back = 0; pg = qk & 0xFF00
for bank in (S and 5, 4, 7):
    pcs = list(range(pg - 64, pg + 256 + 64)) + list(range(qc - 64, qc + 256 + 64)) + [a for w in AXW for a in range((w & 0xFF00) - 64, (w & 0xFF00) + 320)] + [(w + d) & 0xFFFF for w in AXW for d in (-0x100, 0x100)] + [(p + d) & 0xFFFF for d in (-0x100, 0x100, 0x200, -0x2C00, 0x3000) for p in (qk, qk + 8, qk + 10, K['SP_QD'] + 8, K['SP_QD'] + 10, K['SP_QE'], K['SP_QS'])] + [0x0400 + (qk & 255) + 8, 0x0500 + (K['SP_QS'] & 255)]
    if 'ln_b' in SP: pcs += list(range((SP['ln_b'] & 0xFF00) - 64, (SP['ln_b'] & 0xFF00) + 320))      # (E49: the line loop's nine blocks, hot/ln.6502)
    for pc in pcs:
        mem = bytearray(65536); mem[S['low_start']:S['low_start'] + len(low)] = low; mem[0x8000:0xC000] = ax if bank == 7 else sp; mem[AXB] = 7
        mem[S['cur_bank']] = bank; mem[S['lw_sp']] = 5
        m = MPU(memory=mem); m.sp = 0xF0
        # the stack as the stub leaves it: PCH PCL P (the interrupt's); X and Y are in the exit's immediates (section 27)
        for v in (pc >> 8, pc & 255, 0x31): mem[0x100 + m.sp] = v; m.sp -= 1
        assert mem[S['lw_rx']] == 0xA2 and mem[S['lw_ry']] == 0xA0; mem[S['lw_rx'] + 1] = 0xA5; mem[S['lw_ry'] + 1] = 0x5A
        mem[0xFC] = 0x3C; m.pc = S['lw_iq']; m.x = 0x11; m.y = 0x22; steps = 0
        while mem[m.pc] != 0x40:
            m.step(); steps += 1; assert steps < 500
        m.step()                                        # (the RTI)
        off = pc - qk
        want = pc
        if bank == 5 and pc in (qk + 8, qk + 10): want = qk; back += 1
        if bank == 5 and pc in (K['SP_QD'] + 8, K['SP_QD'] + 10): want = K['SP_QD']; back += 1
        if bank == 5 and 'ln_b' in SP and SP['ln_b'] <= pc < SP['ln_e'] and (pc - SP['ln_b']) % 11 in (6, 8): want = pc - (pc - SP['ln_b']) % 11; back += 1
        if bank == 7 and pc in AXW: want = AXW[pc]; back += 1
        ok = m.pc == want and m.x == 0xA5 and m.y == 0x5A and m.a == 0x3C and (m.p & 0xCF) == (0x31 & 0xCF) and m.sp == 0xF0
        n += 1; bad += not ok
        if not ok: print(f'bank {bank} pc {pc:04X}: returned to {m.pc:04X} (want {want:04X}) A {m.a:02X} X {m.x:02X} Y {m.y:02X} P {m.p:02X} S {m.sp:02X}')
print(f'lwtest: {n} return addresses ({back} in a read-modify-write window, sent back), {bad} wrong')
