#!/bin/bash
# md5all.sh ROOT [VTREE]: md5 of every output image and symbol table of the tree at ROOT (run it before and after
# relayout.py: the two listings must be identical).  Paths are printed relative to ROOT, sorted.  Images: build/min/e
# (the product: *.rom *.bin LOWIMG exile-min.ssd), build/min/o (the oracle), build/sp, build/pf, the engine (ek or
# tile/ek build/pfw/elk.bin, printed as ENGINE/elk.bin); symbols: symbols.txt of each.  VTREE: a VWM=1 snapshot
# (bench/vbuild.sh NAME -> build/stage/bench/tree-NAMEv), printed as VTREE/...
R=$(cd "${1:-.}" && pwd) || exit 1
one() { # DIR LABEL
  [ -d "$1" ] || return
  ( cd "$1" && find . -maxdepth 1 -type f \( -name '*.rom' -o -name '*.bin' -o -name '*.ssd' -o -name 'LOWIMG' -o -name 'symbols.txt' -o -name 'aux-symbols.txt' -o -name 'demo-symbols.txt' \) | sed 's#^\./##' | LC_ALL=C sort | while read f; do echo "$(md5 -q "$f")  $2/$f"; done )
}
for d in build/min/e build/min/o build/sp build/pf; do one "$R/$d" $d; done
for e in ek tile/ek; do [ -f "$R/$e/build/pfw/elk.bin" ] && echo "$(md5 -q "$R/$e/build/pfw/elk.bin")  ENGINE/elk.bin"; done
if [ -n "$2" ]; then for d in build/min/e build/sp build/pf; do one "$2/$d" VTREE/$d; done; fi
