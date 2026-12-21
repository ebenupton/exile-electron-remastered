#!/usr/bin/env python3
"""bedclass.py RUNDIR [RUNDIR...]: the edge test's classes (min/edgetest/etclass.py: H1, H2, H2m, H3, H4b, H4d, H4m, N1, P5, M, ...) for
the DESIGN episodes of bed runs (episodes.jsonl), with the playfield's code ranges taken from the installed bank's symbols
(build/pf/symbols.txt: the edge test's were the bank's of 2026-11-24): a byte the column step or the strip rewrote is 'c', the
vertical step's or the tail's 'v'.  Prints the table and writes RUNDIR/events.json; the counts per 100,000 checked frames too."""
import json, os, re, sys
sys.path.insert(0, '/Users/ebenupton/exile/port4/min/edgetest')
import etclass
P = {m[0]: int(m[1]) for m in re.findall(r"'(\w+)':(\d+)", open('/Users/ebenupton/exile/port4/build/pf/symbols.txt').read())}
C0, V0, V1 = P['cj_sb'], P['pf_jv'], P['pf_trim']
def rkind(pc):
    if pc < 0xA440 or C0 <= pc < V0: return 'c'      # (the engine's strip and display code; the column step's slot code)
    if V0 <= pc < V1: return 'v'                      # (the vertical step's, and the tail's)
    return 'o'
etclass.rkind = rkind

def main():
    dirs = sys.argv[1:]
    etclass.main()
    eps = [e for d in dirs for e in etclass.load(d)]
    ev = etclass.events(eps); by = {}
    for k, es in ev.items(): by.setdefault(k[2], []).append(es)
    fr = sum(json.load(open(f'{d}/summary.json'))['frame']['frames'] for d in dirs)
    print(f'per 100,000 checked frames ({fr} frames):', ', '.join(f'{c} {1e5 * len(es) / max(fr, 1):.1f} events' for c, es in sorted(by.items())))
    return by, fr

if __name__ == '__main__': main()
