#!/bin/sh
# snap.sh OUT [ROOT]: a private copy of port4's sources and built banks (OUT/port), so that building and running it never touches ROOT/build.  The banks' images (build/sp, build/pf) are copied as
# they are: only the game bank, main memory and the loader are assembled again (main/build.sh)
set -e
HERE=$(cd "$(dirname "$0")" && pwd); OUT=$1; ROOT=${2:-$(cd "$HERE/../.." && pwd)}
mkdir -p "$OUT"; OUT=$(cd "$OUT" && pwd); T=$OUT/port
rm -rf "$T"; mkdir -p "$T/build/min"
for d in game main common hot spr tile gate; do cp -R "$ROOT/$d" "$T/$d"; done
ln -s "$ROOT/tools" "$T/tools"; cp -R "$ROOT/build/sp" "$ROOT/build/pf" "$T/build/"; for f in "$ROOT"/build/elk-* "$ROOT"/build/sprite-combos.json; do cp "$f" "$T/build/"; done
[ ! -f "$ROOT/build/min/init.bin" ] || cp "$ROOT/build/min/init.bin" "$T/build/min/"
rm -f "$OUT/disc"; ln -s "$(cd "$ROOT/../disc" && pwd)" "$OUT/disc"
echo "$T"
