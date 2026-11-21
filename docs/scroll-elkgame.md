# Scrolling through elkgame

The rule (the user's, 2026-11-20): **the game side makes no framebuffer writes associated with
scrolling.** Leaving and entering edges are elkgame's work, in its fixed time, at its field rate:
no game-side clears, no game-drawn strips, no queued clears for the game, and no large jumps. The
user's design direction:
- the entering **column**: prepare a column buffer for elkgame in fixed time; the beam-raced
  strip writes it;
- the entering **row**: draw it directly in fixed time (the notch, or a thin row);
- sprites at the edge may appear a little late (they are drawn at loop granularity; the scroll
  happens at field granularity), but clipping needs care.

## 1. What the game does today (measured, the full stimulus)

Per game loop (about 3.3 fields), over the first 56,000 loops of 115,570:

| scroll in a loop | share |
|---|---|
| none | 73% |
| 1 column (2 pixels) | 15% |
| 2 columns | 4.5% |
| 4 columns | 0.4% |
| 1 row (8 lines) | 11% |
| 2 rows | 1.4% |
| both axes in one loop | never, apart from jumps |
| jumps (teleport, start) | about 12 in 22,000 loops |

A square is 8 columns by 4 rows. The view is 7 squares across (56 columns) and 5 down (20 rows of
8 lines). `redraw_screen` clears the leaving edge (`elk_clear_column` / `elk_clear_rows`, which
queue clears for the kernel queue) and redraws the entering edge as a strip of whole squares
(`plot_background_strip_from_cache`: `determine_background`, then
`setup_background_sprite_values`, then the sprite plotter in overwrite mode, clipped to the
view). Then the objects are drawn over it. The display follows the game's view at up to one
column and 4 lines a field (`elk_ox`, `elk_oy`), and jumps beyond +-7 columns or +-16 lines.

## 2. The new division of labour

**The game** keeps its view (`screen_offset`, the squares: game state, as the oracle has it).
At a scroll it no longer touches the screen. It describes the entering squares (the strip's
`square_sprite` / `square_orientation`, reduced to plot parameters: sheet address, width,
height, offsets, flips, palette) into a host table, and moves its *target*.

**elkgame** owns the window: its committed position `mx` steps toward the game's target by at
most one column or one 2-line step a field, through its own commit pipeline. Each step:
- **a column:** the host's fixed-time column renderer (in a host slot before the window) renders
  the entering column, one byte for each line of the view and the look-ahead rows, from the
  square descriptors, into the strip's column buffer. The strip stores it during the window, with
  a zero into the leaving column (`cell_out`).
- **a 2-line step:** the host's fixed-time thin-row renderer draws the entering two lines of the
  view's width straight into the ring (below the window, where the screen may be written
  freely), and zeros the leaving two lines.

Every path is the same length whether there is work or not (the dummy page / gap cell for
nothing), so the slots stay exact. Nothing of this runs in game time.

**What the window shows** is the committed position: no separate display offset, and no jumps
except a teleport, which elkgame redraws as a burst of steps (or a deliberate full redraw by the
same renderers).

## 3. Sprites and clipping

The ring is anchored to the map, so a sprite's address doesn't depend on the window. Only its clip
does. A sprite may be drawn only where the background is in place: **clip = the game's view and
the committed window, intersected**, at column and line granularity.

Exile redraws only objects that change, and it erases by EOR-ing the old image again. So:
1. **The erase must use the region actually drawn.** That region shrinks as cells leave the
   committed window (elkgame zeros them) and grows as hidden parts are revealed.
2. **A clipped object that does not move must still appear in full** when the window catches
   up. Otherwise it would stay truncated.

Both are handled on the host side, without touching game state: the kernel queue already holds
each queued sprite's full description. It keeps a small table of live images (key: the sprite's
parameters, which the erase repeats exactly) with the region drawn. On a window step it draws the
newly revealed slices of the images that cross the entering edge. On an erase it EORs exactly the
region currently drawn. Sprites the queue refuses today (palettes with bits 7/6, straddling rows,
overwrite mode) must go through the same tracking, or be made queueable. Particles read the
screen. They may diverge, but they must not write outside the committed window.

The gate's pixel compare becomes: run on until the window has caught up with the game's target
and the reveals are drawn, then compare the view exactly as today.

