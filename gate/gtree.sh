#!/bin/bash
# gate/gtree.sh NAME: a private copy of the tree as it stands (sources, tools, build/ but not build/stage) at build/stage/gt-NAME, with every
# tool's root re-pointed at the copy, so that the slow gates that read the live tree (gate/tools.sh, gate/edge.sh) can run there while
# the live tree moves on.  Prints the copy's path.  An older copy of the same name is replaced.
R=$(cd "$(dirname "$0")/.." && pwd); T=$R/build/stage/gt-$1; [ -n "$1" ] || exit 1
case "$T" in $R/build/stage/gt-*) rm -rf "$T";; esac
mkdir -p $T/build; cd $R
for d in game tile spr hot main common tools gate bench; do cp -R $d $T/; done
for d in min pf sp world; do cp -R build/$d $T/build/; done
cp build/elk-*.bin build/elk-symbols.txt build/sprite-combos.json $T/build/ 2>/dev/null
grep -rlI "$(cd "$(dirname "$0")/.." && pwd)" $T --exclude-dir=stage 2>/dev/null | while read f; do sed -i '' "s#$(cd "$(dirname "$0")/.." && pwd)#$T#g" "$f"; done
echo $T
