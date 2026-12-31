#!/bin/sh
# check/reftree.sh TAG: an earlier installed build, from this repository's history, as the gates' reference: the tag's tree
# (git archive) in build/ref/TAG, built with this tree's assembler, kept for the benches as build/stage/bench/tree-TAG (the
# product build) and tree-TAGv (the VWM=1 build), as bench/snap.sh and bench/vbuild.sh keep them.
# The tags before commit a116ce8 built from inputs left in build/ by an earlier build (the original's sprite sheet and tables, the
# sprite list, the first state); that commit's change, which makes them from the source and the committed inputs with every image
# byte-identical, is applied first.  Prints the two GAME.rom md5s.  Done once: a tree already there is kept.
set -e
cd "$(dirname "$0")/.."; R=$PWD; TAG=$1; [ -n "$TAG" ] || { echo "usage: check/reftree.sh TAG"; exit 1; }
O=$R/build/ref/$TAG; BS=$R/build/stage/bench; BEEBASM=$(sh tools/beebasm-path.sh); export BEEBASM
if [ ! -f "$BS/tree-${TAG}v/build/min/e/GAME.rom" ] || [ ! -f "$BS/tree-$TAG/build/min/e/GAME.rom" ]; then
  case "$O" in "$R"/build/ref/*) rm -rf "$O";; esac; mkdir -p "$O"
  git archive "refs/tags/$TAG" | tar -x -C "$O"
  if ! git merge-base --is-ancestor a116ce8 "refs/tags/$TAG"; then
    git show a116ce8 -- hot/sprites/spdata.py hot/sprites/mkorig.py hot/mksp.py main/mkgame.py hot/build.sh build.sh | patch -s -p1 -d "$O"
    git show a116ce8:main/init.bin > "$O/main/init.bin"; git show a116ce8:hot/sprites/sprite-combos.json > "$O/hot/sprites/sprite-combos.json"
  fi
  ( cd "$O" && sh build.sh > build-ref.log 2>&1 ) || { tail -5 "$O/build-ref.log"; exit 1; }
  for v in "" v; do T=$BS/tree-$TAG$v
    if [ "$v" = v ]; then ( cd "$O" && VWM=1 PFBIN=build/pf/PF.bin SPBIN=build/sp/SP.bin sh main/build.sh > build/b-min-v.log 2>&1 ); fi
    case "$T" in "$BS"/tree-*) rm -rf "$T";; esac; mkdir -p "$T/build/min" "$T/build/sp" "$T/build/pf"
    cp -R "$O/build/min/e" "$T/build/min/e"; cp "$O"/build/sp/*.txt "$O"/build/sp/*.bin "$T/build/sp/"; cp "$O"/build/pf/*.txt "$O"/build/pf/*.bin "$T/build/pf/"
    cp "$O/gate/dead-scratch.txt" "$T/"
  done
fi
for v in "" v; do echo "tree-$TAG$v: GAME.rom $(python3 -c "import hashlib, sys; print(hashlib.md5(open(sys.argv[1], 'rb').read()).hexdigest())" "$BS/tree-$TAG$v/build/min/e/GAME.rom")"; done