## 4. Phases (each gated: state every loop, pixels, full stimulus)

1. **The window: elkgame commits toward the game's target.** The display offset (`elk_ox`,
   `elk_oy`) gives way to elkgame's commit pipeline.
2. **Leaving edges** through `cell_out` and the thin-row zeros. Remove `elk_clear_column`,
   `elk_clear_rows`, `kq_clear` and the queued-clear rules (`kq_cside`, `kq_cdx`, `kq_cdy`,
   `kq_nclr`).
3. **Entering column**: square descriptors from the game, the fixed-time column renderer, the
   strip's buffer (engine change: the line blocks load the buffer, `docs/fixed-slots.md` 3.3).
4. **Entering rows**: the fixed-time thin-row renderer.
5. **Clipping and reveals** in the kernel queue; the refused sprites brought under it.
6. **The game stops drawing strips**: `plot_background_strip_from_cache` on the scroll path goes,
   and with it the game-side cost (about 3.9k cycles a loop of strip plotting, plus the clears).

Engine changes are hosted-only (`HOSTED`), in `~/exile/elkgame` (`docs/elkgame-hosted.diff`
records them).

## 5. What the oracle draws at a scroll (measured)

`harness/elkloop.mjs` `STRIPDIFF=a:b` (the oracle's screen just before
`plot_background_strip_from_cache` and at `scroll_screen`; `STRIPA`/`STRIPB` change the two
points) and `LOOPDIFF=a:b` (loop to loop). Findings:
- Scrolling across, the strip changes **only the newly exposed column** (view column 55 going
  right, 0 going left), and **every byte it writes was zero before**.
- Scrolling down or up, a loop's screen changes are the sprites plus the **leaving row cleared**
  (row 16, just outside the 16-row view). In the cases sampled the entering rows were empty
  background.
So the entering edge is exactly the squares' render onto zero cells. A renderer that gives each
cell its squares' pixels, plus zeros for leaving cells, reproduces the oracle's scroll. Sprites
come after it, as now.

## 6. The renderer: method

The descriptor is a square's *unclipped* parameters, keyed by map square: sheet sprite (`this_sprite_a`,
`_b`, width, height), palette, flips, and the x/y offsets in the square, as
`setup_background_sprite_values` leaves them. The strip's own plots are clipped to the game's view,
but the window lags the view, so the renderer clips to the cells it is asked for. Steps:
1. **Capture** (harness): for scrolling loops, each strip square's parameters and the oracle's
   entering bytes.
2. **Model** the renderer in Python from the sprite sheet: 2bpp `ABCDabcd`, primary =
   `pixel_table[palette >> 4]`, pair = `palette_value_to_pixel_lookup[palette & 15] AND sprite_and`;
   the pixel-phase swap rule (x flip and odd width, odd screen x, sheet pixel phase); the y flip
   (row step +-32). Compare with the capture until every byte matches.
