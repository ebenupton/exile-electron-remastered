#!/usr/bin/env python3
"""climb_prof.py NAME: the windows' per-PC profiles (bench/prof.sh NAME: prof-NAME/L/prof.bin, prof0.bin, 32 MB a window) reduced to what the
placement climb needs (tools/climb.py), then DELETED: for each window, executions and 2 MHz cycles of every address of the game bank and of main
memory below &3000 -> build/stage/bench/prof-NAME/win.npz (labels, kinds, loops, addresses, ex[win, addr], cy[win, addr]);
and the same for the four banks and main memory whole, all contexts together -> banks.npz (ex[win, bank 4-7 / main, &0000-&3FFF], cy)"""
import sys, os, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = f'{R}/build/stage/bench/prof-{sys.argv[1]}'
kinds = {}
for k in ('rand', 'worst'):
    for e in open(f'{R}/bench/win-{k}.txt').read().split(): kinds[e.split(':')[0]] = k
A = np.r_[0:0x3000, 0x8000:0xC000]; L, Kd, N, EX, CY = [], [], [], [], []; BE, BC = [], []
for l in sorted(os.listdir(D)):
    d = f'{D}/{l}'
    if not os.path.exists(d + '/prof.bin'): continue
    rd = lambda n: np.fromfile(f'{d}/{n}', '<u8').reshape(16, 65536, 2).astype(np.int64)
    p = rd('prof.bin') - rd('prof0.bin'); q = np.concatenate([p[:, :0x3000].sum(0), p[4, 0x8000:0xC000]])
    L.append(int(l)); Kd.append(kinds.get(l, '?')); N.append(len(np.fromfile(d + '/fields.bin', '<u2')) - 3); EX.append(q[:, 1].astype(np.float32)); CY.append((q[:, 0] / 8).astype(np.float32))
    b = np.stack([p[k, 0x8000:0xC000] for k in (4, 5, 6, 7)] + [p[:, :0x4000].sum(0)]); BE.append(b[:, :, 1].astype(np.float32)); BC.append((b[:, :, 0] / 8).astype(np.float32))
    os.remove(d + '/prof.bin'); os.remove(d + '/prof0.bin')
np.savez_compressed(f'{D}/win.npz', labels=L, kinds=Kd, loops=N, addr=A, ex=np.array(EX), cy=np.array(CY)); print(len(L), 'windows', sum(N), 'loops')
np.savez_compressed(f'{D}/banks.npz', labels=L, kinds=Kd, loops=N, ex=np.array(BE), cy=np.array(BC))
