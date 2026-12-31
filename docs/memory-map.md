# Memory map: four banks by role, and main memory

`python3 tools/mapreport.py` prints the sizes from the last build. This page describes the installed build, fin40 (27 December 2026): free there are 8 bytes in the
game bank, none in the tile bank, 92 in spr, none in hot (its last image fills it) and 21 in main memory, in runs of 4 to 9 (the cold area is full since fin40). Bank numbers are the loader's choice (defaults:
game 4, hot 5, tile 6, spr 7); only plain bank numbers (bits 4-7 clear) are ever written to `&FE05`.

## The four banks

| bank | role | contents | source files |
|---|---|---|---|
| **game** (16K, 2 MHz) | hot code and data of the original game | the source's `hot` pass (Exile's hot routines), its `low` pass (the original's tables and state block, in the original's order) and `common` pass (page-aligned tables); the hot glue the game calls every loop or field: `gfx_sync`, `vw_make`'s quick way, `pq_push`, the sound tick as the tail runs it (the units run it from the spr bank when they have room: E16); the foreground thunks at &BFDB | `game/exile.6502` (areas hot, low, common), `game/gfx.6502`, `game/part.6502`, `game/sndg.6502` |
| **tile** (16K) | the scrolling tiled background only | elkgame's engine (&8000-&8CAC: the frame, the raster lock, the window, the slots it owns), the playfield (map to ring, steps, edge blitters, the tail), the playfield's map and tiles, the water's raster split, the line tails | `tile/ek/` (elkgame), `tile/pf.6502`, `tile/water.6502`, `tile/eqw.6502`, `tile/mkpf.py`, `tile/mkpfmap.py` |
| **spr** (16K) | slow-path sheet ops and other support | the map lookup (&8000-&8A66: the playfield's, and since E1 the game's one copy of the map's bytes); the sheet's loop, the colour tables, the sheet (86 images); the particles (their table, kept pixels, timed unit); **the plot logic** (Exile's `plot_sprite` cut to what the logic reads, with the fast accept: E2, E5, E10); the UI's share (the Supervisor's control block, the way out, the saved and default positions); the sound tick's fixed-time items in the UI area's free runs (E16, `spr/sndk.6502`); thunks | `spr/aux.6502`, `spr/ax.6502`, `spr/pa.6502`, `spr/pl.6502`, `spr/ax2.6502`, `spr/axth.6502`, `spr/path.6502`, `spr/uiaux.6502` |
| **hot** (16K) | the hot blitter and its data only | the hot images (80 since E72 to E96 took their bytes, with the man's block; what is left out is made in the pool) and their tables; the records and their building (the blitter's front door: show, ensure, a loop's start); the executor (the tail's drawing); `sp_field`; the hot line loops; the timed units' jobs and the slots' dispatch (with the keyboard's way) | `hot/sp.6502`, `hot/plot.6502`, `hot/po.6502`, `hot/dx.6502`, `hot/loops.6502`, `hot/part.6502`, `hot/partf.6502`, `hot/mksp.py`, `hot/mkvars.py` |

What is not as pure as the roles say, and why:
- The **plot logic** is in spr, not with the blitter and not with the game: measured both ways (`docs/history/evals-1222.md`
  sections 4-5): in the hot bank it displaces hot images worth more than the crossings it saves; its commonest ways
  in the game bank were built and gave 55 cycles a loop for 355 bytes (`docs/history/experiments/fast-accept-game-bank/`).
- The **sound tick's items** run in the spr bank's free runs (E16): the game bank had no room for 693 bytes of
  fixed-time code, and the units page spr for the particles anyway. Its tables are in main memory for that (P20).
- The **roles describe the layout; they no longer constrain it** (the user's ruling of 2026-12-22, "Relax all code placement constraints and
  hill climb"): `docs/history/byte-budget.md` has the ranking, the climb and what moved, and the handlers now in main memory with each one's cost.
- The **tick's hand-over** (`sq_del`) and **`vw_make`'s long way**, whole since E32, are glue in the game bank (E23, E24): they run every
  field / a third of the loops and page nothing, so 2 MHz pays.
- **Rare runs of hot routines** are outlined to main memory (P30, P32), and one table (P33): bytes for the bank at
  under 0.03 executions a loop. The man's palette turn (`hot/pot.6502`, E39) and the line of sight's kept start square (`main/losmemo.6502`, P56) are there too.
- The **map lookup** is the tile bank's function but lives in spr: it needs 2,662 bytes (961 of code and variables,
  676 of tables, the map's 1,024) and the tile bank, after the water was squeezed (E25: 620 bytes freed at the same
  cycle counts), had 887 free (none now: E26, E27, E30, E36 and later work used them): 1,745 short (`docs/history/audits/water-and-map-lookup.md` has the budget and the variants;
  the crossing it costs is 18 cycles a loop). The playfield has no map of its own: its map is the lookup.
- The **keyboard's dispatch** is in the hot bank's timed code: it is part of the slot schedule (the read itself is in
  main memory: the keyboard hides every bank).
- **Record building** (`dw_show`, `dp_new`) is in the hot bank: it writes the records the executor reads at 2 MHz.
- The directories are the banks: `game/`, `tile/`, `spr/`, `hot/`, and `main/` for main memory. Two build scripts
  cross them: `hot/build.sh` assembles `hot/sp.6502`, which makes the hot bank and, after it, the spr bank's sprite
  side (`spr/ax`, `ax2`, `pa`, `pl`); `tile/build.sh` also assembles `spr/aux.6502` (the map lookup); `main/layout.6502`
  places `spr/uiaux.6502` and `spr/sndk.6502`. Output directories under `build/` keep their old names (`build/min/e`,
  `build/sp`, `build/pf`): the kept measurements and the baseline's tools hold those paths.

## Main memory (1 MHz): cold code and data of the whole system

| range | contents |
|---|---|
| zero page &00-&DF | the game's (Exile's own); &57-&5A the visibility view; &5B-&5F what the plot logic leaves for the hot bank (`SH_FLIP`, `SH_TW..SH_TB`); &60 `ev_g` |
| zero page &E0-&FB | the sound driver (&F9 `snd_act`), &FB the tail's time left |
| &0100-&012E | the sound driver's `snd_w2`, `pm_nst`; the sheet span's staged variables (`xz_*`), the particles' staged clip |
| &0236-&02FF | `snd_run`, `gs_jump`, redraw's variables, `vw_make`'s leads and flags (`VM_ML`) |
| &0300-&03FB | (E85, E86: main/page3.6502; the loader brings it down with the sound driver) `gs_r`, the window's jumps; &0330-&033D the window's aim (`cm_*`); `cm_out`; `lk_s`, the tile bank's `pt_sl`; `lk_t`, the leak byte's place. The MOS has it until the game starts and after SHIFT+f9 |
| &0206-&022F | the camera's: `cm_new` (E91), `gs_c`, `cm_h`, `cm_o` (E90, E92): main/snd.6502 |
| &0244-&028D | `cm_pw` (E92), where `min_start` was: that runs from LOWIMG's tail (main/start.6502), at the start only |
| free | &0230-&0235 (6), &03FC-&03FF; not the stack page: some scenes push to &0150 (`gate/glitch/used.sh`: what no run touches) |
| &0400-&0517 | low: the banks' numbers, `lw_kbd`, `pf_start`; `f9_arm`; `pu_tl` (E99: particle units at the tail's end); `snd_w1`, `sq_end` |
| &0518-&061C | the sound driver's tables (envelopes, the channels' state, volume: P20), at fixed places for the spr bank's tick items |
| &061D-&27FF | **the game's cold pass** (`; Area: cold`), then cold glue: `wpub`, `redraw`, `vwe` (vw_make's long way, the game's part), `gfxc`, `sndc` |
| &2800-&29C5 | the hot bank's start-up code (`sp_init`), `f9_save`, `lw_clr`, `lw_ntx` |
| &29C6-&2A7F | the interrupt's stub; the line of sight's kept square; `lw_lo` (E101, main/lost.6502): a lost field put right |
| &2A80-&2EFF | the square memo's tables |
| &2F00-&2FFF | shared bytes, one writer each: `AX_BANK`, `LW_WW` (a slot dirty), the water levels, flash and earthquake flags, the keyboard's columns, the published window, `VM_N`/`VM_M`/`VM_B`, the particles' request ring |
| &3000-&7FFF | the screen's ring (the tile and hot banks' and the particles') |

## The two passes of the game source

`game/exile.6502` carries `; Area:` tags (a tag holds until the next): `hot` (the game bank), `cold` (main memory),
`low` (the original's tables and state, game bank, original order), `common` (page-aligned tables, game bank), `none`
(not assembled: the map's bytes, kept for the build's check). `game/streams.py` writes one copy of the source for each
area, the other areas' lines blanked, and checks that no branch and no fall-through crosses areas; `main/layout.6502`
places the copies. Cold is main memory, visible with every bank paged, so a call between the passes is a plain JSR
(no stubs, unlike a cold *bank*); its only cost is 1 MHz. `tools/cold.py add|del NAME` moves a block; `tools/retag.py`
rewrites all tags from a list.
