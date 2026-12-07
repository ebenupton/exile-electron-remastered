# The sprite bank: simple version (plan)

Agreed 2026-11-21.  Replaces the three earlier attempts (stashed in `~/exile/stash/sprite-bank-2026-11-21/`
and on the local branch `stash/sprite-bank-2026-11-21`).  **Built: section 13 has the results.**

## 1. Scope

- **Draw is the only operation, and it is exclusive-or.**  The caller erases by drawing the same sprite
  again at the same place.
- `sp_draw` (foreground) turns a sprite into run records and queues them.
- The kernel runs only in the playfield's fixed-time slots: clip test, cost test, draw or skip, release.
- `sp_field` (interrupt, once a field, constant time) updates the window's place and the clip.
- `sp_sync` waits for the queue to empty.
- Not in this version: kept lists, trims, fix-ups, a bottom half, an image pool.
- No main memory but the screen and the stack.  The driver lives in main memory.

## 2. Sprite data

- **Hot images**: column-major, final screen bytes, one copy for each pixel alignment and each way round
  the pair is drawn.
- **Cold sheet**: column-major, four pixels a byte (two screen columns), at both pixel alignments, so a
  cold run only colours.
- **Zero trimming is in the storage.**  Each column is a two-byte header (first non-zero row, length)
  and then only that span.  `sp_draw` never scans for zeros.  Zeros inside the span stay.  For the sheet
  the span is the union over the two screen columns a stored column covers.

## 3. The run record

One record is one column's bytes within one character cell (1 to 8 bytes).  Structure of arrays, 64
records:

| field | bytes |
|---|---|
| count less one | 1 |
| destination (ring address) | 2 |
| source address | 2 |
| character world x (byte column, low byte) | 1 |
| character world y (cell row, low byte) | 1 |
| flags: hot or cold, which nibble, up-down | 1 |
| colour table (cold: palette and mirror across) | 1 |

## 4. The queue

- A ring: `sp_draw` writes at the tail, the kernel takes from the head.  No links, no free list, no lock.
- A whole sprite is published with one store to the tail.
- Ring full: `sp_draw` waits for the interrupt to drain it.

## 5. `sp_draw`

1. Find the image: the hot index, else the sheet and a 16-entry colour table (built on demand, one per
   sprite slot).
2. Take a consistent copy of the window's place.
3. For each column: its header, the first cell's ring address, one record for each cell the span crosses.

## 6. The kernel, for each record

1. Clip test in constant time: `(x - clip_x) < clip_w` and `(y - clip_row) < clip_rows`.
2. Outside: the record is released; the fixed skip cost is charged.
3. Inside: its cost, by its count.  More than the slot has left: the slot ends, and the next slot goes
   on from this record.
4. Draw: the operands patched from the record, the hot or cold inner loop, the record released.

## 7. Time

- **The quantum is 6 microseconds, in one byte.**  Every cost is a whole number of them by construction:
  a hot byte 12 us (2), a cold byte 18 us (3, the target), the run overhead and the skip cost each padded
  to a multiple of 6.
- The only loss is under 6 us at a slot's end, which no run could use.
- One byte covers 1,530 us: more than any slot above the window.  The long idle slot below it (about
  3,290 us) is topped up in fixed time as the byte runs low.
- If the cold loop cannot be made 18 us, that is reported at step 4, not padded to 24 quietly.

## 8. The clip (set each field by `sp_field`)

- Columns: those the old and the new window both hold while a step is pending; else the whole window.
- Rows: every cell row the next window touches, part-visible ones included, drawn whole.

## 9. Space allocation

The bank is &8000-&BFDF: **16,352 bytes** (the inter-bank area takes the last 32).  Sizes marked
*measured* come from the game's sprite data (`tools/sprites/spdata.py`, `hotset.json`) laid out as section
2 says; sizes marked *budget* are caps for things not yet written.

