#!/bin/bash
# gate/gcopy.sh NAME: a complete private working copy of the tree at build/stage/gt-NAME (gate/gtree.sh + elkgame, docs, the top
# build script, the disc path), built: for a helper's work or a slow gate.  Prints the copy's path.
R=/Users/ebenupton/exile/port4; cd $R; G=$(gate/gtree.sh $1) || exit 1
cp -R ek docs $G/; sed "s#$R#$G#g" build.sh > $G/build.sh; chmod +x $G/build.sh
sed -i '' 's#python3 tools/mkdisc.py ../disc/Exile.ssd#python3 tools/mkdisc.py /Users/ebenupton/exile/disc/Exile.ssd#' $G/min/build.sh
( cd $G && ./build.sh > build/b-copy.log 2>&1 ); cmp -s $G/build/min/e/GAME.rom $R/build/min/e/GAME.rom && echo $G || echo "$G (its build DIFFERS from the live one)"
