# Exile on the Electron: what can move into elkgame's fixed-length slots

An investigation and proposal. Nothing was built or run for it except two read-only
scripts over `build/elk-pcprof.bin`.

Each claim is marked:
- **[V]** verified by reading the code or the profile;
- **[E]** an estimate, by counting instructions with the cost model in section 1.3 or by
  scaling profile shares.

The profile is the one on disk (written 19:57, the symbols 20:20, during another session's
rebuilds). Its counts are self-consistent (3,096 main loops, 43,012 interrupts, 20 rows per
column clear, 576 bytes per row clear), but treat every number from it as indicative.

## 0. Conclusions

1. **Capacity is not the limit.** In hosted mode the two slots hold about 9,000 cycles a
   field of delay or dummy work (6,446 below the window, 2,595 above it). The game gets about
   6,600 a field. What limits the slots is how little of Exile's work can be given a fixed cost
   and deferred without changing what the game reads back from the screen.
2. **The leaving-edge clears are the one clean fit**: 3.1% of the game's time, no read-back
   dependence, and elkgame already has both carriers running every field at zero cost: the
   notch's `nstore` (160 bytes a field, to the dummy page today) for rows, and the strip's
   leaving-cell store (one zero per window line, to a gap cell today) for columns. This is the
   recommended first step. It is worth about 0.4 of the 13.9 fields a loop.
3. **The entering edge (the strip of background squares) is a poor fit**, by either carrier.
   - Its cost is the plotter's set-up and unpack, not its 1 MHz screen stores. Pointing the
     plotter at a buffer saves about 3 cycles in 43 per byte.
   - Sprites and particles drawn later in the same loop read the entering squares back from the
     screen, so the game must wait for delivery or stall on touch.
   - The game's banks and the engine's bank are different sideways slots, so a "sideways RAM
     buffer" the game fills and the engine reads has to go through main RAM.

   A purpose-built column renderer could win 1-2%, at high risk.
4. **Deferred sprite drawing** (the earlier kernels) fits the slots' capacity easily on the
   Electron, but needs the particle-transparency changes and a new oracle. Its net gain is
   about 10%, because sprite set-up (8.7%) and queueing stay in the game.
5. **Overall**: first step 13.9 to about 13.5 fields a loop; everything listed, about 11.5.
   Game logic (57%) and plot set-up are untouched by any of this. Three cheaper game-side
   fixes found on the way are in section 6.

## 1. The slots in hosted mode

### 1.1 Below the window: display end (line 255) to the lock (line 0)

57 lines (58 in the 313-line field) of 128 cycles: 7,296 (7,424) [V: DESIGN 6, `frame.s`].
In hosted mode `frame_irq` jumps straight to `wk_fixed`. `cnext` and `cnext2` are never
non-zero, because `logic` is not run, so the idle path is always taken [V: `frame.s`,
`init.s`].

