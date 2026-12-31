#!/bin/bash
# allpairs.sh OUT [J]: hot/allpairs.py whole on the live build, the image pairs the game makes that can pass a tail: the giant wall moving, the maggot machine in its two colours and to its explosion, and every
# image dear from the sheet against its ready-made one.  J at a time.  OUT/*.txt; "ALLPAIRS PASS": none over a clean tail, and no old image with any new one
R=$(cd "$(dirname "$0")/.." && pwd); O=$1; J=${2:-2}; mkdir -p $O; cd $R
run() { while [ $(jobs -rp | wc -l) -ge $J ]; do sleep 0.5; done; nice -n 12 python3 hot/allpairs.py "$1" $2 > "$O/$3.txt" 2>&1 & sleep 1; }
for p in 0 1 2 3; do run giant $p/4 wall-$p; run "two colours" $p/4 machine-$p; run "explosion, ready" $p/4 blast-$p; done
for s in 17/12 5d/2e 56/33 70/65 41/42 4b/6b 4a/6b 16/33 61/f7 3c/42; do run "$s sheet to ready" 0/2 sheet-${s/\//-}; done
wait; cat $O/*.txt | cut -c1-330; python3 - $O <<'P'
import glob, re, sys
t = [open(f).read() for f in sorted(glob.glob(sys.argv[1] + '/*.txt'))]; q = [re.search(r': (\d+) pairs .*the most ([\d.]+) units, over 192: (\d+); any old with any new: ([\d.]+)', x) for x in t]
ok = len(t) == 22 and all(q) and all(int(m[3]) == 0 and float(m[4]) <= 192 for m in q); print('ALLPAIRS', 'PASS' if ok else 'FAIL', f'({sum(int(m[1]) for m in q if m)} pairs, the most {max(float(m[2]) for m in q if m)}, any old with any new {max(float(m[4]) for m in q if m)}, {len([m for m in q if not m])} runs without a result)')
P
