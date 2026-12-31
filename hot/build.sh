#!/bin/bash
set -e
cd "$(dirname "$0")/.."
BEEBASM=${BEEBASM:-$(sh tools/beebasm-path.sh)}; B=build/sp
export BG8=${BG8:-1}            # (section 50: the background colour 8: the plotter's and the particles' background tests flipped)
mkdir -p $B
python3 hot/sprites/mkorig.py        # (the original's sprite sheet and tables, from game/orig.6502)
python3 hot/mkvars.py
# the game's zero page, by its own names, for Exile's plotter (hot/plot.6502); its own sixteen bytes &57-&66 are the bank's (plot.6502 pz, section 26)
grep -E "^(target_square_[xy](_low)?|this_object_timer|this_object_timer_old|this_sprite_(width|height)(_old)?|this_object_[xy](_low)?(_old)?|skip_sprite_calculation_flags|this_object_flags(_old)?|this_object_flipping_flags(_old)?|this_object_palette(_old)?|this_object_sprite(_old)?|screen_address|zp_various_9c|plotter_x|current_object)=" game/exile.6502 > $B/gzp.6502
python3 hot/mksp.py prep
$BEEBASM -D BG8=$BG8 -i hot/sp.6502 -v > $B/compile.txt 2>&1 || { grep -B4 -A8 "error" $B/compile.txt | head -40; exit 1; }
$BEEBASM -D BG8=$BG8 -i hot/sp.6502 -d 2>/dev/null | grep "^\[{" > $B/symbols.txt
python3 hot/mkvars.py merge
grep "^sprite bank" $B/compile.txt
python3 hot/mksp.py image
python3 hot/tcheck.py || { echo "the timed code is not page-safe as placed: python3 hot/place.py, then build again"; exit 1; }