| Item | Cycles | Status when hosting Exile |
|---|---|---|
| interrupt entry: MOS, `elk_irq` to `JSR ENG_FRAME` | 220 (`CAL_HOST`) | must stay; any constant-time work added to `elk_irq` comes out of `CAL_SPARE` |
| `nstore` (the notch's 20 cells, 160 stores) | about 2,120 | runs every field, to the dummy page (`nnull` at init, never re-planned): **dummy work, usable as it is** |
| the column step, idle: `CAL_NOC1..3` + `CAL_NOC` | 3 x 1,200 + 246 = 3,846 | **pure delay** |
| `CAL_SPARE - CAL_HOST` | 700 - 220 = 480 | **pure delay** |
| `fpar`, the commit pipeline, `setup_frame`, `ula_apply`, markers | about 460 [E: 7,130 less the rows above and 220] | must stay |
| `frame_tail` | 64 + 10, +128 in the long field | must stay (the field-parity compensation) |

**Free: 4,326 cycles of pure delay, 6,446 counting `nstore`** [V for the constants; E for the
remainder].

Constraints [V unless marked]:
- **Memory speed.** MODE 4 from line 200, so main RAM is an uncontended 1 MHz. The engine's
  code and variables are in its sideways bank at 2 MHz.
- **Paging.** The engine's bank is paged. The game's hot and cold banks are not, so the sprite
  sheet and the game's tables are not visible. Low RAM (&01F0-&1F0E) and the screen are.
- **Interrupts** are off.
- **The screen may be written freely.** The beam is below the window and the palette has been
  black since line 200. Everything written here appears, with the new screen start
  (`setup_frame` uses the `wx` that `elk_irq` passed in), in the window that follows.
- **Exactness.** The two-read lock absorbs +-20 us (+-40 cycles) of error in this slot. The
  engine uses about +-12 (1 MHz phase, ring wraps) and the interrupt's latency adds a few. So
  work here must be the same length on every path to within roughly +-10 cycles, not to the
  cycle. Data-dependent addresses are fine (the dummy page for "nothing"). Data-dependent
  branches must be balanced.
- **Padding.** Replace `LDELAY n` by the work and `LDELAY n - cost`. An `LDELAY` is 21 to
  1,296 cycles, a `DELAY`/`PADN` 0 or at least 2. Retune `CAL_REM` or `CAL_SPARE` from the lock
  read's position (`elkx` reports it; DESIGN 7).
- **Pages.** Loops and indexed tables on the fixed path must not cross pages (`NOCROSS`,
  `tools/pagecheck.py`). `nstore` has a page to itself for this reason.

### 1.2 Above the window: line 1 to the palette line (line 29)

| From | To | Contents | Cycles |
|---|---|---|---|
| line 1, S + 3 us | line 9, S + 17 us | `CAL_TA` | 1,042 delay |
| line 9 | line 19, S + 17 us | `build` (the strip's set-up, needed every field), then `CAL_TB` | 960 work + 318 delay |
| line 19 | palette line | `CAL_TC` | 1,235 delay |

**Free: 2,595 cycles** in pieces of 1,042, 318 and 1,235 [V: `cal.inc`, `raster.s`].

Constraints:
- **Exact to the cycle** [V]. Nothing re-locks between line 1 and the window, so an error here
  moves every write of the window. Either straight-line code, or paths with the same count
  *and* the same 1 MHz phase at every main-RAM access (which is why `addrow` avoids the stack).
- **Memory speed** [V]. MODE 6 (the band) or MODE 4: main RAM at an uncontended 1 MHz.
- **The screen may be written** [V]. The palette is black until line 29, so stores land before
  the beam reaches the window and show in this field.
- **The piece boundaries are no-ops for Exile** [V by reading, not by test]. Exile keeps
  `wy` = 0, so f = ((30 - 0) & 7) / 2 = 3: `TOP2`, `W9TAB` and `W19TAB` all give MODE 6, and the
  writes on lines 9 and 19 rewrite the mode already set. A hosted engine could merge the three
  pieces into one run. That is an engine change, not needed below.
- **`k0`** [V]. `build`'s idle path uses `k0`, which hosted mode never writes (only the commit
  and behind paths do). It relies on the image's zero. A host that drives the strip should set
  it.

### 1.3 Cost model for slot code (2 MHz code, main-RAM data)

A main-RAM access takes 2 cycles, plus 1 when it starts out of phase.

| Instruction | Cycles |
|---|---|
| `sta abs` to the screen | 5-6 |
| `sta abs,x` to the screen (it reads its target first) | 7-8 |
| `lda abs,y` from sideways RAM | 4 |
| `lda abs,x` from main RAM | 5-6 |

`nstore` checks the model: 20 cells x (8 x 7.5 + 27) + 5 x 60 is about 2,040 against the
documented 2,120 [E against V].

Code in main RAM (`elk.6502`) pays 2 cycles for every cycle. The profile gives 10.9 for
`STA (zp),Y` to the screen from sideways code [V].

## 2. Where the game's time goes

3,096 loops, 285 M cycles, 92,000 a loop, 13.9 interrupts a loop, 6,623 game cycles a
field [V: profile].

| Work | Cycles a loop | Share | Notes |
|---|---|---|---|
| `plot_sprite` set-up (`plot_sprite` to `plot_lines_loop`, 1971-2578) | 8,013 | 8.7% | 31,001 calls, 800 each |
| unpack (`line_loop`, 2607) | 6,853 | 7.5% | 241,841 source bytes, 88 each |
| screen loop (`plot_screen_loop`, 2658) | 5,734 | 6.2% | 411,214 screen bytes, 43 each |
| line head and tail | 2,460 | 2.7% | 114,642 lines |
| `plot_pixel` (5790) | 4,328 | 4.7% | 56,469 calls, 237 each |
| particle evolution | 4,105 | 4.5% | |
| `elk_scan_keys` (`elk.6502`) | 2,961 | 3.2% | 39 keys from main-RAM code |
| `elk_clear_rows` (4093) | 1,853 | 2.0% | 404 rows in 332 scrolls; 24.7 cycles a byte |
| `elk_clear_column` (4026) | 976 | 1.1% | 829 columns in 669 scrolls; 22.8 a byte |
| `elk_screen_offset` (3946) | 522 | 0.6% | once a loop |
| `narrow_clear_screen` | 437 | 0.5% | 6 view jumps, 225,000 cycles each |

- **Scrolls.** 669 loops in 3,096 scroll across (1, 2 or 4 columns: `focus_on_player_maybe`,
  3750; 1.24 on average) and 332 scroll up or down (1 or 2 rows; never both axes in a loop:
  `redraw_screen` takes x first) [V].
- **Strips.** 8,417 squares went to `plot_background_square` in those 1,001 loops. The brief's
  6% for strips is then about 17,000 cycles a scrolling loop, 2,000 a square [E: the PC profile
  cannot separate background plots from object plots; they share the plotter].
- **Units.** A column is one byte wide: an 8-byte cell is eight scanlines of one byte column.
  A one-column scroll is 8 bytes a row (`scroll_width` = velocity / 4), 160 bytes down the
  view [V]. So the strip's one byte per scanline delivers a whole column per field, not an
  eighth of one.

## 3. Candidates

### 3.1 Leaving rows through the notch's stores (`nstore`) -- recommended, step 1a

**Today.** `elk_clear_rows` zeroes all 576 bytes of each leaving row with `STA (zp),Y`:
14,200 cycles a row [V].

**The carrier.** `nstore` writes five blocks of four cells of eight stores every field, at
(`NBL`, `NBH`), from `NTE`/`NTO`/`NT7`, in the same time whatever the addresses [V: `notch.s`].
With the cell bytes zero it is a 160-byte clear that already runs and is already calibrated.

**Geometry** [V by arithmetic].
- A block must be 32-aligned: the cell loop ends on `and #31`.
- The view's row starts at &3000 + (64u + 8c + 576r) mod &5000, which is 32-aligned only when
  c is a multiple of 4.
- So take 15 blocks from the row's start rounded down to 32. They cover the 448 view bytes and
  up to 24 bytes either side.
- Those spill bytes are gap cells: the previous row's cells 69-71 and this row's 56-59. They are
  zero already.
- 32 divides &5000, so no block straddles &8000. Each block's page is wrapped separately.

**Rate.** 3 fields a row, 6 for a 2-row scroll, against a loop of 11-14 fields.

**Cost.** Fixed per field: none in the engine. The game computes 15 block addresses a row,
about 450 cycles [E], against 14,200.

**Removes** about 1,800 cycles a loop: **2.0%**.

**Hazards.**
- *Ordering against the plotter and particles.* The cleared bytes are outside the new view.
  After `redraw_screen` the game neither reads nor writes outside the new view: if it did, the
  "outside the view is zero" invariant that `harness/narrow.mjs` checks every loop would fail
  today [V: README; the inference is mine]. So a later clear changes nothing the game sees.
- *Deadline.* The rows must be zero before they can re-enter the view, which is the next
  `redraw_screen` at the earliest. Guard: `redraw_screen` waits while the queue is not empty.
  It should never wait; count it.
- *What shows.* After a scroll up, the leaving rows sit in the window's last 10 lines (the
  window is 170 lines, the view 160) for up to 3-6 fields. Queue the row next to the view first.
