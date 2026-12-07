# The minimal port's game bank: design and build notes

Companion to `docs/minimal-port-plan.md` (the agreed plan: read it first).  This file is the working design for
the game side.  Tree: `port/min/`.

## What exists (2026-11-21)

- `min/exile.6502`: the game source.  It is `src/exile.6502` (the staging build's source, with all its grind
  results) flattened by `min/flatten.py` to the standard Model B logic: `SRAM=0 ELK=0 KQ=0 DEFERRED=0 NARROW=1
  PISO=1 NOSOUND=1 SYNCKEYS=1` (view VW=7 by VH=NVH=4 squares, no particles, no sound, keys scanned at the end
  of `process_keys`).  It still carries `; Area:` tags (see `tools/streams.py`'s header).  From now on it is
  edited by hand; the Electron's differences go under a new flag **`MIN`** (`IF MIN ... ELSE ... ENDIF`), the
  `ELSE` side being the BBC Micro oracle's.  `src/exile.6502`'s `IF ELK` branches are the reference for how the
  earlier Electron build did each thing (keys, dry plots, the plot-skip of unchanged objects).
- `min/streams.py`: `tools/streams.py` plus two environment variables: `SRAM` (0) and `AREAMAP`
  (`a=b,c=d`: fold area a into b before anything else).
- `ORACLE=1 min/build.sh`: the oracle, a BBC Micro build banked as the staging build is (low in main RAM, hot
  in bank 6, cold in bank 7), into `build/min/o` with a disc `exile.ssd`.
- `min/h/keysrec.mjs` made `build/min/loopkeys.bin`: `keys_pressed` (39 bytes) at every `process_keys` of the
  enhanced original on the recorded game: 115,548 loops of keys.
- `min/h/oracle.mjs N [OUT]`: runs the oracle on those keys, writing them into `keys_pressed` at each
  `process_keys` entry, and appends zero page &00-&DF and &0800-&0B78 (0x459 bytes) per loop to
  `build/min/otrace.bin`.  This trace is the reference the Electron build is compared with.
- `min/inventory.py BUILD`: each block's size (`blocks.json`).

## The Electron build to make (`min/build.sh` without ORACLE: `build/min/e`)

Three sideways RAM banks: the playfield (`pf/`, `build/pf/PF.bin`), the sprites (`sp/`, `build/sp/SP.bin`), the
game (`GAME.bin`, 16K at &8000).  **Rule (the user's, firm): no main RAM but the stack, the game's existing
zero-page locations, and a small fenced exception `low`** (the interrupt stub and the keyboard matrix read: a
few dozen bytes; put it in page &04 or wherever is free and say where).  A temporary `overflow` area in low main
RAM (say from &0500) may hold what does not yet fit the bank; it is to be emptied later by a size grind, so make
it easy to see what is in it and how big it is.  The playfield and sprite banks use no main RAM but the screen
(&3000-&7FFF) and the stack, and no zero page.

Layout: with `AREAMAP` every area but `none` folds into one, so there are no stubs and no bank switching inside
the game; everything is assembled at &8000 on.  The tables and state that the oracle has in main RAM
(&0200-&0B78) move into the bank as they are (same order, contiguous: the harness reads the state block from the
bank by label).  Watch for the hazards the staging port met: literal page numbers, tables read past their end,
`JSR label+1`, the handler table's offsets, self-modifying code operands.  The far end of the bank, &BFE0-&BFFF,
is the inter-bank area the other two banks share (`IPC` in pf/pf.6502 and sp/sp.6502): the game bank must not
use those addresses unless it holds the same bytes.

### What goes, what replaces it

| the original's | in the Electron build |
|---|---|
| `irq_routine`, sound, the VIA and CRTC set-up | gone.  The display-end interrupt is a stub in `low` (below).  `game_time` is not counted for now (the harness masks it) |
| `scroll_screen`'s wait on `palette_register_updating` and `set_screen_start_address` | gone; `DEC can_we_scroll_screen` and its guard stay, at the same places |
| the plotter (`object_needs_redrawing` onward: the pixel set-up, the line loops), the sprite sheet | gone.  `plot_sprite`'s calculations stay (the game reads `skip_sprite_calculation_flags`, `this_sprite_width`, `object_stack_flags` bit 0).  Background squares plot nothing ("dry"), keeping what the game reads of the plot's side effects (find out which by the state compare; `docs/scroll-elkgame.md` section 12 names the ones the earlier port needed).  Objects go to the drawing layer |
| `redraw_screen`'s and `narrow_clear_screen`'s clears of screen memory | gone; the strip's squares are still worked out and cached (`determine_background`, with its handlers: they create objects) |
| the particles | already not run (PISO's reference form); keep `particle_rng`/`p_rnd` and their table where they are |
| `scan_keys` (the System VIA) | the Electron's matrix: the `low` routine pages the keyboard (bank 8), pushes the 14 column bytes on the stack, pages back by way of 12; the bank pops them and shifts each key's bit into `keys_pressed` (`elk_key_col`, `elk_key_bit2` in `src/exile.6502`, the address list in `src/elk.6502` `elk_read_matrix`) |
| `intro1`, `intro2`, the loader, the decryption | a start-up in the bank: zero page and state initialised, `pf_init`, `sp_init`, the interrupt enabled, into `main_loop` |

### The interrupt stub (in `low`, about 30 bytes)

The OS's entry saves A at &FC and jumps through IRQ1V (&0204).  The stub: save X and Y; `LDA #&0C : STA &FE05`
(out of the keyboard by way of 12); the playfield's bank number `OR &30` to &FE05 (display end and RTC cleared,
the bank paged); `JSR pf_frame` (A = the move wanted: bit 0 left, 1 right, 2 up, 3 down); page the sprite bank
and `JSR sp_field` with the X, Y that pf_frame returned (as `sp/driver.6502`'s handler does: read it for the
exact protocol; later the playfield will chain this call itself); page back the bank the foreground had
(`cur_bank`, a byte beside the stub, which every foreground bank switch writes before it writes &FE05); restore;
`RTI`.  The move wanted is a byte the foreground leaves for it: since the stub may not reach into the game bank,
keep that byte beside `cur_bank`.  The stub's length up to `JSR pf_frame` must be the same on every path; the
playfield's burns (`PF_BURN_*` in pf/pf.6502) are calibrated for the demo's handler (`pf/demo.6502` `d_irq`),
so match its cycle count from interrupt to JSR or report the difference (another workstream is recalibrating
the playfield: do not edit pf/ or sp/ yourself; if you need a change there, say exactly what).

### The drawing layer (in the game bank)

`sp_draw` is exclusive-or: drawing the same thing again erases it.  The sprite bank clips each run to the window
*as it is when the kernel runs it*, so a drawing is only erased exactly if the window's clip is the same both
times, or the sprite is wholly inside both.  So the game draws like this:

- 16 "drawn" records, one per object slot: sprite, palette, mirrors, world x (pixels) and y (lines), and a
  valid flag.  This is what is on the screen for that slot.
- `plot_object`, after `plot_sprite`'s calculations, works out the slot's *wanted* record: the object's current
  sprite, palette, flips and place if it is on the screen by the game's own test (`skip_sprite_calculation_flags
  AND 5` zero) and not teleporting (a teleporting object is not drawn in this version); otherwise nothing.
  Keep the earlier port's skip of unchanged objects (`elk_stable` in `src/exile.6502`) if it still pays.
- At the end of the loop (`gfx_sync`, called where the main loop goes round):
  - **A**, with the window still at the last target: every slot whose wanted record differs from its drawn one,
    or whose object was not plotted this loop, or whose drawn image is not wholly inside both the old and the new
    window, is erased (`sp_draw` of the drawn record).  Slots whose wanted image is wholly inside both windows
    are drawn at once.  Then `sp_sync`.
  - **B**: the new target is given to the scroll, and the game waits until the window is there (the stub asks
    `pf_frame` for moves until `pf_x`, `pf_y` equal the target).  Target: x in byte columns =
    `screen_start_square_x * 8 + screen_start_square_x_low >> 5`; y in lines = `screen_start_square_y * 32 +
    screen_start_square_y_low >> 3`; check both against the oracle's view (the game's screen is VW x VH squares
    from there, which is exactly the playfield's 56 x 128 window).  Exile moves at most 2 columns and 16 lines a
    loop.
  - **C**: the remaining wanted images are drawn; `sp_sync`.
  - A **big jump** (the game's own full-screen redraw, `focus_on_player_maybe`'s `L158E` path; the start; any
    target further than a few squares): `pf_init` at the target's square with the display's interrupt held off as
    the demo's start does, the sprite bank re-initialised (`sp_init`) and every drawn record forgotten, then the
    remaining fraction by seeking.
- Coordinates: an object's x in pixels is `x * 16 + x_low >> 4`, y in lines `y * 32 + y_low >> 3`; work out from
  `sp/dtest.py`, `sp/sp.6502`'s header and `tools/sprites/` exactly which corner `sp_draw` takes and how the
  game's flip flags (object's and the sprite's own, `this_sprite_flipping_flags`) map onto its mirrors byte.
- Sprite-bank calls from the game: page the sprite bank (`cur_bank` first), `JSR` its entry, page back.  The
  code that does the paging cannot be in the game bank (it disappears): a tiny trampoline in `low`.

### The harness (`min/h/elkrun.mjs`)

On `harness/elk.mjs`'s emulator driver (see `harness/sptb.mjs`, `harness/pftb.mjs` and `harness/elkloop.mjs` for
how banks are loaded, breakpoints set and memory read: `romm`/`romput` reach sideways RAM):

- load the three banks and `low`, start the game, run to the first `process_keys`; there, write the oracle's
  whole state of loop 0 from `otrace.bin` (zero page and the state block) over the Electron's, so the two start
  identical whatever the boot did;
- each loop: at `process_keys` entry write the loop's keys, read zero page &00-&DF and the state block and
  compare with the trace.  Zero-page bytes that only the plotter writes and nothing reads may be ignored, each
  one justified (who writes it, that nothing reads it: `harness/elkloop.mjs` has the earlier list, IGN); state
  that depends on time (`game_time`, `palette_register_updating`...) likewise.  Report the first difference with
  the loop number and stop after a few;
- every N loops, the **picture**: the window as the emulator displays it (or the ring's window cells) against the
  map (`map/world.bin`, as pftb.mjs uses it) with each drawn record's sprite put on by exclusive-or under the
  sprite bank's rule (a screen byte with its top bit set is left alone), using the reference renderer that
  `sp/dtest.py` uses.  Expect black at &7E07 whatever the map says once the playfield is rebuilt (the "leak
  byte" of the new elkgame);
- at the end: loops run, fields taken (so loops a second), first difference if any.

## Order of work

1. The build: `MIN` in the source, the layout, the glue, `low`; it assembles; report bank bytes used, `low`
   bytes, `overflow` bytes by block.
2. The harness; state identical to the oracle's trace for as many loops as possible (the whole 115,548 is the
   goal); then the picture check.
3. A disc: a loader that finds three sideways RAM banks, loads PF, SP, GAME and `low`, and starts.

Keep `ORACLE=1 min/build.sh` working and its trace's md5 unchanged by anything done under `MIN` (the oracle's
side of each `IF MIN` must be the code that was there).

## As built (2026-11-22)

`min/build.sh` (no ORACLE) makes `build/min/e`: `GAME.rom` (the bank, the first state in it), `LOWIMG` (low, cold and
the first zero page), `LOADER.bin`, `exile-min.ssd`, copies of the two other banks.  `min/h/elkrun.mjs [LOOPS]` is the
gate (state every loop against `build/min/otrace.bin`, the picture every PIC loops); `min/h/viewcmp.mjs LOOP...`
compares the Electron's ring with the oracle's own screen, byte for byte.

- **Areas** (rule changed during the work: rarely run code may live in main RAM for good).  `common` (862 bytes: the
  page-aligned `wall_base_y_lookup` first), then the entry `JMP min_start` (`game_entry`, &835E), then `low` (4,209
  bytes: the original's tables and state in its order, so `game_time`..`sprite_and` and the tables read past their
  ends keep their relative places), then `hot`, then `min/gfx.6502`: the bank, 16,292 of 16,352 bytes.  `cold`
  (streams' `lowhot`: the source's lowhot tags plus `min/cold.txt`): main RAM &0500-&2C2D, 10,029 bytes.  `low` (the
  plan's sense, `min/low.6502`): &0400-&04DF, 224 bytes (variables 10, interrupt stub 50, bank switches 16, sp_call
  34, pf_start 21, seek and arrival test 40, keyboard 53).
- **What is cold** is chosen by `min/pickcold.py` from elkx's per-address profile of the whole trace: no group of
  blocks entered as often as once a loop (there is not room in the bank for a lower limit: at once in four loops only
  6.1K qualifies), least time a byte first; tables stay in the bank unless the earlier tags say cold.  Blocks that
  branch or fall into each other, or share a conditional, move together.  `min/hot.txt` pins blocks (one so far:
  `some_background_calc_thing`, whose last label is the base of the table after it).  Cold code is 2.1% of all
  time on the trace (the bank's game code 19.3%).
- **Dry plot**: the plot's whole set-up runs unchanged (its patches of the line loop land in plain bytes); the line
  loop, the sheet, the screen clears, the CRTC, palette and VIA code, the interrupt, the sound engine, the intro and
  f9's save are out under `IF MIN`.  `play_sound` stays (it leaves state the trace compares).
- **Seek**: the playfield's own (`pf_seekx`, `pf_seeky`), called from the foreground; when a target's high byte
  changes the call is made just after an interrupt (the stub counts fields) so no interrupt sees half a target.
  `pf_x` is found in the image by `min/mkbanks.py` (5 bytes before the address `pf_seekx` stores to), checked
  against `build/pf/symbols.txt`.
- **Sprites** are at their world position.  The original puts them a pixel off the background while the view is at
  a half column (its screen x_low's bit 4): not copied.  Teleporting objects are not drawn.
- **Results** (the rebuilt banks): 115,570 loops, state identical to the oracle's in all; 4.99 fields a loop
  (10.0 loops a second); 1,156 pictures right against the map, 1,087 displayed pictures right against the ring; every
  field `pal 29/712 exit 158/8`; the leak byte never shown non-zero.
- **Not done**: the disc's first stage (finding banks, the `*LOAD`s) has not run anywhere (elkx has no filing
  system); its second stage (`ld_go`) is what the harness starts the game with.  `game_time` is not counted.  No size
  grind, no `elk_stable` skip.
- **The gateway (2026-11-22)**: the game calls the other two banks through the inter-bank area's gateway
  (pf/ipc.6502: `LDA #bank : JSR GW`, &BFEC; this bank holds the gateway's bytes there, copied from the
  playfield's image by `min/mkgame.py`), not through trampolines in `low`.  `low` is 148 bytes (was 224):
  variables 11 (the game's bank and `cur_bank` first, at &0400 and &0401: the gateway's GW_HOME and GW_CUR),
  interrupt stub 44, pf_start 34, keyboard 59.  The stub is the demo's up to `JSR pf_frame` (eleven
  instructions, 33 cycles by their counts), then `STA lw_arr`: the playfield's frame calls the sprite bank's
  sp_field itself.  The seek is `pf_target` (the target pushed whole, the playfield's tail takes it; no wait
  at high-byte changes) and arrival is `lw_arr`'s bits 7 and 6 against the epoch pf_target returned.

- **Direct plotting and thunks (2026-11-22, later)**: supersedes "The gateway" above.  `gf_put` writes
  `sp_draw`'s parameters to zero page &57-&5D and jumps to `TH_SPDRAW`; `gf_sync` and `sp_call` are gone;
  `pf_target` is `JSR TH_PFTARGET` with the target in `lw_tg`; `pf_start` (low) starts the sprite bank too.
  See `docs/minimal-port-plan.md` section 9 and `pf/ipc.6502`.

- **Particles (2026-11-22, later)**: `add_particles` is `JMP pq_push` under `MIN` (`min/part.6502`, cold): a request
  into the ring at &2F80 (`pf/ipc.6502`'s `PQ_*`); `pq_tick` (`min/gfx.6502`) counts the loop at `p_plot_player` and
  gives the waterline every eighth loop; `pq_init` from `min_start`.  The original's `p_add_particles_body` and
  `particles_add` are not assembled under `MIN`.  The sprite bank does the rest: `docs/minimal-port-plan.md`
  section 10.

- **Exile's plotter on the real window (2026-11-22, later still)**: supersedes "The drawing layer", "Dry plot", the
  records of `min/gfx.6502` and the state gate above.  `plot_sprite`'s own set-up is clipped to the view the sprite
  bank gives at that moment (`SP_V*`, `pf/ipc.6502`; `gfx_view`), its old image to the slot's last view; its own
  tests choose what is unplotted and plotted; `gfx_blit` gives the clipped rectangle to `sp_draw` where the line
  loop was.  The game's state is no longer the oracle's (the on-screen flag and the rest are worked out against
  the window, which moves in the interrupt).  The keyboard's matrix is read in the interrupt's slot 7 (`lw_kbd`).
  The playfield's tail is left out of fields in which it has nothing to do (`lw_tail`).  The gate is now
  `min/h/elkrun.mjs` as a soundness run (no stop, picture counts, divergence report); the strict gate of the build
  before is kept: `sh min/strict/gate.sh [LOOPS]`.  Everything: `docs/minimal-port-plan.md` section 12.

- **Exile's plotter in the sprite bank, on plain rectangles (2026-11-22, last)**: supersedes `gfx_blit` and the game
  bank's copy of the plotter above.  `plot_object` calls `plot_sprite` in the sprite bank by the thunk `TH_SPDRAW`
  (`sp/plot.6502`: the original's set-up, tests and unplot-then-plot loop, and a new line loop on the bank's
  rectangles); the game bank keeps `gfx_view` and `gfx_keep`, whose views are now main memory (`P_V*`, &2F30,
  `pf/ipc.6502`).  The original plotter is assembled only for the oracle (`IF MIN=0`), as are the sheet's two
  offset tables.  `pq_push` and 1,148 bytes of the warmest cold code are back in the bank (`min/grind/refill.py`):
  bank 53 bytes free, cold &0500-&2900.  The strict build has its own `layout.6502`, `cold.txt`, `part.6502`,
  `build.sh` in `min/strict/`.  Everything: `docs/minimal-port-plan.md` section 13.