| item | bytes | basis |
|---|---|---|
| entry jumps and `sp_draw`'s parameter block | 25 | fixed |
| variables and scratch | 100 | budget |
| run records: 9 arrays of 64 | 576 | fixed |
| colour tables: 16 sprite slots of 16 | 256 | fixed |
| sprite tables for the sheet: width, height, two addresses, for 86 sprites | 516 | measured |
| small tables: ring row offsets, costs, palette sources | 136 | budget |
| **code** (see below) | **2,500** | **budget: a hard cap** |
| cold sheet, even alignment: 177 columns, 1,942 bytes and 354 of headers | 2,296 | measured |
| cold sheet, odd alignment: 206 columns, 2,330 bytes and 412 of headers | 2,742 | measured |
| hot set, all 40 pairs: 128 images, 536 columns, 4,944 bytes and 1,072 of headers | 6,016 | measured |
| hot index: 128 image addresses, 40 pairs' keys and variants | 376 | budget |
| **total** | **15,539** | |
| **spare** | **813** | |

Code, within the 2,500:

| part | bytes |
|---|---|
| slot entry and exit, the burn, the long slot's top-up | 250 |
| kernel: clip and cost tests, patching, hot loop | 150 |
| kernel: cold loops (two nibbles; up-down if the data says it is needed) | 150 |
| `sp_field`: the window's step and the clip | 350 |
| `sp_draw`: image lookup, far check, ring address, column loop, record emit | 900 |
| colour table build | 120 |
| `sp_sync`, `sp_init` | 150 |
| contingency | 430 |

What the measurements say:

- **Everything fits, with the full hot set, if the code stays within 2,500 bytes.**  The earlier attempts
  used 5,000 to 7,000 of code; this version has none of what made them big.
- Trimming takes the hot set from 6,998 bytes to 6,016 with its headers (the player's even image: 66 bytes
  to 45, with spans rows 1-21, 0-21 and 10-11).
- Trimming gains nothing in bytes for the sheet (2,296 against 2,257 untrimmed for the even alignment):
  the headers are there so that cold sprites draw 14% fewer bytes, not to save space.
- The odd-alignment sheet costs 2,742 bytes.  That is the price of cold runs never combining two fetches.

If the code overruns its cap, the order of giving way is: the contingency; then hot pairs from the least
used end (the 23-pair core is 3,024 bytes of images and covers 68.8% of the bytes the recorded game
redraws, against 85.7% for all 40); the sheet's odd alignment last.

Layout, low to high: entries and variables; run records; colour tables; code; tables; the sheet; the hot
set; spare; the inter-bank area at &BFE0.

## 10. Known limits of this version

- Rows that scroll out vertically keep their sprite bytes, and the matching erase is skipped.
- A sprite at the entering edge appears there only when next drawn.
- A sprite can be split across two fields when a slot runs out.
- **The player bar (erase and redraw once a field in the three slots above the window) is unlikely to be
  met**: the estimate is about 2,000 us against about 1,300.  Step 2 measures it.

## 11. Steps, stopping after each for review

1. **Data script**: the trimmed layouts as files; exact sizes; how often cold sprites are flipped up-down
   in the recorded game.
2. **Hot kernel and slot entry and exit alone**, with hand-made records for the player, on the emulator:
   the exact run overhead, byte cost and skip cost; every slot cycle-exact or not; the player's
   erase-and-redraw time.
3. **`sp_field`, `sp_draw` for hot sprites, the driver, a checker**: correctness and raster timing with
   the window still, then scrolling.
4. **Cold kernel and colour tables**: the same measurements.
5. **Summary**: bytes used against this table, slot capacity in practice, what the player bar would need.

## 12. Housekeeping

- `sp/` is cleared and started fresh.  Reused: the exact-burn routine, the window-step arithmetic, the
  hot-set packing script.
- Nothing is committed unless asked.

## 13. Results (2026-11-21)