- *View jumps.* `L15B8` (3838) redraws the view as ten 2-row scrolls after
  `narrow_clear_screen`. Its "leaving" rows are rows the loop never drew, so those clears are
  redundant [V by reading, untested]. They must not be queued (they would take 60 fields).
  Skipping them also saves about 120 of the 404 row clears outright.
- *`NTE`/`NTO`/`NT7`* are never initialised in hosted mode. The host must zero them once.

### 3.2 Leaving columns through the strip's leaving-cell store -- recommended, step 1b

**Today.** `elk_clear_column`: 3,650 cycles a column [V].

**The carrier.** Every window line's gadget does `sta cell_in / lda #0 / sta cell_out` in its
horizontal blanking, 170 lines a field. Hosted, both go to the gap column `mx + WIN_W + 7`
(`build`'s idle path) [V: `strip.s`, `gen.py`]. Aim `cell_out` at a leaving column and that
column is zeroed in one field for no cycles at all.

**Geometry** [V].
- `elk_wx` = `screen_offset` / 8 is the engine's map column, and `wy` = 0. So view column j,
  row r, is map character (`wx` + j, r), and `sxout` is simply the old `wx` + i (going right) or
  the new `wx` + 56 + i (going left), mod 2560.
- With `k0` = 0, the gadget on line y stores line y's byte just after line y is displayed (the
  engine's "behind the beam" alignment). Lines 30-199 are all covered: rows 0-19 of the view,
  and the 10 lines below it, where the column is zero anyway.

**Rate.** One column a field: 1, 2 or 4 fields a scroll.

**Engine change (hosted only).** `build`'s idle path takes `sxout` from a host variable in
place of the gap column. Keep the path's length: always load from the host's variable, and have
the host supply the gap column when it has nothing. `build` is in the exact slot, so `CAL_TB`
or `BLD_IDLE` is retuned and the window's writes checked to the cycle. The entering store
stays on the gap cell.

**Removes** about 950 cycles a loop: **1.0%**.

**Hazards.**
- Ordering and deadline as 3.1 (4 fields at most).
- Going left, the leaving column is the window's 57th character: it shows for one more field
  and is then black.
- `nstore` cannot do this job. Its block is four adjacent cells, so one column cell per block
  would zero three cells inside the view.

**Fallback if `build` proves awkward.** A 20-cell variant of `nstore` with an address per cell
(8 patched stores a cell). About 2,600 cycles in place of 2,120 [E], paid from `CAL_NOC`. It
does either a column or 20 cells of a row per field, entirely in the tolerant slot.

### 3.3 The entering column through the strip (the buffer proposal)

**What it needs in the engine** [V for the facts, E for the fit].
- **The data source.** The line blocks' tails load the entering byte from `VE`, `VO`, `VEN` or
  #0: two bytes per colour pair, prepared by slices A0, A1, A5, A6, B3 and B6 (`gen.py`
  `SLICE`, `src`). There is no `VBUF` in this layout.
