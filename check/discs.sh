#!/bin/sh
# check/discs.sh: the game's disc built from source (build/exile-electron.ssd) is the committed exile-electron.ssd byte for
# byte, with its published md5; and the browser player's playback image built from source (build/web/playback.ssd) is
# the image every playback check was proven on.
set -eu
cd "$(dirname "$0")/.."
md5() { python3 -c "import hashlib,sys; print(hashlib.md5(open(sys.argv[1],'rb').read()).hexdigest())" "$1"; }
fail=0
got=$(md5 build/exile-electron.ssd)
if [ "$got" = 7b4a5334986f439746ac105831c03f24 ] && cmp -s build/exile-electron.ssd exile-electron.ssd; then
    echo "exile-electron.ssd: $got (identical to the committed disc)"; else echo "exile-electron.ssd: $got: DIFFERS"; fail=1; fi
got=$(md5 build/web/playback.ssd)
if [ "$got" = de0942704d45725de8c23c863836d4c5 ]; then echo "playback image: $got (the proven image)"; else echo "playback image: $got: DIFFERS"; fail=1; fi
exit $fail
