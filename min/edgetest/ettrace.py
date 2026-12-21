#!/usr/bin/env python3
"""ettrace.py RUNDIR ADDR[,ADDR...] FROM TO [SLOT]: replay a run (its args.json: the same seed and options give the same run,
store for store) and list, in time order, everything that touched the given ring addresses (hex) in fields FROM..TO: every
screen store (the playfield's with its PC; the sprite bank's plotter and particles'), the plots of SLOT (or of every slot)
with their views, the steps shown and prepared, the interrupts that fell inside a plot, the rewinds; and at each field's
snapshot the window and each address's byte, the oracle's verdict and what it expected."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etlib as L, etscen, etoracle

def main():
    d, addrs, f0, f1 = sys.argv[1], [int(a, 16) for a in sys.argv[2].split(',')], int(sys.argv[3]), int(sys.argv[4])
    slot = int(sys.argv[5]) if len(sys.argv) > 5 else None
    a = json.load(open(f'{d}/args.json'))
    sc = etscen.Scenario(a['seed'], still=a['still'], modes=a['modes'].split(',') if a['modes'] else None, objmodes=a['objmodes'].split(',') if a['objmodes'] else None,
                         nobj=tuple(map(int, a['nobj'].split(','))), delay=tuple(map(int, a['delay'].split(','))), bigdelay=a['bigdelay'], particles=a['particles'], pool=a.get('pool', 'all'), edges=a['edges'].split(',') if a.get('edges') else None)
    em = L.Emu(f'trace{os.getpid()}', sc, f1 + 2); orc = etoracle.Oracle(em, '/private/tmp/claude-501/trace', ndump=0)
    A = set(addrs)
    for r in em.fields():
        if r.field >= f0:
            items = []
            for w in r.pfw:
                if int(w['a']) in A: items.append((int(w['t']), f'  PF store [{int(w["a"]):04x}] {int(w["o"]):02x}->{int(w["v"]):02x} pc {int(w["pc"]):04x}'))
            for w in r.st:
                if int(w['a']) in A:
                    who = 'particle' if int(w['slot']) == L.SPB and int(w['pc']) >= L.S['kp_tbeg'] else 'plotter' if int(w['slot']) == L.SPB else f'slot {int(w["slot"])}'
                    items.append((int(w['t']), f'  {who} store [{int(w["a"]):04x}] {int(w["o"]):02x}->{int(w["v"]):02x} pc {int(w["pc"]):04x}'))
            for e in r.ev:
                ty = L.EVN[int(e['type'])]; t = int(e['t'])
                if ty in ('PRE', 'POST', 'SPPO') and (slot is None or int(e['x']) == slot): items.append((t, f'{ty} slot {int(e["x"])}' + (f' (loop {orc.loop})' if ty == 'PRE' else '')))
                elif ty == 'PS' and (slot is None or int(e['d'][37]) == slot):
                    dd = [int(q) for q in e['d']]
                    items.append((t, f'PS slot {dd[37]}: view {etoracle.clip_of(dd[:26])} old view across from {dd[4+1]*8+(dd[1]>>5)} size {(dd[12+1]*256+dd[8+1])>>5}, down from line {dd[4+3]*32+(dd[3]>>3)} size {(dd[12+3]*256+dd[8+3])>>3}; P_SX {dd[24]:02x} P_SY {dd[25]:02x}; skip {dd[26]:02x} sprite {dd[38]} pal {dd[39]} x {dd[33]}.{dd[29]:02x} y {dd[35]}.{dd[31]:02x} old x {dd[34]}.{dd[30]:02x} y {dd[36]}.{dd[32]:02x}'))
                elif ty == 'SPF': items.append((t, f'sp_field: next slot move {int(e["x"])} (1 right 2 left 3 down 4 up), tail step {int(e["y"]) & 0x7f} (3 down 4 up)'))
                elif ty == 'IRQ' and any(p is not None for p in orc.prog): items.append((t, f'interrupt in a plot: return {int(e["d"][1]):02x}{int(e["d"][0]):02x} slot {int(e["slot"])}'))
                elif ty == 'RW': items.append((t, f'rewind: return {int(e["d"][1]):02x}{int(e["d"][0]):02x}'))
                elif ty == 'JUMP': items.append((t, 'JUMP'))
                elif ty == 'LOOP': items.append((t, f'loop {int(e["d"][0]) | int(e["d"][1]) << 8} begins'))
            for t, s in sorted(items): print(f'{t // L.TPF:7d}.{(t % L.TPF) // 1024:03d}/{t % 1024:04d} {s}')
        orc.field(r)
        if r.field >= f0:
            v = L.fvars(r)
            bad = {ep['addr']: ep for ep in orc.open.values()}
            print(f'{r.field:7d}.158 SNAPSHOT window {v["pf_x"]},{v["pf_y"]} pa0 {v["pa0"]:04x}; ' + '; '.join(f'[{q:04x}]={orc.ring[q - 0x3000]:02x}' + (f' WRONG({bad[q]["reg0"]} want {bad[q]["exp"]:02x})' if q in bad and bad[q]['last'] == r.field else '') for q in addrs))
        if r.field >= f1: break
    em.p.kill()

if __name__ == '__main__': main()