- **The change.** A hosted build would drop those slices and load `lda HBUFk,y`: eight tables
  by line, indexed by window row (22 rows, 176 bytes), with `ldy hrow` in each block and
  `inc hrow` once a row.
- **The budget.** A block is 45 cycles (`BLK_LEN`). The fullest carry an address slice and
  reach 40. `ldy` would leave a pad of 1, which `PADN` cannot make. So the four high-byte
  slices move to the blocks freed (A0, A5, A6, B3, B5, B6, at 18-24 cycles). The line-7 blocks
  come to exactly 45 with the `inc`. It fits; `gen.py` counts it.
- **Coverage.** With `k0` = 0 all 170 lines are stored, behind the beam.
- **Control.** The host supplies `sxin`, and commits `wx` in the field after the last column
  lands. For a 2- or 4-column scroll the engine could instead pan one column a field: its own
  commit pipeline, minus `colop`, which must not run because it writes the demo's pattern.

**Where the buffer lives.** The game runs in the hot and cold banks, the engine in a third.
The game cannot store into the engine's bank and the engine cannot read the game's. So the
buffer is in main RAM (1 MHz stores, as the screen's). Then either:
- the tails read main RAM, a 1 MHz access inside the cycle-exact loop: possible, since the
  phase is deterministic, but every block's count changes; or
- the engine copies 176 bytes to its own bank in `CAL_TA` and `CAL_TC`: about 1,900 cycles
  [E], which fits.

"Emit into sideways RAM at 2 MHz" is not available to the game.

**What the game still pays** [E]. The strip's time is the plotter's:

| Part of the plotter | Share |
|---|---|
| set-up | 32% |
| unpack | 28% |
| screen loop | 23% |
| line overhead | 10% |

In the screen loop only the `EOR (zp),Y` operand read and the `STA (zp),Y` dummy read and
write are 1 MHz screen accesses: about 3 cycles in 43. Redirecting the existing plotter to a
buffer therefore saves about 0.1% of the loop.

A real saving needs a new column renderer: for each of the 5-6 squares, one byte column
straight from the packed sprite through the palette. That is about 25 cycles a line plus 300
a square, about 5,500 a column [E], against roughly 8,000 today. It saves about 0.5-1% of the
loop. It must reproduce the plotter's flips, offsets, palettes and its "EOR where bit 7 is
clear" rule exactly.

**Hazards.**
- **Read-back.** Objects after the player in the same loop are plotted over the entering
  squares with `EOR (screen),Y / BMI`: they read the background. Particles read the screen too,
  and in the Electron build (`DEFERRED=0`) what they read reaches game logic. So when
  `plot_background_strip_from_cache` returns, the squares must be on the screen. The choices:
  - the game waits 1-4 fields, which costs more than plotting;
  - it stalls only when a plot touches a pending column: a range test in `plot_sprite` and
    `plot_pixel`, about 0.3% of the loop [E], and a variable wait;
  - particles are made transparent, which is a new oracle.
- **Same-field appearance.** The data and the screen-start change must land together. The
  engine's pipeline does that, provided `elk_wx` is committed by the engine, not by the game.
- **Raced lines.** A sprite over the entering or leaving column while it is being raced is
  overwritten by the strip (DESIGN 9). The stall-on-touch test covers it.

**Verdict.** Mechanically sound and the display would be smoother. As a way of saving game
time it returns at most 1-2% for the largest engine and game change on this list. Rank it last
among the edge candidates. Take the leaving store (3.2) from the same machinery now.

### 3.4 The entering row through the notch's plan

**Why the plan does not fit as it is** [V]. `nstore`'s plan gives a cell three bytes: lines
0/2/4/6, lines 1/3/5, and line 7. That suits the demo's two-line dither and cannot express an
Exile square, whose eight lines differ.

**What it would take.** An eight-byte variant (`lda NT8,y / sta abs,x` eight times a cell) is
about 2,500 cycles for the same 160 bytes [E]. Ten blocks (320 bytes, about 5,000 cycles) fit
the slot. Fourteen (a whole view row, about 7,000) do not. So a row takes 2-3 fields and a
2-row scroll 3-6.

**The same objections as 3.3.**
- The game must still render the row into a main-RAM plan with the existing plotter, saving
  nothing, or with a new row renderer.
- The read-back hazard is the same, and worse: a row is 56 columns of potential overlap, not
  1-4.
- The spill cells need the plan to carry zeros, as `NSPAN` does for the demo.

**Verdict.** Not recommended. Capacity per scroll is ample (many fields of `nstore` per
loop), but nothing is saved in the game and the stall returns. The notch is the right carrier
for the leaving row (3.1) and the wrong one for the entering row.

### 3.5 Sprite plotting as fixed-cost kernels (the deferred build's method)

**Units and costs.** The BBC Micro kernels were: a line 179 + 75 per source byte + 41 per
column; a clear 38 + 10 n [V: README]. On the Electron, with the kernel in sideways RAM and
patched absolute operands, about 60 per source byte and 30 per column [E].

**Load.** An average loop draws 37 lines, 78 source bytes and 133 screen bytes [V], about
15,000 cycles of kernels [E]. The slots offer about 9,000 a field, 125,000 a loop.

**Scheduling.** A unit that does not fit the field's remaining budget waits for the next
field. The remainder is padded: exactly above the window, loosely below it. A line of a
32-column sprite is about 1,600 cycles, so the 318-cycle piece is useless for lines, and the
1,042 and 1,235 pieces take the short ones.

**Removes** unpack 7.5%, the screen loop 6.2%, about 1% of line tail. **Adds** queueing: about
100 cycles a line and 150 a sprite, 3-4% [E]. `plot_sprite`'s set-up (8.7%) stays in the game.
**Net about 10-11%.**

**Hazards.**
- Particles read the screen and feed game logic. This needs the `DEFERRED` changes
  (transparent particles, own RNG) and so a narrow reference built like `ExileRef`, not the
  present oracle.
- Kernels must run in order (EOR plots do not commute with the BMI test).
- The kernels need the sprite sheet, which is in the hot bank: page it in the slot (a
  fixed-cost trampoline in main RAM) or keep a copy in the engine's bank.
- The &7F/&30 straddle doubles a line's passes, counted when queued, as before.

### 3.6 The keyboard

**Today.** `elk_scan_keys` is 2,961 cycles a loop (3.2%). It must run from main RAM, since the
keyboard is paged over &8000-&BFFF, so its 39-key loop runs at 1 MHz [V].

**In a slot.** The matrix has 14 columns. A straight-line read of 14 bytes into low RAM (page
8 through 12, 14 x `LDA abs / STA abs`, page back) is about 300 cycles from main RAM, with no
branches: a natural fixed unit for the slot below the window [E].

**In the game.** It then shifts `keys_pressed` once a loop from those 14 bytes, in sideways
code: about 1,100 cycles [E]. The shift must stay once a loop, at the end of `process_keys`:
`keys_pressed` is a history, and `player_crawling` reads it.

**Removes** about 1,800 cycles a loop: **2.0%**. Honestly: about 1,500 of that comes from
splitting read from decode, which needs no slot. The slot adds the last 300.

**Hazard.** The keys seen are up to a field old. The harness writes `keys_pressed` at
`process_keys`, so `elkloop.mjs` is unaffected.

### 3.7 Fixed-cost precomputation

- **A row-address table for the view** (22 rows, about 660 cycles) would replace the ring
  arithmetic in `plot_sprite` and `plot_pixel` (2524-2552, 5808-5830): about 50 cycles a call,
  about 1.5% of the loop [E]. But the table is needed in the same loop as the scroll that
  changes it, so the game must build it (about 210 cycles a loop averaged). Not a slot
  candidate; worth doing in the game.
- **Unpacked sprite rows.** A slot cannot know which rows the game will want. The game
  unplots each object with the data it plotted a loop before, so a per-object cache of the
  last unpack would halve the unpacks. That is game-side and memory-hungry, not slot work.
- **`setup_frame`, the idle `build`.** Already fixed, already in the slots.

## 4. Ranking

| # | Candidate | Carrier | Removes a loop | Slot cost a field | Risk |
|---|---|---|---|---|---|
| 1 | leaving rows (3.1) | `nstore`, unchanged | 2.0% | 0 (already spent) | low |
| 2 | leaving columns (3.2) | the strip's leaving store | 1.0% | 0 | low-medium (`build` is exact) |
| 3 | keyboard matrix read (3.6) | 300 cycles of `CAL_NOC` | 2.0% (0.3% from the slot) | 300 | low |
| 4 | deferred sprite lines (3.5) | both slots | 10-11% net | up to 9,000 | high (new oracle) |
| 5 | entering column by strip (3.3) | line blocks + a buffer | 0.1% (0.5-1% with a new renderer) | 0-1,900 | high |
| 6 | entering row by notch (3.4) | an 8-byte `nstore` | about 0 | 2,500-5,000 | high |

## 5. Recommended first step: the leaving edges through `nstore` and the strip

**Hand-off.** Two small queues in low RAM, written by the game where it now calls
`elk_clear_rows` and `elk_clear_column` (`redraw_screen`, 9324):
- `cq_blk`: up to 30 block addresses (2 rows x 15), padded to a multiple of 5 with dummy-page
  entries, plus a count;
- `cq_col`: up to 4 map columns, plus a count.

The counts are published with interrupts off for the store, as `elk_wx` is.

**The per-field quota.** One `nstore` plan (5 blocks) and one leaving column, every field.
The engine pops them at the start of `wk_fixed` in constant time, with no branch on "empty": a
count of 0 indexes a null plan (five dummy-page blocks, the gap column) kept in front of each
queue, and the count steps down through a table (`next[n]` = max(n - 5, 0)). About 90 cycles
in the engine's bank [E]. `LDELAY CAL_SPARE - HOSTED * CAL_HOST` shrinks by exactly that, so
the lock read does not move. Nothing else below the window changes. `nstore` and the gadgets
take the same time whatever they are aimed at.

**In `build`.** `sxout` comes from the popped column (3.2), balanced against the present idle
path and retuned to the cycle.

**The game.**
- `redraw_screen` first waits for both queues to be empty (expected never; counted).
- The view-jump redraw (`L15B8`) queues nothing.
- `set_screen_start_address`, the strip and the plotter are unchanged.

**Verification.**
1. `elkx`'s per-field positions: the lock read still at line 0, h 448-640; the palette line at
   29/712; the exit at 200/8, in every field, with and without pending clears. Any drift is a
   calibration error and shows at once.
2. `elkx` store watches on a leaving row and column: the stores fall between line 255 and
   line 0 (rows) and in the window's horizontal blankings (columns), in the fields predicted.
3. `harness/elkloop.mjs` over the whole stimulus: game state every loop, the view's pixels
   every 25. Both should be unchanged, since only memory outside the view is written later
   than before.
4. `harness/narrow.mjs` with a model of the two queues applied before its
   outside-the-view-is-zero check, and an assertion that `redraw_screen` never waited.
5. elkgame's own fingerprints and soak for the unhosted builds: unchanged, since every change
   is under `HOSTED`.

Step 1a alone (rows by `nstore`, the host loading `NBL`/`NBH`) changes no engine timing path
except the spare delay. It is the place to start.

## 6. Overall speed-up, and cheaper wins found on the way

Fields a loop scale with the game's cycles a loop, at 6,623 a field [E throughout].

| Stage | Removed | Fields a loop |
|---|---|---|
| today | - | 13.9 |
| step 1 (3.1 + 3.2) | 3.0% | about 13.5 |
| + keyboard (3.6) | 2.0% | about 13.2 |
| + entering column, new renderer (3.3) | 0.5-1% | about 13.1 |
| + deferred sprite lines (3.5) | 10-11% | about 11.5-11.8 |

After the full set the game still spends about 52,000 cycles a loop on logic and 8,000 on
plot set-up, about 9 fields. No fixed slot touches that.

Game-side changes of similar size that need no slot (all from this reading, none built):
- `elk_clear_rows` clears 576 bytes a row where 448 can be non-zero, and the view-jump redraw
  clears 120 rows that are already zero: about 0.9% together.
- `narrow_clear_screen` zeroes 20K where only the old view (8,960 bytes) can be non-zero:
  about 0.25%.
- The row-address table (3.7): about 1.5%.
- The keyboard read/decode split (3.6): 1.7% of its 2.0%.
