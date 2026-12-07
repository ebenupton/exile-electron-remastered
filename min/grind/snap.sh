#!/bin/sh
# snap.sh OUT [ROOT]: a private copy of the minimal port's build tree, so that building and running it never
# touches ROOT/build/min (other work goes on there).  ROOT (default: this port) gives min/ (copied: the sources
# as they are now) and, by symbolic link, what the build only reads: src/ tools/ pf/ sp/ harness/ build/pf
# build/sp build/min/init.bin and ../disc.  The tree is OUT/port (so ../disc resolves); builds go to
# OUT/port/build/min/{e,o}.  COLD=file replaces the copy's min/cold.txt.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); OUT=$1; ROOT=${2:-$(cd "$HERE/../.." && pwd)}
mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd); T=$OUT/port
rm -rf "$T"; mkdir -p "$T/build/min"
for d in src tools pf sp harness; do ln -s "$ROOT/$d" "$T/$d"; done
ln -s "$ROOT/build/pf" "$T/build/pf"; ln -s "$ROOT/build/sp" "$T/build/sp"
ln -s "$ROOT/build/min/init.bin" "$T/build/min/init.bin"
rm -f "$OUT/disc"; ln -s "$(cd "$ROOT/../disc" && pwd)" "$OUT/disc"
mkdir "$T/min"; ( cd "$ROOT/min" && tar cf - --exclude grind --exclude v --exclude __pycache__ . ) | ( cd "$T/min" && tar xf - )
# COLD=file: that list in place of the copied min/cold.txt (to analyse or gate another choice of cold blocks)
if [ -n "$COLD" ]; then cp "$COLD" "$T/min/cold.txt"; fi
echo "$T"
