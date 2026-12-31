#!/bin/sh
# snap.sh OUT [ROOT]: a private copy of the build tree, so that building and running it never touches ROOT/build/min
# (other work goes on there).  ROOT (default: this tree) gives main/ and game/ (copied: the sources as they are now)
# and, by symbolic link, what the build only reads: tools/ tile/ spr/ hot/ common/ gate/ build/pf build/sp
# build/min/init.bin and ../disc.  The tree is OUT/port (so ../disc resolves); builds go to OUT/port/build/min/{e,o}.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); OUT=$1; ROOT=${2:-$(cd "$HERE/../.." && pwd)}
mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd); T=$OUT/port
rm -rf "$T"; mkdir -p "$T/build/min"
for d in tools tile spr hot common gate; do ln -s "$ROOT/$d" "$T/$d"; done
ln -s "$ROOT/build/pf" "$T/build/pf"; ln -s "$ROOT/build/sp" "$T/build/sp"
ln -s "$ROOT/build/min/init.bin" "$T/build/min/init.bin"
rm -f "$OUT/disc"; ln -s "$(cd "$ROOT/../disc" && pwd)" "$OUT/disc"
for d in main game; do mkdir "$T/$d"; ( cd "$ROOT/$d" && tar cf - --exclude __pycache__ . ) | ( cd "$T/$d" && tar xf - ); done
echo "$T"
