#!/usr/bin/env python3
"""wsplit.py SCENES BUILDS (comma lists): the traced loops (bench/wsplit.sh) split by what ran: a row a loop and build: cycles; the game's logic, its waits, the tail's drawing, the tick, the frame and slots; the images
drawn from the sheet and the pool's fills in it"""
import sys, os, collections
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))   # the repository
R = ROOT; sys.path.insert(0, R + '/bench/worst10'); import tan
FG = ('fg.game', 'fg.main', 'fg.spr', 'fg.hot', 'fg.other'); tot = collections.defaultdict(collections.Counter)
def one(n, s):
    T = f'{R}/build/stage/bench/tree-{n}'; O = f'{R}/build/stage/an-worst/ws/{n}-{s}'; X = tan.Trace(T, O + '/dump.bin', O + '/trace.txt'); ml = X.G['main_loop']; a = int([l for l in open(O + '/cmds.txt') if l.startswith('itr')][0].split()[4])
    vs = X.G.get('vs_wait', -1); st = [i for i in range(X.n) if X.pc[i] == ml and X.bank[i] == '4' and X.dep[i] == 0] + [X.n]; sp = X.S.get('ax_span', -1); bf = X.S.get('bf_fill', -1); o = []
    for q in range(len(st) - 1):
        c = collections.Counter(); 
        for i in range(st[q], st[q + 1]):
            k = X.cls[i]
            if X.bank[i] == 'M' and vs <= X.pc[i] < vs + 13 and X.dep[i] == 0: k = 'fg.wait'
            c['logic' if k in FG else 'wait' if k == 'fg.wait' else 'draw' if k == 'tail.draw' else 'tick' if k == 'tail.tick' else 'frame'] += X.c[i]; c['all'] += X.c[i]
            if X.pc[i] == sp and X.bank[i] == '7': c['sheet'] += 1
            if X.pc[i] == bf and X.bank[i] == '5': c['fills'] += 1
        o.append((a + q, c))
    return o
if __name__ == '__main__':
    SC, BU = sys.argv[1].split(','), sys.argv[2].split(','); D = {(n, s): dict(one(n, s)) for n in BU for s in SC}
    print('scene:loop  build      cycles fields |   logic    wait    draw    tick   frame+slots | sheet spans, fills')
    for s in SC:
        for l in sorted(set.intersection(*[set(D[n, s]) for n in BU])):
            for n in BU:
                c = D[n, s][l]; tot[n].update(c); print(f"{s:>6s}:{l:<4d} {n:6s} {c['all']:9d} {c['all'] / 40000:6.2f} | {c['logic']:7d} {c['wait']:7d} {c['draw']:7d} {c['tick']:7d} {c['frame']:8d}      | {c['sheet']:3d} {c['fills']:2d}")
    print('all the loops:'); 
    for n in BU: c = tot[n]; print(f"            {n:6s} {c['all']:9d} {c['all'] / 40000:6.2f} | {c['logic']:7d} {c['wait']:7d} {c['draw']:7d} {c['tick']:7d} {c['frame']:8d}      | {c['sheet']:3d} {c['fills']:2d}")
