# Engine changes made in port4

The engine is the tile, spr and hot banks, main memory's stubs and the loader. It is not a patch series on an original;
this list is what port4 changed against the previous build (`port` @ `5968c52`), one entry a commit. Game-source
patches are in `patches.md`. Figures are fields a loop on the 108 playthrough windows (mean random / mean worst
windows / own worst 1% / own worst 0.1%) against the commit before.

## E1 The map's bytes are the spr bank's alone (with game patch P01)
`min/mkbanks.py` gives the game the address of the map lookup's `map_data` in the spr bank (`AUX_MAPD`, from
`build/pf/aux-symbols.txt`) and checks that its 1,024 bytes are the game source's `map_data_bytes`. The game's one
read (`rd_map`, cold) pages the spr bank for it. Main memory: 985 bytes free (3 before).
3.426 / 5.387 / 11.957 / 14.562 -> 3.429 / 5.392 / 11.975 / 14.500 (+0.10% mean: 0.48 reads a loop).

## E2 The plot logic leaves the hot bank for the spr bank
The hot bank held, beside the blitter, Exile's own `plot_sprite` cut to what the game's logic reads (`sp_po`,
`e_view`, the dry plot `sp_eb`, `plot_sprite`, `consider_whether_object_has_changed`: 660 bytes of code, their views
and scratch). It is now `sp/pl.6502`, in the spr bank after the particles (entry `SPR_PO`), with its own copies of
the game's two size tables (`build/sp/swl.6502`, written by `sp/mksp.py prep`).
- `TH_SPDRAW` (the game's thunk) pages the spr bank and calls `SPR_PO`; the loader writes the spr bank's number into
  every bank's copy, the spr bank's included (`min/loader.6502 ld_th`); `min/mkbanks.py` copies the foreground thunks
  and `TH_ACT` into the spr bank's image.
- The plot ends with one of two acts on the slot, in the hot bank: `TH_ACT` (12 bytes, the same in both banks) pages
  the hot bank and jumps to its entry `&8003`, `sp_act`: X = 0 show (`dw_show`), 1 ensure (`dw_ensure`), &80 or more a
  loop's start (`sp_dr`, which `gfx_sync` reaches the same way). The act's RTS returns into `TH_SPDRAW`'s own bytes,
  which are the same in every bank, and so to the game.
- What the hot bank reads of the logic's work is in zero page (bytes no trace comparison reads): `SH_FLIP` &5B (the
  new image's way round), `SH_TW`, `SH_TH`, `SH_TA`, `SH_TB` &5C-&5F (a teleporting object's shrunk rectangle).
  `ev_g` &60: the view count the logic's views were made at (`po_init`, in main memory, makes them stale).
- The hot bank's 660 freed bytes hold five more hot images (`HOTBYTES` 8,584 -> 9,250: 92 -> 97 images, 89.4% ->
  90.1% of the playthrough's plotted bytes). A sprite whose rectangle is longer than a page is no longer a candidate
  (it stopped the build).
- Tools: `sp/ebtest.py` runs the dry plot from the spr bank's image; the edge test's emulator has `PLSLOT` (the plot
  logic's bank) and is rebuilt by `min/edgetest/mkelkx-et.sh`; `./build.sh` builds everything in order; the game
  build takes the banks from `build/` (the stored images of earlier builds are gone from the tree).
