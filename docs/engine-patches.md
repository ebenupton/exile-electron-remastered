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

## P02 (game patch) with E2: the loop's start pages the hot bank itself
`mx_sync` no longer goes through `TH_SPDRAW` (now the spr bank's). E2 + P02 together: 3.429 / 5.392 / 11.975 / 14.500 ->
3.436 / 5.405 / 12.000 / 14.750 (+0.21% mean). Timing-neutral whole recording identical to the reference and the oracle
variant at all 115,570 loops (free cycles 3,202,868,285: +0.10%); the 112 positions 0 not identical.

## E3 Tail-less fields: the sound tick from the stub, no hot-bank entry when nothing is dirty (an-tail 01)
74% of fields have no playfield tail, and half of all tails find nothing to draw, yet every field went stub ->
hot bank -> pushes -> `snd_rx` -> charge -> `xe_run` -> `lw_ep` for the sound tick alone (408 cycles). Now `lw_nt`
goes to `lw_ntx` (`min/lowsd.6502`): the tick's second divider write in line, then the tick with I set (the
interrupts-off span of such a field is the stub's and the tick's alone: under 2,800 cycles after the window), and
- no slot dirty (`W_w`, the tail's own flag, moved to main memory &2F01 so the stub can read it): `snd_n` and `xb` left
  as `sp_exec` would leave them, out by `lw_iq`: 200 cycles;
- a slot dirty: the hot bank by `SP_EXEC2` (&80F3), which does not run the tick again.
Measured on top of P08: 3.405 / 5.356 / 11.888 / 14.500 -> 3.377 / 5.310 / 11.888 / 14.438 (-0.82% mean random,
-0.86% worst windows); ops half drawn 1.34%; `lwtest` 0 wrong; 3,000-loop gate PASS.

## E4 The span's variables at 2 MHz again; `ct_used` in the bank (an-tail 03, 07)
Since the sheet went to the spr bank the executor's span variables (`x_a`, `x_cnt`, `x_r`, `x_ud`, `x_cp`, `x_nc`) were
in main memory so that the sheet loop could read them: 117 accesses a loop from the hot path, each stretched to 1 MHz.
They are the hot bank's again; a sheet span stages them (`xs_stg`: eight bytes to `xz_*` at &0118-&011F, which the
spr bank's loop reads) before its thunk. `ct_used` (a colour table's 32-record scan, 0.12 times a loop) is in the
bank's gap before the loops' page, compared against an immediate; its main-memory place (`SPLOW2`) is one byte now.
3.377 / 5.310 / 11.888 / 14.438 -> 3.358 / 5.290 / 11.907 / 14.562 (-0.56% mean random, -0.38% worst windows; own
worst 0.1% +0.87%: one loop's worth); ops half drawn 1.43% (to be brought back under 1.38%).
