#!/bin/sh
# snap.sh: copy what gen.py reads from the build (./build.sh first) into build/explainer/snap (read-only on the build); then
# python3 docs/explainer-memory/gen.py writes docs/explainer-memory/index.html.  make explainer does both.
set -eu
cd "$(dirname "$0")"; R=../..; D=$R/build/explainer/snap
mkdir -p $D/min $D/sp $D/pf $D/bin
cp $R/build/min/e/compile.txt $R/build/min/e/symbols.txt $R/build/min/e/streams.txt $R/build/min/e/streams.log $R/build/min/e/sv-compile.txt $R/build/min/e/banks.6502 $D/min/
cp $R/build/sp/compile.txt $R/build/sp/symbols.txt $D/sp/; cp $R/build/sp/data.6502 $D/sp/data.txt
cp $R/build/pf/compile.txt $R/build/pf/symbols.txt $R/build/pf/aux-symbols.txt $R/build/pf/aux.txt $D/pf/
cp $R/tile/ek/build/pfw/elk.map $R/tile/ek/build/pfw/elk.lbl $D/pf/
cp $R/build/b-min.log $R/build/b-sp.log $R/build/b-pf.log $D/
cp $R/build/min/e/exile-min.ssd $D/bin/
python3 $R/tools/mapreport.py > $D/mapreport.txt
python3 -c "import hashlib,sys; print('disc md5 ' + hashlib.md5(open(sys.argv[1],'rb').read()).hexdigest()[:8])" $D/bin/exile-min.ssd > $D/commit.txt