All five steps are done.  Files: `sp/sp.6502`, `sp/costs.6502`, `sp/mksp.py`, `sp/driver.6502`,
`sp/build.sh`; tests `sp/kcal.py` (kernel timing on a bare 6502), `sp/dtest.py` (drawings against the
game's own images), `harness/sptb.mjs` (emulated Electron: the ring, the raster), `harness/spspan.mjs`
(slot lengths).

### What was measured (emulated Electron unless said)

| | |
|---|---|
| slot lengths | every slot cycle-exact, on every path through the kernel, over runs of 4,000-6,000 fields with 1, 4 and 8 sprites, window still and bouncing |
| raster | exact in every field of every run (3,000 fields: 8 sprites still; 8 sprites bouncing; the player tests) |
| drawing (bare 6502) | 1,248 drawings (39 sprites, four ways round, both pixels, four places): all equal the game's image, all gone when drawn again |
| ring, window still | 0 errors: 3,920 sprite images checked with 8 sprites, hot and sheet mixed |
| ring, window bouncing | errors in 226 of the fields checked: the known limits of section 10 |
| the same on the engine of 21 November, with the slot after a move a working one (2026-11-22) | the fixed slots cycle-exact (1,123, 825, 1,187 and 6,649 cycles: one number each over 4,000 to 6,000 fields); the slot after a move 12 cycles a unit and a constant, and the playfield's whole slot one length whatever the units (`harness/pfspan.mjs`); raster exact in every field of 13 runs of 6,000 to 20,000; `sp/dtest.py`: 768 drawings, 0 wrong; still (`SPR=1 HOLD=1 MODE=0 KFIX=0`, 6,000 fields): 0 ring errors, 10,840 sprite images checked; bouncing (`SPR=1 HOLD=1 MODE=1`, 6,000 fields): errors in 413 of 882 fields checked, 136 of them in the window (the build before, same test: 241 of 677, 54 in the window): sprites are drawn in more of the fields in which the window moves; the game's gate, which takes its images off the ring at every third loop, has 0 wrong pictures of 2,000 |

### Costs (microseconds)

| | a run | a byte |
|---|---|---|
| hot | 66 | 12 |
| hot, mirrored up-down | 76 to 81 | 13 |
| sheet, low nibble | 82 to 92 | 16 |
| sheet, high nibble | 82 to 93 | 19 |
| a record outside the clip | 36 | |
| a slot's own time | 62 above the window; 66 the long one | |
| a top-up of the long slot | 28 | |

The spread on a run is the NOPs that bring its whole time to a multiple of 6.

### The player (sprite 4, palette &3E: 45 bytes in 9 runs)

One drawing is 1,134 us; erase and redraw 2,268 us.  The three slots above the window have 1,323 us between
them (542, 393 and 574 us, less 62 each: on the engine of 21 November, whose lock is a line earlier; they
were 478, 393 and 574: 1,259).  Loops (erase, redraw, sync) in 1,500 fields (`SPR=1 MODE=0 NSPR=1 PACE=1
PLAYER=4,3e KFIX=0|2|8|10 node harness/sptb.mjs 1500`; in brackets, the build before on the same test):

| window | loops | |
|---|---|---|
| still | 1,504 (1,504) | once a field (the long slot does it) |
| scrolling right | 1,018 (806) | once in 1.5 fields |
| scrolling down | 920 (835) | once in 1.6 fields |
| diagonal, full speed | 427 (334) | once in 3.5 fields |

So the bar (once a field in the three slots) is not met when the window scrolls, as section 10 expected:
the slots have 58% of the time one erase and redraw takes.  The run overhead (594 of the 1,134 us) is the
larger part of it: the clip test, the time test, the operands patched, the ring stepped.

### Space, against section 9

| item | planned | built |
|---|---|---|
| entry jumps, parameter block, variables | 125 | 192 |
| run records (64) | 576 | 577 |
| colour tables | 256 | 256 |
| tables (sheet's, hot index, small ones) | 1,028 | 1,365 |
| **code** | **2,500 cap** | **about 2,440** |
| padding (page alignment for timing) | - | about 70 |
| hot set and sheet, as laid out | 11,054 | 11,390 |
| **spare** | **813** | **98** |

Code by part: slot entry 141; kernel common and the hot run 240; the burn, the up-down run 173; the two
sheet kernels 237; `sp_draw` and the colour tables 1,160; `sp_field` 331; `sp_init` 114.  The data came
out 336 bytes over the plan (columns that start a new page so as not to cross one), the tables 337 over
(sprite numbers run to &7C, not 86; four addresses a hot pair).

### Where the build departs from sections 1-12

1. **Mirrored up-down is 16.5% of the bytes the recorded game redraws** (14.5% of them hot pairs), so the
   hot kernel has an up-down form (the image read upwards as the screen goes down: 13 us a byte).  Sheet
   sprites mirrored up-down (2%) are drawn as runs of one byte instead of having two more kernels.
2. **A run's time is made a multiple of 6 us by NOPs chosen by its length**, not by padding each byte: so a
   sheet byte costs 16 or 19 us, not 18 or 24.
3. **Colour tables are a cache of sixteen keyed by palette and mirror**, not one a sprite slot (`sp_draw`
   has no slot).  A miss waits for the ring to empty before it overwrites the oldest.
4. **The slots' times are this build's constants** (`sp/costs.6502`); nothing checks that the playfield
   gives those times.  A playfield build with other slots needs the constants changed.  (Now SP_S6, SP_S7,
   SP_S8 = 542, 393, 574 and SP_SB = 3305, for the playfield on the engine of 21 November: 1,123, 825, 1,187
   and 6,649 cycles by `harness/spspan.mjs`.)
6. **The slot after the playfield's move is a working slot** (it was burnt).  The playfield hands it over in
   units of 6 us (X; Y = 16 x (1 + the move)): 6 with nothing blank in what it drew, 7 more for each blank
   cell, 14 for a blank tile's set-up, 20 for an aligned column: up to 236.  The kernel runs in it as in the
   long slot, with no top-ups.
7. **The playfield calls the gate, not the host**: the inter-bank area's call (pf/ipc.6502) enters `sp_slot`
   with C = 0 for a slot and C = 1 for `sp_field` at the frame's end; a game in a third bank calls sp_init,
   sp_draw and sp_sync through the gateway there (`sp_gw`: Y = the entry, the seven bytes of sp_p pushed).
8. `sp_draw` looks for a hot pair from the list's start (the commonest are first): the player's is found at
   the second place, not the thirty-ninth.
5. The driver has two test-only bytes (`d_set`, `d_hold`) so the checker can find fields with every sprite
   drawn.

### Where the game's time goes (the minimal port, 3,000 loops of the recorded game, 2026-11-22)

elkx's per-address profile (`PCPROF` of min/h/elkrun.mjs), all time = 100%:

| | |
|---|---|
| the engine: lock, window loop, strip build, set-up | 42.7% |
| the sprite bank's slots: burnt with nothing to draw | 20.0% |
| the sprite bank's slots: the kernel at work (records looked at, drawn, each slot's own time) | 2.8% |
| the playfield's slot (moves, hand-over) 1.9%, its own burning 0.2%, its tail 0.9%, start-up at jumps and the frame's end 1.3% | 4.3% |
| sp_field 0.3%, the inter-bank area 0.4%, the gateway's callee 0.25%, the OS's interrupt entry 0.2% | 1.2% |
| the game: its bank 21.6%, its cold code in main memory 1.7%, its interrupt stub and keys 0.7% | 24.0% |
| `sp_draw` in the foreground | 3.25% |
| `sp_sync` waiting in the foreground | 1.7% |

A loop is 5.70 fields (5.73 on the banks before).  Of it, by elkx's `lspan`: the wait for the sprite bank after
the erases and draws 0.69 of a field; the wait for the window to arrive 0.90 (3.9 fields in each of the 23%
of loops that scroll); the wait after the edge draws 0.08; the rest of the game's drawing layer 1.04; the
game itself 3.0.

So the sprite bank is not short of time here: seven-eighths of what its slots are given is burnt.  What a
loop waits for is the next interrupt's end: the foreground runs only between the window's exit and display
end (29% of all time), and a wait that starts there cannot end before the whole of the next interrupt.
Proposals, largest first (none built: each changes a design):

1. **`sp_sync` draws what is left on the ring itself**, in the foreground (which is all below the window, so
   nothing tears): the 0.69 and 0.08 of a field become the drawing's own time, about 0.15: 0.6 of a field
   a loop, 10%.  It needs the slots to stand off while the foreground is in the kernel (a flag the slot
   reads once: it then burns its time) and the clip's guarantee stated for a draw that an interrupt splits.
2. **The first step a field sooner**: a target given in the foreground is taken by the tail of the next
   interrupt and its first step made in the slot of the one after.  If `pf_target` chose the move itself
   (the tail's code, guarded against the interrupt), each scrolling loop would wait a field less: 0.23 of a
   field a loop, 4%.
3. **The game does not wait for the window** before it goes on (its edge draws moved to the next loop's
   start): up to the other 0.67 of a field a loop.
4. `sp_draw` (3.25% of all time, 11% of the foreground's): its address arithmetic a column and its nine
   stores a run could lose about a third: 1% of all time, 0.06 of a field a loop.
5. The kernel's 66 us a run (clip test, time test, four operands patched) matters only when the slots are
   full, which the game's are not; the player test above is where it would show.

Built, as clearly safe: the hot pair search from the list's start (item 8 above: sp_draw 3.38% to 3.25%).

### sp_sync draws in the foreground (2026-11-22, later)

`sp_sync` no longer only waits: it takes the ring and deals with every record itself, with the slots' own
kernels and clip test, in the caller's time (which is all below the window: nothing tears).

- **The hand-off** is one store: the operand of the slots' test of the head against the tail (`k_nx`) is
  made the head's own address, so every slot from then on finds the ring empty and burns its time as it does
  for an empty ring: no slot path is changed or added.  Only then is the head read.  While it holds the ring
  the foreground has three more patches in, all in code only a record's drawing reaches: the kernels' common
  exit returns to it (`k_tax`), and the row clip reads the foreground's rows (`k_cr`, `k_cn`).  It takes them
  out, then gives the ring back with one store.
- **An interrupt in the middle of a record** finds the ring empty in all its slots; the record goes on
  afterwards.  `sp_field` leaves the slot's time variable at its most (the slots have used it).
- **The window's steps**: a record drawn in a slot is drawn after the playfield's step of that field, one
  drawn in the foreground before it.  The column clip is already what both windows hold.  The row clip
  was the rows the next window touches, of which the row a vertical step is about to bring in is not yet the
  map's: so `sp_field` keeps a second pair (`fc_r`, `fc_n`: the rows both windows touch) and the foreground
  clips to that.  With it the bank is as safe as it was for any caller; the limits of section 10 stand (a
  record outside the clip is dropped, not kept).
- The cost: 95 bytes (the bank has 3 free below the inter-bank area and 5 before its page-aligned tables;
  nothing was given up).  A record costs the foreground what it cost a slot, and a slot's time is free
  where the foreground's is a third of all time: so sp_sync now costs its records' time, or a whole
  interrupt if one arrives before it is done.
- The player test, loops in 1,500 fields (before this): still 1,519 (1,504); right 1,350 (1,018); left 1,351
  (1,088); down 1,436 (920); up 1,406 (943); right-down 425 (427); left-up 569 (586).  With the window
  moving down or up a few of its checked fields (17 and 7) have sprite bytes left in rows that have
  scrolled out: section 10's limit, seen now that most fields can be checked.

The game (3,000 loops; fields a loop): 5.70 before; 5.55 with this; 5.52 with the quicker jump below.  By
phase: the wait after the erases and draws 0.69 to 0.35; the wait for the window 0.90 to 0.87; the wait
after the edge draws 0.08 to 0.05; the rest of the drawing layer 1.04 to 0.93; a jump's share 0.12 to 0.07;
the game itself 3.0 to 3.25 (it no longer starts each loop at an interrupt's end, where the wait used to
leave it).

**The rest of the drawing layer** is processor time, not waiting: 0.27 of a field a loop, which the
foreground's 29% share makes 0.93: `sp_draw` 3.4% of all time (62% of it: its runs' records 1.4%, its
columns' addresses 0.8%), min/gfx.6502's own code 1.15% (21%), the gateway and its callee's copy of the seven
bytes 0.25% (5%).  Not removed here: sp_draw's arithmetic would give about a tenth of it (0.08 of a field a
loop) for some thirty bytes the bank has not got without dropping hot pairs.  In min/gfx.6502 the levers
are its own: fewer images taken off and put back a loop (4,412 in 3,000 loops), and the sync early in its
window rather than after its drawing.

**Not done: pf_target choosing the first move** (a field sooner for each scroll: 0.23 of a field a loop).  The
sprite bank must hear of every step before its slots of that field (sp_field's X: it keeps its own copy
of the window by them, and its clip), and pf_frame tells it at the end of the field before.  A move chosen
in the foreground would have to be told to it from the foreground: the playfield's call of the sprite bank
(IPC) is not safe with interrupts on, the gateway returns to the game's bank, not the playfield's, the area
has one byte left, and telling it by a second call of the game's leaves a window in which a step is made
that it has not heard of, after which its window is wrong for good.  It needs either a second gateway
(nineteen bytes more in all three banks) or sp_field told what was done instead of what will be.

**The bouncing test's in-window errors**, 20,000 fields each (`SHOW=100000 SPR=1 HOLD=1 MODE=1`): the old
engine's build 192 fields of 2,432 checked (7.9%); the blank paths' build 321 of 2,880 (11.1%); the same with
the slot after a move burnt, lock intact, 277 of 2,686 (10.3%); now 191 of 3,008 (6.3%).  The slot after a
move is not the cause; the rate moves with where the test's sprites happen to be when the window steps.

### Not done, and known

- Section 10's limits stand: rows hidden by a vertical scroll keep sprite bytes; edge sprites wait for
  their next draw; a sprite can straddle two fields.
- One timing oddity is unexplained: the up-down run's "no time" exit is exact on the emulator with a pad
  one cycle different from the count on the bare 6502 model.  It was settled by measurement.

## 14. Direct plotting (2026-11-22)

The user's decision: sprites are drawn directly in the foreground; the fixed slots are kept for particles.
`sp_draw` now draws at once (`sd_cols`, `du_go`, `uu_go`, `dc_go`); the records, the ring and `sp_sync` are
gone; the slots' kernel code is still there, never given a record, so the slots' timing is what it was.
Parameters are zero page &57-&5D; the call is by a thunk (`pf/ipc.6502`).  `sp_hx` (made by `sp_init`) finds a
sprite's hot pair without a search.  Figures and checks: `docs/minimal-port-plan.md` section 9.  The queueing
bank: `sp/sp-queue.6502`, `sp/SP-queue.bin`.  `sp/driver.6502` (the demo driver) has not been brought over
and is no longer built.

## 15. Particles in the slots (2026-11-22)

The three small slots above the window are the particles' alone (the user's request); the long one is still burnt.
The full account, with every figure: `docs/minimal-port-plan.md` section 10.  For this bank:

- **Source**: `sp/part.6502` (the timed code: `sp_slot`, the unit `kp_unit` and its ways, the pads), `sp/partf.6502`
  (`kp_clpa`, `kp_forget`, `kp_init`: sp_field's and sp_init's part), `sp/costs.6502` (the pads, written by
  `min/h/pcal.mjs`), `sp/mkvars.py` (the single variables, placed in the gaps of the kept-pixel table), `sp/tcheck.py`
  (no branch of the timed code crosses a page), `sp/place.py` (an order and address that make that so).  The queue's
  kernels and record space are gone; the bank before the particles is `sp/sp-noparticles.6502`,
  `sp/costs-noparticles.6502`, `sp/SP-noparticles.bin`.
- **Rule relaxed** (section 1, "no main memory but the screen and the stack"): the particles' requests are in main
  memory, &2F70-&2FFF, at addresses fixed in `pf/ipc.6502` (`PQ_*`): the game writes them with its own bank paged,
  this bank reads them in the interrupt.  Each byte has one writer.
- **The slots' lengths are what they were** (1,130, 832, 1,194 cycles from the inter-bank area's JSR to its
  return; 6,656; 250 + 12 X), whatever a unit does: section 10's proofs.
