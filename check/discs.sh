#!/bin/sh
# check/discs.sh: the two discs built from source (build/exile-electron.ssd, build/exile-electron-demo.ssd) are the
# committed exile-electron.ssd and exile-electron-demo.ssd byte for byte, and those have their published md5s.
set -eu
cd "$(dirname "$0")/.."
fail=0
for d in exile-electron.ssd:7b4a5334986f439746ac105831c03f24 exile-electron-demo.ssd:de0942704d45725de8c23c863836d4c5; do
    f=${d%%:*}; want=${d#*:}
    got=$(python3 -c "import hashlib,sys; print(hashlib.md5(open(sys.argv[1],'rb').read()).hexdigest())" "build/$f")
    if [ "$got" = "$want" ] && cmp -s "build/$f" "$f"; then echo "$f: $got (identical to the committed disc)"; else echo "$f: $got, want $want: DIFFERS"; fail=1; fi
done
exit $fail
