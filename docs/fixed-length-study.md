# What of the game could become fixed-length slot work (a study, 2026-11-22)

A study only: no source was changed, nothing was built into the live tree, nothing committed. The build
measured is `build/min/e` as it stood at 15:59 (frozen copy: `build/fls/e`), on the emulated Electron (elkx),
with the recorded keys. Every figure is marked **[M]** measured or **[E]** estimate. Cycles are 2 MHz
cycles of foreground time (the interrupt's time taken out) unless a line says otherwise.

**Since built** (the same day: `docs/minimal-port-plan.md` section 14): items 1, 2, 5 and 6 of the table below and
the dead pieces of section 7. Where building showed this study wrong it is marked **[Built: ...]** in place, and
section 10 lists the corrections together. The estimates are left as they were written.

## 0. The answer

Very little of Exile's loop can be made into fixed-length slot work, and what can is small.

- The loop is a chain: each object's turn reads what the turn before it wrote, and every piece of a turn
  needs its result at once. A slot can only help with work whose result is wanted a field or more after its
  inputs are known. Almost nothing in the logic is like that.
- The pieces are small. The game's code is flat: the largest single label is 2,567 cycles a loop [M], and the
  only single pieces over 2,000 a loop are the object's load, its store, the object search, the wall
  collision and the plot.
- The slot cannot see the game: the object stack and the state are in the game bank, which is not paged in
  a slot, and zero page is the foreground's working set in the middle of a turn. Anything a unit reads or
  writes has to be copied to main memory first, at 1 MHz, by the foreground.
- The idle time is large: the long slot burns 21,342 cycles a loop in the first 3,000 loops [M], 46% of what
  the whole foreground loop costs. The one thing that would use it is the drawing, which is ruled out.
  The one thing that would hand it back is an interrupt later than display end, which on the Electron
  means the RTC (section 5).

Ranked (foreground cycles a loop saved; first 3,000 loops / busy stretch; 12,300 cycles are one field):

| | candidate | saves | kind | difficulty, risk | verdict |
|---|---|---|---|---|---|
| 1 | off-screen reject in `plot_object`, against a view box the interrupt publishes (4.6b) | 2,200 / 2,700 [E] **[Built: 1,677 in the first 3,000 loops; no box needed]** | foreground test; the slot side is four bytes | low-medium; the plot's by-products must be reproduced | do first |
| 2 | a memo of `determine_background` and the wall data per square (4.2) | 1,000-2,000 [E] **[Built: 823: 666 and 157]** | foreground cache, not slot work | medium; needs about 60 bytes in the game bank (48 free) **[Built: 207 bytes, and 1,152 of main memory]** | do second |
| 3 | the playfield's tail (map squares, the next move) as long-slot units (4.12) | 1,400 a loop's worth of the field [M for the tail's size, E for the gain] | true slot work | medium-high; the playfield bank has 1 byte | blocked by space |
| 4 | a broad phase for the object search, in small-slot units (4.3) | 1,000 / 1,900 [E] | true slot work | high: staleness, creation, teleports | not worth its risk |
| 5 | `gfx_view` / `gfx_keep` done once a view, not once a plot (4.6a) | 500-700 [E] **[Built: 565]** | foreground | low | cheap, do with 1 |
| 6 | keyboard: history kept by column, the slot keeps the previous read (4.1) | 350 [E] **[Built: 441]** | true slot work, 11 bytes of it **[Built: 84 bytes, in `low`]** | low-medium (`process_keys` rewritten) | the only clean slot candidate |
| 7 | speculative wall collisions in the long slot (4.4) | 2,000-4,000 [E], upper bound 5,000-7,000 | true slot work | very high; 1.5K of new constant-time code with nowhere to put it | no |
| - | the drawing in the long slot (4.6c) | 4,700 / 1,500, 2,900 over the whole recording [M], less a record's cost | true slot work | - | ruled out by the user |
| - | whole object turns, load/store, handlers, events, timers, scroll bookkeeping, the jump redraw | 0 | - | - | do not work (4.5, 4.7-4.11) |

Realistic total: items 1, 2, 5 and 6 are 4,000-5,700 cycles a loop [E], 0.33-0.46 field a loop: 3.76 to
about 3.3-3.4 on the first 3,000 loops [E]. **Only item 6 of those, 350 cycles, is slot work.** With the
playfield's tail (item 3) if bytes are found, 0.1 more.

## 1. Method

- **A private emulator** (`build/fls/elkx`, made by `build/fls/mkelkx.py` from `build/min/elkx.cpp`): three
  additions, all counting foreground time only (the interrupt, from the stub's entry `lw_irq` to past its
  RTI, is taken out):
  - `cmark`: the inclusive time of each call of a marked routine, as a histogram (a routine entered by a
    jump is timed to its caller's return);
  - `phase`: in a group of marks, the time from one mark to the next, as a histogram. This is how the
    object's turn, which is straight-line code, was cut into phases (marks at `p_found`, `not_being_used`,
    `not_held_object`, `static_object`, `L1BF9`, `no_wind`, the return of the handler's JSR,
    `not_exploding`, `L1D2B`, `L1D2E`, `L1D61`, `L1DFA`, `pon_cpx`, `p_plot_player`), optionally keyed by
    the object's type;
  - `zlog`: at a marked PC, a line with the foreground clock and chosen bytes of memory. The analyses of
    which squares are looked up, why a plot was not skipped, which searches find nothing, and whether a wall
    pass repeats the last loop's were made from this log in Python.
- **The run** (`build/fls/run.mjs`): the game started and keyed exactly as `min/grind/prof-cmp.mjs` does,
  with its call contexts (`pmark`) and `pcprof`, plus the above. `build/fls/rep.py` prints the histograms
  (cycles a loop, calls a loop, mean, least, median, 90%, 99%, worst); `pc.py` sums `pcprof` by label;
  `z1.py` ... `z5.py` are the log analyses.
- **Stretches.** The first 3,000 loops (`a5`); the whole recording, 115,570 loops (`w1`, the first mark
  set only); and a busy stretch chosen from the whole run's foreground cycles loop by loop: loops
  101,000-104,000, the busiest 3,000-loop window that has no jump (`c5`). Loop 60,000, which the brief
  suggested, is the quietest part of this build's game (34,318 cycles a loop, 2.86 fields: `b1`), so it was
  not used. The build's game differs from the oracle's after loop 4,456, so "loop 101,000" is this build's.
- **A loop** here is `process_keys` to `process_keys`, as in the other tools. It is 1.03 turns of
  `main_loop` in the first 3,000 loops (the player's handler does not run in every one).
- **Checks.** The run reproduces the known figures: 46,452 cycles a loop and 3.761 fields a loop on the
  first 3,000 [M] (the plan's section 13: 46,493 and 3.76). `min/grind/analyse.py --out build/fls/grind`
  still builds and analyses the present source (9,361 instructions); it was used for addresses of local
  labels. Its memory liveness treats all of zero page as read at the top of the loop, so it cannot say
  which of the old plotter's variables are now dead (section 8).
- One caution about `cmark`: a routine re-entered before it returns is counted twice. That affects `q_blit`
  (the plotter's line loop, entered once for each of a plot's two images); the drawing's figures below
  are from the `pmark` contexts, which do not double count.

## 2. What a slot unit can be here

From `sp/part.6502`, `min/low.6502`, `pf/ipc.6502`, and the plan's sections 10, 12, 13.

- **Where a unit's code can be.** The interrupt's thunk reaches the sprite bank only. The sprite bank has
  nothing free after its code and about 95 bytes in gaps; the playfield bank has 1 byte; the inter-bank area
  is full to &BFFF. A unit can also be main-memory code, as `lw_kbd` is: `cold` has &2900-&2F2F free, 1,584
  bytes [M], but code there runs at 1 MHz, so a unit of N cycles is 2N there.
- **What a unit can touch.** Main memory, the screen, the sprite bank. Not the game bank (the object stack,
  `keys_pressed`, the background objects' data, the map): reaching it means a main-memory stub that pages it,
  as `lw_kbd` pages the keyboard. Not zero page, in general: the interrupt lands in the middle of a turn, and
  zero page is that turn's working set.
- **When a result comes back.** The frame is: display end (line 256), the long slot, the lock, the three
  small slots (lines 1-29), the window (30-157), then the foreground (158-255). So everything the foreground
  asks for in one of its periods is served, in order long, small 1, small 2, small 3, before its next period
  begins; but nothing is served during the period in which it is asked. A result is therefore ready between
  0 and 12,360 foreground cycles after the request, by where in the period the request fell. Work whose
  result is wanted sooner than that must wait (on average half a period: 6,000 cycles, more than any unit
  here saves) or be done in the foreground anyway.
- **How much there is.** In the first 3,000 loops, a loop has 3.76 long slots and 18.8 small units. The long
  slot's burn loop is 21,342 cycles a loop and the particles' "nothing due" pad 5,301 [M, `pcprof`]. Over the
  whole recording 67% of small units find nothing due (the plan, section 10): about 12 idle small units a
  loop. A small unit is 528 cycles; slot 7 has 246 cycles of pad beside its unit, 484 when it reads the
  keyboard (`sp/costs.6502`).
- **The long slot is the playfield's.** It is idle exactly when the window is not stepping; the least idle
  time sampled was 1,871 us. Work put there must fit what a column step leaves, or not be needed in fields
  that step.

## 3. Where a loop's foreground cycles go

### 3.1 The loop [M]

| | first 3,000 | busy (101,000-104,000) | whole recording |
|---|---|---|---|
| foreground cycles a loop | 46,452 | 53,951 | 43,540 |
| fields a loop | 3.761 | 4.400 | 3.596 |
| foreground cycles a field | 12,361 | 12,274 | 12,120 |
| top of the loop, with `gfx_sync` | 2,152 (jumps 1,722) | 389 | 1,653 (jumps 1,212) |
| `process_objects` | 43,403 | 52,741 | 41,033 |
| `process_events` | 881 | 812 | 854 |
| objects' turns a loop | 9.76 | 11.67 | 8.61 |
| loop without a jump: least, median, 90%, 99% | 15,116 / 43,458 / 59,791 / 78,571 | 16,020 / 53,912 / 64,121 / 77,412 | 8,401 / 40,976 / 58,718 / 77,168 |

Over the whole recording 4,354 loops span one field and 19 none at all [M]: a loop is not always longer than a field.

### 3.2 An object's turn, by phase [M]

Cycles a loop; then for one turn: mean, least, median, 99%, worst (first 3,000 loops).

| phase | first 3,000 | busy | a turn: mean / least / median / 99% / worst |
|---|---|---|---|
| finding the next slot | 138 | 127 | 13 / 7 / 7 / 37 / 85 |
| load from the stack (`p_found`) | 2,702 | 3,226 | 277 / 273 / 274 / 311 / 320 |
| rotator, water level, weight, sizes, clears, the move | 1,637 | 1,920 | 168 / 152 / 160 / 191 / 221 |
| maxes, held object, **the search and the walls** (`not_held_object` to `static_object`) | 11,935 | 19,375 | 1,222 / 68 / 1,433 / 3,757 / 6,069 |
| gravity flags, the off-screen test | 966 | 1,171 | 99 / 31 / 91 / 242 / 281 |
| teleport, wind | 1,805 | 630 | 185 / 19 / 248 / 453 / 751 |
| **the type's handler** | 4,387 | 8,727 | 471 / 67 / 172 / 3,108 / 26,960 |
| held-object check, explosion | 178 | 214 | 19 / 18 / 19 / 19 / 881 |
| timers, invisibility, the background object's data | 800 | 1,010 | 86 / 71 / 73 / 109 / 152 |
| acceleration | 562 | 706 | 60 / 54 / 55 / 108 / 160 |
| removal, secondary stack | 596 | 524 | 61 / 17 / 31 / 677 / 752 |
| flags, **store to the stack**, and for the player focus, refocus, redraw | 4,411 | 4,812 | 452 / 258 / 259 / 2,812 / 43,968 |
| **`plot_object`** | 12,202 | 9,341 | 1,250 / 193 / 869 / 9,819 / 18,949 |
| after the plot | 120 | 145 | 12 |
| the player's extras (strip, scroll, `pq_tick`, secondary stack) | 979 | 820 | 949 / 344 / 882 / 3,564 / 5,270 |

A whole turn: mean 4,446, least 1,496, median 3,757, 90% 8,534, 99% 19,268, worst 50,637. The player's:
mean 13,625. Other objects that take no part in collisions (4.0 a loop): mean 2,177, least 1,496, 99% 9,149,
worst 25,076. The others (4.5 a loop): mean 4,425, least 2,680, 99% 9,549, worst 31,270.

### 3.3 Inside the phases [M]

| routine | first 3,000: cycles a loop, calls a loop | busy | a call: mean / least / median / 99% / worst (first 3,000) |
|---|---|---|---|
| `determine_what_supporting` with the walls | 10,818, 5.63 | 17,916, 8.32 | 1,920 / 1,206 / 1,778 / 3,922 / 5,870 |
| ... the object search | 2,481 | 3,725 | 440 / 274 / 327 / 986 / 3,232 (9,419 over the whole recording) |
| ... the walls, to `static_object` | 8,723 | 14,748 | 1,549 / 966 / 1,496 / 3,370 / 4,942 (5,552) |
| ... `get_wall_start_*` (in the walls) | 3,264, 7.97 | 5,990, 14.35 | 429 / 222 / 302 / 1,376 / 1,907 |
| `determine_background`, all callers | 2,945, 11.39 | 4,966, 16.96 | 259 / 99 / 176 / 1,104 / 1,783 |
| ... its pure part, to `dbg_post` | 1,828 | 2,864 | 160 / 69 / 146 / 448 / 493 |
| ... a background-object square (`bg_lt16`) | 798, 1.80 | 1,654, 4.58 | 443 / 46 / 418 / 1,298 / 1,607 |
| ... handlers run from it | 221, 0.75 | 156, 0.45 | 296 / 62 / 252 / 902 / 1,159 |
| `plot_object`'s own code | about 1,560 | about 1,860 | |
| `gfx_view` | 1,452, 6.30 | 1,392, 7.34 | 230 / 172 / 172 / 568 / 675 |
| `gfx_keep` | 430, 6.30 | 501, 7.34 | 68, fixed |
| `plot_sprite`'s set-up (the `sprite` context) | 3,918, 6.30 | 3,936, 7.34 | about 620 |
| the line loop (the `blit` contexts) | 4,708, 1.42 images | 1,488, 1.04 | 3,300 an image (1,430 busy; 2,886 whole) |
| `scan_keys` (`kb_back`'s shifts) | 473, 1 | 474 | 473 / 471 / 472 / 509 / 510 |
| `process_keys` | 758, 1 | 744 | 759 / 686 / 760 / 972 / 1,544 |
| `focus_on_player_maybe` | 477 | 392 | 462 / 370 / 388 / 438 / 42,644 |
| `refocus_on_player` | 739 | 705 | 704 / 698 / 702 / 741 / 753 |
| `redraw_screen` | 669 | 649 | 638 / 108 / 338 / 2,748 / 4,164 |
| `plot_background_strip_from_cache` | 497 | 379 | 475 / 84 / 278 / 1,625 / 1,843 |
| `consider_objects_on_secondary_stack` | 316 | 256 | 306 / 88 / 102 / 3,107 / 3,930 |
| `find_nearest_object` (in handlers) | 308, 0.06 | 1,925, 0.39 | 5,027 / 758 / 4,083 / 16,494 / 20,570 |
| `stop_supporting_objects` | 205, 0.53 | 120 | 386 / 370 / 386 / 423 / 429 |
| `is_object_offscreen` | 249, 2.56 | 310 | 97 / 45 / 120 / 120 / 158 |
| `pq_push` | 259, 1.08 | 33 | 240 / 121 / 299 / 338 / 340 |
| `gfx_sync` without a jump | 230-290 | 259 | 230 / 230 / 230 / 495 |
| a jump (`pf_init`) | 1,722 (6 jumps) | 0 | 861,160 / 797,623 / 833,547 / - / 951,139 |

By label (`pcprof`), the largest in the game bank are `L1D61` (the store) 2,567, `process_object` (the load)
2,512, `plot_object` 1,555, `no_anti_gravity` 1,118; nothing else is over 800. The profile is flat.

### 3.4 The interrupt's tail [M]

Not foreground cycles, but it comes out of the foreground's field. From `lw_tail` to the stub's exit, first
3,000 loops (elkx `lspan`): in 8,571 fields of 11,179 the tail is skipped (58 cycles); in the other 2,608 it
runs: mean 1,652, least 634, median 1,604, 99% 3,478, worst 8,546. Average 430 cycles a field, 1,600 a loop.

## 4. The candidates

### 4.1 The key decode after the matrix read

- **Today.** Slot 7 reads the fourteen columns into `KB_BUF` (`lw_kbd`); `kb_back` in the foreground shifts
  each of 39 keys' bits into `keys_pressed` (`LSR A : ROR keys_pressed+k`): 473 cycles, every loop, the same
  length every time (471-510) [M]. Only bits 7 and 6 of a key's byte are ever read (down now; down last loop).
  **[Built: not quite: Ctrl's whole byte is ORed into `player_crawling` (of which only bit 7 is tested), and the
  game itself shifts the fire key's byte (`LSR`, for auto-fire): the fire key keeps a history byte of its own.]**
- **Moving the shifts into the slot does not fit.** `keys_pressed` is in the game bank, so it would have to
  move to main memory. The 39 shifts from sprite-bank code on main memory are about 540 cycles and 210 bytes
  [E]; the slot has 484 cycles left after the read and the bank has no such space. In main-memory code they
  are about 1,000 cycles.
- **What does fit: no decode at all.** Keep the history by column: before `lw_kbd` overwrites `KB_BUF`, the
  slot copies the fourteen bytes to `KB_PREV` (a loop of 11 bytes in the sprite bank, 224 cycles [E], fixed:
  constant count, no page crossed, inside the 484). **[Built: in `lw_kbd`, main-memory code, unrolled with the
  read: 84 bytes of `low`, exactly 224 cycles; the timed code of the sprite bank had 2 bytes.]** `process_keys` and the six other readers test a bit of a
  column (down: the bit in `KB_BUF`; newly down: there and not in `KB_PREV`).
- **Dependency.** The copy must happen exactly once between one `process_keys` and the next, or a key reads
  as newly pressed twice or never. So the request is set after `process_keys` has read, not at the loop's top;
  and since a loop can pass with no interrupt in it (19 of 115,570 did [M]), a loop that finds its request
  still pending either makes the copy itself or waits for the slot. Order of events: unchanged. A key is seen at most a loop late,
  as now. **[Built: it makes the copy itself, after taking the request back in one instruction (`LSR KB_REQ`), so
  the slot cannot answer it half-way. And a key is seen a loop SOONER than before: before, the read asked for at a
  loop's top usually came after that loop's scan, and a key was acted on at the second or third `process_keys`
  after it went down; now at the first.]**
- **Length.** One unit a loop, in slot 7, which is already given to the keyboard once a loop.
- **Behaviour.** None, if the pending case is handled. `min/h/kbtest.mjs` covers it. **[Built: `kbtest` read
  `keys_pressed`, which is gone: it was rewritten. The pause key's wait turned out never to have ended in the build
  studied (it scanned without asking for a read); it does now.]**
- **Saving.** 473 less the dearer tests in `process_keys` (a mask more in each of 13 groups, the pending
  test): about 350 cycles a loop [E].
- **Bytes.** Sprite bank 11 (gaps); main memory 14 (`KB_PREV`); game bank: `kb_back`'s 140 bytes go,
  `process_keys` grows by about 40 [E].

### 4.2 `determine_background` for the squares about the window

- **Is it pure?** In two parts. `calculate_background` (to `dbg_post`) is a pure function of `square_x` and
  `square_y` and fixed tables (the map data, `background_lookup`): 160 cycles mean, 69-493 [M]. `dbg_post` is
  not: a result below &10 is a background object's square (1.8 of 11.4 calls; 4.6 of 17.0 in the busy stretch
  [M]). Results below 9 search the hash table, which is written while it is searched (the sentinel at
  `background_objects_x_lookup`), and any below &10 may run a handler, by `background_processing_flag`. So
  the cacheable thing is the pure part's byte, with "run `dbg_post`" for a byte below &10.
- **Call sites** [M, calls a loop, first 3,000 / busy]: the walls (`get_wall_start_*`, flag &20) 7.27 / 12.41,
  1.31 / 3.52 of them a background-object square; `process_events`' random square (flag &10) 1.0, there to
  run handlers near the player; the strip of entering squares in `redraw_screen` (flags &40, &80, which
  create objects) 0.95 / 2.18; flag 0 (`find_wall_underneath_y`, `setup_background_sprite_values`) 1.82 / 1.38.
  Handlers run from it 0.75 / 0.45 times a loop.
- **Precomputation about the window is the wrong shape.** Only 49% of the squares looked up are in the
  playfield's grid (the window and one square round it) in the first 3,000 loops, and 35% in the busy stretch;
  33% and 10% are in the window itself [M]. The game processes objects that are nowhere near the view (a third
  of the first stretch's lookups are ten squares or more below it). A cache keyed on the window misses half.
- **A memo keyed on the square does not.** Simulated on the logged lookups [M]: a direct-mapped table of
  16 x 8 squares (by x mod 16, y mod 8, with the square's own x and y kept as a tag) hits 85.8% of calls in
  the first 3,000 loops and 90.9% in the busy stretch; 16 x 16 hits 92.5% and 98.2%. A loop looks up 9.4
  distinct squares (13.8 busy) in 11.0 calls (17.0).
- **As slot work**, the pure part would need: a second copy of the generator and its 1K of map data where a
  slot can run it (the sprite bank has no room; the playfield bank has both already, but not a byte to
  publish a result with); padding to its worst path, 493 cycles against a mean of 160; and a main-memory
  table both sides read. It would then serve the half of the lookups that are near the window. The playfield
  already works out every square of its grid, in its tail (`pf_sq`), and throws the game's byte away after
  finding the tile: publishing it needs about 8 bytes there [E], and it has 1.
- **So: a foreground memo, not slot work.** What moves: nothing. Inputs `square_x`, `square_y`; the table in
  `cold`'s free space (two tag bytes and the result a square: 384 bytes at 16 x 8; with the three bytes
  `get_wall_start_*` derives from the result, 768). No dependency question: the function is pure and the table
  is the foreground's alone. Behaviour: none. **[Built: nine bytes a square, not three or six: a hit has to leave
  what `calculate_background` leaves that is read afterwards (`square_is_mapped_data`, `zp_various_9d`), and the
  wall data needs a validity byte that also carries the carry `get_wall_start_*` leaves: 1,152 bytes at 128 squares.]**
- **Saving** [E]: 8.1-8.6 hits a loop on plain squares (11.4-12.1 busy) at 160 less a lookup of about 60:
  800-1,200; and for the 7-10 of those that are `get_wall_start_*`'s, the 100-150 it spends turning the byte
  into its wall data: 700-1,000. Together 1,000-2,000 a loop, if the lookup's code (about 60 bytes) is in the
  game bank, which has 48 free; in `cold`, at 1 MHz, about half. **[Built: 666 for the memo and 157 for the wall
  data: a hit costs about 75 cycles, not 60, and the wall data's hit saves about 60, not 100-150 (it must leave
  `determine_background`'s by-products and make its own probe; a miss pays the probe twice). The code is 207 bytes
  in the bank; the tables are in main memory, which costs a hit 5 to 18 cycles.]**

### 4.3 A broad phase for the object-object search

- **Today.** `determine_what_supporting` scans the sixteen slots with a three-compare reject (17 cycles a
  slot). 5.5 searches a loop (8.3 busy); 69% find nothing near (82% busy) and cost 345 each; a search with
  something near but nothing touching costs 592; one with a touch 1,453 [M]. A touching pair has side
  effects on both objects and draws two random numbers.
- **What would move.** For each object, a sixteen-bit mask of the slots that could pass the reject, worked
  out by a unit: fifteen balanced compares on main-memory copies of the stack's x and y, about 450 cycles
  [E], one particle unit's size. 5.5-8.3 units a loop against about 12 idle small units a loop.
- **Dependency.** This is where it fails to be clean. The mask is made at some point in one loop and used at
  the object's next turn; in between, every other object may have moved once or twice, the object itself
  moves, a held object is put beside the player, teleports change squares, objects are created and removed.
  The mask must be conservative: the reject window widened by a square or two, and any creation, teleport or
  pull-in from the secondary stack marking every mask as "scan all". If the unit has not run, the foreground
  scans as now.
- **How much a widened window still filters** [M, simulated on the logged positions]: with one square of
  margin, 53% of searches have nothing in the window (49% busy); with two, 47% (49%); about one candidate a
  search.
- **Behaviour.** None if the mask is conservative: the exact test still runs on the candidates, and the
  random numbers are drawn for the same pairs.
- **Saving** [E]: about 250 cycles for a search that the mask empties, less for the others: 1,100 a loop
  (1,900 busy), less about 100 for copying x and y to main memory at each store: 1,000 / 1,800.
- **Bytes.** About 120 in the sprite bank for the unit (not there: gaps are 95, in pieces), 64 of main
  memory, 60 in the game bank.
- **Verdict.** Real, but every way an object's place can change outside its own move is a way to miss a
  collision. High risk for 2-3% of the loop.

### 4.4 The wall collisions

- **Today.** The largest piece of logic: 8,723 cycles a loop (14,748 busy), 1,549 a pass, 966-4,942 (5,552
  over the whole recording) [M]. 60% of passes look up one square, 29% two (48% and 38% busy).
- **It is wanted at once**: the rest of the turn runs on its results. So it can only be slot work
  speculatively: a unit works out object k's next pass from the place it will have (its stored place plus its
  stored velocity), and the turn uses the answer if its inputs turn out as predicted, else does the pass.
- **It does not repeat.** Only 15% of passes have the same place and sprite as the object's last (0.8 of
  5.5 a loop); in the busy stretch 30% (2.5 of 8.3), but 1.8 of those are beside a background object, whose
  square is not pure [M]. An object at rest is not still: so there is no cheap "same as last loop" memo.
- **Length.** A unit padded to the worst path is over 5,000 cycles; cut down to passes of one or two plain
  squares (about 85%), perhaps 2,600 [E]. One fits an idle long slot; a loop needs 5.5-8.3 and has 3.8-4.4
  long slots, fewer when the window moves.
- **What it needs.** A second, constant-time copy of about 300 lines of Exile's collision code, working on
  its own variables (zero page is the foreground's), agreeing exactly with the original on some 25 bytes of
  output that later code and handlers read; about 1.5K [E]. The sprite bank has no room. In `cold` it fits
  (1,584 free) but runs at 1 MHz: the cut-down unit is then about 2,600 us, most of a long slot. Its squares
  must come from the memo of 4.2, since it cannot run a handler.
- **Saving** [E]: the upper bound is every pass on plain squares, at the pass less a compare of the inputs and
  a copy of the outputs: about 5,000 a loop (7,000 busy). With the slots there are, and predictions that
  fail, 2,000-4,000. The prediction's hit rate was not measured.
- **Verdict.** No. It is the only large piece of logic with a narrow enough waist to try, and it is a
  second implementation of Exile's physics that must never differ from the first.

### 4.5 Whole object turns as units

- No. A turn is 1,496 cycles at least and 50,637 at worst; even the turns of objects that take no part in
  collisions and draw nothing run from 1,496 to 25,076 (mean 2,051) [M]. The length is set by the type's
  handler, and the handlers are sixty-odd pieces of ordinary code that call the rest of the game
  (`find_nearest_object` alone is 758-20,570).
- Nor are they independent: every turn that has energy advances the four timer bytes (the random numbers), so
  the order of turns is part of the game's state; turns write other objects' stack entries (collisions,
  `stop_supporting_objects`, targets); and they would need the zero page the foreground is using.
- Off-screen and far objects are not a special case in Exile: it processes them in full. A third to two
  thirds of the wall lookups are for objects outside the playfield's grid [M].

### 4.6 The plotter

**(a) The views (`gfx_view`, `gfx_keep`).** 1,882 cycles a loop (1,893 busy) [M]. `gfx_view` reads the view
the interrupt published (five bytes under a count, `SP_GEN`) and writes 26 bytes of main memory for the
plotter at every plot, 172 cycles on its common path; `gfx_keep` stores six bytes a plot. The view changes at
most once a field; there are 6.3-7.3 plots a loop. The copy is the hand-over and has to stay (the plotter
needs one view for the whole of a plot), but it need only be made when `SP_GEN` has changed since it was last
made, with a flag for "the old view's fields are the new one's". Not slot work; about 500-700 cycles a loop
[E], about 25 bytes in the game bank. (The derived sizes could instead be written by `sf_pub` at publish
time. That saves nothing more: the copy is what costs.)

**(b) Plots that draw nothing.** Of 9.76 `plot_object` calls a loop, 3.4 take the unchanged-object short cut
(209 cycles) and 1.42 images are drawn in 0.7 of them. **2.9 a loop (3.7 busy) are objects that have moved,
whose old image was already off the screen, and that are two squares or more outside the view** [M]: each
goes through `gfx_view`, the thunk, `plot_sprite`'s calculation of the new image and `gfx_keep` to learn that
it is still off the screen, 857 cycles each (898 busy): 2,484 a loop (3,288). The fixed-length part is small:
when the view changes, `sf_pub` (or a slot unit; it is a few stores) also publishes the view as a box of whole
squares with a margin, four bytes. `plot_object` then rejects with four compares. **[Built: no box and nothing
new published: the view the sprite bank already gives is enough, since the test is on whole squares.]**
- Dependency: the box is read under the same count as the view. If the view moves between the test and the
  plot, the plot is of an object two squares away from a view that moves a column a field: still off. The
  plot's by-products must be set as the plotter sets them for an image off the screen: the on-screen bit of
  `object_stack_flags`, the skip flags, `this_sprite_width` (which `find_wall_underneath_y` reads from the
  last plot), and the slot's kept view. I have not traced each. **[Built: traced. The game reads the skip flags
  only as "(flags AND 5) not 0", `this_sprite_width`, and the on-screen flag; the slot's view is never read after
  an off-screen plot. To leave the flags and the width EXACTLY, the reject is narrower than "two squares outside":
  each axis must be clear of the view whatever the low bytes are, or inside it clear of both edges, and one clear
  at least; a teleporting object has the plot.]**
- Behaviour: none intended.
- Saving [E]: about 750 of each 857-898: 2,200 a loop (2,700 busy). Bytes: about 40 in the game bank, 12 in
  the sprite bank's gaps, 4 of main memory. **[Built: 1,677 a loop in the first 3,000 loops, 600 a rejected plot
  (2.8 a loop; 3.7 over the whole recording); 120 bytes in the game bank, none anywhere else.]**

**(c) The drawing itself**, in one line: the idle long slot is 21,000 cycles a loop and the line loop is
4,708 (1,488 busy; 2,909 over the whole recording) [M], 3,300 an image with a 99th centile under 9,000, so
the long slot could draw every image the game asks for, at the price of a record for each (a snapshot of the
object's sixteen zero-page bytes and its views): the queue again.

**(d) The rest of the set-up** (`plot_sprite`'s calculations, 620 a call) is wanted at once: the on-screen
flag it leaves is game state. Nothing there can be deferred without a record.

### 4.7 The scroll's bookkeeping: `focus_on_player_maybe`, `refocus_on_player`, `redraw_screen`, the strip

- 2,382 cycles a loop (2,125 busy), once a loop in the player's turn [M]. `refocus_on_player` is nearly
  constant already: 698-753.
- Their results are wanted at once: `redraw_screen` runs the handlers of the squares that have just entered
  the game's view (they create objects), and every later turn in the loop tests `is_object_offscreen`
  against the new position. Done a field late in a slot, the game's view would lag its player by a field in
  some loops and not others: **timing-dependent** behaviour, for at most 700 cycles.
- A unit would also need the scroll's state, which is zero page.
- No. (But see section 7: part of `refocus_on_player` and all of the strip's plot set-up may now be dead.)

### 4.8 Housekeeping, timers, events, random numbers

- The top of the loop is 359 cycles without a jump, 230 of it `gfx_sync` working the window's target out
  again; `process_events` is 854: the random square's `determine_background` (about 260), the four water
  levels (about 170), the rest tests of counters. Nothing is over 300 except the lookup, which is there to
  run handlers.
- The timers are advanced in line in every turn, in `process_events`, and at each touching pair. They cannot
  move: their order is the game.
- Nothing here.

### 4.9 Creation, removal, the secondary stack

- `consider_objects_on_secondary_stack` 316 a loop (median 102; 3,107 at the 99th centile, when it pulls
  objects in); `reserve_objects` 170; `copy_object_onto_secondary_stack` 72; `stop_supporting_objects` 205
  (386 a call, nearly fixed, when an object is removed) [M].
- All change the object stack in the middle of the loop and are wanted at once; the secondary stack's scan
  draws a random number. Each is under or at the threshold. Nothing here.

### 4.10 The load and the store

- 277 and 259 cycles a turn, the same every time: 5,200 cycles a loop (6,200 busy), 11% of the loop [M].
  They are the most fixed-length code in the game and cannot be slot work: the store of one turn must come
  before the load of the next, in the same foreground period, two or three times a field.
- They copy 22 bytes each way and make ten "old" copies. A turn that worked on the stack in place would not
  need them; that is a rewrite of every handler.

### 4.11 The jump redraw (`pf_init`)

- 861,160 cycles a jump, interrupts off (0.43 s; 797,623-951,139) [M]; 82 jumps in 115,570 loops; 1,212
  cycles a loop over the whole recording, 2.8% of all foreground time.
- As slot work it would be the column step run 56 times in 56 fields with the game running behind a
  picture that fills in: a visible change, slower to complete than now, and the sprites would have nothing
  to be drawn on meanwhile. No.
- Where its time goes was not separated: the ring's clear is 29% of it (`pi_s`), and at least 45% is in the
  engine's own code below the playfield's first label, which is the start-up synchronisation or the column
  loop (section 8).

### 4.12 The interrupt's tail as long-slot work

- **Today.** After the window's exit, in fields where the window moves or a target is new, the playfield's
  tail makes up to two map squares for its grid (`pf_fill`: the game's `determine_background`, then the tile),
  chooses the next field's move, and the sprite bank's `sp_field` publishes the view and forgets particles'
  pixels. It is any length and it is the foreground's time: 430 cycles a field on average, 1,652 in the 23% of
  fields that run it, 8,546 at worst [M].
- **What would move.** The squares and the choice of move into the long slot of the next field, as units.
  The grid has a square of margin, so a square is wanted about eight fields before the window reaches it; a
  column step leaves at least 1,871 us of the slot. A square padded to its worst path is perhaps 1,200 cycles
  [E]: two or three fit even then.
- **Dependency.** The move for a field is chosen from the grid as it is; with the squares made a field
  later, a move that needs a square not yet made waits a field (as it does now when the tail has not made it).
  The game's state does not depend on it except through where the window is, which it already does.
- **Behaviour.** Timing only, of the kind the build already has.
- **Saving.** Up to 370 cycles a field, 3% more foreground: about 1,400 cycles a loop's worth, 0.1 field a
  loop [E from M].
- **Bytes.** The playfield bank, which has 1. A constant-time generator is larger than the one it has. This
  is the candidate that fits the long slot best, and it is blocked by space alone.

### 4.13 Particle requests

`pq_push` is 259 cycles a loop, already only a request. Nothing to move.

## 5. The opposite question: handing the long slot back

**What fixes its length.** Display end is the last event of the field that can interrupt; the lock is at line
0, 56 lines later, and must be reached within about 10 us of the same moment on every path. The lock can take
up the interrupt's own jitter (the instruction it lands in) because nothing variable lies between. The slot
is the time between the two, whether or not there is work for it.

**Nothing sound gives it back inside this frame.** To let the foreground run in the slot, the engine would
have to take the CPU back at an exact time, and the only things that can do that are interrupts. The Electron
has two a field: display end (line 256) and the RTC (line 99-100). There is no timer, no readable raster
position, and during the blank lines 256-311 not even the display's hold of the processor to synchronise on.
Running foreground code "for a bounded time" inside the slot and padding afterwards is the same problem: the
pad needs to know how long the code took. The cassette's transmit interrupt as a timer
(`docs/later-interrupt.md`) depends on hardware behaviour nobody has measured.

**What is sound is to start the engine on the RTC**, as the earlier build did (`RTC=1`,
`docs/later-interrupt.md`: 64 lines of game a field became about 158). Then the window is in the lower half of
the picture and ends at display end, nothing after it is timed, the column step's work is done after the exit
and costs only what it takes, and the foreground runs from line 256 to line 99: about 140-155 lines against
96 now, 3.76 fields a loop to about 2.3-2.6 **[E, not built for this engine]**. What it costs: the picture
moves down; and this playfield's frame needs the lock and a 30-line band between the interrupt and a
128-line window, which is 160 lines against the 156 there are from line 100 to line 255: the window or the
band has to lose about 4 lines, or the lock has to move. Whether the band can be shorter I did not
determine. With that frame the long slot does not exist, and the fixed-length question is about the three
small slots only.

## 6. Ranking, and what I would do

By foreground cycles a loop, with section 0's table: the off-screen reject (2,200-2,700 [E]), the square memo
(1,000-2,000 [E]), the tail in the long slot (1,400 [E], blocked), the broad phase (1,000-1,900 [E], risky),
the views (500-700 [E]), the keyboard (350 [E]); the speculative walls and whole turns are refused.

First: the off-screen reject with the views (4.6a, 4.6b): the largest figure, small, and its measurement is
direct (2.9-3.7 plots a loop at 857-898 cycles). Then the memo. Then the keyboard, if a third of a percent of
a field is wanted for a rewrite of `process_keys`. I would not start the broad phase or the walls.

Reachable: 4,000-5,700 cycles a loop, 3.76 to about 3.3-3.4 fields a loop on the first 3,000 loops [E]; of
that, slot work is 350. The frame of section 5 is worth three times all of it.

## 7. Found on the way (not slot work; none verified by a build) **[Built: the first two are dead and are gone: 1,111 cycles a loop with what hung on them]**

- **`plot_background_strip_from_cache`** (497 cycles a loop [M]) still sets up each entering square's sprite,
  palette and place for `plot_background_square`, which returns at once in this build. If the handlers'
  side effects are in `redraw_screen`'s `determine_background` calls and not in the strip's loop, the loop is
  dead. Not checked. **[Built: dead, and `setup_background_sprite_values` (208 bytes) with it.]**
- **`refocus_on_player`** (704 cycles, once a loop) works out the original plotter's screen addresses
  (`some_screen_address_offset` by an eight-step division, `screen_offset`,
  `plot_sprite_screen_location_offsets`, `plot_sprite_screen_address_offsets`), which the plotter in the
  sprite bank does not name. `screen_offset_x` and its low byte are still read (`is_object_offscreen`). Up to
  about 400 cycles a loop may be dead [E]. Not checked: the analyser treats zero page as read by the gate.
  **[Built: dead, with the waterline's raster position (and its `SEI`), `set_screen_start_address`'s sums,
  `redraw_screen`'s edge sums and `plot_object`'s stores to `sprite_and`: about 610 in all.]**
- **`gfx_sync`** works the window's target out from the screen position every loop (230 cycles); it changes
  in about a quarter of loops.
- **Walls beside a background object**: in the busy stretch 1.8 passes a loop repeat the last loop's inputs
  exactly, next to a door or the like, at 2,664 cycles each [M]: 4,865 cycles a loop spent finding the same
  answer, which is not cacheable only because the square's handler runs each time.

## 8. What I could not determine

- The savings of sections 4.1, 4.2, 4.3, 4.6 are estimates from measured call counts and measured path
  lengths; none was built. The reject's by-products (4.6b) were not traced through the plotter.
- The speculative walls' prediction hit rate (how often an object's place at its turn is its stored place
  plus its stored velocity).
- Which zero-page bytes of the old plotter are now dead (section 7): it needs the liveness analysis with the
  gate's reads of zero page taken out, or a poison run.
- Where `pf_init`'s 0.43 s goes beyond the ring's clear.
- Whether the playfield's band can be shorter than 30 lines, which decides what an RTC-start frame costs;
  and everything about real hardware.
- The busy stretch is one window of 3,000 loops of this build's own game (which left the oracle's at loop
  4,456); another build will play another game from the same keys, and the figures will move with it.
- The idle times of the four slots are the brief's; I measured only the burn loops' totals (21,342 and 5,301
  cycles a loop, first 3,000 loops).

## 10. Corrections after building (docs/minimal-port-plan.md section 14)

- **Section 1's method could not have checked a build.** "The build's game differs from the oracle's after loop
  4,456" understates it: any two builds play different games in real time, so no change can be shown harmless by
  running it. A timing-neutral emulator (the foreground takes no time; the fields fall at marked fetches) was
  made for that; with it every item is state-identical to its base at all 115,570 loops.
- **The game depended on where its code was** (not seen here): `get_angle_between_objects` reads
  `sprite_height_lookup` past its end, and the tables the original has there were taken out in section 13. Fixed
  first; the items are measured against the build with that fix.
- **Item 1** saves 1,677, not 2,200: an off-screen plot is cheaper in the plotter than an average one. Nothing
  need be published. The reject is exact only away from the view's edges.
- **Item 2** saves 823, not 1,000-2,000, and takes 207 bytes of the bank, not 60. No invalidation is needed: the
  part kept reads only two tables nothing writes; doors and switches are read in `dbg_post`, which always runs.
- **Item 5** (the views): 565, as estimated.
- **Item 6** (the keys): 441 against 350; the copy is main-memory code in `low`, not sprite bank code; keys are
  seen a loop sooner; the fire key needs its own history; pause was broken and is mended.
- **Section 7's dead pieces** are dead: 1,111 cycles a loop and 622 bytes.
- **The total**: 46,493 to 41,991 cycles a loop and 3.76 to 3.40 fields a loop on the first 3,000 loops. This
  study said 3.3-3.4 for items 1, 2, 5 and 6 alone; they came to about 3,500 cycles, under the 4,000-5,700
  estimated, and the dead pieces, which it did not count, to another 1,100.

## 9. Files

All under `build/fls/` (private; nothing else was written): `e/` the frozen build; `elkx`, `elkx.cpp`,
`mkelkx.py` the emulator with `cmark`, `phase`, `zlog`; `run.mjs` and `marks*.json` the runs; `rep.py`,
`pc.py`, `z1.py`-`z5.py` the reports; `a5.*` the first 3,000 loops, `c5.*` loops 101,000-104,000, `w1.*` the
whole recording, `b1.*` loops 60,000-63,000, `t1.lspan` the tail; `grind/` the analyser's output for this
source.
