#!/usr/bin/env python3
"""bedreport.py RUNDIR [RUNDIR...]: the frame oracle's tallies over several bed runs (their summary.json 'frame'): frames, wrong
frames, each class's frames and bytes per 100,000 frames and its persistence (from the runs' histograms), late frames, the
throughput and latency; then the D bytes' classes (bedclass.py: the edge test's H1-H4 ...) per 100,000 frames."""
import collections, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def pct(h, q):
    n = sum(h.values()); c = 0
    for k in sorted(h):
        c += h[k]
        if c >= q * n: return k
    return 0

def main():
    dirs = sys.argv[1:]; S = [json.load(open(f'{d}/summary.json')) for d in dirs]; F = [s['frame'] for s in S]
    fr = sum(f['frames'] for f in F); per = lambda n: 1e5 * n / max(fr, 1)
    wf = sum(f['wrong_frames'] for f in F); late = sum(f['late_frames'] for f in F)
    print(f'{len(dirs)} runs ({", ".join(os.path.basename(d) for d in dirs)}): {sum(s.get("fields", 0) for s in S)} fields, {fr} frames checked, {sum(s.get("loops", 0) for s in S)} loops')
    print(f'wrong frames: {wf} ({per(wf):.0f} per 100,000); late frames (N1): {late} ({per(late):.1f} per 100,000); map bytes unknown (skipped): {sum(f["unknown_bytes"] for f in F)}')
    print(f'{"class":5} {"frames":>8} {"/100k":>8} {"bytes":>9} {"/100k":>9} {"episodes":>9} {"persist med":>11} {"p90":>5} {"max":>6}')
    for c in ['N1', 'BG', 'D', 'T', 'L', 'S', 'SL', 'ST', 'lit']:
        if c not in F[0]['classes']: continue
        fr_c = sum(f['classes'][c]['frames'] for f in F); by = sum(f['classes'][c]['bytes'] for f in F)
        h = collections.Counter()
        for f in F:
            for k, v in f['classes'][c].get('persist_hist', {}).items(): h[int(k)] += v
        ep = sum(h.values()) or sum(f['classes'][c]['episodes'] for f in F)
        mx = max([f['classes'][c]['persist_max'] for f in F] + [0])
        print(f'{c:5} {fr_c:8} {per(fr_c):8.0f} {by:9} {per(by):9.0f} {ep:9} {pct(h, 0.5) if h else "-":>11} {pct(h, 0.9) if h else "-":>5} {mx:6}')
    T = [f['throughput'] for f in F]; lat = collections.Counter()
    for t in T:
        for k, v in t['latency_hist'].items(): lat[int(k)] += v
    comp = sum(t['completed'] for t in T); req = sum(t['requests'] for t in T)
    print(f'throughput: {comp / max(fr, 1):.3f} requests completed a field ({req / max(fr, 1):.3f} made; {sum(t["superseded"] for t in T)} superseded); '
          f'latency, request to first frame showing it: median {pct(lat, 0.5)}, p90 {pct(lat, 0.9)}, p99 {pct(lat, 0.99)}, max {max(lat) if lat else 0} fields')
    print(f'the edge test\'s DESIGN on the ring: bad byte-fields by region {dict(sum((collections.Counter(s.get("regbad", {})) for s in S), collections.Counter()))}')
    try:
        import bedclass
        by, _ = bedclass.main()
    except SystemExit: pass

if __name__ == '__main__':
    sys.argv = [sys.argv[0]] + sys.argv[1:]
    main()