3. **Port** the model to 6502 (the host's slot code, kernel bank, with the sheet) and check it with
   the same capture, in the build.

## 7. The model is exact

`tools/scroll/sqmodel.py` (rules in `tools/scroll/README.md`) reproduces every byte the oracle's
strip wrote in 300 sampled scrolls (12,612 bytes, loops up to 29,400): 0 mismatches.

## 8. Implementation v1 (correctness first)

**Where.** The kernel bank already holds the sheet at the same address; the renderer goes there.
The background squares use the whole sheet (81 lines), so a copy in the engine bank (4.9k free)
would cost 2.6k. Kernel bank free: about 500 above the sheet and 1,170 below it.

**Descriptors.** `plot_background_square` (ELK) stores the square's parameters into a grid in
the kernel bank, keyed by map square modulo 16 x 8 (5 bytes: sprite, palette, flips, x_low,
y_low; sprite = empty for `&19`). It returns without plotting. The game's strip plotting ends
there.

**Jobs.** The interrupt (src/elk.6502) keeps the committed window (column, line) and steps it
toward the game's view: one column, or one 2-line step. A step is first rendered by a job, a unit
in the slots' scheduler with its cost, possibly over several fields, into ring cells that are not
yet displayed:
- a column going right (cell `mx + 57`, hidden) and its leaving column;
- 2 lines below or above the window (hidden), written across all 72 cells (the window's 57
  rendered, the gap's 15 zero). So rows need no leaving clear.
When the job is done, the step is committed: `ENG_WX`/`ENG_MX`/`ENG_WY` move. Going left, the
entering cell `mx - 1` may show in the left margin. Check it: render it in the commit field, or
accept a field of margin.

**Budget.** About 4-5k cycles a column (128 lines at about 30 cycles plus a set-up per square)
and about 3.5k per 2-line step. In slot time this competes with queued sprites. Optimise after
v1: the strip's free stores from a buffer, palette tables per square, unrolling.

**Not in v1:** sprite clipping and reveals (section 3). Until then, sprites drawn into cells
not yet rendered get overwritten, so the pixel gate fails in those places. The state gate must
still pass. If particles reading unrendered cells change game state, the state gate will show it.

## 9. Status and the fixed-time renderer

**Done (src.AO).** The descriptor grid (written by `plot_background_square`, ELK). A 6502 square
renderer (`sqr_col`, `sqr_square`, `sqr_byte`; kernel bank, no zero page). `SQVERIFY=1` checks
each entering column against what the game's strip drew: 0 differences over 3,000 loops with
particles off. (With particles on, a few particle pixels land in the column between the strip and
the check, as expected.)

**Why v1 is not enough.** The slot scheduler (`kq_sched`) runs units of exact, calibrated cost.
The v1 renderer is data-dependent (empty squares, pixels outside the sprite, the index bits), and
balancing it naively would cost about 70 cycles a line (9k a column).

**The fixed-time renderer.** It works per job (one column, or 2 lines of a row):
- a per-square header, fixed length: a 32-entry table of sheet-line addresses for the square's
  lines (lines outside the sprite point at a zero row), and a 16-entry palette table keyed by the
  two pixels' bits, with pixels outside the sprite masked to 0 in the table and the left/right
  roles swapped for an x flip;
- per line, branch-free: load the sheet byte, shift by the job's constant phase (one unrolled
  variant per phase; a straddle, both pixels from adjacent bytes, is a fifth variant),
  `AND #$CC`, look up the colour, store: about 20 cycles, so about 3k a column;
- costs per variant, calibrated with the span probe (`harness/kqcal.mjs`), as the queue's are.

**Space.** The kernel bank has about 370 bytes free. The space comes from what this redesign
removes anyway: `elk_clear_column`, `elk_clear_rows`, the queued-clear logic in `kq_clear`, and
the game's strip plotting beyond the descriptor store. So the switch-over and the fixed-time
renderer land together.

## 10. The column buffer is in sideways RAM (fixed rule)

The strip's entering bytes come from a column buffer in **sideways RAM, in the engine bank**
(`HBUF`: eight tables by line in the row, indexed by window row; the line-block tails do
`ldy hrow : lda HBUFk,y`). Never main RAM: the tails run in the visible part of the line, where any
main-RAM access in MODE 2 stalls until the line's fetches end, which would wreck the strip's timing.
The renderer's output has to land in that sideways-RAM buffer.

## 11. Where things live (decided)

- **The engine bank** (elkgame's, sideways slot 6) holds Exile's tile set and the renderer: the
  sheet transposed three byte columns a page (85-byte columns; masked lines read a pad byte by a
  per-line index table, so no read crosses a page), the sprite tables the renderer needs, the
  renderer and its slot scheduler, and `HBUF`. The renderer writes `HBUF` directly. The strip
  reads it in the window, and its `cell_out` zeroes the leaving column, so there is no commit copy.
- To make room, the hosted elkgame build drops what only its demo uses (the test pattern's hash
  tables, its trajectory and logic, `colop`'s pattern writes, the notch's plan builder).
- The cold bank's sheet goes back to its original layout (only the renderer read the transposed
  one).
- The descriptor grid stays in main RAM: the game writes it, the renderer only reads it, per square.

## 12. Status (src.AU): state gate passes; the particle diagnosis was wrong

The engine-bank renderer, HBUF strip feed and slot scheduler run, and the state gate passes for
3,000 loops with the original ignore list. The divergence at loop 1,053 was **not** particles:
PISO (NARROW=1) already isolates them from game logic in both builds. Skipping the game's plot of
a column strip's squares had dropped the plot's side effects on the game. Those are its pixel-colour
slots (&01/&02/&10/&11/&20/&22), its `scroll_screen` call, and `lines_in_sprite`. The fix is the
"dry" plot (`sqd_dry`, src/exile.6502). A strip square still runs the plot's whole set-up, then
leaves where a queued sprite does (`JMP plotting_done`), with `lines_in_sprite` = &FF as the line
loop leaves it. It writes no pixel.

Scheduler timing (src/engr.6502 `ex_sched`): as in `kp_sched`, every way from the dispatch to
`es_fit` is padded to one length (ESPAD), and so is every way out. Each unit's cost (ES_*) is then
its body plus the fixed scheduling, measured with the span probe per unit. ES_RES holds back time
for the next schedulers' own ways; ES_OVH is elk_slot's own work.
Measured: the units' bodies (JSR to RTS, cycles) are start 216, cell 674, straddle cell 818, prep 1,686,
commit 682. Then ES_OVH = 204 centres the slot in the lock's tolerance. The slot's length is still
bimodal by 37 us (5,900 or 5,974 cycles), but that comes from the kernel queue and was already in
src.AN (5,820 / 5,890). With it, 97% of fields read pal 29/712, exit 158/8 (3,000 loops).

Outstanding: sprite clipping and reveals; a pixel gate on the caught-up region; rows through
elkgame; the view jump's redraw through elkgame (game-drawn today: a TODO against the rule).

## 13. Sprites at the leading edge: what goes wrong, and the model in the game

The window lags the game's view by up to 15 columns. In the view but outside the window, a cell is
not yet rendered: it is empty until the strip stores its background byte, and that store replaces
the cell. A sprite the game EORs into such a cell first is lost when the column enters. When the game
later erases it, the erase EORs it in again, as garbage. The ring's spare cells are the black edges
of the picture (elkgame's DESIGN.md 2.2: the gap is kept zero), so entering columns cannot be
drawn ahead. The fix has to be clipping.

Exile already has the mechanism: its own clip at the view's edges. The plotter works out each
image's clipped extent from the view it was drawn in (`screen_offset_*_old` for the old image, the
current view for the new). When an object is unchanged but its clipped width has grown,
`redraw_object_resized_sprite` draws only the newly revealed slice, so the reveal is just that slice.
The window adds a second clip, for drawing only: the game-visible results (the on-screen flag,
`this_sprite_width`) must still come from the view alone. Its old image's clip is the window as it
was when that image was drawn. Objects unchanged in an unscrolled view are not redrawn (nor are
they through elk_stable's short cut), so that window must be kept for each object. A reveal is the
plotter's slice path, with the window's growth in place of the view's.

## 14. The testbed (TESTBED=1): background scrolling alone

`TESTBED=1 ./build.sh` replaces the game's main loop with `src/testbed.6502`, a camera that walks the
map (`TB_FPL` fields a step, at most `TB_VMAX` columns, a 16-bit generator), and `TB_DUMP=1` dumps every
square's descriptor. The squares come from the game's own map code: `determine_background` with the
background objects' handlers called (flag &80, as at the game's strips), then
`setup_background_sprite_values_from_08_09` to the descriptor (`src/elk.6502` elk_tb_sq). The ring
starts clear, and a screen and more are scrolled in before checking starts. `harness/scrolltb.mjs`
stops at every field's host slot (the window just shown) and checks every window byte against
`map/world.bin` (the game's own `redraw_screen` render of the whole map, physical colours: logical 8+c
-> c, and 6 -> 6). It also checks the gap cells against zero.

Found and fixed with it:
- **elkgame's idle path cleared the host's commit.** `wk_fixed2` runs after the host slot. With no
  commit of its own it stored `smode` = 0, so the strip never stored the host's column: the game
  build showed black entering columns, and the state-only gate could not see it. Under HOSTBUF the
  store is now `bit smode` (same bytes and cycles).
- Background-object squares (sprites below &10) need their handlers called to get their picture.

Result (horizontal, `TB_FPL=10 TB_VMAX=1`): 29,198 fields, 0 wrong.

The whole map (`harness/tbdump.mjs` -> `build/squares.bin`): 65,536 squares, 24,742 empty. Of the
rest, about 98% are full 16 x 32 squares at offset 0. Odd pixel offsets (straddles) occur in about 320
squares. No sprite overflows its square. All four flips are common; there are 34 palettes and 50 sprites.

Speed: a column is 20 rows: 6 preps (902 us) and 20 cells (396 us), about 13,300 us, or 6 fields. The
budget is about 2,100 us a field. In the game, the window was pinned at the 15-column clamp 5.9% of
loops (measured), where it is dragged over unrendered columns.

## 15. Rows through elkgame (src/engrow.6502, ROWS=1: the testbed's default) -- state at src.BB

**The window is 128 lines** (16 rows; 17 when its top line is not a row's first). The column band was 120/128
and the checker 15 rows: both one row short. Now 128/136 lines, and `harness/scrolltb.mjs` checks 128 lines
from the window as it was set up the field before (`ENG_WY` then, and that view's row).

**Bugs found on the way**
- `es_m26` (26 n for the band templates) lost its carries at n = 32: every full-height template segment was
  declared 768 cycles (6 lines) too cheap. That was the "late field after a commit". Fixed (src/engr-low.6502).
- A band move with the same square column and row base did not bump the generation, so the start unit chained
  segments on the old band's fields before the band units ran: a column a row out. `es_u_start` now bumps
  `es_gen` when the band has moved (ES_START 827).
- `es_addr` looped once per row of vertical offset: fixed length now, by a table (ES_COMMIT 810).
- elkx: the span probe's exit tags read `roms_[-1]`; main-RAM span addresses now match in any slot; `regs`
  gives the raster position.

**The row renderer** runs in the engine's slot below the window after `ex_sched` (`elk_slot` -> `elk_rrt` ->
`rr_sched`, the cold bank), with `ex_sched`'s accounting (X, Y microseconds in and out; RR_RES, RR_ENT). It
reads the game's own row-major sheet (`sprite_data_C`) and sprite tables, and the descriptor grid.
- The window steps two lines a field over **line pairs rendered ahead of it**, outside the window, straight
  into the ring: 57 cells from the map, the gap's cells zero. A job plans the eight squares once and renders
  the pairs left in the cell row beyond the window's edge (at most four); each finished pair is banked
  (`rr_vb`); the step stage, first thing each field, takes one (`elk_oy` += 2 or -= 2; shown a field later:
  the engine takes `elk_dwy` at the interrupt).
- Rows and columns take turns: a job starts only with the column job idle and `elk_ox` = 0 (the window's
  squares are then the grid's: the grid is map square mod 8 x 8); while a job runs or pairs are banked
  `ex_sched` sees `elk_oxg` = 0. `elk_irq`'s old seek of `elk_oy` is off under ROWS.
- Units: idle, start (geometry, sprite count), plan (types, sheet pointers, costs), and per pair render 1
  (squares 0-3, the cells left of the window) and render 2 (squares 4-7, the gap, the pair banked).
- Square types: empty; full (16 wide, 32 lines, even start pixel, at the square's corner: the pair table,
  four unrolled variants by mirror and start-pixel phase); any other (a pixel at a time: slow).

**Measured (2 MHz cycles; the budget a field is 4,041)**: main RAM is 1 MHz, so a ring store through the
zero page is ~12 (14 with its LDY), an indirect sheet read ~9. Start 936, plan 434 + 150 an empty square +
458 a sprite, render 1 188 + squares, render 2 687 + squares (the gap's 30 stores in it), empty square 281,
full 685, a table fill 444, any other 3,703 (!), dispatch 53 a unit. An all-empty pair is ~3,100 + ~640 of
amortised start and plan: about a field. A typical pair (3 full) ~4,200; all full ~6,000.

**Results**: vertical alone, random walk: 0 wrong pixels, every field standard, where the rows keep up.
Horizontal alone: 0 wrong, every field standard, 0.864 columns a field saturated. It does not reach two
lines a field on dense rows, and rows of narrow sprites crawl; a render dearer than a field is charged a
field (RR_MAX) and overruns. All directions together: correct until the window is dragged at a clamp
(`elk_ox` +-15, `elk_oy` +-16), and ~30% of fields a line late (not found yet).

**Next (the user's direction)**: a bank of its own for scrolling -- the tiles, the map and the blitters for
rows and columns -- so that space can be spent on speed: unrolled code per square position with patched
absolute stores (~8 a ring byte), palette tables cached by key, a pair-table path for narrow sprites, units
that never exceed a field. A copy of the map stays by the collision code.