- **`sp_draw`** is as it was but for the hold: `INC p_hold` at the start of its columns, `DEC p_hold` at its end.
- **`sp_field`**: a step forgets the particles' kept pixels in the cells it takes (`kp_forget`), and keeps the
  clip's first cell (`kp_clpa`); `cl_y`, `cl_h` (unused) are gone.
- **Layout**: &8000 entries, arrays, small tables; &8100 kept pixels and variables; &8200 particles; &8300 colour
  tables; &8400 images; then tables and untimed code; the timed code last, ending at the inter-bank area, at
  addresses that do not move with the hot set.  **33 hot pairs** (`sp/mksp.py`'s `NHOT`; `SP_NHOT` for another
  number), 43 bytes free.  The images are now placed best fit (nothing lost at page ends).
- **Build**: `sh sp/build.sh` (runs `mkvars`, `mksp prep`, the assembly, `mksp image`, `tcheck`).  After a change
  to the timed code: `SPBIN=build/sp/SP.bin sh min/build.sh`, `WRITE=1 node min/h/pcal.mjs`, `python3 sp/place.py`,
  build again, until `pcal` reports every way and slot of its length and `tcheck` nothing wrong; then
  `node min/h/pslot_t.mjs`, `pstep_t.mjs`, `pmake_t.mjs` and the gate.

