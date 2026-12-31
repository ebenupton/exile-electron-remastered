#!/usr/bin/env python3
"""ledger.py NAME: gate/ledger.sh's logs: in every long slot that drew queued images the entries' cost is no more than the slot can draw (RQ0, 290 quanta of 20 cycles), a page's end in each too, and what the ledger has left after them, and after each unit, is never
under 0 (over 290: it went round).  An overdrawn ledger is a slot that does not end for many fields (E100)"""
import sys, os, numpy as np; R = os.path.dirname(os.path.abspath(__file__)) + '/..'; sys.path.insert(0, R + '/bench'); from flick import bl
RQ0 = 290; S = f'{R}/build/stage/bench/led-{sys.argv[1]}'; n = slots = over = under = 0; most = 0; least = RQ0; ex = []; empty = []
for l in sorted(os.listdir(S)):
    d = f'{S}/{l}'
    if not os.path.isdir(d): continue
    n += 1; q, r = bl(d + '/q.bin', 11), bl(d + '/l.bin', 2)
    if not (os.path.exists(d + '/log') and 'done' in open(d + '/log').read()[-40:]) or q is None: empty.append(l); continue
    if not len(q[0]): continue
    a = q[1].astype(int); k = np.arange(8)[None]; use = ((k - a[:, 1:2]) & 7) < a[:, :1]; c = (a[:, 2:10] * use).sum(1); slots += len(c); most = max(most, int(c.max())); w = c > RQ0; over += int(w.sum()); b = a[:, 10] > RQ0 // 2; over += int((b & ~w).sum())
    if (w | b).any(): ex.append((l, 'loaded with', int(c.max()), 'room', int(a[:, 10].max())))
    if r is not None and len(r[0]): v = r[1][:, 0].astype(int) + 256 * r[1][:, 1].astype(int); under += int((v > RQ0).sum()); least = min(least, int(v[v <= RQ0].min())) if (v <= RQ0).any() else least
    if r is not None and len(r[0]) and (v > RQ0).any(): ex.append((l, 'ledger', int(v.max())))
print(f'{n} runs, {slots} slots with images queued; the most loaded {most} of {RQ0} quanta; the least left {least}; loaded over it {over}; the ledger under 0 {under}; runs without a result {len(empty)} {empty[:4]} {ex[:6]}')
ok = n >= 221 and slots > 10000 and not over and not under and not empty; print(f'LEDGER {"PASS" if ok else "FAIL"} ({sys.argv[1]})'); sys.exit(not ok)
