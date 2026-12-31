# tile: the playfield bank

The scrolling tiled background: elkgame, the playfield engine (`ek/`, assembled with cc65's ca65 and ld65; its own
README and docs), and the bank built on it (`pf.6502`): the window onto the map, the water (`water.6502`), the earthquake
(`eqw.6502`), the jump redraw (`jump.6502`, `jsync.6502`). `mkwmap.py` turns the original's map code
(`mapsrc/`) into the bank's map; `data/` holds the tiles and palette tables baked from the original. `build.sh` makes
`build/pf/PF.bin`; `sim.py`, `sqcheck.py` and `memcheck.py` are its checks.