## 16. Exile's plotter and plain rectangles (2026-11-22)

The blit infrastructure of sections 13 and 14 is gone (the user's instruction): `sp_draw`, `sd_cols`, `sd_prep`, the
column loops `du_go` / `uu_go` / `dc_go` / `dv_go`, the columns' headers and spans, `sp_hx`'s making at start-up.
In its place Exile's own `plot_sprite` is assembled into this bank (`sp/plot.6502`, entry &8003, the thunk
`TH_SPDRAW`), working on the game's zero page and the views in main memory (`P_V*`), with a line loop that indexes
plain rectangles by Exile's clipped rectangle.  The full account and every figure: `docs/minimal-port-plan.md`
section 13.  For this bank:

- **Data** (`sp/mksp.py`): every image columns x rows, a column after a column, each the sprite's whole height;
  byte (c, r) at address + c x rows + r.  Hot: the screen's bytes, one image a (sprite, palette, way round across)
  at each of the two pixel alignments; cold: the sheet at each alignment, a stored column two byte columns (even
  and odd bit places), through a colour table.  Across: hot stored both ways where used; cold columns in reverse
  with the table's pixels changed over.  Up-down: rows in reverse.  Tables: the game's `sprite_width_lookup` and
  `sprite_height_lookup` (copies), `sp_sl`/`sp_sh` (the sheet's rectangles), `sp_hx` (a sprite's first hot pair),
  `sp_hs`/`sp_hp`/`sp_hl`/`sp_hh` (the pairs, sorted by sprite; four rectangles each).
- **The hot set** is chosen by measured use: `PLOG=prefix node min/h/elkrun.mjs` (the plotter's log), `python3
  sp/hotuse.py prefix` (-> `sp/hotuse.json`), `NHOT` in `mksp.py` (38 images of 25 pairs: 94.3% of plotted bytes).
- **Build**: `sh sp/build.sh` also writes `build/sp/gzp.6502` (the game's zero-page names, from `min/exile.6502`).
  The timed code (`sp/part.6502`) was not touched; `TELEPORT = 0` in `sp/sp.6502` leaves teleporting objects undrawn.
- **Sizes**: images 9,200 bytes, tables 1,126, the plotter 1,965, `sp_field`/`sp_init`/the particles' untimed part
  938; 0 bytes free after the code (41 in the first page, 52 in the variables' gaps, 2 in the timed code).
  `sp/SP.bin` is the gated image; the one before is `sp/SP-spdraw.bin`.
