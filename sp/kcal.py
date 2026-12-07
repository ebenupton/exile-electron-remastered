#!/usr/bin/env python3
"""kcal.py: the kernel's timing on a bare 6502 (py65): each way through a slot must take the slot's time and a
constant.  Calls sp_slot with a slot's microseconds and hand-made records; screen accesses counted as the
Electron's (1 MHz, on its clock).  Prints, for each case, the slot's length less twice its microseconds: every
line should show the same number for a given slot kind."""
import sys, os, collections
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(here, '..', 'tools', 'sprites'))
from twobank import Machine
M = Machine(); S = M.S; b = M.m.bank[1]
def sp(n, v=None, o=0):
    if v is None: return b[S[n] - 0x8000 + o]
    b[S[n] - 0x8000 + o] = v
M.call(1, 0x8000, 1, 0)
SCR = {S['hu_1']: 1, S['hu_2']: 2}; SCR.update({S[k]: v for k, v in (('ud_1', 1), ('ud_2', 2), ('cu_1', 1), ('cu_2', 2), ('cf_1', 1), ('cf_2', 2)) if k in S})
def slot(us, kind):
    """One slot: kind 0 above the window, else 1 + the playfield's move.  Returns cycles."""
    mpu = M.mpu; M.m.cur = 1; mpu.x = us & 255; mpu.y = (us >> 8) | kind << 4; mpu.p &= 0xFE; mpu.sp = 0xFD; M.m.lo[0x1FF] = (M.STOP - 1) >> 8; M.m.lo[0x1FE] = (M.STOP - 1) & 255
    mpu.pc = S['sp_slot']; t = mpu.processorCycles
    while mpu.pc != M.STOP:
        k = SCR.get(mpu.pc)
        if k: w = (mpu.processorCycles - t + PH) & 1; mpu.processorCycles += w + k
        mpu.step()
    return mpu.processorCycles - t
PH = int(os.environ.get('PH', '1'))
def rec(i, n, inside=1, x=None, y=None, k=None):
    sp('r_n', n - 1, i); sp('r_f', (S[k] & 255) if k else 0, i); a = 0x4000 + 16 * i; sp('r_dl', a & 255, i); sp('r_dh', a >> 8, i); sp('r_sl', 0, i); sp('r_sh', 0xB0, i)
    sp('r_x', (sp('cl_x') + (5 if inside else 200)) & 255 if x is None else x, i); sp('r_y', (sp('cl_r') + 3) & 255 if y is None else y, i)
def run(name, us, kind, recs, slots=1):
    q0 = Q0[0]; Q0[0] = (Q0[0] + 23) & 63; sp('q_h', q0); sp('q_t', (q0 + len(recs)) & 63); sp('ch', 0); sp('ss_j', S['ss_6'] & 255, 1)
    for i, r in enumerate(recs): rec((q0 + i) & 63, *r) if isinstance(r, tuple) else rec((q0 + i) & 63, r)
    out = []
    for k in range(slots): c = slot(us, kind); out.append(c - 2 * us)
    print(f'{name:44s} {us:5d} us: {out}  left on the ring {(sp("q_t") - sp("q_h")) % 64}')
import re
K = {m.group(1): int(m.group(2)) for f in ('costs.6502', '../pf/pf.6502') for m in re.finditer(r'^(SP_S\w+|PF_BURN_\w+)\s*=\s*(\d+)', open(os.path.join(here, f)).read(), re.M)}
US6 = K['SP_S6']; US8 = K['SP_S8']; USB = K['SP_SB']; Q0 = [0]     # (the slots' times: sp/costs.6502)
run('nothing', US6, 0, [])
run('one outside (column)', US6, 0, [(3, 0)])
run('one outside (row)', US6, 0, [(3, 1, None, (sp('cl_r') + 40) & 255)])
run('five outside', US6, 0, [(3, 0)] * 5)
for n in range(1, 9): run(f'one run of {n}', US6, 0, [n])
run('four runs of 8, 3, 1, 5', US6, 0, [8, 3, 1, 5])
run('runs of 8: the slot ends before one', US6, 0, [8] * 12)
run('outside ones until the slot has no time to look', US6, 0, [(3, 0)] * 60)
run('long slot, nothing', USB, 1, [])
run('long slot, runs of 8 through its top-ups', USB, 1, [8] * 30)
run('long slot, 40 runs: ends before one', USB, 1, [8] * 40)
for u, recs in ((0, []), (6, [8]), (40, [8]), (40, [8, 8]), (150, [8] * 4), (150, [(3, 0)] * 3 + [5, 2]), (235, [8] * 12)):       # (after a move: X = units of 6 microseconds: the slot is 12 cycles a unit and a constant)
    q0 = Q0[0]; Q0[0] = (Q0[0] + 23) & 63; sp('q_h', q0); sp('q_t', (q0 + len(recs)) & 63); sp('ch', 0)
    for i, r in enumerate(recs): rec((q0 + i) & 63, *r) if isinstance(r, tuple) else rec((q0 + i) & 63, r)
    c = slot(u, 2); print(f'{"slot after a move, " + str(u) + " units, " + str(len(recs)) + " records":44s} units: [{c - 12 * u}]  left on the ring {(sp("q_t") - sp("q_h")) % 64}')
for n in range(1, 9): run(f'one up-down run of {n}', US6, 0, [(n, 1, None, None, 'kh_ud')])
run('up-down runs of 8, 3, 1, 5, 2', US8, 0, [(n, 1, None, None, 'kh_ud') for n in (8, 3, 1, 5, 2)])
if os.environ.get('LONG'):
    for k in (1, 3, 4, 5, 6, 11, 12, 13, 18, 19, 20, 25): run(f'long slot, {k} runs of 8', USB, 1, [8] * k)
    for k in (20, 21, 40, 41, 42, 60): run(f'long slot, {k} outside', USB, 1, [(3, 0)] * k)
if os.environ.get('COLD'):
    for z in ('kt_a', 'kt_b', 'kt_fa', 'kt_fb'):
        for n in range(1, 9): run(f'one sheet run of {n} ({z})', US6, 0, [(n, 1, None, None, z)])
        run(f'sheet runs until the slot ends ({z})', US6, 0, [(5, 1, None, None, z)] * 9)
    run('up-down runs until the slot ends', US6, 0, [(5, 1, None, None, 'kh_ud')] * 9)
