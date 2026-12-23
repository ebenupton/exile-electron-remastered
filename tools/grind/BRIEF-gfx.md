# Addendum to the reviewer brief: windows of `game/gfx.6502` and `main/low.6502`

Read `BRIEF.md` first; everything there holds. This page adds what a reviewer of the drawing layer needs, and
replaces the brief's short paragraph on it. These two files are assembled for the Electron only (the oracle has no
copy): the applier replaces your `original` by your `replacement` directly. `file` is `game/gfx.6502` or
`main/low.6502`. Comments in them start with `\`.

## What the drawing layer is

The sprite bank draws by exclusive-or: drawing an image a second time, with the same fields and with the window
(the scrolling view) where it was the first time, removes it exactly. So the layer keeps, per object slot (0-15):

* the **drawn** record `gr_v,X gr_s,X gr_p,X gr_m,X gr_xl,X gr_xh,X gr_yl,X gr_yh,X` (X = slot): what is on the
  screen now (`gr_v` = 1: there is an image);
* the **wanted** record, the same arrays at `+16,X`: what the game's `plot_object` asked for this loop
  (`gfx_want`, called once per plotted object with X = slot).

`gfx_sync` runs once at the top of each game loop and brings the screen to the wanted records, in three phases.
**What each phase must still guarantee after your change:**

* **A** (label `gs_a` .. `ga_end`), with the window still where the last loop left it (`gf_w`): for each slot,
  the drawn image is **erased** (`gf_put` of the drawn record, then `gr_v,X := 0`) if it is not wanted, or any of
  its seven fields differs from the wanted record, or the window is about to move (`gf_mx` or `gf_my` non-zero)
  and the image is not wholly inside the window by that move on every side (`gf_in`, C clear). A wanted image
  with no drawn image is **drawn now** (`gf_take` copies wanted to drawn, then `gf_put`) only if the window is
  not moving or the image is wholly inside by the move. Then `gf_sync` (the sprite bank has drawn everything
  asked) **before** the window moves.
* **B** (`gs_b` .. `gb_c`): the target `lw_tg` (four bytes, pushed in the order they are now) is given to the
  playfield through its thunk (`JSR TH_PFTARGET`, the target in lw_tg; Y comes back with the target's epoch), and the loop at
  `gb_l` waits until the interrupt's `lw_arr` says the window is there for that epoch. Then `gf_w := lw_tg` and
  `gf_dbl`. Skipped when the window does not move.
* **C** (`gc_l` ..): every wanted image still not drawn is taken and drawn; `gf_sync`.
* **End** (`gs_end`): `gf_ef := lw_fld`; the sixteen wanted `gr_v+16,X` are cleared. **Only the valid flags:**
  the wanted records' other fields must stay as they are, because `plot_object` (game/exile.6502) re-marks an
  unchanged object's record as wanted without recomputing it.

Invariants the gate's picture check and the game rely on:

* a drawn record is erased with exactly the fields it was drawn with, and before the window moves if it would
  not be wholly inside afterwards; `gr_v,X` and the drawn fields always describe what is on the screen;
* the harness reads `gr_v` (256 bytes from it: all eight arrays), `gf_w`, `gf_ef`, `gf_loops`, `gf_jumps`,
  `gf_puts` by label: do not move, resize or reorder them or the variables after them, and keep the counters'
  meaning;
* `gfx_want` keeps X and every flag (its `PHP` / `PLP`): its caller uses C and X afterwards. It may use A only.
  It reads `skip_sprite_calculation_flags`, `this_object_flags`, `this_object_sprite`, `this_object_palette`,
  `this_sprite_flipping_flags`, `this_object_x`, `_x_low`, `_y`, `_y_low` (zero page: 4.3 cycles a read) and
  writes the wanted record (bank: 5 cycles an indexed store);
* the gateway's calling convention is fixed: `gf_put` pushes its seven bytes in that order, `LDY #LO(SP_DRAW)`,
  `JSR sp_call`, and drops the seven with `TSX / TXA / CLC / ADC #7 / TAX / TXS`; `sp_call` is `LDA lw_sp : LDX
  JMP TH_SPDRAW`; `gs_jump`'s `SEI` ... `CLI` section and its order of calls are fixed. A is lost across a thunk; X
  and Y come back from the callee.

## What not to optimise

* **Waits are not code.** The loop at `gb_l` (marked `WAIT`) and the time inside `gf_sync` are the scroll's and
  the plotter's time; their cost does not change with the instructions around them. No proposals there.
* `gs_jump` runs at a teleport (0.002 times a loop). Byte savings only.
* `main/low.6502`: the interrupt stub (`LOCKED`) must not change at all. `kb_read` is the keyboard matrix read: any
  proposal there must leave exactly the same fourteen bytes pushed in the same order and the same bank paged at
  each point; it will be tested with a keyboard test.

## Where the time is (per game loop)

`gfx_want` runs for every plotted object (about 5.8 times a loop, about 77 cycles each); `gfx_sync`'s phase A
compares sixteen slots every loop (about 16 iterations; most slots are empty or unchanged: order the tests so
those leave soonest); `gf_put` runs 1.5 times a loop. The arithmetic in `gfx_want` and at `gs_t` (shifts through
`gf_t`, `ROL lw_tg+1`) may be re-expressed if the result is identical for every input; `lw_tg` is main RAM (slow:
6 cycles a store, 10 a `ROL`), `gf_*` and `gr_*` are the bank (fast).
