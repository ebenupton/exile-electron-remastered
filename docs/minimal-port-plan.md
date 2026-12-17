# The minimal Exile port (plan)

Agreed by question and answer, 2026-11-21.  The whole game on the Electron with the two banks as they
are, the things the banks cannot do yet left out.

## 1. What it is

- **Three sideways RAM banks**: the playfield (`pf/`, as built), the sprites (`sp/`, as built), and **one
  bank for the whole game**: its code, its tables, its state, and its own copy of the map for collisions.
- **Main RAM**: the screen (the banks' business), the stack, and the game's existing zero-page locations.
  `low`, a few dozen bytes: the keyboard read (paging the keyboard hides every bank) and the interrupt's
  stub (the OS's &FC and IRQ1V at &0204).  **`cold` (agreed 2026-11-22): genuinely cold code and data live
  permanently in low main RAM**, the one source tagged by area (hot: the bank; cold: main RAM) and chosen by
  how often each block runs.  The bank then keeps the big, fast implementations of the earlier speed grind.
- **Game logic: standard Model B Exile** (the source's `SRAM=0`), with the view 7 x 4 squares (`NARROW=1`,
  `NVH=4`), no particles (`PISO=1`'s reference form), and no sound (`NOSOUND=1`).
- **The two banks are part of this work**: the blank-tile fast paths in the playfield, and an aggressive
  performance grind over the sprite and scrolling banks (section 6).

## 2. What it leaves out (for now)

| | in the port |
|---|---|
| particles | **back since 2026-11-22 (section 10)**: the sprite bank's, in the interrupt's three small slots; the game only asks (`add_particles` puts a request in a ring and changes nothing of the game's).  In the oracle `add_particles` still returns at once and nothing evolves them (the `PISO` reference): the Electron's state is compared with a game that has none |
| sound | none: samples and tone engine gone, calls removed |
| water | acts, not shown (no palette split) |
| background flash, earthquake shudder | not shown |
| sprites at the window's edges | today's limits: debris when the window moves between a draw and its erase; edge sprites wait for their next draw |

## 3. How the game drives the banks

- **Drawing**: Exile's own unplot-then-plot pairs, which already keep the previous sprite's details, call
  `sp_draw` (exclusive-or) instead of the plotter.  Sprite number, palette and mirrors pass straight
  through; the position goes from Exile's (square, fraction) to pixels and lines.  The plot's side effects
  on the game's state stay (the "dry plot" lesson, `docs/scroll-elkgame.md` section 12: the pixel-colour
  slots &01/&02/&10/&11/&20/&22, `lines_in_sprite`, the `scroll_screen` call).
- **Scrolling**: the game's own screen position is its logic's screen, exactly as the original's, and
  is the playfield's target.
- **Sync, at the end of each loop**: waits until the sprite ring is empty **and** the window has reached
  the target.  At every loop boundary the picture and the logic agree, and a loop depends only on the keys.
- **Big jumps** (teleports, the start, a restart): beyond a set distance, `pf_init` at the new place (the
  display stops for a few fields) and the sprite ring flushed.
- **The interrupt** (section 3a).

## 3a. The interrupt

A stub in main RAM (part of `low`) whose only job is to get into the playfield bank quickly:

1. The OS's entry (the 6502's vector is in the MOS ROM): A saved at &FC, the BRK test, `JMP (&0204)`.
2. The stub: X and Y saved; `LDA #&0C : STA &FE05` (out of the keyboard by way of 12, should it be paged);
   the playfield's number `OR &30` to &FE05 (display end and RTC cleared, the bank paged); `JSR pf_frame`.
3. The playfield does its slot and window, and calls `sp_field` itself through the shared area (today the
   demo's driver calls it), so the stub knows only one bank.
4. Back at the window's exit: the bank the foreground had is paged again from `cur_bank`, a byte the stub
   keeps (every bank switch in the foreground writes `cur_bank` first, then &FE05: a switch interrupted
   between the two is redone by the restore, to the same bank); Y, X, A restored; `RTI`.

About 30 bytes and `cur_bank`.  The stub's length from the interrupt to `JSR pf_frame` is fixed, and the
playfield's burns are calibrated for it; the jitter of the interrupt's entry (the instruction it lands in)
is within the lock's +-20 us.  The stub must stay that short: anything more is done in the banks.
Nothing else is enabled: display end only.
## 4. Space

The bank is 16,384 bytes.  Standard Model B is 24.7K.  Rough count, to be measured at step 1:

| | bytes |
|---|---|
| standard Model B | 24,700 |
| less: sprite sheet and tables, the plotter | about -4,000 |
| less: screen, scroll, palette and CRTC code, tile strips | about -1,400 |
| less: sound and envelopes | about -650 |
| less: loader, intro, unused | about -1,100 |
| less: particle plotting | about -200 |
| plus: glue to the banks, sync, big-jump test, interrupt handler | about +500 |
| **estimate** | **about 17,500-18,500: 1-2K over** |

Closing the gap, in order: the collision map and its tables compacted (the drawing copy is the
playfield's); dead and screen-only code; the size grinds already done on the port's source
(`docs/grind.md`) reused where they apply; then larger routines rewritten for size.  No feature cuts.
Whatever does not yet fit goes to `overflow` until it does.

## 5. Checking

- **Oracle**: a BBC Micro build of exactly the same logic under beebjit.
- **State, every loop**: zero page and the game's state compared between the oracle and the Electron
  (the Electron's state is in the game bank: the harness maps it), as `loopsoak` and `gate.sh` did.
- **Picture**: in fields where the window is still, the displayed window against the map plus the
  sprites the game asked for.
- **Keys**: to start, the enhanced recorded game's keys, which should at least move the player around and
  perhaps out of the ship.  A proper Model B stimulus is to be derived later.

## 6. Steps, stopping after each for review

1. **Inventory**: build the oracle (standard B, `NARROW`, `NVH=4`, `PISO`, `NOSOUND`) and measure what is
   left by category once the screen, sprite and sound parts go.  The true size of the overrun.
2. **The game bank's build**: a new target in the same source (areas: `game`, `low`, `overflow`); the
   plotter, the screen and scroll code, sound and the particles taken out; the calls to the banks put in;
   the interrupt stub and `sp_field` chained from the playfield; a disc that loads the three banks.  It
   runs on the emulator.
3. **The harness**: the oracle and the Electron driven by the same keys, state compared every loop, and
   the picture check.  The enhanced stimulus's keys as far as they keep the two together.
4. **Blank tiles**: the playfield's fast paths for blank cells and blank tile segments, in the column
   step and the vertical step, the time saved handed to the sprites by count through `pf_give`
   (measured on the recorded game's route: 45% of entering cells blank, about 700 us a column step on
   average).  Slots stay cycle-exact; `pf/sim.py` counts the new paths.
5. **Grind the two banks** for speed, with bytes as the price: the sprite run's overhead first (594 of the
   1,134 us of a player drawing), then the column and vertical steps, the tail, `sp_draw`.  Every change
   gated by the existing checks (slots cycle-exact, raster exact, ring and picture right).  The figures
   that matter: sprite time a field while scrolling, the game's loops a second on the recorded keys.
6. **Place the game**: hot blocks in the bank, cold ones in main RAM, by the measured profile; the state
   check passing at every step.  No size-for-speed reversals.

Within each step I work autonomously, stopping when something is needed that this memo does not call for,
or a budget here is exceeded.  Nothing is committed unless asked.

## 7. Status (2026-11-22)

Built and checked on the emulated Electron; nothing committed.  Details: `docs/min-game-design.md` ("As built"),
`docs/min-game-results.md`, `docs/playfield.md`, `docs/sprite-bank-simple-plan.md` section 13.

| | |
|---|---|
| engine | elkgame at GitHub's latest (single-read lock), our playfield build on local branch `pf-lock1`; the leak byte (&7E07) is left alone, as decided |
| state | identical to the oracle's trace on all 115,570 loops of the recorded keys |
| pictures | 2,312 against the map and 2,145 displayed against the ring, 0 wrong |
| keyboard | `min/h/kbtest.mjs`: 73 cases, 0 wrong |
| speed | 3.85 fields a loop over the whole recording (13.0 loops a second) with the deferred sync of section 8 (4.51 before it); first five minutes 4.31 without the three long loops (5.14 before) |
| game | bank 16,269 of 16,352 bytes; cold (main RAM) &0500-&2E80, 10,624 bytes; `low` 173 bytes |
| playfield bank | blank-tile fast paths, `sp_field` chained, the gateway and `pf_target`; 33 bytes free |
| sprite bank | `sp_sync` draws in the foreground; 8 bytes free |
| oracle | the flattened standard Model B source matches the genuine standard Model B game on all 115,570 loops (with four fixes, three of them in `min/exile.6502`) |

Not done, or open:
- the disc's first stage (finding banks, loading files) has not run anywhere: the emulator has no filing system;
- teleporting objects are not drawn; a big jump blanks the picture for 27 fields;
- the playfield's first move a field sooner (needs a second gateway or a changed `sp_field` protocol);
- waiting (for the window to arrive, for the sprites) is the largest single item of a loop: it follows from
  the sync rule and the frame's layout, not from code;
- the dropped PHP/PLP in `give_minimum_energy_and_flash_if_damaged` is also in the staging source
  (`src/exile.6502`), not fixed there;
- a proper Model B stimulus (the enhanced one's keys leave the standard game near its start).

## 8. Why it was slower than the enhanced-derived build, and the deferred sync (2026-11-22)

Measured over the first five minutes (15,002 fields, 2,815 loops; `min/grind/prof.mjs`, `prof-loops.mjs`).

- **The frame is the same as the old build's**: the engine holds the CPU from display end to the window's exit;
  the game gets 30.1% of the machine (the old build: 98 lines, 31%).  Of the interrupt's 69.9%: the window's
  line blocks 40.5%, sprite slots burnt with nothing to draw 21.2%, real work 7.6%.
- **The old build filled its slots** (sprite plots, scroll clears, particles) and never waited: its display
  sought the game's.  This build did every loop's sprite work and its scroll at the loop's end, in the
  foreground, while the slots idled:

  | loop | share | logic | sync | total (fields) |
  |---|---|---|---|---|
  | no scroll | 76% | 3.02 | 0.84 | 4.11 |
  | one column across | 13% | 3.57 | 4.06 | 7.81 |
  | 8 lines up or down | 8% | 3.28 | 6.46 | 9.88 |

  Scrolling loops were 24% of the loops and 39% of the time.
- **Deferred sync (`GF_DEFER = 1`, `min/gfx.6502`)**: a loop no longer waits for its own records or its own
  move.  With no move the records are left to the slots; with a move the records are drained (the window
  must not move under them), the target given, and the loop goes on.  The next loop's start waits for the
  window (usually there already) and drains what is left.  Images not inside both the old and the new window
  are drawn a loop later (phase C is gone).  The picture is at most one loop behind the logic.
  Result: 5.14 -> 4.31 fields a loop (first five minutes), 4.51 -> 3.85 (whole recording); state identical on
  all 115,570 loops, 2,312 pictures against the map 0 wrong, keyboard 73/73.  The displayed-picture check
  does not run in this mode (the ring changes in the slots); `GF_DEFER = 0` is the old behaviour, for it.
- **Now the loop is bound by foreground CPU**: about 54,000 cycles a loop against 12,000 a field.  Logic
  43,100 (of it the dry plot about 5,000); `sp_draw` 7,300 (5,255 cycles an image, of which about 4,600 is
  building run records for a blit of about 40 bytes); `pf_init`, the keyboard, sync and waiting 3,600.
  19.5% of the machine is still burnt in sprite slots.
- **Next, by size**: `sp_draw`'s set-up out of the foreground, or made cheap: a direct foreground plotter
  (about 1,500 cycles an image), a replay of an image's records for its erase, or the set-up as slot work;
  each needs sprite bank bytes (8 free: hot pairs would have to go).  The dry plot (a windows grind).  A
  vertical step of 4 lines a field in the playfield (a fall of 8 lines a loop cannot go faster than 4 fields
  a loop).
- **The camera**: the port tracks as the genuine Model B does (centring: column 3 of 7, row 2 of 4).  The
  recorded keys press the game's own scroll-viewpoint keys (cursor keys); from loop 2019 the vertical offset
  is +2 squares, which in a 4-square view puts the player off the top.  The genuine game, 8 x 4 squares
  with the same +-4 limit, has the player outside the view 28% of the first 3,000 loops; the port 11.9%.
  Optional patch `docs/min-camera-scroll-limit.diff` (vertical limit +-1: 2.5%), not applied: it changes
  the game from the genuine one's.
- **Window round after the change** (16 Sonnet reviewers on the 16 heaviest windows of the new profile, 6,000
  loops): 15 returned nothing, one a 27-cycle branch inversion (`build/min/grind/proposals/w_0026.json`, not
  applied).  The logic is at this method's floor; what is left is structural (above).

## 9. Direct sprite plotting and the thunks (2026-11-22)

- **Sprites are drawn at once, in the foreground** (`sp_draw`, `sp/sp.6502`: `sd_cols` and the three column
  loops `du_go`, `uu_go`, `dc_go`).  No records, no ring, no `sp_sync`.  The slots still reach the sprite bank,
  find nothing and burn their time exactly as before (the interrupt's code is at the addresses it had, byte for
  byte): they are free for particles.  The queueing source and image are kept as `sp/sp-queue.6502`,
  `sp/SP-queue.bin`.
- **The gateway is gone.**  Every call between banks is its own thunk, the same bytes at the top of all three
  banks (`pf/ipc.6502`): `TH_SPDRAW` (&BFDB), `TH_PFTARGET` (&BFEA) running on into their common end `TH_RET`
  (&BFF6); the interrupt's `IPC` (sp_slot) is now at &BFCF.  `min/mkbanks.py` and `min/mkgame.py` refuse a build
  whose three copies differ.  At the top, not the bottom: the playfield bank's first bytes are elkgame's.
- **Parameters**: `sp_draw`'s seven bytes are zero page &57-&5D (the game's plotter's scratch, dead outside a
  plot); `pf_target`'s four are `lw_tg` in `low` (&0407); the banks' numbers are `low`'s first four bytes.
  `sp_init` is called from `pf_start` in `low`, which pages banks itself.
- **Result**: 3.75 fields a loop over the whole recording (3.85 with the deferred queue); state identical on all
  115,570 loops, 2,312 pictures against the map 0 wrong, raster locked as before, keyboard 73/73; with
  `GF_DEFER = 0` the displayed picture 1,043 checked, 0 wrong (6,000 loops).
- **The cost of an image did not fall as I had estimated** (1,500 cycles): it is about 5,000, as the queue's
  set-up alone was, but now with the drawing in it (about 46 screen bytes an image, 30-50 cycles each with the
  background test and the cell hops; columns about 240 each; the header about 800).  Perhaps 1,000 more can be
  trimmed.  What the change buys is the slots' time, whole, for particles, and a simpler bank.
- Sizes: game bank 152 bytes free, sprite bank 81 (and about 1K of dead kernel code and record space to take
  back when the slots are given to particles), playfield bank 1.

## 10. Particles (2026-11-22)

The request: the particle work of the previous version (`src/kq.6502`, `docs/kq.md`) brought back, with all three
small slots above the window given to it.  Built, calibrated and gated; nothing committed.

**What runs where.**
- **The game** (`min/part.6502`, in `cold`; `min/gfx.6502`): `add_particles` is `JMP pq_push`: the original's test
  of the place against the view, then what the original's code is given (kind, how many, place, angle, the object's
  motion and size: 15 bytes) into a ring of eight requests.  Registers, flags, zero page and the game's state are
  as they were; the original's own making of particles is not assembled in this build.  Once a loop, where the
  original moves its particles, `pq_tick` counts the loop, and every eighth loop gives the waterline at the
  screen.  The oracle (`MIN=0`) is byte for byte what it was: `add_particles` is `RTS`.
- **Main memory &2F70-&2FFF** (`pf/ipc.6502`: `PQ_HEAD`, `PQ_TAIL`, `PQ_LOOP`, `PQ_WSEL`, `PQ_WL`, `PQ_DROP`, `PQ_Q`): the
  ring and the two things the sprite bank needs of the game.  This is the one exception to the sprite bank's "no
  main memory but the screen and the stack" (relaxed for parameters); every byte has one writer (the head is the
  game's, the tail the sprite bank's), and the waterline is given by writing the pair not in use and then one
  store.  No inter-bank call was added; the playfield bank is untouched.
- **The sprite bank** (`sp/part.6502`, timed; `sp/partf.6502`, not timed): each small slot is one or two **units**
  (`kp_unit`): slot 6 two, slot 7 one, slot 8 two: five a field.  A unit does the most pressing of:

  | way through a unit | its own length (2 MHz cycles, measured) | pad |
  |---|---|---|
  | `sp_draw` is at the screen (the hold): nothing | 20 | 508 |
  | a particle's step: old pixel off, gravity or buoyancy, colour, life, move, new pixel on (or not, on background) | 528 | 0 |
  | ... the particle has died: taken out (the last takes its place) | 350 | 178 |
  | ... it has left the clip across: taken out | 416 | 112 |
  | ... it has left the clip up or down: taken out | 482 | 46 |
  | a particle made of the open request | 514 | 14 |
  | a request's first half: where, the motion, the angle, the speed | 508 | 20 |
  | its second half: the speeds along the angle, the object's size, the request done with | 510 | 18 |
  | a new loop: a pass begun (every particle due a step, from the last; the waterline taken) | 110 | 418 |
  | nothing due | 58 | 470 |

  Every way is **528 cycles from `kp_unit` to its return, 534 with the JSR: 267 microseconds**.  The order is the
  priority: a pass in hand is finished before anything is made, a request that is open is made before the next is
  opened, and a new pass is begun only when nothing else is due.  (The previous version's units were 378
  microseconds for a step, 133 for a taking out, 489 for an opening, 356 for a making.)

  | slot | what | cycles, from the inter-bank area's JSR to its return's RTS |
  |---|---|---|
  | 6 | two units, 12 of pad | 1,130, as before |
  | 7 | one unit, 252 of pad (not room for a second) | 832, as before |
  | 8 | two units, 76 of pad | 1,194, as before |
  | below the window, the playfield not having stepped | burnt | 6,656, as before |
  | below the window after a step, X units left | burnt | 250 + 12 X, as before |

**Exact time.**  No time depends on the data: balanced pairs of branches, masks, no branch across a page
(`sp/tcheck.py` follows the timed code from its entries and fails the build's check if one does, or an indexed read
could cross a page, or zero page is touched; `sp/place.py` finds an order of the code's blocks and a first address
that make it so).  The stack, the screen and the requests are main memory, on the 1 MHz clock, so the pads are
measured, not counted: `min/h/pcal.mjs` forces every way in turn and writes `sp/costs.6502`.  The proofs:
- `min/h/pslot_t.mjs`: every way forced in the slot of one unit and every pair of ways in the slots of two, with
  random particles and requests, ten times each: 720 slots, every one 1,130, 832 or 1,194;
- the gate with `LSPAN` over the whole recording: slot 6 1,130 x435,040, slot 7 832 x435,040, slot 8 1,194 x435,040, the slot below the window 6,656 x379,573 and, after a step, 62 different lengths, each 250 + 12 X: one time a slot, whatever was done in it;
- the gate's raster line and `lockr` as before (below).
(`src/espad.6502`'s `ESPAD n` is two cycles more than n when its page fix needs no NOPs: its `FOR` runs once for
none.  The particles' own `KD` is exact.)

**The step and the making** are the previous version's, and through it the original's sums (the angle from the
motion by five steps of division, the speeds along it by five of multiplication, the kind's randomness from the
particles' own random numbers), tested against models: `min/h/pstep_t.mjs` (random particles in, at the edges of
and outside the clip; the record, the kept pixel, the rest of the table and every byte of the screen) and
`min/h/pmake_t.mjs` (both halves of an opening, and a making with the table empty, part full and full): 2,000 steps
and 600 of each of the three, 0 wrong.

**Where a pixel may be, and that it is only taken off where it still is.**  A particle's pixel is put on only
inside the sprite bank's clip (`cl_x`, `cl_w`, `cl_r`, `cl_n`: what the window holds whichever way it is stepping),
at an address found from its world place and the clip's first cell (`cl_pa`, which `sp_field` keeps), and the address
and bits are kept (`kp_c`).  The kept bits are on the screen exactly while they are not 0: when the window is about
to step, `sp_field` (`kp_forget`, in the game's time, no screen access) forgets the kept pixels in the cells the
step takes: the column that leaves; and for a step of two lines the half row that one "class" of columns gives up
(`docs/playfield.md`, "How the picture is kept": every eighth square column holds twenty rows from a start that
depends on the line; the cells given up are not seen again until they are written anew).  So the step's "old pixel
off" needs no test of the view (the previous version tested the place against the view, which a window that had gone
and come back could deceive).  With `kp_forget` taken out the picture check fails at loop 103 of the test below.
A screen byte with bit 7 or bit 6 set is background (the playfield's tiles set them a pixel each): a particle that
meets it is not put on and dies at its next step, unless its kind survives (type bit 5), as before.  A view jump
(`sp_init`, interrupts off) clears the particles, the request being made and the requests waiting.

**Sprites and particles on the same bytes.**  `sp_draw` raises a count (`p_hold`: one `INC`, at the start of its
columns) and drops it at its end; a unit that finds it raised does nothing.  No `SEI`.  An interrupt that lands in
`sp_draw` loses its five units: 5.4% of all units over the recording.  (With the hold taken out, 3,000 loops of the
test below showed no wrong picture: the collision needs a particle in the one byte `sp_draw` has read and not yet
stored.  The hold is there because it is exact, not because the fault was seen.)

**Checks** (all on the emulated Electron; the oracle's images' MD5s are what they were):
- **the gate**, `node min/h/elkrun.mjs`: all 115,570 loops identical to the oracle's trace; 2,312 pictures against the map, 0 wrong, with
  3,843 particle pixels taken off (4,127 particles alive at the checks, 32 at most); the raster: every field
  `pal 29/712 exit 158/8` with the lock's marker at h 160 to 352, the same classes as before (435,207 fields; and the
  same start-up and jump classes); `lockr` 168 360 435207 3627 232 888 (before: 168 360 430299 3620 264 904: the
  marker's range, 168 to 360, is the same; the last two figures, the range of the last mode write of a field, move
  with the foreground's code: the bank before the particles with 33 pairs gives 264 920);
- `STORM=2 PIC=3 node min/h/elkrun.mjs` (the harness adds two requests a loop for up to eight particles each, of
  any kind, anywhere in the window: the table is full nearly all the time): all 115,570 loops identical, 38,524
  pictures 0 wrong, 816,585 particle pixels taken off;
- the picture check takes the particles' pixels off first, from the sprite bank's own record (`kp_n`, `kp_c`), and
  says how many; it also fails a kept pixel beyond the last particle, outside the screen, or with a top bit;
- `node min/h/kbtest.mjs`: 73 of 73.
- The logs: `build/min/elkrun-particles.log`, `build/min/elkrun-particles-storm.log`.  The five-minute video of the
  whole frame: `build/video/min-frame-5min-particles.mp4`.  `sp/SP.bin` is the gated image; the one before is
  `sp/SP-noparticles.bin`.

**How well they are served** (the whole recording; elkx `hits`, `min/h/elkrun.mjs`): 71,978 requests taken and 9 dropped because the ring was full; 71,956 opened; 75,331 particles made; 252,964 steps (42,136 ended in a
death, 7,705 in leaving across, 24,293 up or down; 2,110 met background).  118,226 loops' ticks and 117,153 passes:
**1,073 loops (0.9%) had no pass of their own**, the pass before not being finished (the previous version: 34% of
its first 3,000 loops, 21% with a second slot).  **118,145 of 2,193,025 units (5.4%) were lost to the hold.**
1,467,530 units (67%) found nothing due.  Under the test's load (STORM, above) 86% of loops have no pass of their
own and 11,411 requests are dropped: the table is full and the ring with it.

**Space.**
- Sprite bank: 43 bytes free (81 before).  The particles take 1,945 bytes of timed code, 121 of the kinds' table,
  267 not timed (`kp_clpa`, `kp_forget`, `kp_init`), 36 of small tables, and two pages: the particles (32 x 8), and
  their kept pixels (32 x 3) with the bank's 90 bytes of single variables in the gaps (`sp/mkvars.py`).  The dead
  queue kernels gave back about 700; packing the images to lose nothing at page ends (`sp/mksp.py` now places
  them best fit) 336; and **seven hot pairs went: 33 kept of 40** (the last seven of the hot set's own order:
  (2,&33), (23,&10), (23,&34), (123,&1F), (91,&35), (34,&03), (34,&11)).  Their cost, measured on the bank before
  the particles with 33 pairs: 433,872 fields against 433,690: **0.04%**.
- The previous version's twelve pages of tables are gone (masks and a few instructions instead: about four cycles
  more each); so is the queue's record space.  The bank's image is laid out anew (`sp/sp.6502`'s header): the timed
  code ends at the inter-bank area and does not move with the number of hot pairs.
- Game bank: 51 bytes free (152 before): `pq_tick` and three calls.  `cold`: &0500-&2E54, 10,580 bytes (10,624
  before: `pq_push` in, the original's making of particles out).  Playfield bank: untouched, 1 free.

**Speed.**  3.75 fields a loop before (433,690 fields over the recording), **3.80 after (438,605): 1.1% slower.**
It is the game's side, in the foreground, which has under a third of the machine (each microsecond there costs
three): by elkx's profile of the first 3,000 loops, `pq_push` 193 microseconds a loop (main-memory code, 1 MHz),
`pq_tick` 94 (before its waterline went to every eighth loop, which took 20 fields off those 3,000 loops),
`kp_forget` 55 and `kp_clpa` 20 (sp_field's, after the window).  The seven hot pairs are 0.04% of it.  The slots cost
nothing: their time was burnt before.

**What differs from the previous version's particles.**  All three slots, five units a field, where it had one slot
of its own and what the queue left of two; a taking out is part of the step's unit, not a unit of its own; an
opening is two units; no table pages; the pixel kept is forgotten by the window's steps rather than tested against
the view; a particle that meets background is taken out at its next step (it had a flag and a unit for it); a
displaced particle's pixel is taken off by its kept bits; a pass in hand comes before making (it was the other
way); the requests are in main memory (they were in the cold bank); the waterline is given every eighth loop
(every loop); a view jump is cleared by `sp_init` in the foreground (it was a way through the slot); the hold is new
(its sprites were queued kernels in the same interrupt, with nothing to collide with).
**From the original's**: as the previous version's.  They have their own random numbers and take none of the
game's; they are made and moved a few a field, after the game asked, not all at once in the loop; a loop whose
pass was not finished gives its particles no step; they live inside the sprite bank's clip (one column narrower
than the window while it steps); they are not the original's to the pixel.

**Not done, or uncertain.**
- Real hardware: everything above is the emulator's.  The pads assume its model of the 1 MHz clock.
- `pq_push` runs in `cold` (main memory, 1 MHz): about 190 microseconds a loop; in the bank it would be half, and
  there is not the room (it is 180 bytes).
- Slot 7 burns 252 cycles and slot 8 76 that no unit fits; a sixth unit a field would need a unit of 400 cycles.
- The old test tools of the queueing bank (`sp/kcal.py`, `sp/dtest.py`, `harness/sptb.mjs`, `harness/spspan.mjs`)
  were not brought over.

## 11. Against the previous (enhanced-derived) build, first 3,000 loops (2026-11-22)

The staging build still builds and passes its own gate (`harness/gate.sh 3000`: identical, oracle md5 26cb9d69),
though against today's elkgame its raster is not locked (window exit about line 155, not 158), which gives its
game about 3 lines a field more than it had: 9,402 fields (3.13 a loop) now, 3.25 when it was locked.
Both profiled over the same 3,000 loops (`PROF=1 PCPROF=... node harness/elkloop.mjs 3000`;
`min/grind/prof-cmp.mjs 3000`).  Foreground cycles (2 MHz) a loop:

| | previous | this build |
|---|---|---|
| game logic, with `determine_background` | 29,100 | 33,500 |
| sprites | 6,900 (Exile's plot set-up and the queue's push; the blits in the slots) | 14,200 (the dry plot 5,700, `sp_draw` 6,600, the drawing layer 1,200, waiting for the window 700) |
| scroll, strips, redraw, clears | 4,500 | 850 |
| jumps (`pf_init`) | in redraw | 1,700 |
| keyboard | in a slot | 700 |
| particle requests | in its logic | 400 |
| **total** | **40,500** | **51,400** |
| foreground cycles a field | 12,930 (12,500 when locked: 98 lines) | 12,010 (94 lines) |
| fields a loop | 3.13 (3.25 locked) | 4.28 |

- The standard game on these keys does more: 9.80 objects processed a loop against 7.81, 7.51 plots against
  6.03 (+25%).  A processed object's logic costs less here than there (3,420 against 3,720 cycles).
- A plotted object costs 1,890 foreground cycles here against 1,150: Exile's plot set-up still runs whole, for
  what it leaves the game, and then `sp_draw` does its own set-up and the drawing.
- The interrupt holds about 4 lines a field more after the window's exit (the playfield's tail, `sp_field`,
  the particles' `kp_forget`).
- Of the 1.03 fields between 3.25 and 4.28: the workload about 0.5, sprite cost a plot about 0.45, the
  interrupt's tail 0.17, jumps 0.14, keyboard and particle requests 0.08, less 0.29 saved on scrolling.
- Next by size: the dry plot cut down to what the game reads of it (up to about 0.35 field); the interrupt's
  tail; `sp_draw`'s set-up.

## 12. Exile's plotter on the real window; the keyboard in a slot; the tail (2026-11-22)

The user's plan, as changed during the work: "update our build to use Exile's sprite plotters, but accelerated to
use our pre-shifted, pre-coloured sprite data"; "Clip the sprites to the instantaneous clip rectangle at the point
in the loop where they start.  No holds"; and, of the game's state: "This will clearly diverge from the oracle and
that's fine."  Built, run over the whole recording, nothing committed.  Emulated Electron only.

**What was built.**
- **One set-up, Exile's own, against the real window** (`min/exile.6502` under `MIN`, `min/gfx.6502`).  At
  `plot_object`, `gfx_view` reads the view the sprite bank last gave (`SP_V*`, six bytes of main memory at &2F7A
  that `sp_field` writes when the window's clip changes: `sf_pub`, `sp/sp.6502`) and `plot_sprite` clips the new
  image to it; the old image is clipped to the slot's last view (`s_v*`, kept by `gfx_keep`), across to what the
  new view still has of it (Exile's own old-screen mechanism: a column that leaves is zeroed by the playfield as
  the original's scroll clears it), down to the whole of it (below).  Exile's on-screen tests, its "has the object
  changed" test, its unplot-old and plot-new pair and its uncovered-strip plot (across) decide what is drawn.
  What the game reads back (the on-screen flag in `object_stack_flags`, the clipped width) is that set-up's.
- **The line loop is the sprite bank's blitter** (`gfx_blit` -> `sp_draw`, by its thunk): the object's image
  (hot pair if kept, else the sheet with a colour table), the rectangle Exile clipped (first byte column, columns,
  first line, lines), by exclusive-or, at once.  Nothing is re-checked during the blit.  `sp_draw`'s parameters
  are eleven bytes of main memory at &2F60 (the plotter's zero page is in use at that point); no thunk was added.
- **The view** is the window's columns (56, or the 55 that the window and its next step both hold while a column
  step is in hand) and the eighteen cell rows that the ring holds for every column whatever its class (from the
  top line's half row; sixteen for the field in which a step changes the half row).  The window's 128 lines are
  always inside them.  This was established from `pf/pf.6502` and `docs/playfield.md`: a cell is rendered whole
  (blank cells zeroed) when its class acquires its row, which is before the window reaches it, so sprites may be
  drawn in every held row; but the ring's sixteen gap cells a row are displayed in the margins and must stay zero,
  and a row's cells are another row's once their class gives them up.
- **No holds, no waits.**  `p_hold` is never raised (the test of it in the particles' timed unit is left, never
  taken: taking it out means re-timing every pad).  `gfx_sync` only gives the target (`TH_PFTARGET`) when it
  changes; a jump (`gs_jump`: 9 columns or 33 lines from the last target) restarts both banks and marks every
  slot as having no old view.
- **Removed**: `gfx_want`, the 32 records and their compare, `gf_take`, `gf_in`, phases A/B/C, the waits
  (`gd_l`), the dry plot's line-loop set-up (the sheet address, the palette's pixel values, the screen address:
  `do_the_plotting` is now the test and `JSR gfx_blit`), background squares' dry plots (`plot_background_square`
  returns at once), the foreground keyboard read.
- **The playfield's tail left out of idle fields** (`lw_tail`, `min/low.6502`): `min/mkbanks.py` points the one
  `JSR pf_tail` of `pf_frame`, in the game's copy of the image only, at `low`; when the last tail made no move, made
  no map square and chose no move, and no target has been given since, the tail, the sprite bank's `sp_field` and
  the frame's result are skipped.  Nothing before the window's exit is touched; `pf/PF.bin` is unchanged.
- **The keyboard in the tiny slot.**  The previous build's 318-cycle slot was the middle one of the three above
  the window (elkgame's `htb`/`CAL_TB`); here that is the playfield's `pf_hb` (393 microseconds, `PF_US_B`), which
  is handed to the sprite bank: its slot 7, 832 cycles from the inter-bank JSR to its return.  `ss_7`
  (`sp/part.6502`) tests `KB_REQ` (&2F6B: the game sets it at the top of each loop, `gfx_sync`); set: `JSR LW_KBD`
  (`lw_kbd`, &042E in `low`: keyboard paged, fourteen columns into `KB_BUF` at &2F50, request cleared, back by way
  of 12) in place of the slot's one particle unit.  `scan_keys` shifts the bits out of `KB_BUF`.  If no slot 7
  has come since the loop's top, the scan uses the last read: a key is seen at most one loop late.

**Two departures from the brief's Job 1, both because the plain rule draws wrong pictures every time, not by a race.**
1. *Down the screen, an unplot uses the whole of its old view's rows, and the sprite bank writes no cell that the
   ring does not hold for that row* (per column class: twenty rows from the half row, or from two above:
   `sd_cl`, `d_q` in `sp_draw`).  Rows that leave the view are not cleared as the original's scroll clears them:
   an image left in them was erased when the view came back (found by the picture check: 9,216 wrong bytes in
   3,000 loops before this).  And an unchanged object whose old and new views are not the same rows, and is cut
   off by either, is unplotted and plotted whole (`p_cw_redo`), not given a strip.
2. *The on-screen carry* (`CLC` before `plot_sprite_skip_calculations`): the original relies on its old view never
   beginning before the new one.

**Checks** (`node min/h/elkrun.mjs`; logs `build/min/stage/fin/full1.log`, `full2.log`).
- The game runs all 115,570 loops of the recorded keys: no stop, the processor never in &2F70-&7FFF (elkx `wild`),
  0 stores into `low`'s code from the banks (elkx `ww`), 186 jumps.
- Raster: every field `pal 29/712 exit 158/8`, lock marker h 160 to 352, `lockr` 168 360.  Slots over the whole run:
  slot 6 1,130 x408,672; slot 7 832 x290,167 by its unit and 832 x118,505 by the keyboard; slot 8 1,194 x408,672;
  the long slot 6,656 x343,497; after a move 62 lengths, each 250 + 12 X.
- Picture (new check: when the window has been at its target for two loops, the ring's cells in the rows the
  window touches against the map plus every object the game holds as on the screen, clipped to the window,
  particles' pixels taken off; gap cells against zero): 16,886 pictures, **12 wrong bytes** in 12 of them (one
  stray byte at a time, &14 or &28, 11 not under any object: one fixed place in the world seen at several
  checks), **0 gap bytes**, 0 of 844 displayed frames with light outside the window.  The stray bytes are not
  traced; they are what a particle and a sprite writing one byte at the same moment would leave (accepted).
- `kbtest` 73 of 73 (it now lets three loops pass, for the read's latency).  `pslot_t` 720 slots, 0 wrong;
  `pstep_t` 2,000 steps and `pmake_t` 1,800, 0 wrong (they clear `KB_REQ` before a forced slot).
- **Determinism**: two runs, same keys: traces identical at every loop (128,629,410 bytes).  But the state now
  depends on where in a loop the window steps, so any change of timing changes the game: the three builds below
  played three different games from the same keys.  On real hardware the result will vary with the phase of the
  keys against the frame, as play does anyway.
- **Against the oracle**: plot by-products in zero page differ from loop 0 (this build no longer writes the
  palette's pixel values and the line loop's counts).  The first other difference is at **loop 118**: an object's
  on-screen flag (`object_stack_flags` bit 0, &8D1), worked out against the window.  The player's place first
  differs at **loop 4,456** and is different in 104,072 of the loops.
- The oracle's images are byte for byte what they were.  **Kept for strict work**: `sh min/strict/gate.sh [LOOPS]`
  builds the build of before this section (its sources are in `min/strict/`, its sprite bank
  `sp/SP-records-layer.bin`, source `sp/sp-records-layer.6502`) in a private tree and runs the old identity gate:
  3,000 loops identical, 4.28 fields a loop, as it was.

**Speed.**  Fields a loop are no longer of one game (the builds diverge), so they are indications only.

| build | first 3,000 loops | whole recording | foreground cycles a loop (3,000) |
|---|---|---|---|
| before (records layer, section 10) | 4.28 | 3.80 | 51,444 |
| an intermediate build, state still identical (shadow records beside Exile's set-up; superseded) | 4.34 | 3.81 | 52,548 |
| Exile's plotter on the real window, with the tail left out | 4.26 | 3.66 | 52,602 |
| + set-up cut (2a) | 4.03 | 3.71 | 49,796 |
| + `sp_draw` trimmed (2c) | 4.01 | not run | 49,516 |
| + keyboard in slot 7 (final) | 3.98 | 3.57 | 49,253 |

The tail alone (2b), measured on the intermediate build where the game was the same: 4.34 -> 4.21.
Foreground cycles a loop by context, first 3,000 loops (`min/grind/prof-cmp.mjs 3000`, `min/grind/ctxsum.py`):

| | before | final |
|---|---|---|
| game logic (with `plot_object`'s own code) | 30,680 | 31,719 |
| `plot_sprite`'s set-up for objects | 4,250 (7.51 calls) | 3,928 (6.29 calls, with `gfx_blit`'s sums) |
| background squares' dry plots | 1,489 + 519 | 488 (the strip's loop) |
| `sp_draw` | 6,576 (1.31 images a loop: 5,020 each) | 7,089 (1.36 rectangles a loop: 5,200 each) |
| drawing layer and waits (`gfx_sync`) | 1,889 | 269 |
| keyboard | 682 | 416 (`kb_back`'s shifts) |
| jumps (`pf_init`) | 1,729 | 1,727 |
| `determine_background` | 2,457 + 398 | 2,446 + 401 |
| **total** | **51,444** | **49,253** |
| foreground cycles a field | 12,022 (93.9 lines) | 12,363 (96.6 lines) |

`sp_draw` did not get cheaper per image: its cost is its front (about 700 cycles a call), its columns (about 300
each) and the screen's 1 MHz bytes; new column loops were tried and gave nothing (kept: they are no slower); a
one-entry cache of the last image's column spans saved 290 cycles a loop.

**Particles' service** (whole recording, before -> now): requests dropped 9 -> 96 of 74,295; loops with no pass of
their own 0.9% -> 2.7%; units lost to the hold 5.4% -> none; slot 7's unit given to the keyboard in 118,505 of
408,672 fields.

**The window is not waited for**: at `process_keys` it is at its target in 73.1% of loops, behind by 0.24 columns
and 2.5 lines on average, and by 14 columns and 292 lines at most (a long fall: the playfield moves 2 lines a
field).

**Sizes.**  Game bank 417 bytes free (51 before); `low` 254 bytes (196); `cold` unchanged.  Sprite bank 546 bytes
free and 2 in the timed code (43 before), with **28 hot pairs, not 33**: five went to make room during the work
and were not put back (the next, sprite 57, is 544 bytes and does not quite fit).  Playfield bank untouched.

**Not done, or uncertain.**
- Teleporting objects are still not drawn: Exile's shrinking rectangle is to the pixel across, and the blitter
  draws whole byte columns.
- The 12 stray bytes are explained by likelihood, not traced.
- A double reversal of the window inside one loop (a row or column that leaves and comes back between an
  object's plot and its next) can still leave wrong bytes; none was seen.
- The video (`build/video/min-frame-5min-exileplot.mp4`, 15,000 fields, 3,900 loops) was looked at in a tiled
  overview and four frames: sprites whole, nothing outside the window; I did not find a frame with a sprite cut
  by an edge to look at.
- 2c was small; 2d (anything else over 300 cycles a loop) was not looked for.  The five hot pairs.  Real hardware.

## 13. Exile's plotter in the sprite bank, on plain rectangles (2026-11-22)

The user's instruction: "Throw away all our blit infrastructure.  Repackage all our data as plain rectangles.  Put
exiles plotter in the sprite bank and teach it to use our preexpanded (hot and shifted cold) data."  (He had asked
"Why are we calling spdraw": section 12 had two set-ups an image, Exile's in the game bank and `sp_draw`'s own in
the sprite bank.)  Built, run over the whole recording twice, nothing committed.  Emulated Electron only.

**What was built.**
- **Exile's plotter is in the sprite bank** (`sp/plot.6502`, included by `sp/sp.6502`): `plot_sprite` and everything
  under it: the calculations for the old image and the new, each clipped to its view as section 12 has it; the
  teleport shrink; the changed / uncovered-strip tests; the unplot-then-plot loop; the line loop.  The game's
  `plot_object` calls it by the existing thunk (`JSR TH_SPDRAW`, whose sprite bank entry &8003 is now
  `JMP plot_sprite`): no thunk was added and the thunks' bytes are what they were.  It works on the game's own zero
  page, by the game's own names (`sp/build.sh` takes the equates from `min/exile.6502`: `build/sp/gzp.6502`).  The
  game bank's copy is gone (`IF MIN=0` round the original, which the oracle still assembles), and so is `gfx_blit`.
  `gfx_view` and `gfx_keep` (which work out the views before a plot and keep the slot's after it: `plot_object`'s
  own) stay in the game bank.
- **There is one set-up, Exile's.**  What the old `sp_draw` worked out again (the image's size and place, its
  flips, its alignment, each column's stored span, each column's screen address) is read off Exile's clipped
  rectangle: `this_sprite_a`, `this_sprite_b` (the rectangle's first column and row in the image: the original's
  place in the sheet, here counted from the image's own corner, 0 unclipped), `this_sprite_width`, `_height`,
  `this_object_screen_x`, `_y`, `this_sprite_flipping_flags`.
- **Every image is a plain rectangle** (`sp/mksp.py`): columns x rows, a column after a column, each the sprite's
  whole height, nothing stored with it: the byte of column c, row r is at (address) + c x rows + r.  Its rows and
  width are the game's own `sprite_width_lookup` and `sprite_height_lookup` (copied into the sprite bank: they
  replace the bank's own two tables, byte for byte the same size), its address is in a table.
  - *Hot*: a sprite in a palette, one way round across, at one pixel alignment: the screen's bytes as they are
    stored; a column is a byte column.  Kept at both alignments.
  - *Cold*: the sheet's pixels at each alignment; a stored column is two byte columns: the first one's two pixels
    (four bits: the index into a sixteen-entry colour table made for the palette) at the byte's even bit places,
    the second's at its odd ones.  (A byte a byte column would be twice the bytes: 9,850 against 4,924, which the
    bank has not got.)
  - *Mirrored across*: hot images are **stored both ways** where the use pays for it (the two ways are chosen
    separately by measured use: 13 of the 25 pairs are kept both ways); a reversing table would cost 256 bytes and
    a second indexed read a byte.  Cold images take their **byte columns in reverse** from the alignment that puts
    the pixels in pairs as the screen has them, through a colour table made with the two pixels changed over (the
    table is per palette and way round, as before: a cache of sixteen).
  - *Up-down*: nothing is stored twice: the **rows are taken in reverse** (the line loop's row index counts the
    other way: one patched instruction, as the original patches its own).
- **The line loop** (`do_the_plotting`, `q_span`) is new, and column-major where the original is row-major: the
  ring's cells are 8 lines of one byte column, so a column's bytes are a cell at a time under one index, where a
  row's are 8 bytes apart; the ring's wrap falls between cells; and the rows the ring holds differ by column (the
  first departure, below).  A rectangle is drawn a cell row at a time down the ring, and in a cell row a column at
  a time.  The inner loop (hot): `LDA image,X : BEQ next : EOR screen,Y : BMI next : STA screen,Y : DEX (or INX) :
  DEY : BPL`: 28.8 cycles a byte drawn, 14.5 a byte of the image that is empty (measured; the screen is 1 MHz
  memory).  Its three operands are patched once a cell row and stepped a column (the screen's by 8, the image's by
  the rows).  Cold bytes go through `LDA sheet,X : (LSR A) : AND #&55 : BEQ next : ORA #table : STA (the operand
  below) : LDA colour` into the same exclusive-or, test and store.  The test for the background's bytes is
  Exile's own (after the exclusive-or); no object palette in the recording has a top bit in its bytes, so it is the
  test of before.
- **Teleporting objects are drawn** (they were not).  Exile's shrunk rectangle falls out of the rectangle clipping:
  the byte columns that hold it are drawn whole, so the image is up to a pixel wider at each side than the
  original's (the same bytes come off again at the unplot: the shrink is by the object's own timer).  The picture
  check models it (`min/h/elkrun.mjs`, `shrink`); `TELEPORT = 0` in `sp/sp.6502` is the build without.

**The state that moved.**  `plot.6502` can only name the game's zero page, main memory fixed in `pf/ipc.6502` and
the sprite bank's own labels (anything else does not assemble), so the list is complete by construction:

| | was | is |
|---|---|---|
| the views: `p_vl p_vh p_al p_ah p_ll p_lh` (4 bytes each), `p_sx`, `p_sy` | the game bank (`min/gfx.6502`) | main memory &2F30-&2F49 (`P_V*`, `pf/ipc.6502`): `gfx_view` writes them, the plotter reads them |
| `sp_draw`'s eleven parameters (`SP_P`, &2F60) | main memory | gone (`sp_init`'s two bytes are left there) |
| the count of images (the harness's) | the game bank (`gf_puts`) | the sprite bank (`q_puts`) |
| `gf_bsy`, the line loop's patch bytes but `L1064`, `L1066` | the game bank | gone |
| `sprite_offset_a_lookup`, `_b_lookup` (the sheet's places: 250 bytes) | the game bank | not assembled under `MIN` (the oracle has them) |

What the game reads back of a plot (`skip_sprite_calculation_flags`, `this_sprite_width`) is zero page, as it was.

**Thrown away.**  `sp_draw`, `sd_cols`, `sd_prep`, `sd_cl`, `du_go` / `uu_go` / `dc_go` / `dv_go`, `d_hop`,
`hx_fill`, the column headers and spans and their page rule, the per-column set-up and its four tables (`e_top`,
`e_len`, `e_pl`, `e_ph`), `gfx_blit` and its conversion, `gf_put`.  Kept: the particles and their slots, the
keyboard's slot, `sp_field` and the view it publishes, `sp_init`, the thunks, the colour tables (`ct_get`); the
playfield bank is untouched.  `sp_hx` is now a table `mksp.py` writes (each sprite's first hot pair: something has
to find a sprite's image).  The image before: `sp/SP-spdraw.bin`.

**Section 12's two departures are both kept.**  (1) An old image is unplotted from the whole of its old view's
rows, cut to the rows the ring still holds for each column's class (`q_each`, `q_class`: the plotter's own, once an
image's lines are not all inside the eighteen rows every class holds: 958 of 116,471 images), and an unchanged
object whose two views are not the same rows and is cut by either is redrawn whole.  Rectangles do not make a
simpler rule possible: it is the playfield's ring that holds twenty rows from a start that depends on the column,
not the image data.  (2) The `CLC` before `plot_sprite_skip_calculations`.

**The hot set, by measured use.**  The plotter's own log of a whole run (`PLOG=prefix node min/h/elkrun.mjs`;
`sp/hotuse.py` -> `sp/hotuse.json`): 137,787 images, 6,866,707 bytes of rectangle (49.8 an image), 106 kinds of
image (sprite, palette, way round).  `mksp.py` keeps the most plotted bytes a stored byte first: **38 images of
25 pairs** (13 both ways round), 4,276 bytes, which were **94.3%** of the plotted bytes of that run; in the final
build's own run hot images are 95.7% of the bytes plotted (cold 4.3%).  The old set (chosen on another game's
recording) was 77% of the bytes of the measuring run with its first 24 pairs kept; 28 pairs were kept before.  The next image (20 bytes and a new pair's 10 of table) does not fit.

**Cold code back in the bank** (`min/grind/refill.py`, from a whole-recording profile of the build):

| | bytes | main-memory cycles a loop it was costing |
|---|---|---|
| `pq_push` (`min/part.6502`, now assembled in the bank) | 216 | 392 before, 254 now (per-context profile) |
| `process_keys` and 38 blocks with it | 558 | 458 |
| `bob_up_and_down` and 5 with it | 348 | 333 |
| `something_motion_related` 56, `has_object_been_hit_by_rcd_beam` 35, `find_target_occasionally` 32, `get_object_centre` 29, `absorb_object` 23, `compare_wall_collision_angle_with_3962` 21, `handle_cannon` 19, `give_minimum_energy` 18, `get_object_gravity_flags` 9 | 242 | 203 |

Cold is 9,216 bytes (10,580): what is left costs 933 cycles a loop in main memory, the warmest `speed_limit`
(109 bytes, 54 cycles), `npc_fast_absorb` (170, 85).

**Checks** (`build/min/stage/s13/`: `f1`, `f2` the two runs of the final build, `f3` a third; `run.sh`).
- Soundness, all 115,570 loops of the keys: no stop, the processor never in &2F70-&7FFF, 0 stores into `low`'s or
  the cold area's code from the banks, 166 jumps, 116,485 images.
- Slots (elkx `lspan`, the whole run): slot 6 1,130 x412,049; slot 7 832 x293,877 by its unit and 832 x118,172 by
  the keyboard; slot 8 1,194 x412,049; the long slot 6,656 x341,226; after a move 62 lengths.  Raster: every field
  `pal 29/712 exit 158/8`, lock marker h 160 to 352, `lockr` 168 360.  The timed code was not touched (it is the
  same bytes at the same addresses); `tcheck` 0 wrong.
- `kbtest` 73 of 73; `pslot_t` 720 slots, 0 not of their length; `pstep_t` 2,000 steps and `pmake_t` 1,800, 0 wrong.
- Picture (section 12's check, with teleporting objects' images now expected): 16,328 pictures, **44 wrong bytes**
  in 44 of them (12 before), 0 gap bytes, 0 of 816 displayed frames with light outside the window.  They are three
  stray single bytes (&28 at ring address &642D, counted at 7 checks; &14 at &5EA4, 2; &14 at &7039, 35: one pixel of
  a particle each), each counted at every check while its place stays in view (`f3/full.log`).  **Traced** (an earlier build of this section, where one such
  byte was counted 172 times: elkx's store watch on its address): the plotter had read the byte (`EOR screen,Y`),
  the interrupt came, a particle's unit took its pixel off the same byte, and the plotter's `STA` put it back: the
  read-modify-write race of sprites and particles that "no holds" accepts (section 12 supposed it; now seen).
  With every byte of 3,000 loops checked at every loop (`PIC=1`): 2,235 pictures, 0 wrong.
- Determinism: two runs of the final build: traces identical at every loop (128,629,410 bytes), the plotter's logs
  identical.
- The oracle's four images are byte for byte what they were (`min/grind/oracle.md5`).  (Its build was found broken
  as section 12 left it: `min/streams.py` did not know `SP_GEN` and `KB_BUF`; `pf/ipc.6502` is now among its glue
  files.)  `sh min/strict/gate.sh`: 3,000 loops identical, 4.28 fields a loop; the strict build now has its own
  `layout.6502`, `cold.txt`, `part.6502`, `build.sh` in `min/strict/` (this section changed the live ones).
- Frames (`build/min/stage/s13/frames/`; the moments found from the plotter's log by its clipped rectangles: 645
  images cut at the left, 41 at the right, 5,496 at the top, 502 at the bottom).  Seen: the player cut cleanly by the
  window's top edge (`ptop-z.png`, loop 18,317: 14 of 17 rows) and by its bottom edge (`pbottom-z.png`, loop 8,977),
  nothing outside the window; a 13-pixel sprite (&56) cut by the left edge over sixteen fields (`sleft-tile.png`,
  loop 1,486: 5 of 7 columns); the player mirrored up-down, whole (`pright-z.png`, `updown-z.png`) and across.
  Not seen clearly: a cut at the right edge (at the moments looked at the window had moved on by the frame taken;
  the ring check above is what covers it).  Two of sixteen consecutive fields show the player half drawn: the
  plot is in the foreground while the window is displayed, as it has been since section 9.  Video: `build/video/min-frame-5min-rect.mp4` (15,000 fields, 4,113 loops; 3,900 before).

**Particles' service** (whole recording, section 12 -> now): requests 74,295 -> 70,221, dropped 96 -> 143; loops with
no pass of their own 2.7% -> 3.8% (another game; and more loops a second leave each loop fewer units).

**Speed.**  Foreground cycles (2 MHz) a loop by context (`min/grind/prof-cmp.mjs`, `ctxsum.py`):

| | first 3,000 loops: before | after | whole recording: before | after |
|---|---|---|---|---|
| game logic (with `plot_object`'s own code) | 31,719 | 31,500 | 29,096 | 30,802 |
| `plot_sprite`'s set-up (calls a loop) | 3,928 (6.29; with `gfx_blit`'s sums) | 3,918 (6.30; with the thunk) | 3,345 (6.01) | 3,579 (6.30) |
| the line loop (`sp_draw`; now `do_the_plotting`) | 7,089 | 4,708 | 4,625 | 2,909 |
| ... images a loop | 1.36 | 1.43 (teleports drawn) | 1.00 | 1.01 |
| ... **cycles an image** | **5,212** | **3,293** | **4,629** | **2,886** |
| `determine_background` | 2,446 + 401 | 2,431 + 401 | 2,609 + 467 | 2,715 + 464 |
| jumps (`pf_init`) | 1,727 | 1,723 | 1,370 | 1,212 |
| `pq_push` | 377 | 249 | 413 | 254 |
| strip, redraw, scroll, `gfx_sync`, keyboard, `pq_tick` | 1,568 | 1,564 | 1,623 | 1,646 |
| **total** | **49,253** | **46,493** | **43,548** | **43,580** |
| foreground cycles a field | 12,362 | 12,361 | 12,196 | 12,120 |
| **fields a loop** | **3.98** | **3.76** | **3.57** | **3.60** |

- The first 3,000 loops are nearly the same game in both builds and are the fair comparison: 5.6% fewer foreground
  cycles a loop, 3.98 -> 3.76 fields a loop.  Over the whole recording the two builds play different games (the
  state depends on where in a loop the window steps: section 12): this build's game has 5% more objects worked
  out a loop (`plot_sprite` 6.30 calls against 6.01, `determine_background` 12.72 against 11.70) and its logic costs
  1,700 cycles a loop more, which is what the plotter saved; fields a loop over the whole recording moved between
  3.60 and 3.75 across this section's four builds for that reason alone, and say nothing about the plotter.
- Where an image's 2,886 cycles go (whole recording, per image): the set-up from Exile's rectangle to the first
  cell 780; cell rows (2.3 an image) 360; column steps 290; the bytes 1,240 (54 bytes of rectangle an image: 30 of
  them drawn at about 29 cycles, 24 empty at about 14.5); the loop round the two images and the image's finding 220.
- `plot_sprite`'s own set-up is no cheaper (568 cycles a call, 557 before): it is the original's code on zero page;
  every call now crosses the thunk (about 50 cycles), and the views are main memory (1 MHz) where they were the
  bank's.  5.4 of the 6.3 calls a loop draw nothing.

**Sizes.**

| | before | now |
|---|---|---|
| sprite bank: images | 8,877 (28 hot pairs 3,839; sheet 5,038) | 9,200 (38 hot images of 25 pairs 4,276; sheet 4,924) |
| ... sprites' tables | 1,155 (and `sp_hx` made at start-up) | 1,126 |
| ... the plotter | 1,710 (`sp_draw` and all under it, `ct_get`) | 1,965 (Exile's set-up, tests and loop 458; the line loop's set-up 562; columns, cells and the inner loop 625; finding the image 160; `ct_get` 160) |
| ... free | 546, and 2 in the timed code | 0 after the code, 41 in the first page, 52 in the variables' gaps, 2 in the timed code |
| game bank free | 417 | 53 (1,417 after the plotter and the sheet's two tables went; `pq_push` 216 and 1,148 of cold code came in) |
| `cold` (main memory) | &0500-&2E54, 10,580 | &0500-&2900, 9,216 |
| `low` | 254 | 254 |
| playfield bank | untouched | untouched |

**Not done, or uncertain.**
- The line loop is not the original's row by row: it keeps Exile's rectangle and its counts but goes down columns
  (above, and why).  If the row-major form is wanted it costs about 6 cycles a byte more and the ring's wrap inside
  a row.
- The hot loop uses X for the image and Y for the screen in both directions; upright images could share Y (2
  cycles a byte less) for a second copy of the loop.  The set-up (780 cycles an image) recomputes the window's
  constants for each of the two images of a plot; about 100 an image could come out.  Neither was done.
- Stray bytes: the race is there by design (no holds); 44 counted here, 12 in section 12, 172 in one intermediate
  build (one byte, long in view): the count is chance and how long a place stays on the screen.
- A double reversal of the window between an object's plot and its next (section 12) is as it was.
- The whole-recording fields a loop is not lower (3.60 against 3.57): explained above by the games differing, not
  measured apart from that.
- `min/grind/place.py`, `analyse.py`'s model and `mkprofile.py` still describe the gateway build and were not
  brought up to date; `refill.py` is what placed the cold code.
- While this was being done a tool left in the scratch directory by an earlier session (a bisection of the cold
  list) was run by accident; it rewrote `min/cold.txt` and `build/min/prof/cold.groups.json` and rebuilt
  `build/min/e`.  `min/cold.txt` was put back from the snapshot taken at the start (`build/min/stage/pre13/src.tar`)
  before anything was measured; `build/min/prof/cold.groups.json` (an artefact of the old cold-picking work) is as
  that tool left it.
- Real hardware.

## 14. The fixed-length study's items, built (2026-11-22)

The study (`docs/fixed-length-study.md`) offered its items 1 to 4; the user: "do it all please".  Built: the
off-screen reject, the square memo (with the wall data), the views once a view, the key decode in the keyboard's
slot, and the pieces the study thought dead.  Emulated Electron only; nothing committed.  Every figure is measured
unless it says estimate.

**The result.**  Foreground cycles (2 MHz) a loop and fields a loop:

| | before (section 13) | now |
|---|---|---|
| first 3,000 loops | 46,493, 3.76 | **41,991, 3.40** (9.7% fewer cycles) |
| whole recording (115,570 loops) | 43,580, 3.60 | **36,112, 2.98** (a different game: below) |
| the same game played by both (the timing-neutral run, below): bus cycles a loop, whole recording | 33,394 | 29,268 (12.4% fewer) |

The whole recording's 17% is not all the code's: in real time the two builds play different games from the same
keys (section 12), and this build's has 3.7 plots a loop rejected against 2.8 in the first 3,000 loops.  The
third line is the like-for-like figure (it counts bus cycles, not time: a main-memory cycle is one, as a bank's is).

**Each item**, first 3,000 loops in real time, each stage against the one before
(`build/min/stage/s14/prof/*/ctx.json`; the stages' trees and builds are `build/min/stage/s14/v/*`):

| stage | cycles a loop | fields a loop | saved | the study's estimate | the same game, whole recording: bus cycles a loop |
|---|---|---|---|---|---|
| before (section 13) | 46,493 | 3.761 | | | |
| the base: `sprite_height_lookup`'s tail kept (below; three cold groups pushed out to make its room) | 46,608 | 3.771 | -115 | | 33,394 |
| + the dead pieces (item 5) | 45,497 | 3.681 | 1,111 | about 900 | 32,419 (974) |
| + the off-screen reject (item 1) | 43,820 | 3.546 | 1,677 | 2,200 | 30,854 (1,565) |
| + the views once a view (item 3) | 43,255 | 3.498 | 565 | 500-700 | 30,559 (295) |
| + the square memo (item 2) | 42,589 | 3.445 | 666 | 1,000-2,000 with the next | 29,846 (713) |
| + the wall data kept with it (item 2) | 42,432 | 3.432 | 157 | | 29,705 (141) |
| + the keys by column (item 4) | 41,991 | 3.397 | 441 | 350 | 29,268 (437) |

By context, first 3,000 loops, before -> now: game logic 31,500 -> 30,412; `plot_sprite` through its thunk 3,918
(6.30 calls a loop) -> 2,733 (3.51); the line loop 4,708 -> 4,710; `determine_background` 2,431 + 401 -> 1,267 + 314
(11.39 calls a loop -> 5.40: the wall data's hits do not call it); the strip 488 -> 7; `kb_back` 416 -> none; the
scroll's sums 67 -> 13; jumps 1,722 -> 1,721.

### How "nothing the game does has changed" was shown

**It cannot be shown in real time.**  The game's state depends on where in a loop the window steps (section 12),
so any change in how long code takes changes the game: a copy of the section 13 build with twelve `NOP`s in it
(seven before `gfx_view`, five at `p_found`) leaves that build's own trace at loop 1,233.

**The timing-neutral run** (`min/h/mkelkx-tn.sh` -> `build/min/tn/elkx`; `TN="SEED P" ELKX=build/min/tn/elkx node
min/h/elkrun.mjs`; `min/h/tracecmp.mjs` compares two traces).  A private emulator (a patched copy of Clock Signal's
Electron in `build/min/tn/`; `~/elkgame` is only read) in which the foreground takes no time: a bus cycle made with
the processor's I flag clear does not advance the video.  Time passes only in the interrupt (and the game's own
`SEI` stretches: the start, a view jump) and in a *stall*: at a fetch of `gfx_sync` (always), `p_found` or `L1DFA`
(each object's turn and its plot: 30 in 256, by the emulator's own pseudo-random sequence) the processor is held
at that instruction for exactly one field.  So where the fields fall in a loop is a function of the sequence of
those fetches alone: two builds whose logic is the same see the same views at the same points and must leave the
same state at every loop, however long their code takes.  The run is still a real one: every field is locked
(`pal 29/712 exit 158/8`), the window seeks, views change between an object's turn and its plot and between plots
(about three fields a loop).  Validation: the twelve-`NOP` build is identical to its base at all 115,570 loops in
this run; two seeds give two different games (they part at loop 120).

**What the first comparison found: the game depended on where its code was.**  With the neutral run the stages
still parted, all at loop 11,490, each with a different value.  Traced (instruction traces of two builds, diffed):
`get_angle_between_objects` is given "object 16" (X = &10), whose sprite is the byte after the sixteen slots'
(&7E), and reads `sprite_height_lookup + &7E`: past the table's end.  In the original that is
`sprite_offset_a_lookup + 1`; section 13 took the two sheet tables out of this build (only the plotter reads them
by name), so the read fell on whatever came next, and the game's state followed the bank's layout.  **Fixed**:
`sprite_offset_a_lookup` and the first six bytes of `sprite_offset_b_lookup` are assembled again under `MIN` (131
bytes: an index up to &FF reads what the original reads).  This changes the game from loop 11,490 of the
recording, and is why the comparisons below are against a *base* (the section 13 source with this alone), not
against the section 13 build itself.  The earlier port had met the same kind of thing (`port_orig_3962_code`).

**The comparisons** (zero page &00-&DF less the harness's exempt plotter scratch, and the state block, at every
`process_keys`; seed 1; all 115,570 loops; traces in `build/min/stage/s14/t/`):

| build against the base | bytes left out besides the harness's | result |
|---|---|---|
| twelve `NOP`s | none | identical at every loop |
| + item 5 | &93 &94 &B0-&B3 (the removed code's own outputs), &71 &72 (below) | identical at every loop |
| + item 1 | the same | identical at every loop |
| + item 3 | the same | identical at every loop |
| + item 2 (the memo) | and &0F &10 &A4 &A5 | identical at every loop |
| + item 2 (the wall data) | the same | identical at every loop |
| + item 4, the final build | the same; &31 compared in bit 7 only | identical at every loop; and again with seed 2 |

The bytes left out, and why each is dead:
- &B0 &B1 `screen_offset`, &B2 `screen_start_square_x_low_copy`, &B3 `some_screen_address_offset`, &93 &94
  `screen_address_two`: written only by the code item 5 removed, read only by it and by `plot_pixel` (which nothing
  calls in either build: `DEFERRED` = 0);
- &71 &72 `this_object_flipping_flags` and its old: the strip's loop left a square's there; every reader is after
  the store of an object's turn, which writes both;
- &0F &10 `f3_xy`, `f2_xy`, &A4 &A5 `map_address`: written and read only inside `calculate_background`;
- &31 `player_crawling`: the original ORs the whole history byte of Ctrl into it and only ever tests bit 7; a
  history by column has two bits of it.

### 1. The off-screen reject (`plot_object`, `min/exile.6502`)

**What was traced first** (the readers of everything a plot leaves, by name in the game's source; the plotter is
in the sprite bank and can name only its own list):
- the skip flags: read by `plot_object` alone, as "(flags AND 5) is not 0" (the on-screen flag), and kept for its
  short cut; the next turn's store writes them afresh;
- `this_sprite_width`: `find_wall_underneath_y` reads the last plot's;
- the on-screen flag (`object_stack_flags` bit 0): nothing but a plot ever clears it (creation and the start set it),
  so the plot after an off-screen plot has its old image skipped (the skip flags' bits 7 and 5) and `gfx_view`
  does not read the slot's kept view: after an off-screen plot the slot's view is never read;
- `sprite_and`: read only by the original's line loop: dead here;
- the plotter's other zero page (heights, places, flips): written before read in every plot, read by nothing else.

**The reject.**  An object whose old image is not to be worked out (skip flags &A0) and that is not teleporting
leaves exactly: skip flags &0A + 4 (off down the screen) + 1 (off across); `this_sprite_width` the sprite's own
(the plotter clips it only when an edge of the view cuts the image across); the on-screen flag set.  That is known
without the plot when, on each axis, the object's square is either clear of the view whatever the low bytes are
(dx = x - view x in 8..&FE, dy in 6..&FE: the plotter's own eight-bit differences, wrap and all) or inside it clear
of both edges (dx in 1..4, dy in 1..2), and it is clear on one axis at least.  **Narrowed there**: a square
nearer an edge (dx in &FF, 0, 5, 6, 7; dy in &FF, 0, 3, 4, 5) has the full plot, because whether an edge cuts the
image, and so the exact flags and width, is the plot's own sum.  Skip flags &F0 (neither image wanted) need no view:
the plotter only rotates them to &0F.  The slot is left with no old view (`s_vf` = 1) and its short cut off.
**No view box is published**: the view the sprite bank already gives is enough; the sprite bank did not change
for this.
- 2.8 plots a loop are rejected in the first 3,000 loops (calls of the plotter 6.30 -> 3.51), 3.7 over the whole
  recording (6.30 -> 2.60).
- 1,677 cycles a loop against the study's 2,200: 600 a rejected plot, not 750.  What a rejected plot no longer
  spends: 425 in the plotter and its thunk (an off-screen plot takes the plotter's short ways: less than the 620 of
  an average call) and 240 in `gfx_view` and `gfx_keep`; what it spends instead: the reject, about 120 cycles
  (estimate, by count), and the test costs a plot that is not rejected 10 (its old image was on the screen: one
  compare) to about 70.  120 bytes.

### 3. The views once a view (`gfx_view`, `gfx_keep`, `min/gfx.6502`)

The new view's eight bytes and four zeros are written when `SP_GEN` is not the count they were made at
(`gv_fresh`: 0.62 times a loop, against 3.5 plots); the old image's twelve, when they are the same view whole, once
until something else is written there; `P_SX`, `P_SY` are cleared only after they have been written; `gfx_keep`
stores nothing when the slot already holds the view (63% of the time).  The view is also kept in the bank for
`gfx_keep` and the reject (2 MHz reads).  565 cycles a loop (estimate 500-700).  74 bytes.

### 2. The square memo (`determine_background`, `get_wall_start_*`; tables `min/memo.6502`)

**Purity, by call site.**  `calculate_background` (to `dbg_post`) reads `square_x`, `square_y`,
`background_lookup` and `map_data`, and nothing writes either table (every store in the source was looked at: the
only indirect access through `map_address` is its own read).  Everything else is in `dbg_post`: a result below
&10 searches the hash table (which it writes while it searches) and may run a handler that creates objects, by
`background_processing_flag`.  So the memo keeps only `calculate_background`'s result, and **every call site uses
it** (the walls; `process_events`' random square; `redraw_screen`'s strip, flags &40 and &80; the explosion's
squares): `dbg_post` runs every time, for every square.  **Nothing has to be invalidated**: doors, switches and
the rest are background objects, and their state is read in `dbg_post`, not in the part that is kept.
- A hit must leave what `calculate_background` leaves that is read afterwards: `square_is_mapped_data`
  (`process_events` reads it for the stars) and `zp_various_9d` (kept, to be exact: no reader was found);
  `new_object_data_pointer` 0.  X and Y at `dbg_post` are not the same as before: no caller reads them (each was
  looked at).
- **The wall data** (`get_wall_start_*`): for a plain square (the result's low six bits &10 or more) the three
  bytes it derives are a function of the result by tables nothing writes; they are kept with the square, with the
  carry it leaves, and a hit skips `determine_background` altogether, leaving its by-products.  A background
  object's square always goes the long way.
- 128 places, by (y * 16 EOR x) AND 127, the square's own x and y the tag: 77% of `determine_background`'s calls
  hit, and 75% of the walls' (6.0 a loop).
- **Where**: the code in the bank (74 + 133 bytes); the tables in main memory after the cold area (&2A00-&2E7F:
  nine of 128 bytes, in the loaded image: they start with no square in them and need no code to clear them).  The
  arithmetic: a hit reads 3 to 12 table bytes, each about a cycle and a half dearer at 1 MHz: 5 to 18 cycles of a
  hit that saves 60 to 90; the bank had 53 bytes.
- 666 + 157 cycles a loop against 1,000-2,000: a hit is about 75 cycles, not 60, and the wall data's saves about 60
  a hit, not 100-150 (it has `determine_background`'s by-products to leave and its own probe; a miss pays the
  probe twice).  The wall data is the weakest thing built here: 133 bytes for 157 cycles.

### 4. The keys by column (`process_keys`; `lw_kbd`, `min/low.6502`; `min/h/keys.mjs`)

- **The slot** (7, when asked): `lw_kbd` copies each column it last read to `KB_PREV` (&2F20) and reads the
  matrix into `KB_BUF`: 224 cycles more, of the 484 the keyboard's way had spare (`KP_S7K` 484 -> 260); the slot is
  832 cycles on both ways.  It is main-memory code (the keyboard paged hides every bank): `low` is 84 bytes longer
  (&0400-&0551; the cold area starts at &0560).  The sprite bank's image differs in the pad alone.
- **The game**: no scan, no decode, no `keys_pressed`.  `process_keys` tests each key's bit in its column (down)
  and in `KB_PREV`'s (held), in the original's order, 37 to 0, with the original's `pk_down`.  First it sorts the
  loop from the columns' ORs: no key (straight out), only keys that share the movement keys' bits (eight tests), or
  all 37.  It asks for the next read at its end.  If the request is still there at the next `process_keys` (no slot
  7 since: a loop shorter than a field) it takes it back with `LSR KB_REQ` (one instruction: the slot cannot answer
  afterwards) and makes the copy itself.  The other readers (Shift for `f9_pressed` and `change_to_weapon`, Ctrl for
  crawling, the booster) test their column's bit.  **The fire key keeps a history byte of its own** (`kb_fire`),
  shifted at the end of `process_keys` as the original's scan shifted it: the game's auto-fire shifts it too
  (`LSR`), and its timing is the original's.
- **When a key is seen**: a loop sooner.  Before, a key held from one `process_keys` was acted on at the second
  after it (42 of 54 tests) or the third (12): the read was asked for at the loop's top and usually came after
  that loop's scan.  Now it is acted on at the next (82 of 85 key tests) or the one after (3: the fire key).
- **Checks**: `kbtest` (rewritten for this build: what the game takes as down is which keys' functions
  `process_keys` calls; each key must be newly pressed in the first loop it is down in and held after; the
  functions themselves are not run) 73 of 73; `pslot_t` has the keyboard's way (60 slots with any columns and any
  keys held: 832 cycles, `KB_PREV` the columns as they were, `KB_BUF` the matrix, the request cleared: 0 wrong); the
  whole recording's slots and raster below.  The recorded run gives the keys as the columns the slot would leave
  (`KB_BUF` from each key's "down", `KB_PREV` from "down at the loop before", the fire key's byte), and clears the
  columns at `pk_exit`, where the build before scanned a matrix with no key held: with that the recorded run is
  state-identical before and after (table above).
- **Found on the way: pause never ended.**  The wait in `pause` scanned the columns again and again but never
  asked the slot for a new read: COPY paused the game for good.  Now it asks and waits for the read
  (`p_kb_read`): COPY pauses, COPY again resumes (`build/min/stage/s14/pausetest.mjs`: the build before: 0 loops
  after the second press; this one: 82 in 200 fields).
- 441 cycles a loop (estimate 350): `kb_back`'s 416 and what the three-way sort saves, less the dearer tests (a
  key is down in 52% of the first 3,000 loops).

### 5. What was dead, and went (all under `IF MIN`)

| piece | why dead | cycles a loop |
|---|---|---|
| `plot_background_strip_from_cache`'s loop, and with it `setup_background_sprite_values` (208 bytes), `change_display_mode`, `plot_background_square`'s body | the entering squares' handlers are run by `redraw_screen`'s `determine_background`; the loop only set up a plot that draws nothing here | 482 |
| `refocus_on_player`: the eight-step division for the view's screen address (`screen_offset`, `some_screen_address_offset`), the old image's offsets (`plot_sprite_screen_location_offsets`, `_address_offsets`, `screen_offset_x_old`), the waterline's raster position (`water_level_interrupt`, `_on_screen`) with its `SEI` | read only by the original's plotter, the CRTC code and the BBC's interrupt | 536 with the last row's (game logic 31,624 -> 31,088) |
| `set_screen_start_address`'s sums; `redraw_screen`'s leaving-edge address and size | their stores to the CRTC and the screen were already out | 53 + 22 |
| `plot_object`'s two stores to `sprite_and` | read only by the original's line loop | in the 536; about 60 of it (estimate: ten cycles a full plot) |

Kept in `refocus_on_player`: the scroll's velocities, the view's corner for `is_object_offscreen`, the water level
for the view's column, and Y for `redraw_screen` (its strip's length depends on it when nothing scrolls: the
original's quirk).  **Not dead after all**: nothing the study listed.  The foreground now has **no `SEI`** but the
start's and a jump's.  622 bytes came back to the bank.

### 6. The rest of the study's section 7

Not built: `gfx_sync`'s target worked out only when the screen position changes is about 140 cycles a loop
(estimate), under the 200 asked for; the walls beside a background object repeat because the square's handler runs
each time, and are not cacheable.

### Checks on the final build

- **The whole recording** (two runs, `build/min/stage/s14/f1`, `f2`): 115,570 loops, no stop, the processor never
  in &2F70-&7FFF, 0 stores into `low`'s code from the banks, 164 jumps, 105,103 images; **2.98 fields a loop**.
  The two runs' traces are identical at every loop (128,629,410 bytes).
- **Picture**: 16,803 pictures, **0 wrong bytes** (44 before), 0 gap bytes, 0 of 840 displayed frames with light
  outside the window.  The 44 were three stray bytes of the sprite-and-particle race (section 13), each counted
  while it stayed in view; the race is still there (no holds) and this game did not meet it at a check: chance,
  not a fix.
- **Raster**: every field `pal 29/712 exit 158/8`, lock marker h 160 to 352, `lockr` 168 360.  **Slots**: slot 6
  1,130 x340,908; slot 7 832 x225,482 by its unit and 832 x115,426 by the keyboard; slot 8 1,194 x340,908; the long
  slot 6,656 x276,862; after a move 62 lengths, each 250 + 12 X.  `sp/tcheck.py` 0 wrong.
- `kbtest` 73 of 73; `pslot_t` 780 slots (720 and the keyboard's 60), 0 wrong; `pstep_t` 2,000 steps, `pmake_t`
  1,800, 0 wrong.  Particles' service (whole recording): 75,169 requests, 294 dropped; 4.9% of loops with no pass
  of their own (3.8%: more loops a second).
- The oracle's four images are byte for byte what they were; `sh min/strict/gate.sh`: 3,000 loops identical, 4.28
  fields a loop.
- `sp/SP.bin` is the new image (the one before: `sp/SP-pre-study.bin`); video `build/video/min-frame-5min-study.mp4`
  (15,000 fields, 4,568 loops; 4,113 before).

### Files and tools

- Source: `min/exile.6502` (all under `IF MIN`), `min/gfx.6502`, `min/low.6502`, `min/layout.6502`, `min/memo.6502`
  (new: the memo's tables), `pf/ipc.6502` (`KB_PREV`; the playfield bank is not rebuilt), `sp/costs.6502` (`KP_S7K`).
- `min/h/mkelkx-tn.sh` (the timing-neutral emulator), `TN=` in `min/h/elkrun.mjs`, `min/h/tracecmp.mjs` (two traces
  compared; `EXTRA`, `BITS` for the bytes left out); `min/h/keys.mjs` (the recorded keys given to either kind of
  build; every harness that injects keys uses it); `min/h/mkelkx.sh` has `pokeat` (bytes written at a fetch);
  `min/h/kbtest.mjs` and `min/h/pslot_t.mjs` as above.
- `build/min/stage/s14/`: `pre/` (the sources and images as they were: `src.tar`, `e/`), `v/*` (each stage's own
  tree and build: `b0` the base, `nops`, `i5a`, `i1`, `i3`, `i2a`, `i2b`, `fin`), `t/` (the neutral runs' traces
  and logs), `prof/` (the profiles), `f1`, `f2` (the final build's whole recording), `f3` (its counts), and the
  scripts that made them (`mk.sh`, `tn.sh`, `p3k.sh`, `run.sh`, `orc.sh`, `pausetest.mjs`).

### Sizes

| | before | now |
|---|---|---|
| game bank free | 53 | 46 (622 back from the dead pieces; the reject 120, the views 74, the memo 207, the table's tail 131, the keys 97 more than `kb_back` and the old `process_keys` were) |
| `low` | 254 bytes, &0400-&04FD | 338, &0400-&0551 (`lw_kbd`'s copy) |
| `cold` (main memory) | &0500-&2900, 9,216 bytes | &0560-&2972, 9,234 bytes; the memo's tables &2A00-&2E7F (1,152); `KB_PREV` &2F20-&2F2D |
| sprite bank | 0 free after the code, 2 in the timed code | 0, and 3 (one pad is shorter) |
| playfield bank | untouched | untouched |

### Not done, or uncertain

- **The comparisons are of the timing-neutral run**, not of real time, where no two builds play the same game;
  in it the fields fall only at the three marked places (never inside a plot or a handler), and the play is that
  run's own (2.95 fields a loop by its sequence).  What it proves is that the logic is the same; that the real-time
  build is sound is the whole-recording run's and the picture check's to say.
- The base is not the section 13 build: it has the `sprite_height_lookup` fix, which changes that build's game
  from loop 11,490.  Other reads past a table's end that depend on the layout may exist where this recording's
  game does not go; the twelve-`NOP` comparison says there is none on its path.
- The reject's exactness rests on the range argument above and on the comparison; a self-checking build (both
  ways worked out at every plot and compared) was not made.
- The wall data's 157 cycles for 133 bytes is poor value; it is in because it was asked for and is exact.
- The busy stretch (loops 101,000-104,000 of the study) was not measured again: the build plays another game.
- `kbtest` does not run the key functions; pause was tried once by hand-written test, the other keys' functions
  in real time not at all (the recorded run exercises them with injected keys).
- `min/grind/analyse.py`, `place.py`, `mkprofile.py` were not brought up to date (as section 13 left them).
- Real hardware: everything is the emulator's; `KP_S7K` assumes its model of the 1 MHz clock.

## 15. Four lines a field when only vertical; the pan window (2026-11-22)

The user: "let's update the game to support double-rate vertical scrolling if there's no horizontal scrolling to do
(so run both interrupt mode and "diagonal"-style notch workloads); and check that your maximum pan window is correct
for the screen size - I keep seeing the player off the screen even when things are stationary".  Built, run over the
whole recording, nothing committed.  Emulated Electron only.  Every figure is measured unless it says estimate.
Run directories: the session's scratch (`base/`, `new/`, `fin/`, `cam/`, `soak/`), summarised here.

### Job 1: two vertical steps in a field

**What was built** (pf/pf.6502's tail; docs/playfield.md, "Two vertical steps in a field", has the detail).  The
diagonal's machinery as it is: the tail's own call of `vj_do` after the window, recorded in `pf_tv` and `pf_done`,
the wanted rectangle moved by `pt_bnd`.  The tail now makes a vertical step itself when one is wanted (and the grid
has its squares) and either a column step is wanted too (the diagonal, as before) or more than this one vertical
step is wanted; it then works out the moves again from the window's new place, and the next slot makes the column
step, or the second vertical step (the slot's own, "interrupt mode"), or nothing.  So with no column to move the
window goes four lines a field, two in the tail after this window and two in the next slot before the next.  The
last step of an approach (two lines left) stays the slot's, which costs the game nothing.  pf_frame's result has a
new bit 4: the vertical move made twice.

**Where the cycles come from: the game's time.**  The tail's vertical step is about 6,400 cycles with stretching (84
fewer a blank cell), as a diagonal's is; a second vertical step does not fit the fixed slot (a vertical step is
about 6,015 cycles of the 6,760 there).  Nothing at interrupt time changed: the slot, its paths, its hand-over to
the sprite bank and the three slots above the window are the same bytes at the same addresses (the image differs
only from the tail, &B09D, on, and in four untimed operands below it), so their lengths and the raster lock are
unchanged by construction; measured again all the same.  The column step's share of a field (its slot work, and
the tail's 400-cycle copy of the hidden rows) is not spent when there is no column step, so the tail's worst case
in such a field is below a diagonal's (the bare 6502's count: 10,039 cycles at most in `pf/sim.py 20000 7`).

**Where the bytes came from** (the playfield bank had 1 free; the new choice is 21 bytes longer): `pf_fill`'s
square worked out by one indexed add (`square_x`, `square_y` adjacent; the strip's kind renumbered) 15; the tail's
dead `CMP #12` test (the request is the tail's own sums: both bits of an axis are never set) 4, and two dead
`CMP #3` tests that went with the old choice; a reload of `pf_y` in `pf_init` 3.  Free now: 2 at the top, 21 in
pieces of 1 to 7.  Nothing went to the sprite bank: the playfield bank is still self-contained.

**The sprite bank** learns of a four-line move from sp_field's X (the next slot's move) and Y (the tail's step), as it
learnt of a diagonal: `m_dy[X] + m_dy[Y]` = 4 or -4.  `sf_step` (its window copy, `w_pa`, the clip) and `sf_pub` (the
view at &2F7A for the plotter; the half row changes by one at most in eight lines) are arithmetic on any small move
and needed nothing.  `kp_forget` (the particles' kept pixels in the cells a step takes) said "there is never more
[than two lines] in a field" and was rewritten (sp/partf.6502): as one byte, a cell's key 8 x half row + class is
(line >> 1) & 255, and consecutive steps' keys are consecutive, so a four-line step forgets keys K and K + 1.  It is
14 bytes shorter; checked on py65 against the old routine called twice for each four-line step (3,000 random
cases of 1 to 32 particles about the window: 0 differences).  The hot set is unchanged (38 images; `mksp` 0 spare as
before); `tcheck` 0 wrong.  `pf_target`, the thunks, the game's `lw_tail` (it ORs `PF_DONE`, which still has the
move's bit) needed nothing.

**Checks of the playfield bank** (the new `pf/PF.bin`, md5 b06ea9c6e0828313b9f4c47e94d68413; before:
`pf/PF-2lines.bin`): `pf/sim.py` (its targets now 1, 2, 3 or 32 steps ahead; NEAR=1 for the old one step), 20,000
fields each of the walk, NEAR=1, vertical only (KMASK=12) and the map's corner: 0 wrong; slot 6,760 cycles still,
6,506 a column step, 6,274-6,279 a vertical step, as before; 4,065 (walk) and 4,822 (vertical only) fields with two
vertical steps.  `pf/memcheck.py 3000` (now driven by targets: it had been writing `pf_req`, which the tail works
out itself, so its walk never moved): only the stack, and the ULA at start-up.  `harness/pftb.mjs`, twelve runs of
20,000 fields (walk, the eight held moves and none, the corner, FPGA): 0 ring errors, 0 wrong pictures of 3,999 in
every run, every field `pal 29/712 exit 158/8`, lock marker h 200-344 (as before); held down or up 19,997 fields of
20,000 with two steps.  The demo's foreground count held down 219.4 a field (596 before), up 212.1 (599): the cost.

**The game** (`sh min/build.sh` with the new PF.bin and SP.bin; the camera of before, so that the window's lag can be
compared on the same play):

| whole recording, 115,570 loops | before | Job 1 |
|---|---|---|
| window at its target at process_keys | 72.7% | 73.7% |
| behind, lines: mean / most | 5.79 / 400 | 0.69 / 74 |
| behind, columns: mean / most | 0.26 / 16 | 0.29 / 17 |
| loops more than 32 lines behind | 4,548 | 71 |
| fields a loop | 2.98 | 3.03 |
| first 3,000 loops (the same game in both): fields a loop; lines behind at most | 3.40; 44 | 3.45; 16 |

Gate results of the Job 1 build: no stop, the processor never in &2F70-&7FFF, 0 stores into `low`'s or the cold
area's code; every locked field `pal 29/712 exit 158/8` (the unlocked ones are the 164 jumps' restarts, as before),
`lockr` 168-360 as before; slots 1,130 / 832 (both ways) / 1,194 / 6,656 cycles, each one length; two runs' traces
identical (128,629,410 bytes).  Picture: 17,026 checked, **15 wrong bytes**: one byte, &14 at &7CFB, counted at 15
consecutive checks while its place stayed in view (loops 64,160-64,230).  Traced with elkx's store watch (the run
is deterministic): the only stores to it are the plotter's (`q_st`) and the particles' make and step (`km_w`,
`st_w1`, `st_w2`), with the window still; no playfield store and no step: the sprite-and-particle race of section 13
("no holds"), which this game happened to meet; not the four-line steps.

### Job 2: the pan window

**What caused the player to be off the screen: the pan.**  A per-loop record of the player against the window as it
is and as targeted (`PVIS=file node min/h/elkrun.mjs`; `min/h/pvis.py` sums it), on the build before:

- the player's sprite (5 to 13 pixels by 9 to 22 lines) was wholly on the window in **36.1%** of the recording's
  loops, partly in 14.7%, not at all in **49.2%**; with the player still (velocity 0, 0) it was wholly on it in 357
  of 929 loops;
- of the loops it was not wholly on, the target view itself had it off in 71,703 because of the pan, 54 because of
  the camera's lead with no pan, 27 with neither (fast motion), and the window lagging its target in 2,046;
- the recording's cursor keys leave the vertical pan at +4 for most of the game from loop ~24,000 (and +2, -2 before):
  the standard game's limits ($FC-$04 squares up and down, $FE-$02 across) are half its own 8-square-high view; here
  the view is 4 squares high, so +4 moves it a whole view: the player is entirely above it, and stays so standing
  still.  +2 puts the player's middle on the top edge.  **[Correction, section 16: the standard game's view is 8
  squares across and 4 high, the same height as this one, so +4 takes the player wholly out of view on the Model B
  too: the original's own behaviour, not a port's artefact.  The half-square pan built below was reverted.]**
- The centring is not the cause: with no pan and no lead the target view's margins round the player were (5%, median)
  36, 55 lines above, 24, 56 below, 37, 46 pixels left, 40, 59 right.  (The camera's dead band is one square either
  side of its rest, by the original's hysteresis, so the rest is anywhere in a 64-line band; and its vertical lead
  is a square down for any upward speed: in a 4-square view these cut the player only in fast motion.)

**What was built** (min/exile.6502, all under `IF MIN`; the oracle's four images are byte for byte as they were).
The pan is now counted in **half squares** (8 pixels across, 16 lines down): `ship_not_moving` adds 128 x the pan
to the player's centre (its low byte, then its square: `gf_pan`, a byte in min/gfx.6502) where the original adds the
pan to the square.  A whole square is too coarse vertically: one square up or down (32 lines) already cuts the
player at rest.  **The limits: across -2 to +2 half squares (one square either way; it was two squares), up and
down -1 to +1 half square (16 lines; it was four squares).**  19 bytes of the game bank (27 free now).

**Checked by forcing each offset** (`FORCEPAN=x,y`: the pan held every loop, the cursor keys withheld; 6,000 loops of
the recording each, x -2..2 and y -2..2 half squares; "at rest": the player still, no lead, the window at its target):

| pan (half squares) | at rest: the player whole | least margin at rest: top, bottom (lines); left, right (pixels) |
|---|---|---|
| y = -1, 0, +1, every x in -2..2 (the limits) | 100% in all 15 | top 8, bottom 8; left 15, right 29 (the least over all 15) |
| y = +2 (the old one square up) | 96.4% (x = -2), 98.6% (x = 0), 100% for the others | top -8 (x = -2), -2 (x = 0): cut |
| y = -2 (the old one square down) | 92.2% (x = +2), 98.2% (x = 0), 100% for the others | bottom -8 (x = 0, +2), 0 (x = -2, -1): cut or touching |

(The at-rest samples are 23-70 loops a pan: the player is seldom still with no lead.)  By the camera's
arithmetic: at rest the player's middle is within the 64-line band 32-96 and the 32-pixel band 32-64, so with a pan
of 16 lines and 16 pixels at most a 22-line, 13-pixel sprite keeps at least 5 lines and 9 pixels (estimate by
count; measured at least 8 and 15).

**The game with both jobs** (the final build: `build/min/e`; logs `fin/f1`, `fin/f2`, `fin/f3`):

| whole recording | before | Job 1 only | final |
|---|---|---|---|
| player wholly on the window | 36.1% | 36.3% | **98.7%** |
| ... not at all | 49.2% | 47.7% | 0.46% |
| player still: wholly on it | 357 of 929 | 354 of 919 | **914 of 914** |
| window at target; lines behind mean / most | 72.7%; 5.79 / 400 | 73.7%; 0.69 / 74 | 71.6%; 0.65 / 72 |
| images plotted or unplotted | 105,103 | 107,067 | 215,242 |
| fields a loop | 2.98 | 3.03 | 3.49 |
| first 3,000 loops: fields a loop | 3.40 | 3.45 | 3.43 |

The 1.3% of loops with the player not wholly on the window in the final build: 1,097 with the target view cutting it
(fast motion, the lead and pan together: e.g. falling at speed 63 with the pan at -1 half square down), 357 with the
window behind its target.

**Fields a loop over the whole recording rose 2.98 -> 3.49, and it is not the scrolling**: the old camera had the
player off the screen in half the loops, and a view without the player in it has fewer objects to draw (the final
build plots and unplots 215,242 images against 105,103); every build here plays another game from the same keys
(section 12).  The fair comparison of Job 1's cost is the first 3,000 loops, where base and Job 1 play the same game:
3.40 -> 3.45 (1.5% more fields a loop); the final build's 3.43 there is another game from loop 2,083.

**Gates of the final build**: the whole recording twice: no stop, the processor never in &2F70-&7FFF, 0 stores into
`low`'s or the cold area's code; every locked field `pal 29/712 exit 158/8`, `lockr` 168-360; slots 1,130 / 832 /
1,194 / 6,656, each one length; the two runs' traces (128,629,410 bytes) and player records identical.  `kbtest` 73 of
73; `pslot_t` 780 slots, 0 not of their length; `pstep_t` 2,000 and `pmake_t` 1,800, 0 wrong.  `sh min/strict/gate.sh`
(it takes `pf/PF.bin`): 3,000 loops identical to the oracle, 4.29 fields a loop (4.28).  `ORACLE=1 sh min/build.sh`:
the four images' md5s are `min/grind/oracle.md5`'s.  Picture: 16,528 checked, **110 wrong bytes** in 110 pictures, 0 gap bytes,
0 of 826 displayed frames with light outside the window.  They are **5 places**, one byte each (&14, &28 or &2A: a
particle's pixel), each counted at every check while it stayed in view: &6454 53 times, &685A 29, &5BCA 19, &3C65 5,
&42A9 4.  The commonest traced (store watch, loops 28,050-28,161): a particle's step drew &2A, the plotter drew the
player's byte over it (&15), then in one field the plotter read &15, the interrupt's particle step took its pixel
off (&3F), and the plotter's store wrote &15 EOR &3F = &2A: the pixel back, which the particle no longer keeps.
Section 13's race exactly (it counted 44; section 14's game met none).  It is likelier now because far more is
drawn (twice the images, 107,119 particle requests against 75,169).  No store of the playfield's was involved.

### Installed, and files

- `pf/PF.bin` (and `pf/pf.ssd`, the demo disc) the new image; `pf/PF-2lines.bin` the one before.  `sp/SP.bin` the new
  sprite bank (kp_forget); `sp/SP-2lines.bin` the one before.  elkgame is not changed (`docs/elkgame-pf.diff` as it was).
- Source: `pf/pf.6502` (the tail, `pf_fill`, `pf_init`, comments), `pf/demo.6502` (bit 4; aims eight lines ahead),
  `sp/partf.6502` (`kp_forget`), `min/exile.6502` (`ship_not_moving`, the limits), `min/gfx.6502` (`gf_pan`).
- Tools: `pf/sim.py` (targets further ahead, NEAR, the count of double fields), `pf/memcheck.py` (driven by targets),
  `harness/pftb.mjs` (counts double fields), `min/h/elkrun.mjs` (`PVIS`, `FORCEPAN`), `min/h/pvis.py` (new).

### For the agents who regenerate the stimulus

- The pan keys (cursor keys) now move the view by **half a square** a press (8 pixels across, 16 lines down), and
  stop at **-2..+2 across and -1..+1 up and down** (half squares).  `scroll_offset_x`, `scroll_offset_y` hold half
  squares in this build.  A stimulus that pressed them to look around will see far less movement; the old runs' long
  stretches at +4 are now +1.
- The camera puts the player in view, so far more is drawn: loops are slower (3.49 fields a loop on the recording),
  and every timing-dependent thing (where the window steps in a loop) differs: the old keys play another game.
- The window seeks its target four lines a field vertically when it has no column to move; it lags much less (at
  most 72-74 lines on the recording, 400 before).  pf_frame's result bit 4 is new (nothing in the game reads it).

### Not done, or uncertain

- The camera's dead band (a square either side, the original's hysteresis) and its vertical lead (a square down for
  any upward speed, none for downward) were left as the original's: in a 4-square view they still cut the player in
  fast motion (1,097 loops of the recording).  Halving them for this view would be the next step; not asked for.
- The 4-line step costs the game a third of its time in the fields where it runs (the demo's count); that is the
  user's choice of mechanism.  A distance threshold larger than "more than one step" (doubling only when well behind)
  would trade lag for speed; not tried.
- The stray bytes are the known race: traced at Job 1's one place and at the commonest of the final build's five;
  the other four were grouped by place and value, not each traced.
- `sptb` (the sprite bank's own testbed) drives the old `sp_draw` interface and was not run; the game's picture check
  compares the sprite bank's window with the playfield's at every check (none differed).
- Real hardware.

## 16. The hot-image kernel, the rewind, the scroll threshold and the pan (2026-11-23)

Items 10, 11 and 12 of `docs/optimisation-worklist.md`, and the user's pan request ("don't totally nerf the ability
to pan the camera; just make sure we can't pan the player any further offscreen than in the Model B version ...
panning is important to gameplay because it can be used to suppress triggering certain enemies"), in one build.
An agent began it and stalled; this section is the finished job.  Its kernel and rewind were kept, after checking
(they build, pass their tests, and were rerun here); its pan was kept; its threshold of 8 was confirmed by
measurement; one thing it did not see (a stray picture at loop 64,718) was traced.  Emulated Electron only;
nothing committed.  Every figure is measured unless it says estimate.  Runs: `build/min/stage/s17/` (TV study
`r*`, `k*`; pan `pan/`; profiles `prof/`; the old plotter on this game `ab/`; the stray picture `ev/`; playfield
checks `pf/`), and the earlier agent's `build/min/stage/s16/` (`f1`, `f2`: the final build's two traced runs).

### Item 12: the kernel for hot images (`sp/plot.6502`, `qk_*`)

**What it is.**  A cell of a byte column is eight screen bytes in a row, and a stored column of a hot image is its
rows in a row, so one cell is eight 13-byte blocks, one a line:

    LDA img+k,X : BEQ next : EOR scr+k,Y : BMI next : STA scr+k,Y

Y is the cell's low byte (cells are 8-aligned: no page is crossed inside one) and the cell row's page is patched
into the sixteen screen operands once a cell row (`qk_pshi`); X is the low byte of the image's address for the
cell's line 0, its page patched only when it changes (`qk_pihi`).  A cell row is entered at the block of its
first line (a patched JMP) and falls out of block 7 into the column step (Y + 8, X + the image's rows, one compare
with the row's last Y: no counter); the last cell row, if it ends before line 7, is left by a BCC patched over the
first two bytes of the block after its last line and put back after (`qk_mk`).  The ring's end and page carries
are rare paths outside the loop.  Up-down mirroring re-patches the seven image operands' low bytes (img - k)
instead of keeping a second copy of the 104-byte blocks (`qk_mode` is 46 bytes; the way changes 0.11 times a loop).  This is "better" than the
proposal's per-cell screen address in one respect: the column step costs no patching at all.

The **zero-byte skip stays**: 46% of the hot bytes worked are zero (first 3,000 loops: 94.8 a loop, 51.0 not zero),
and a zero byte costs 7 cycles with the BEQ against 15 without it.  The background test (bit 7, after the EOR)
stays, as in the original.  Sheet (cold) images keep the general column loop.

**Bytes.**  The line loop is 863 bytes (380 before), plus `qk_ent` (9) and `sp_rw` (8) in the bank's spare bytes and
nine variables in `kp_c`'s gaps.  The room came from the hot set, now chosen by bytes (`sp/mksp.py`, `HOTBYTES`
4,080: the best images by plotted bytes a stored byte, with their pair tables, that fit): 4,276 -> 3,825 bytes.
Dropped: sprite &17 palette &34 (56,779 bytes plotted on the recording), &00/&35 both ways round (28,896 and
22,014); added because they fit what was left: &21/&6F (3,140), &0B/&2D across (640), &0A/&2D (346).  **Coverage
of the recording's plotted rectangle bytes: 94.3% -> 92.8%.**  The bank: 12 + 3 bytes free, 0 spare in the data.

**Checks.**  `sp/ktest.py` (new; py65): random spans on one machine, the kernel's patches carried from span to span,
against a model and against the old build's loop, every screen byte compared after every span: 6,000 spans (SEED
7; and 2,000 more) of hot and sheet images, upright and up-down, first and last cells cut anywhere, one-line spans,
one cell row, 1-9 columns, the ring's end among the columns, page crossings in a cell row and in the image,
background bytes on the screen: 0 differences, byte-identical to the old loop.  (Random, not an enumeration of the
clip cases; the counts of each kind are printed, all in the hundreds or more.)

**Speed.**  Measured on one game: this tree against the same tree with the old plotter and the old `low` (no rewind),
same pan and threshold (`ab/`), first 3,000 loops, `prof-cmp.mjs` and `perbyte.py`:

| | old loop | kernel |
|---|---|---|
| cycles a byte, hot (in the blocks / the old inner loop) | 22.1 | **14.7** |
| line loop, cycles a loop (an image) | 3,505 (2,461) | 3,235 (2,271): -7.7% |
| the plot's set-up, an image | 757 | 758 |
| contexts `sprite>blit` + `blit>blit`, cycles a loop | 4,711 | 4,435 |
| fields, first 3,000 loops | 10,212 (3.404 a loop) | 10,162 (3.387): -0.5% |

**Far short of the estimated halving.**  The blocks are as tight as planned, but the hot path outside them is
about 1,500 cycles a loop: the span's set-up about 195, the cell rows about 845 (the sixteen page stores 286, the row
start and step 351, image page patches 104, the exit patch 103: about 245 a cell row, 3.44 rows a loop), the column
steps about 415 (25 a column).  The old loop's overheads were smaller, so the net saving is 270 cycles a loop, about
0.65% of the foreground's 41,700.  Trimming the row work (constant-time exit, a direct branch back from the column
step, zero-page variables) might save another 150-250 (estimate); not done.

### Item 11: the rewind (`min/low.6502`, `lw_iq`)

After `JSR PF_FRAME` returns (nothing there is timed), if the foreground's bank (`cur_bank`) is the sprite bank and
the stacked return address (at &0104,X under the stub's X and Y and the interrupt's P) is a hot block's BMI or STA
(8 or 10 bytes into a 13-byte block of `qk_0`: one page, found by subtraction and a mod-13 loop) it is put back to
the block's LDA; if it is the sheet loop's BMI (`q_eor` + 3) or STA (`q_st`) it is put to `q_cd`.  The addresses come
from the sprite bank's `sp_rw` (&80F8) through `min/mkbanks.py` (`SP_QK`, `SP_QE`, `SP_QS`, `SP_QC`; it asserts the
opcodes there).  What the restart relies on: X and Y (the stub restores them; nothing in a block or the sheet loop
changes them between the byte's LDA and its store), the patched operands (only the foreground patches them; the
interrupt never enters the plotter), C (the kernel needs C clear; the interrupt's P is restored by RTI) and, for the
sheet loop, `q_hf` and `q_ct` (per column, unchanged) and `q_cv` (rewritten by the restarted byte itself).  Cost:
83 bytes of `low` (338 -> 421 bytes; the cold area starts at &05B0, 80 bytes later); about 10 cycles an interrupt,
about 40-60 when the foreground is in the sprite bank (estimate by count).

**Checks.**  `sp/lwtest.py` (new; py65): `lw_iq` run to its RTI for every return address from 16 before the kernel
to 16 after it and round the sheet loop's window, with the foreground in the sprite bank and not: the 18 window
addresses sent back, every other left alone, A, X, Y, P and S as they were: 334 cases, 0 wrong.  `RW=1 sp/ktest.py`:
3,000 spans run a step at a time; at random in-window steps the screen byte being worked is changed (as an interrupt
might) and the PC put back as `lw_iq` would: 60,540 forced rewinds, every screen byte the model's worked from the
changed byte.

**Effect** (whole recording, a picture every 5 loops).  Without the rewind (the old plotter and `low`, `ab/`), this
game showed the race once: 1 wrong byte, &14 at &65C0 (a particle's pixel, under no image) in 1 of 16,242 pictures.
It is much rarer here than in section 15's game (110 bytes) because the restored pan often has the player out of view
and about half as much is drawn (114,890 images plotted or unplotted against 215,242).  With the rewind, five
recordings (thresholds 2, 4, 8, 16, 32: five different games, 15,325 to 17,650 pictures each): 0, 0, 6, 0, 0 wrong
bytes and **no particle-pixel byte in any**.  So the race is not seen with the rewind, but one byte against none is
thin evidence on its own; the unit tests above are the proof that the restart is right.

### The one stray picture left (threshold 8, the installed build): traced

Loop 64,718, 6 bytes, one picture (`ev/`: the run is deterministic; elkx store watch on &6110-&611F from loop
64,690).  Slot 14's image (a sheet image, so not the kernel) was drawn at field 205,342 by the sheet loop's store
into &6119-&611E (cell column B) and &6110-&6117 (A).  In fields 205,343 and 205,344 the window took two column
steps one way: the playfield's strip zeroed the leaving cells A and then B, wiping the image's bytes in B (the
engine's `gA`/leaving-cell store at &84FA, `0c->00`...).  In 205,345 and 205,346 it stepped back: the entering
cells B and then A were written from the map (zero).  The game's next plot (205,347) drew A again but not B, and the
next picture found B without the image.  The sprite bank's clip (`cl_x`, `cl_w`: the columns the window holds now
and after its *next* step) protects one step ahead; two steps away and two back inside one game loop is outside
what it covers.  Not the kernel and not the rewind (no store of either is involved); not the threshold (the steps are
columns).  Why the plot at 205,347 drew A but not B was not traced further; a scroll-and-clip question for the sprite
bank, left open.

### Item 10: the double vertical step only when clearly lagging (`pf/pf.6502`, `PF_TV`)

The tail makes the second vertical step of a field (section 15, Job 1) when a column step is wanted too (the
diagonal, as before) or when the window is more than `PF_TV` lines from its target: `|d| > PF_TV` worked out on the
distance's low byte as `(d + PF_TV) mod 256 > 2 PF_TV` (exact for any lag under 248 lines; section 15's test was
"more than this one step", that is `PF_TV` = 2).  Measured for 2, 4, 8, 16 and 32 (`k*`: first 3,000 loops, where all
play the same game; `r*`: whole recording, each its own game, indicative only):

| PF_TV | fields, first 3,000 | lines behind: mean / most (first 3,000) | whole recording: fields a loop; lines behind mean / most; loops > 32 behind |
|---|---|---|---|
| 2 (section 15) | 10,301 (3.43) | 0.56 / 16 | 2.93; 0.56 / 58; 18 |
| 4 | 10,227 (3.41) | 0.57 / 18 | 3.06; 0.88 / 50; 35 |
| **8** | **10,162 (3.39)** | **0.69 / 18** | 3.04; 0.94 / 72; 32 |
| 16 | 10,153 (3.38) | 0.89 / 26 | 3.05; 1.61 / 84; 102 |
| 32 | 10,151 (3.38) | 1.00 / 36 | 2.91; 2.27 / 72; 2,379 |

**Chosen: 8** (a quarter of a square; two fields of ordinary scrolling).  It takes 139 of the 150 fields that never
doubling would save on the common stretch (93%), for 0.13 lines more lag on average and 2 more at worst; 16 saves 9
fields more for 0.2 lines more mean lag, and on the recording 16 and 32 let the window fall more than 16 lines
behind far more often (4,326 and 6,387 loops, against 785 at 8 and 191 at 2: `r*.pvis`).  The whole-recording fields a loop do
not rank the thresholds: each plays another game.

**The playfield bank's checks** (the new `pf/PF.bin`, md5 4b135eb51656f6b1b674f141afbde502; `pf/PF-always-fast.bin` the
one before): `pf/sim.py 20000 7` walk, `KMASK=12`, `NEAR=1`, the corner (`X0=255 Y0=255`): 0 wrong, the slot 6,760 /
6,506 / 6,274-6,279 cycles as before, tails up to 9,694 cycles; `pf/memcheck.py 3000`: only the stack and, at
start-up, the ULA.  `harness/pftb.mjs` twelve runs of 20,000 fields (walk; none; each of the eight held moves; the
wrap-round corner, `SEED=777 PFX0=255 PFY0=255`; `FPGA=1`): 0 ring errors, 0 of 3,999 pictures wrong, every field
`pal 29/712 exit 158/8` locked on line 0; held up or down 19,997 fields of 20,000 with two steps.

**The demo** (`pf/demo.6502`) aimed 8 lines ahead, which at `PF_TV` = 8 never doubles, so it now aims 16.  With its old
aim code (16 single increments of the target, in the interrupt after `PF_FRAME`) the held diagonals made 15 fields
of 20,000 late (`lock 1/...`) and 3 wrong pictures, at `PF_TV` 2 just as at 8: the demo's own unbudgeted interrupt
time.  Its aim is now one add (`d_aim`, `d_an`), and all twelve runs are clean.  The game's interrupt never runs the
demo's code.  `harness/elk.mjs` takes `PFDEMO` (another demo image) for such comparisons.

### The pan (`min/exile.6502`, under `IF MIN`)

**Section 15 was wrong about the original's view**: the standard (Model B) game's view is **8 squares across and 4
high** (not 8 high), so its own vertical limits of $FC..$04 squares already move the player wholly out of a 4-high
view; section 15's half-square pan was a port-made restriction, and it went.

- **Up and down: the original exactly**: whole squares a press, $FC..$04 (the `IF MIN` overrides and `gf_pan` removed;
  `ship_not_moving` adds the pan to the square as the original does).  The view is 4 high in both, the player kept in
  the same row (VH DIV 2 arithmetic is the original's), so every vertical offset frames the player as Model B's does.
- **Across: -2..+1 whole squares** (the original's -2..+2).  The geometry: Model B's view is 8 squares with the player
  kept 4 from its left edge (the same `VW DIV 2` with VW = 8: 64 pixels from each edge of 128, by that arithmetic; the
  Model B itself was not run); this view
  is 7 squares with the player kept 3 from its left edge (`VW DIV 2`): 48 pixels from the left edge and 64 from the
  right of 112.  So the right-hand margin is the same as Model B's at every offset and the left-hand one is one square
  less.  At pan p the player's centre is 48 - 16p pixels from the left edge here (Model B: 64 - 16p) and 64 + 16p from
  the right (the same).  Model B's nearest approaches are 32 pixels from the right (p = -2) and 32 from the left
  (p = +2).  Here p = -2 gives 32 from the right (Model B's -2 exactly) and p = +1 gives 32 from the left (Model B's
  +2); p = +2 would give 16, nearer the edge than Model B ever allows, so it is cut.  At every offset allowed, the
  player is no nearer the edge it is pushed toward than at the Model B offset that pushes it as far that way (the
  same offset for p <= 0; Model B's +2 for +1).  One press less to the left; nothing else lost.

**Checked by forcing each offset** (`FORCEPAN=x,y`, 6,000 loops of the recording each; `panchk.py`: the sprite's
centre against the target view; "at rest": still, no lead):

| pan (squares) | centre from left / right edge at rest, pixels: least / median | loops with the sprite not wholly in the target view (of 6,000) |
|---|---|---|
| x = -2 | 68 / 82 ; **18 / 30** | 147 |
| x = -1 | 54 / 66 ; 28 / 46 | 8 |
| x = 0 | 38 / 48 ; 52 / 64 | 83 |
| x = +1 | **18 / 32** ; 64 / 80 | 104 |
| x = +2 (not allowed now) | **4 / 16** ; 76 / 96 | 610 |
| y = +1, -1 | top 9 / 29 ; bottom 3 / 28 lines (centre from the edge it is pushed to) | 126, 231 |
| y = +4, -4 (the original's limits) | the player wholly out of the 4-high view (its centre a median 67-70 lines beyond the edge) | 5,996, 5,982 |

The median at x = 0 (48 / 64) confirms the geometry; at -2 and +1 the medians are 30 and 32, the predicted 32.

### The game, the installed build (threshold 8, the kernel, the rewind, the pan)

- Whole recording (`r8`; the same as the earlier agent's `f1`, `f2` line for line, and those two runs' traces,
  128,629,410 bytes, identical): no stop, the processor never in &2F70-&7FFF, 0 stores into `low`'s or the cold area's
  code; **3.04 fields a loop**; 178 jumps; 114,890 images plotted or unplotted; every locked field
  `pal 29/712 exit 158/8` (the 3,818 unlocked fields (plus three at start-up) are the jumps' restarts, as before); slots (LSPAN, `f1`) 1,130 /
  832 / 1,194 / 6,656 cycles, each one length.  Picture: 15,979 checked, **6 wrong bytes in one picture** (above),
  0 gap bytes, 0 of 798 displayed frames with light outside the window.  Window: at its target 69.2% of loops,
  behind 0.94 lines (72 at most) and 0.31 columns (17) on average.
- First 3,000 loops: 3.39 fields a loop (10,162).
- `min/h/kbtest.mjs` 73 of 73; `pslot_t` 780 slots, 0 not of their length; `pstep_t` 2,000 and `pmake_t` 1,800, 0
  wrong.  `sh min/strict/gate.sh`: 3,000 loops identical to the oracle, 4.28 fields a loop.  `ORACLE=1 sh min/build.sh`:
  the four images' md5s are `min/grind/oracle.md5`'s.
- Sizes: game bank 46 bytes free (27 before: the half-square pan's 19 went); `low` &0400-&05A5; cold &05B0-&2E80;
  sprite bank 12 + 3 free; playfield bank 49 free at the top (51 before).

### Installed, and files

- `sp/SP.bin` (md5 f7a01c3c9c0900439dc8f28198d5545b) the kernel; `sp/SP-generic-loop.bin` the one before.
- `pf/PF.bin` (md5 4b135eb51656f6b1b674f141afbde502) `PF_TV` = 8, and `pf/pf.ssd` (the demo, aiming 16 lines);
  `pf/PF-always-fast.bin` the one before.
- Source: `sp/plot.6502` (`qk_*`), `sp/sp.6502` (`qk_ent`, `sp_rw`), `sp/mkvars.py`, `sp/mksp.py` (`HOTBYTES`),
  `min/low.6502` (`lw_iq`), `min/layout.6502` (`COLD_ORG`), `min/mkbanks.py` (`SP_Q*`), `min/exile.6502` (the pan),
  `min/gfx.6502` (`gf_pan` gone), `pf/pf.6502` (`PF_TV`), `pf/demo.6502` (`d_aim`).
- Tools: `sp/ktest.py`, `sp/lwtest.py` (new); `harness/elk.mjs` (`PFDEMO`).

### For the agents who regenerate the stimulus

- The pan keys are the original's again up and down (whole squares, $FC..$04); across they stop at -2..+1 (not +2).
  `scroll_offset_x`, `_y` hold whole squares again.
- The plotter, the rewind and the threshold all change where the loops' fields fall: regenerate once for all of
  sections 15 and 16.

### Not done, or uncertain

- The kernel's per-row overhead (about 245 cycles a cell row) is most of what it did not save; trimming it was not
  tried.  Coverage lost: 1.5 points of the plotted bytes.
- The stray picture's last step (why the plot after the window came back drew one column of the image and not the
  other) was not traced; the clip covers one step ahead only.
- `ktest` is random, not an enumeration of every clip case.  The rewind's cost an interrupt is an estimate.
- The whole-recording comparisons between thresholds are of five different games.
- `sptb` was not run (it drives the old interface).  Real hardware.

## 17. The rolled hot loop, the one-page rewind, and plot_object in the sprite bank (2026-11-23)

Emulated Electron only (elkx; the timing-neutral elkx for logic); nothing committed.  Runs and copies in
`build/min/stage/s18/` (`pretree/`: section 16's tree and builds; `v/NAME/`: each build measured; `ab/`: the real-time
A/B on the recorded keys; `prof/`, `prof8k/`: profiles; `t/`: timing-neutral traces; `full-*/`: whole-recording runs).
Every figure is measured unless it says estimate.

### Phase 1: the unrolled kernel replaced by a rolled, patched loop (`sp/loops.6502`)

**What it is.**  The hot images get the sheet loop with the colour work taken out, its own tight loop, nothing shared
with the sheet's:

    qh_ld:  LDA img,X : BEQ s : EOR scr,Y : BMI s : STA scr,Y
    s:      DEX (INX up-down, patched) : DEY : BPL qh_ld

with the sheet's walk (a cell row at a time down the ring, a column at a time in it; per column the screen operands
+8 with the ring's wrap on the carry, the image operand + the image's rows).  The zero-byte skip and the background
test (BMI after the EOR) stay.  `qk_*` (the 863-byte line loop with its per-row patching, entry JMP, exit BCC and
mirroring re-patch), `qk_ent` and the nine `qk_*` variables are gone.  Both loops, with their column steps, are in
`sp/loops.6502`, assembled at &8400 (the start of the images' area, so a fixed place whatever the hot set) so that
both loops' read-modify-writes and restarts are in one page (asserted).

**The rewind** (`min/low.6502`, `lw_iq`): with the foreground in the sprite bank, one compare of the return address's
high byte with that page rejects almost every interrupt; then low-byte compares send the hot loop's BMI or STA (8, 10
on from its LDA) back to its LDA and the sheet loop's to `q_cd`.  The modulo-13 path is gone.  `sp_rw` (&80F6 now:
five words, below) gives the restarts and the sheet loop's BMI and STA; `min/mkbanks.py` asserts each loop's opcodes
at those places and that all of them share one page.  `low` 421 -> 378 bytes (388 with Phase 2's second hot loop).

**Bytes.**  The line loop code (q_span .. q_locate plus loops.6502) 863 -> 531 bytes; the 332 bytes freed went to the
hot set (`sp/mksp.py` HOTBYTES 4,080 -> 4,400): **coverage of the recording's plotted bytes 92.8% -> 94.0%**
(Phase 2 later took some back: below).

**Tests** (all 0 wrong): `sp/ktest.py` 6,000 random spans (SEED 7) byte-identical to the model and to section 16's
kernel (`build/min/stage/s18/pretree`, the new default OLD) and 2,000 against the generic loop before it (s16
pretree); `RW=1` 3,000 spans with 58,454 forced interrupted read-modify-writes, every byte the model's;
`sp/lwtest.py` 822 return addresses (the loops' page, 64 bytes either side, the same low bytes in other pages and in
low and the cold area, foreground in the sprite bank and not): 4 sent back, every other left alone.

**Logic transparency** (timing-neutral elkx, seed 1, all 115,570 loops): identical to section 16's build at every
loop.

**Real-time A/B to the first divergence.**  Section 16's build and this one on `build/min/loopkeys.bin`, traces
compared (`tracecmp.mjs`): the **first difference is at loop 1,237** (one state byte for one loop); over 8,000 loops
only 23 single loops differ and the games reconverge each time (the player's place is the same throughout), so the
8,000-loop figures are like for like as well.

| loops 0..1,236 | section 16 (unrolled kernel) | Phase 1 (rolled loop) |
|---|---|---|
| fields | 4,070 (3.290 a loop) | 4,093 (3.309): **+0.6%** |
| foreground cycles a loop | 40,972 | 41,227 (+255) |
| interrupt cycles a loop | 90,740 | 91,233 |
| `sprite` (plot_sprite's calculations) | 2,960 | 2,955 |
| `sprite>blit` + `blit>blit` (an image's set-up and line loop) | 4,800 | 5,066 (+266) |
| set-up an image | 752 | 756 |
| line loop, cycles a loop | 3,534 | 3,794 |
| hot bytes a loop (not zero / stored) | 106.4 (60.7 / 55.2) | 106.4 |
| cycles a hot byte, the byte's own work | 14.8 | 21.6 |
| line loop a hot byte | 33.2 | 35.6 |

(The kernel's profile counts 110.3 "hot bytes" a loop: the block entries include the patched-BCC exits; 106.4 is the
true count.)  **The rolled loop is slower**: DEX/DEY/BPL cost about 7 cycles a byte (728 a loop) and the per-column
and per-row patching it still has is about what the kernel's row patching was.  Timing-neutral foreground cycles over
the whole recording (like for like, but counting instruction cycles only, not 1 MHz memory): 29,681 -> 29,801 a
loop (+120).

**Gate** (Phase 1 build, whole recording, `run.sh` with slot lengths): no stop; 0 stores into low or the cold code;
pictures 16,100 checked, **0 wrong**, 805 displayed frames 0 light outside; every locked field `pal 29/712 exit
158/8` (the unlocked ones the 174 jumps' restarts and three at start-up); slots 1,130 / 832 / 1,194 / 6,656 cycles,
each one length; 3.18 fields a loop (its own game).  `kbtest` 73/73 (with `build/min/elkx`: the stale
`build/min/grind/elkx-kb` fails every build, old and new, 53 wrong), `pslot_t` 780 slots 0 wrong length, `pstep_t`
2,000 and `pmake_t` 1,800 0 wrong, `min/strict/gate.sh` PASS.

### Phase 2

Measured on loops 0..7,999 of the recorded keys (`prof8k/`; each build's trace against section 16's: at most 23
isolated loops differ, so these are like for like) and by the timing-neutral run over all 115,570 loops (logic
identical to the base each time; its foreground count is instruction cycles only).

| build | fields, 8,000 loops | fg cycles a loop | line loop a loop | set-up an image | TN fg a loop | coverage | kept |
|---|---|---|---|---|---|---|---|
| section 16 (kernel) | 26,029 (3.254) | 38,546 | 3,780 | 753 | 29,681 | 92.8% | |
| Phase 1 (rolled) | 26,184 (3.273) | 38,803 | 4,042 | 757 | 29,801 | 94.0% | |
| p2a: upright loop on Y alone, up-down loop separate, end of row by the screen's low byte | 26,053 (3.257) | 38,588 | 3,836 | 753 | 29,703 | 93.6% | yes |
| p2b: + the window's own sums cached (q_u, q_lb, q_ph worked out only when the window's top line moves; the +&180 folded in) | 25,983 (3.248) | 38,485 | 3,836 | 683 | 29,625 | 93.6% | yes |
| p2c: + the next cell row inlined (no JSR qs_down, direct dispatch) | 25,934 (3.242) | 38,411 | 3,766 | 683 | 29,600 | 93.3% | yes |
| d2: plot_object's plot all in the sprite bank (below) | 26,292 (3.287) | 38,983 | 3,804 | 679 | 30,198 | 88.2% | yes (directive) |

- **p2a, two hot loops.**  Upright, the image's rows and the screen's lines run together, so one index does both:
  `LDA img,Y : BEQ : EOR scr,Y : BMI : STA scr,Y : DEY : BPL` (no DEX: 2 cycles a byte off); up-down keeps X
  (`INX`).  23% of hot bytes are up-down.  The column counter went: a row ends when the screen operand's low byte
  reaches its first + 8 x columns (an `EOR #` that leaves C alone).  The rewind has six low-byte compares now
  (`SP_QK` upright, `SP_QD` up-down, the sheet's two); `sp_rw` is five words at &80F6.  Cost 138 bytes (coverage
  94.0 -> 93.6%).  -215 fg cycles a loop against Phase 1.
- **p2b, the window's sums cached.**  The vertical set-up worked the window's top line into the ring's first line
  and the class limits for every image; now only when `w_y` has moved since (`qc_wy`, invalid after `sp_init`).
  -70 cycles an image.
- **p2c, the next cell row inlined.**  -74 a loop for 21 bytes (coverage -0.3 points, about 8 cycles' worth).
- Net after p2c: **-135 fg cycles a loop and -0.4% fields against section 16** (and -255 / -1.0% against Phase 1).
- Findings that steered the rest: on the Electron, zero page and main memory are 1 MHz (an `LDA zp,X` costs about 6
  2 MHz cycles, `JSR`/`RTS` about 10 and 9 with the stack in main memory), the sprite bank's own variables 4:
  **"zero-page variables for the plotter" would make it slower**, not faster.  Hot coverage is cheap in cycles:
  a point of coverage is about 1.1 bytes a loop moved from the sheet's loop (about 40 cycles a byte) to the hot one
  (about 20): roughly 20-25 cycles a loop.  The interrupt is 69% of the machine (its slots fixed by design);
  the game's own logic is about 26,700 of the 38,500 foreground cycles.

### Phase 2: plot_object's plot in the sprite bank ("don't have a 'dry' anything")

**Inventory: what the game bank still worked out of a plot before this** (min/exile.6502 `plot_object`,
min/gfx.6502):
1. `gfx_view`, `gv_ax`, `gv_fresh` (the views the plotter clips to, written to P_V* in main memory; and `gv_no`, which
   ORs &A0 into the skip flags when the old view has nothing of the slot's last one) and `gfx_keep` (the slot's view
   kept), with their per-slot arrays `s_vx s_vxl s_vy s_vyl s_vf s_g` and twelve variables.
2. The off-screen reject (`p_rj_*`): a second copy of what plot_sprite leaves for an object off the screen before and
   after (the skip flags, `this_sprite_width` the sprite's own, the on-screen flag; &F0 rotated to &0F).
3. The skip of unchanged objects (`p_es_*`, eleven arrays of 16): the skip flags and width of the slot's last plot
   put back without the plotter.
4. The jump's and the redraw's resets of 1 and 3 (`gs_jump`'s loop and `JSR gv_fresh`; `narrow_clear_screen`'s loop).
5. Not plotting (left in the game): plot_object's own setting of the object's on-screen flag
   (`object_stack_flags` bit 0, from the skip flags: the original's LSR/ROL; the object stack is the game bank's,
   which the sprite bank cannot see); the background strip's stub (`strip_length` and X as the original's empty
   strip loop leaves them: the background is the playfield bank's and nothing is plotted); `elk_soff_done` (the
   view's corner for `is_object_offscreen`, game logic).  The pixel-colour slots and `lines_in_sprite` are no
   longer written anywhere in the MIN build (the original plotter is `IF MIN=0`).

**What was done.**  1-4 moved, instruction for instruction where the game's state can see them, into `sp/po.6502`
(the sprite bank's entry &8003, `sp_po`, by the same thunk `TH_SPDRAW`): X = the slot; it runs the reject, the
unchanged-object skip, or the views + plot_sprite + gfx_keep, and returns Y = 0 (the game sets the on-screen flag
from the skip flags) or Y = 1 (unchanged: the flag left as it was, as before).  `sp_init` (every jump) does what
`gs_jump` did (no slot with an old view or as it was; the view to be read afresh: `po_init`); the game's
`narrow_clear_screen` counts `P_EP` (&2F4A), and the plotter forgets every slot's last plot when the count has moved.
The views (P_V*, 26 bytes) and the published view (SP_GEN, SP_V*) are the sprite bank's own now (bank RAM, not main
memory; `pf/ipc.6502` no longer has them).  plot_object in the game is `LDX current_object : JSR TH_SPDRAW : LDX
current_object : TYA : BNE` + the original's flag update.  The oracle's four images are unchanged (md5s as
`min/grind/oracle.md5`).

**Proof**: the timing-neutral run (all 115,570 loops, seed 1) is **identical at every loop** to the base (p2c), for
the build with the views in main memory (d1) and with them in the bank (d2).

**The trade**: 1,209 sprite-bank bytes (929 of code, 272 of slot arrays; the variables went in kp_c's gaps, 26 left)
came out of the hot set: HOTBYTES 4,230 -> 3,020, **coverage 93.3% -> 88.2%**; the game bank went from 46 to **1,254
bytes free**.  Speed, 8,000 loops: **+572 fg cycles a loop, +1.4% fields** against p2c (+437 / +1.0% against section
16).  Where it goes: every plot_object call now crosses the thunk (8.17 a loop against 2.98 before: the rejects and
the skipped unchanged objects used to stay in the game bank), about 70 cycles a crossing with the stack in 1 MHz
memory, plus the epoch test; and 2.1 more sheet bytes a loop from the lost coverage (about 50).  The game context fell
26,660 -> 25,098, the `sprite` context rose 2,425 -> 4,523.

**Refilling the freed game-bank bytes** with the warmest cold code (`min/grind/refill.py`: 1,200 bytes, about 416
cycles a loop of main-memory time by its estimate) was tried and **dropped**: the timing-neutral trace differed from
loop 0 (`keys_collected` + 2, object 10's place and flags), the layout hazard `min/pickcold.py` warns of (a block parted
from a neighbour whose table it reads through a label); a hand-trimmed list did not assemble (a group split).  The
1,254 bytes are free for a careful refill later.

**Gate (d2, the installed build)**: whole recording see below; `kbtest` 73/73, `pslot_t`/`pstep_t`/`pmake_t` 0 wrong,
`ktest` 6,000 + RW 3,000 0 wrong, `lwtest` 842 0 wrong, `min/strict/gate.sh` PASS.

**Gate, whole recording (d2)**: no stop; 0 stores into low or the cold code; pictures 16,457 checked, **0 wrong**, 0
gap bytes; every locked field `pal 29/712 exit 158/8` (the unlocked ones are the 180 jumps' restarts and three at
start-up); slots 1,130 / 832 / 1,194 / 6,656 cycles, each one length; 3.05 fields a loop (its own game: not
comparable with another build's whole-recording figure).  The p2b and p2c builds' whole-recording runs were also
clean (0 wrong pictures, raster and slots as above).

### Installed, and files

- `sp/SP.bin` (md5 def9eb8e02f3943c731732853f332216) = d2.  Durable copies: `sp/SP-unrolled-kernel.bin` (section 16, f7a01c3c...),
  `sp/SP-rolled-phase1.bin` (Phase 1), `sp/SP-before-po.bin` (p2c, before plot_object moved).  `pf/PF.bin` unchanged.
- Source: `sp/loops.6502` (new: the line loops), `sp/po.6502` (new: plot_object's plot), `sp/plot.6502`, `sp/sp.6502`
  (`sp_rw` at &80F6, the views, `po_init`), `sp/mkvars.py`, `sp/mksp.py` (HOTBYTES 3,020), `sp/build.sh` (current_object),
  `min/low.6502` (`lw_iq`), `min/mkbanks.py` (`SP_QK`, `SP_QD`, asserts), `min/exile.6502` (plot_object,
  narrow_clear_screen), `min/gfx.6502` (gfx_view etc. gone), `min/layout.6502`, `pf/ipc.6502` (`P_EP`; the views gone).
- Tests: `sp/ktest.py` (default OLD the s18 pretree; qu/qd windows), `sp/lwtest.py` (the loops' page).
- Measuring: `build/min/stage/s18/ab.sh`, `p8k.sh`, `perbyte.py`, `tn.sh`, `run.sh`.

### Not done, or uncertain

- The rolled loop the user asked for is slower than the unrolled kernel by itself (+255 fg cycles a loop to loop
  1,236); Phase 2's loop work more than recovered it (-135 against section 16), and the no-dry move then cost +572.
- The timing-neutral emulator's foreground count is instruction cycles only (d1, views in main memory, and d2, in the
  bank, count the same); memory-speed effects are measured only by the real-time profiles.
- The 1,254 free game-bank bytes are not refilled (the refill tried broke state from loop 0: a layout hazard, not
  traced to its block).
- The redraw signal is a count (`P_EP`); a slot's memo after 256 redraws without a plot of it is not a case (the count
  is compared for change at every plot, not stored per slot).
- Real hardware.

### Phase 2: the off-screen test and dry plot back in the game bank (user's directive)

"Do the off-screen check in the game bank, then call either a dry plot in the game bank (off the screen) or the real
plotter in the sprite bank (on it)."  `plot_object` (min/exile.6502, MIN) now does section 14's off-screen test
itself (the skip flags &A0 or &F0, not teleporting; dx, dy against the view the plotter would clip to, read whole
from `SP_VX`/`SP_VY` with the `SP_GEN` check: those six bytes are main memory again, &2F7A-&2F7F) and, off the screen,
the dry plot: the skip flags (&0A + 4 + 1, or &F0 -> &0F), `this_sprite_width` the sprite's own, the on-screen flag
set, and `P_RJ,X` = 1 (&2F30, a byte a slot).  `P_RJ` is how the reject's effect on the sprite bank's own state (the
slot has no old view and is not as it was: `s_vf`, `p_es_st`) reaches it: `sp_po` applies and clears it at the slot's
next real plot, before anything reads those bytes.  On the screen (or maybe) the real plotter as before.  The
unchanged-object skip stays in the sprite bank: it could sit on the same game-side decision (it is a lookup of
the plotter's last results, not a recomputation) and would save about 1.9 thunk crossings a loop, but its eleven
slot arrays and their resets would have to move with it; not built.

**Proof**: timing-neutral, all 115,570 loops, identical to its base (d2) at every loop.  Oracle images unchanged.
Gate (whole recording, `run.sh`): 15,906 pictures, **0 wrong**; every locked field `pal 29/712 exit 158/8` (the
unlocked ones the 170 jumps' restarts and three at start-up); slots 1,130 / 832 / 1,194 / 6,656, each one length;
no stores into low or the cold code.  `kbtest` (build/min/elkx) 73/73, `pslot_t`/`pstep_t`/`pmake_t` 0 wrong,
`ktest` 3,000 + RW 1,500 0 wrong, `lwtest` 0 wrong, `min/strict/gate.sh` PASS.

**Bytes**: the sprite bank got 95 bytes back (HOTBYTES 3,020 -> 3,110, coverage 88.2% -> 88.7%); game bank 1,139 free.

| 8,000 loops | section 16 | d2 (all in the sprite bank) | e1 (off-screen split, installed) |
|---|---|---|---|
| fields | 26,029 (3.254) | 26,292 (3.287) | 26,119 (3.265) |
| foreground cycles a loop | 38,546 | 38,983 | 38,700 |
| thunk crossings (TH_SPDRAW) a loop | 2.98 | 8.17 | 4.89 |
| timing-neutral fg a loop, whole recording | 29,681 | 30,198 | 29,871 |

`sp/SP.bin` = e1 (md5 2046c40bfd0a9bb45fcdaa7b83bbd56e); `sp/SP-po-all.bin` is d2.

### Phase 2: the hot loops unrolled by two (tried, dropped) and the work round the loop (kept)

**Unrolled by two (u1, the user's design)**: body A; DEY; body B; DEY; BPL (up-down: INX with each DEY), both bodies
on the same operand values; A's skips go to the middle DEY; an even count of lines enters at A, an odd one at B
(`LDY #m : BPL body B`), the entry chosen once a cell row by patching the column step's two branches (cheaper than a
test every column).  The column step stores the same screen low byte into all four screen operands and the same
image low byte into both image operands.  Each body restarts at its own LDA (lw_iq has ten low-byte compares;
`SP_QKB`, `SP_QDB` from mkbanks; lwtest 882 addresses, 10 sent back, 0 wrong; ktest 6,000 + 2,000 + RW 3,000 with
both bodies' windows, 0 wrong; timing-neutral identical to its base over all 115,570 loops).  Its sources are kept in
`build/min/stage/s18/u1-src/`.
- The byte work fell from 19.5 to 18.4 cycles a hot byte (upright), about 115 a loop; but the column step's two extra
  operand stores and the cell row's extra stores and entry patch cost more (the cell-row set-up 353 -> 513 a loop),
  and it took 175 bytes from the hot set (coverage 88.6% -> 87.5%).  8,000 loops: **38,999 fg cycles a loop against
  38,633 for the same build not unrolled (e2): +366; fields 26,314 against 26,083 (+0.9%)**.  Timing-neutral fg
  30,023 against 29,846.  **Dropped.**

**The work round the loop (e2, kept)**: the image step's `ADC q_h` became `ADC #rows`, patched once a span (q_span's
hot entry, next to q_n8); the column step's CLC went (C is clear throughout the hot loops: every way into them leaves
it clear, the rare page paths with a CLC).  A cell-row set-up that falls into its loop (no JMP) was looked at: it
would need the set-up inside the rewind's page, about 10 cycles a loop; not done.
- 8,000 loops against e1: fg **38,633 against 38,700 (-67)**, fields 26,083 against 26,119; against section 16
  (38,546; 26,029): +87, +0.2%.  Line loop 3,755 a loop; 19.8 cycles a hot byte of byte work, 35.7 of line loop a
  hot byte.  Thunk crossings 4.89 a loop.  HOTBYTES 3,110 -> 3,095 (coverage 88.7% -> 88.6%).
- Proof: timing-neutral identical to e1 over all 115,570 loops (fg 29,846 a loop); gate (whole recording) 17,285
  pictures 0 wrong, every locked field `pal 29/712 exit 158/8`, slots 1,130 / 832 / 1,194 / 6,656 one length each,
  no stores into low or cold code; kbtest (build/min/elkx) 73/73; pslot/pstep/pmake 0 wrong; ktest 3,000 + 2,000
  (generic loop) + RW 3,000 and lwtest 842: 0 wrong; strict gate PASS.
- Installed: `sp/SP.bin` = e2 (md5 edf8b68bdfa289cde53957fa7c086b91); `sp/SP-offscreen-split.bin` = e1.

## 18. Playfield-bank space: the inventory, and why in-bank reclaim stops short of 650 bytes (2026-11-23)

Asked for: an aggressive reclaim of the playfield bank (about 1 byte free; 49 at the top below IPC) to make room for
worklist items 1-3 (about 1,150 bytes).  Done so far: the inventory and the measurements below; **nothing in the bank
is changed** (`pf/PF.bin` md5 4b135eb51656f6b1b674f141afbde502, rebuilt byte for byte from the sources;
`pf/PF-before-reclaim.bin` is the durable copy).  Coverage from the whole recording's per-address profile of the
installed build (`build/min/stage/s18/v/d2/pcprof.bin`, 115,576 loops); inventory listing in the scratchpad
(`pfinv.txt`, regenerated by the script in this section's run).

**The bank** (&8000-&BFFF): elkgame's engine &8000-&8CAC (not ours to touch, with the PF_G1-G4 gaps already used),
then pf.6502 &8CAD-&BFCF (13,090 bytes), the thunks.

| region | bytes | runs | notes |
|---|---|---|---|
| tile columns `es_ca`, `es_cb` | 4,096 | every kernel line | all 256 column numbers used; 471 distinct half-columns, so one shared table (which would halve them) does not fit a byte |
| palette tables `es_pt` | 1,088 | every kernel line | 34 palettes x (as is, mirrored across): all 68 tables distinct; building them at start-up saves no RAM (the bank is the RAM) |
| the map's code (the game's `determine_background`, `setup_background_sprite_values...`, as cut) | about 930 | 0.6 squares a loop, in the tail | all but 98 bytes run on the recording; the rest are other squares' paths (must stay: pictures) |
| the map's tables (`map_data` 1,024, `background_objects_x_lookup` 255, `..._handler_lookup` 255, palette 64, `background_lookup` 45, small ones about 60) | about 1,700 | with the map code | byte-identical to the game's own copies (in the game bank or its cold area) |
| timed code: the slot, the column step, the vertical step (`pf_slot`, `pf_jcol`, `cj_*`, `vj_*`) | about 2,500 | every field | dense; the macros KP (24 bytes each, 6 uses) and KHI (48, 2 uses) are its patching; rolling them costs 50-100 cycles each in the slot |
| the tail (`pt_*`, `pf_sqs`, `pf_trim`, `ptr_*`, `pf_fill`, `pfl_*`, `pf_plot`) | about 1,000 | every field | untimed, but its time is interrupt time |
| jumps' picture build (`pf_init`, `pi_*`, `pf_cprows`, `pf_want`, `pi_u`, `pi_w`) | about 330 | 180 jumps a recording | runs with the bank's tables: cannot run from another bank |
| grid, blocks, tile tables (`gr_*` 384, `eng_bs*` 416, `eng_tb` 208, `pf_sty`/`pf_sfy` 128, `vj_ct` 64, small tables) | about 1,300 | every field / square | page-aligned where indexed in timed code (mkpf asserts) |

**Findings.**
- Never-executed code in the bank's own part: **98 bytes** in 12 runs, all of them the map code's paths for squares the
  recording never draws, or one-instruction never-taken tails.  Dead code is not a source.
- No padding waste to speak of: the gaps before the page-aligned tables are already filled with untimed routines;
  ESPAD pads are loops.
- Untimed code (tail, map, jumps) is about 2,300 bytes and already tight; a hand squeeze might find 100-200 bytes at a
  cost in interrupt time (estimate).
- **The timed code** could give perhaps 150-300 bytes by rolling patch sequences, but each change moves the slots'
  internal times, so every pad and unit constant (PF_U_*, PF_P_*, PF_PAD_SEG) must be re-fitted until `pf/sim.py`
  shows the old slot lengths exactly; items 1-2 themselves replace that patching, so this would be work thrown away.
- **The one source of 650+ bytes is the map lookup (about 2,600 bytes: its code and tables)**, which duplicates the
  game's: moved into the game bank (its 1,139 free bytes hold the code; the tables are the game's own, identical bytes)
  and called from the tail through a small bridge placed at the same address in both banks (the pf bank's free top
  and the game bank's free space: `LDA lw_gm : STA &FE05 : JSR ... : LDA pf bank : STA &FE05 : RTS`), with its private
  variables in the game bank and its results handed back in registers.  Price (estimate): about 40 cycles a square
  (0.6 a loop) plus 1 MHz reads of the game's cold-area tables in the hash search; the sentinel the search writes
  into `background_objects_x_lookup` is put back before the interrupt returns, so the foreground never sees it.
  **But** the playfield bank's own test benches (`pf/sim.py`, `harness/pftb.mjs`, the standalone demo disc) would no
  longer run on the bank alone: they would need the game bank (or a stand-in) loaded.  Not done: it needs a decision.

**Recommendation**: the map lookup move (frees about 2,600 bytes: enough for items 1-3 twice over), with the test
benches taught to load a game bank; or, if the bank must stay self-contained, accept about 300-500 bytes from a
squeeze of untimed and timed code with re-fitted pads, which is not enough for items 1 and 2 together.

### 18b. Done: the map lookup moved to the game bank (2026-11-23, the user's go-ahead)

**What moved.**  The playfield bank's copy of Exile's map code (`determine_background` and the palette set-up, as
`pf/mkpfmap.py` cuts them: the playfield's own version, whose result is the pictures') and all its tables left the
playfield bank.  `min/mkpmap.py` makes the game bank's copy, `build/min/e/pmap.6502` (included by `min/layout.6502`
after `min/part.6502`): the same code with every name it defines prefixed `pm_`, its eleven variables bytes of the game
bank, and its tables **the game's own** (`map_data`, `background_objects_handler_lookup`, `background_palette_lookup`,
`background_objects_range` and the byte before it, `wall_palette_three_lookup` in the game bank; `background_objects_x_lookup`,
`background_lookup`, the data and type offsets, `lookup_for_unmatched_hash`, `wall_palette_zero/four_lookup` in its cold
area).  `min/pmapchk.py` (run by `min/build.sh`) checks all 13 against the playfield copy's bytes: 0 differ.  The game's
own `determine_background` is not used: it writes the game's zero page and the square memo.
- **The thunk** `TH_MAP` (`pf/ipc.6502`, &BFBD-&BFCE, just below IPC): `LDA TH_HOME : STA &FE05 : JSR MAP_E : PHA :
  LDA TH_PFB : STA &FE05 : PLA : RTS`, the same 18 bytes in the playfield and game banks (`min/mkgame.py` asserts
  them); `MAP_E` (&BFBA, game bank) is `JMP pm_entry`.  X, Y = the square in; A = palette, Y = background sprite,
  X = mirrors back.  No `TH_CUR` write: it runs in the interrupt, whose exit pages the foreground's bank.  It is not in
  the sprite bank (no room, and it is never run there: only the two banks it switches between need the bytes).
- **The playfield side**: `pf_sq` is `LDX square_x : LDY square_y : JSR TH_MAP : STX square_orientation : JMP
  pf_plot`.  The map variables went (25 bytes `pf_spare1` before `pf_target`, which stays at `PF_TARGET`).
- **The sentinel**: the hash search writes `square_x` at the end of its range of `background_objects_x_lookup` (now
  the game's copy) and puts the old byte back before it returns; the interrupt cannot be interrupted, so the
  foreground never sees it, and if the foreground was itself mid-search the byte put back is its own sentinel.
- **The playfield's tools** now run with a stand-in for the game bank (`pf/build.sh` makes it with `min/mkpmap.py`):
  `build/pf/PFMAP.bin` (the code, `map_data` and the tables the game keeps in its bank) in the playfield bank's free
  space, in the demo's copy of the bank only (`PFDEMOBANK`, `PFDEMO`; `MAP_E` patched to it), and `build/pf/PFMAPR.bin`
  (the tables the game keeps in its cold area) in main memory at &0E00.  `harness/elk.mjs` (PF) loads PFMAPR at &0E00;
  the demo sets &0400 and &0402 to its bank; the disc's `!BOOT` loads PFMAP then runs PFDEMO; `pf/sim.py`,
  `pf/sqcheck.py`, `pf/memcheck.py` load both through `pf/standin.py`.  (A first stand-in wholly in main memory, at
  1 MHz, made the demo's interrupt overrun in 4 fields of 20,000 and 2 pictures wrong in `pftb`: the demo's
  timing must be the game's, so the code lives in the bank.)  `min/strict/gate.sh` builds its frozen game against
  `pf/PF-before-reclaim.bin` (its old game has no `pm_entry`).

**Free bytes now**: playfield bank **2,357** contiguous (&B688-&BFBC) **+ 25** (`pf_spare1`), was about 50;
game bank **178** (was 1,139: the lookup's code is 961); sprite bank unchanged (6 + 3).

**Cost**: a square (`pf_sq` with the lookup, without `pf_plot`) 187 -> 287 cycles (the thunk, and 1 MHz reads of the
cold-area tables in the hash search), 0.87 squares a loop: about 90 interrupt cycles a loop.  8,000 loops: fields
26,083 -> 26,133 (+0.19%), foreground 38,633 -> 38,649 cycles a loop (+16), interrupt 91,887 -> 92,121.

**Checks**: `pf/sim.py 20000 7` walk, `KMASK=12`, `NEAR=1`, the corner: 0 wrong, the slot 6,760 / 6,506 / 6,274-6,279
cycles as before; `pf/sqcheck.py` all 65,536 squares 0 wrong (`pf_sq` 263-1,402 py65 cycles, mean 488 with `pf_plot`);
`pf/memcheck.py 3000`: the stack, and the ULA (the thunk's paging writes and start-up); `harness/pftb.mjs` twelve runs
of 20,000 fields (walk; none; each held move; diagonals; the corner; FPGA): 0 ring errors, 0 wrong pictures, every
field locked.  Game: timing-neutral identical to e2 at all 115,570 loops (foreground count 29,846 a loop, as e2's);
whole recording 16,885 pictures 0 wrong, every locked field `pal 29/712 exit 158/8` (the unlocked ones the 178 jumps'
restarts and three at start-up), slots 1,130 / 832 / 1,194 / 6,656 each one length, no stores into low or cold code;
kbtest (build/min/elkx) 73/73; pslot/pstep/pmake 0 wrong; strict gate PASS.

**Installed**: `pf/PF.bin` md5 f2ecae31db609acb93132d3798c1a23b (`pf/PF-before-reclaim.bin` the one before; the game
image before: `build/min/stage/s19/GAME-before-reclaim.rom`, `e-before/`).  Sources: `min/mkpmap.py`, `min/pmapchk.py`
(new), `min/layout.6502`, `min/build.sh`, `min/mkgame.py`, `pf/pf.6502`, `pf/ipc.6502`, `pf/build.sh`, `pf/mkpf.py`,
`pf/demo.6502`, `pf/standin.py` (new), `pf/sim.py`, `pf/sqcheck.py`, `pf/memcheck.py`, `harness/elk.mjs`,
`min/strict/gate.sh`.  Not done: items 1-3.

## 19. Items 1-3 (playfield column step): analysis before building (2026-11-23)

Not built yet; `pf/PF-before-items123.bin` is the durable copy of the installed bank (md5 f2ecae31...).  Measured on
the installed build (whole-recording profile): 42,135 column steps (0.36 a loop), 236,744 tile set-ups (5.6 a column
step), the tail's `cj_copy3` (three hidden rows) about 180 cycles a loop, about 165 cycles a row a column step.

**Where a saving in the column step can go.**  The slot is fixed length (6,506 cycles for a column move); what the
step does not use is handed to the sprite bank's slot below the window (`pf_givu`: `PF_U_COL` = 6 units of 12 cycles
fixed, plus what blank cells and blank tiles saved), and that slot is mostly idle (section 14's slot study: the
fixed slots are 51-92% idle).  So items 1 and 2 alone change nothing the game sees: they turn into idle sprite-slot
time.  The game gains only what leaves the time after the window: item 3 (a hidden row copied in the slot instead of
the tail) takes about 165 cycles a column step out of the tail, about 60 foreground cycles a loop.  Item 3 needs about
130-165 cycles of slot time that the worst-case column step (six whole tiles, no blank cells) does not have today
(6 units = 72 cycles spare), so item 3 needs item 1 or 2 first.

**Designs and bytes (estimates).**
- Item 2 alone: four copies (half x up-down) of the tile set-up, row loop and kernel, chosen per tile by one patched
  low byte; removes the eight page patches (KHI, 64 cycles) and their index work per tile, adds about 25 cycles of
  dispatch: about 40-50 cycles a tile, 240-300 a column step; about 840 bytes.
- Item 1 with item 2: a kernel per tile row and half (12 copies; up-down patched only when the square changes) keeps
  the palette patch (64 cycles) and the page patch across the eight columns of a square: about 600-750 cycles a
  column step, but about 2,200 bytes: no room left for item 3.
- Recommended: item 2 + item 3 (about 900 bytes): about 100-150 cycles a column step more for the sprite bank and
  about 60 foreground cycles a loop from the tail.  Every pad and unit constant (`PF_U_COL`, `PF_U_SEG`, `PF_P_SB`,
  `PF_U_AL`, `PF_PAD_SEG`, `PF_P_COL`) must be re-fitted until `pf/sim.py` shows the old slot lengths.

## 20. The map lookup reverted; the game bank's bytes used; branch sense; a grind (2026-11-23)

Emulated Electron only (our elkx builds); nothing committed.  Every figure is measured unless it says estimate.
Runs, copies and scripts in `build/min/stage/s20/` (`v/NAME/`: each stage's build, its 8,000-loop profile `prof/`,
its timing-neutral trace `tn.trace`; `src-18b/`, `e-18b/`, `PF-18b.bin`: the tree and images this work started
from; `tree-start.tar`).  Measures: loops 0..7,999 of `build/min/loopkeys.bin` in real time (`p8k.sh`, which is
`min/grind/prof-cmp.mjs`), fields and foreground cycles a loop; logic proved by the timing-neutral run over all
115,570 loops (`tn.sh`, `cmp.sh`).

### 1. The map-lookup move of section 18b, reverted

Section 19 found that the column step's savings (items 1 and 2) only become idle sprite-slot time (the slot is fixed
length) and item 3 alone is about 60 foreground cycles a loop: the 2,357 bytes the move freed in the playfield bank
buy nothing worth having, while it cost the game bank 961 bytes and +0.19% fields.  So it was undone.

- **Sources** put back from section 18b's own snapshot (`build/min/stage/s19/src-before/`: `pf/pf.6502`, `ipc.6502`,
  `demo.6502`, `mkpf.py`, `build.sh`, `sim.py`, `sqcheck.py`, `memcheck.py`, `min/layout.6502`, `harness/elk.mjs`) and
  by hand (`min/build.sh`: no `mkpmap.py`, no `pmapchk.py`; `min/mkgame.py`: no `MAPTH.bin` block; `min/strict/gate.sh`:
  no `PFBIN=pf/PF-before-reclaim.bin`, the default `pf/PF.bin` again); `min/mkpmap.py`, `min/pmapchk.py`,
  `pf/standin.py` removed (copies in `src-18b/`), and their outputs (`build/pf/PFMAP*.bin`, `PFDEMOBANK`,
  `pfmap-standin.*`, `build/min/e/pmap.6502`, `MAPTH.bin`).  `min/mkbanks.py` had no change of 18b's to undo.
- **Confirmed**: `sh pf/build.sh` makes `build/pf/PF.bin` byte for byte `pf/PF-before-reclaim.bin` (md5
  4b135eb51656f6b1b674f141afbde502, 49 bytes free at the top); installed as `pf/PF.bin` (the 18b image stays as
  `pf/PF-before-items123.bin`, f2ecae31...).  `min/build.sh` then makes `GAME.rom` and `LOWIMG` byte for byte section
  18b's "before" images (`build/min/stage/s19/GAME-before-reclaim.rom`, `e-before/`, md5 4a9675e3...): **game bank
  1,139 bytes free**.  Being identical images to section 17's e2 build, they carry its gate.
- 8,000 loops: the 18b build 26,133 fields (3.267 a loop), 38,649 foreground cycles a loop; reverted 26,083 (3.260),
  38,633: -50 fields, -16 cycles, as section 18b measured the other way.
- Worklist items 1-3 marked not worth doing, item 14 reverted.

### 2. The game bank's bytes

**Worth, before spending them** (whole-recording per-address profile of the reverted build, real time,
`v/s1/pcprof-full.bin`; 8,000-loop profiles agree in kind):
- *All* cold code and data together cost 875 cycles a loop of main-memory time over the whole game (595 on the first
  8,000 loops).  Moving code to the bank saves about half of its time (its fetches go 2 MHz; its zero-page accesses
  stay 1 MHz): the 1,139 bytes could buy at most about 150-200 cycles a loop.
- Main-memory *data* the game's code reads or writes by absolute address (`dataprice.py`): 165 accesses a loop, about
  220 cycles, and most of it must stay where it is (the keyboard's columns, `SP_GEN` and the view, `P_RJ`, `low`'s
  bytes: shared with the interrupt or the other banks).  The movable ones are small: `gravity_flags_18` about 11
  cycles (101 bytes), `ogf_hot` about 7 (101), **the square memo's tables at &2A00 about 17 cycles for 1,152 bytes**
  (not worth it), the rest under 4 each.
- Item 13 (the unchanged-object skip into the game bank): about 1.9 thunk crossings a loop saved at about 90-100
  cycles each, the P_EP test of every crossing, and its sprite-bank bytes back to the hot set: estimate about 250
  cycles a loop for about 360 game-bank bytes, five times the refill's worth a byte.  So item 13 first, then the
  refill with what is left.

**The layout hazard of section 17, traced and fixed.**  Section 17's refill list (`build/min/stage/s18/v/d2/cold-refill.txt`)
no longer fits; trimmed to fit it reproduced the divergence from loop 0 exactly (`keys_collected` + 2 decremented,
object 10 removed).  Bisecting by group (`mvgroups.py`, `tryc.sh`: build, 300 timing-neutral loops, compare) found it
in one group alone: `handle_collectable` / `keep_object_floating_until_disturbed` / `hc_collect`.  The cause:
`keep_object_floating_until_disturbed`'s block ends `BMI p_lb4 : JMP L4C14 : .p_lb4`, and `p_lb4` *falls into*
`handle_bush`.  `min/streams.py` judged a block's fall-through by its last instruction alone (the JMP), so the label
after it was not tied to the next block: neither streams' cross-area check nor the groupers (`refill.py`,
`pickcold.py`, `place.py`, which read `falls` from `xrefs.json`) knew.  With the group in the bank and `handle_bush`
still cold, `p_lb4` in the bank was followed by `hc_collect`: a floating key that was disturbed was collected.
(My first trial list, made with the old grouping, happened to take `handle_bush` with it: that is why it passed.)  Not a table read: a fall-through.
- **Fixed in `min/streams.py`**: a block falls through if its last instruction does, *or* if a label is defined
  after its last statement (instruction or data; conditionals aside).  The present build is unchanged by it (same
  image), the bad layout is now reported (`block falls through from hot into lowhot`), and `min/build.sh` now stops
  on any streams error (before, streams' output went through `grep | head`, which hid its exit status: that is how
  the bad layout was built and run silently).
- `min/grind/hazards.py` (the other kind: an indexed read reaching past a block) on the current list shows only the
  splits the accepted build already has (all exercised by the recording and so covered by the comparisons).

**Item 13: the unchanged-object skip in the game bank** (`min/exile.6502` plot_object, MIN; `min/gfx.6502`
`p_es_forget`; `sp/po.6502`).  The skip test and its twelve arrays of 16 (`p_es_st`, `_g`, `_x`, `_y`, `_xl`, `_yl`,
`_s`, `_p`, `_f`, `_e`, `_w`, `_k`) are the game's now, beside the off-screen test; the sprite bank's `sp_po` is
only the P_RJ fix-up, the views, the plotter and `gfx_keep`.
- The one thing the game could not see was `s_g,X` (the view count the slot was last worked out against): the game
  keeps `p_es_g,X` = `SP_GEN` read just before each real plot.  `gfx_view` reads `SP_GEN` a moment later, so in real
  time the game's copy can only be older than the plot's (a missed hit, never a wrong one); in the timing-neutral run
  no field falls between, so it is exact.
- The forgetting: the slot's dry plot clears its `p_es_st` at once (it used to be applied at the slot's next
  `sp_po`, before any skip test: the same); a jump (`gs_jump`) and a redraw (`narrow_clear_screen`, which counted
  `P_EP`) call `p_es_forget`.  `P_EP` and `sp_ep` are unused now.
- Common path first: tests, the hit (`LDA #$FF : RTS` as before), a 3-byte trampoline to `p_po_first` (out of a
  branch's reach; it lives after plot_object's RTS), then `p_po_no` falling into the on-screen flag update.
- Sprite bank: 401 bytes freed; `HOTBYTES` 3,095 -> 3,490 (`sp/mksp.py`): **coverage 88.6% -> 90.7%**; 10 bytes
  free (+3).  Game bank 1,139 -> 731 free (408 bytes).
- **Measured** (8,000 loops): fields 26,083 -> 25,888 (-0.75%), foreground 38,633 -> 38,344 cycles a loop (-289;
  estimate 250); thunk crossings 4.89 -> 2.98 a loop.  Timing-neutral, all 115,570 loops: **identical** to the
  reverted build at every loop, no byte left out; its instruction-cycle count 29,846 -> 29,674 a loop.

**The refill** (`min/cold.txt`; chosen by `min/grind/refill.py` on the whole-recording profile, with the fixed
grouping): 16 groups, 716 bytes, 326 cycles a loop of main-memory time (`compare_this_object_x_y_tx_ty`,
`process_collision_velocities`, `get_angle_between_objects`, `move_towards_target`, `handle_switch`,
`do_wind_motion_hot`, `pull_objects_in_from_tertiary_stack`, `compare_extra_with_a_and_f` (+3),
`get_object_centre_and_determine_velocities_from_angle_quarter`, `alter_velocity_in_collision`, `handle_bird_red`
(+5), `do_momentum_exchange`, `speed_limit` (+8), `set_object_x_y_tx_ty_to_square_x_y`, ...), and then
`handle_background_stone_door` / `handle_background_door` (78 bytes, 25 cycles of main-memory time) into what was left.
No data moved (the two small tables are no better a byte than the weakest code; the memo tables much worse).  Two
of the weakest groups (`handle_background_object_from_type`, `handle_background_switch`: 13 bytes, about 1 cycle) went
back to cold later to pay for the branch flips (part 3).
- **Measured** (8,000 loops): fields 25,888 -> 25,869, foreground 38,344 -> 38,316 (-28).  The first 8,000 loops
  hardly run these blocks; the whole-recording profile's estimate is about 150 cycles a loop over the whole game.
  Timing-neutral: **identical** to item 13's build at every loop.

### 3. Branch sense

**The counts.**  A scratch emulator (`build/min/stage/s20/elkx-br/`, made by its `mk.sh` from `min/h/mkelkx.sh`'s
source; `build/min/elkx` untouched) has `brprof FILE`: beside `pcprof`'s executions, per (slot, PC), how often the
next instruction was at PC + 2.  For a branch, not taken = that, taken = the rest (an interrupt between a branch and
its next instruction is counted as taken: a few in millions).  `min/h/elkrun.mjs` gives it with `BRPROF=file`
(and `PCPROF`).  `build/min/stage/s20/br/br.py` lists every branch run, by bank, with executions, taken and not
taken a loop, page crossing and its source line (game bank, cold, low: from the analyser's `insns.json`; the
playfield and sprite banks: nearest label).  The profile: the whole recording in real time on item 13's build
(`v/i13/pc-full.bin`, `br-full.bin`; branch counts are by source line and do not move with the refill).
- Taken branches cost, a loop: game bank 668 cycles, cold 45 (counted at 1 MHz), playfield bank 380, sprite bank
  4,689 (almost all the timed slots' and the hot loops').
- Every forward branch flipped so its common way falls through, with the rare way paying a taken branch and a JMP
  back (worth = taken - 4 x not taken): 81 branches worth 1 cycle a loop or more, 268 cycles a loop in all; in the
  game bank and cold about 150.  Of the rest: the two biggest (&82CD, &84CD, 17 cycles each) are elkgame's engine
  in the playfield bank (not ours); `sp_slot`, `vj_*` are timed slot code (not to be touched); the sprite bank's
  foreground ones are 1-2 cycles each and would cost hot-set bytes.  Backward branches (loops) are not flippable.
- Page crossings: 30 taken branches cross a page more than half a time a loop, 47 cycles a loop in all; they move
  with every layout change, so none was chased.

**Applied** (game bank, each under `IF MIN`; the oracle's images unchanged), the ones with an unconditional exit
within a branch's reach for the rare way, each stub returning by a branch on a known carry rather than a JMP:

| where | was | now | worth (whole game, cycles a loop) | bytes |
|---|---|---|---|---|
| `determine_what_supporting` | `LDY #$F0 : BNE p_ws_body` (always taken) | `LDY #$EF`, into `consider_next_support`'s `INY` (Y = &F0, N = 1, Z = 0 as before) | 6.1 | -2 |
| `is_player` | `BMI L1D61 : SEC` | `BPL p_inv_sec` (stub `SEC : BCS L1D61` after `JMP p_acx_endi`) | 8.4 | +3 |
| `csl1_99` | `BCC csl1_99 : LDA #$FF` | `BCS p_csl1_ff` (stub `LDA #$FF : BCS csl1_99`) | 4.1 | +2 |
| `csr_99` | the same | `BCS p_csr_ff` | 5.2 | +2 |
| `L2F01`, `L2F19`, `L2F3F` (`do_object_wall_collisions`) | `BCC L2F01 : DEX`; `BCC L2F19 : DEX`; `BCS L2F3F : LDX water` | `BCS`/`BCS`/`BCC` to stubs after the RTS before `convert_object_to_range` | 6.1 each | +2 each |

Eleven bytes more in all, paid by sending the two weakest refill groups back to cold (13 bytes, about 1 cycle a
loop).  The stub block's `ENDIF` carries `port: ok`: streams cannot tell that its last branch is always taken.
**Not done**, and why: `move_object`'s four sign/carry branches (22 cycles a loop) have no unconditional exit within
reach and a branchless form costs more than it saves; the acceleration code's `BPL p_acy_posi`/`p_acx_posi` (13
cycles) were placed taken on purpose by an earlier grind and turning them round means moving about 150 bytes of rare
tails with several branch-range knock-ons; `not_held_object`, `not_held_object2`, `not_underwater` (8, 8, 6) need
blocks of 20-60 bytes moved out of line.  Together about 60-80 cycles a loop for well over 100 bytes the bank does not
have.
- **Measured** (8,000 loops): foreground 38,316 -> 38,254 cycles a loop (-62; estimate 42 over the whole game: these
  paths are busier early), fields 25,869 -> 25,831.  Timing-neutral: **identical** to the refill's build at every
  loop (instruction cycles 29,688 -> 29,656).

### 4. Static analysis and a grind round

- `min/grind/analyse.py` runs on the current tree as it is.  `min/grind/mkprofile.py` did not (labels of the
  gateway era: `gf_put`, `gd_l` and the drawing layer's old entries): made tolerant of names that are gone, so
  `windows.py` ranks on today's profile again (`node min/grind/prof.mjs 20000`: 3.151 fields a loop, 37,409
  foreground cycles a loop on this build).  `min/grind/BRIEF.md`'s figures and gate are out of date: an addendum
  `build/min/stage/s20/BRIEF-s20.md` gives today's (11,900 cycles a loop = one field; the gate is the timing-neutral
  identity; the bank is full).
- **Eight Sonnet reviewers** on the hottest non-overlapping windows (`w_0150` the support search, `w_0094` the
  object stack write-back, `w_0064` process_object's entry, `w_0174` the side collisions, `w_0124` the wall memo,
  `w_0044` determine_background's memo, `w_0020` and `w_0022` this section's new plot_object code): six returned
  nothing; two proposed one change each, both also among the analyser's findings.
- **The analyser's findings priced by the profile** (102 findings; executions a loop x cycles): five worth more
  than 1 cycle a loop, all applied:

| line | change | cycles a loop (20,000-loop profile) | bytes |
|---|---|---|---|
| 6690 `static_object` | dead `CLC` (C dead on both ways after it) | 16.3 | -1 |
| 8632 `get_wall_start_7c_7f` (memo hit) | dead `ASL A` (A and all flags dead to the exit) | 11.6 | -1 |
| 2698 `plot_object` (off-screen test) | `SEC` after `CPY SP_GEN` fell through equal (C = 1 already) | 9.7 | -1 |
| 9708 `sup_b2` | `CLC` with C already 0 | 4.8 | -1 |
| 5296 scroll | dead `TAX` | 2.1 | -1 |

- **Measured** (8,000 loops): foreground 38,254 -> 38,214 (-40), fields 25,831 -> 25,804.  Timing-neutral:
  **identical** to the flips' build at every loop (29,656 -> 29,608).  The oracle's four images unchanged.

### 5. Results

8,000 loops of `build/min/loopkeys.bin`, real time (each build's own game; the games part only for single loops in
this stretch, as section 17 found):

| stage | fields | a loop | foreground cycles a loop | thunk crossings a loop | timing-neutral instruction cycles a loop (whole recording) |
|---|---|---|---|---|---|
| start (section 18b: the map lookup in the game bank) | 26,133 | 3.267 | 38,649 | 4.89 | |
| 1. reverted (= section 17's e2) | 26,083 | 3.260 | 38,633 | 4.89 | 29,846 |
| 2a. item 13: the unchanged-object skip in the game bank | 25,888 | 3.236 | 38,344 | 2.98 | 29,674 |
| 2b. the refill | 25,869 | 3.234 | 38,316 | 2.98 | 29,688 |
| 3. branch flips | 25,831 | 3.229 | 38,254 | 2.98 | 29,656 |
| 4. grind | **25,804** | **3.225** | **38,214** | 2.98 | 29,608 |

Against the build this started from: **-329 fields (-1.26%), -435 foreground cycles a loop (-1.13%)**; against the
reverted build -279 fields, -419 cycles.  Whole recording in real time (the final build's own game): 333,806 fields,
2.89 a loop.  Every logic-touching stage is identical to the one before over all 115,570 loops in the timing-neutral
run (seed 1), with no byte left out.

**Free bytes now**: game bank **19** (16,333 of 16,352); sprite bank **10** (+3 in the timed code), hot set 3,490
bytes, coverage 90.7%; playfield bank 49 at the top (section 18's image: `pf/PF.bin` = `pf/PF-before-reclaim.bin`);
`low` &0400-&0584 (388 bytes); cold &05B0-&2B80 with the memo's tables (9,680 bytes; it was &05B0-&2E80, 10,448).

**Checks on the final build** (`v/s4`; `full-s4/`): the whole recording, no stop; 0 stores into `low`'s or the cold
area's code from the banks; pictures **16,440 checked, 0 wrong**, 0 gap bytes; every locked field `pal 29/712 exit
158/8` (the 3,381 unlocked: the 158 jumps' restarts and start-up); slots 1,130 x330,482 / 832 x215,060 and the
keyboard's 832 x115,422 / 1,194 x330,482 / the long slot 6,656 x264,963, each one length; `kbtest` (build/min/elkx)
73 of 73; `sp/ktest.py` 4,000 spans and RW 4,000 spans (82,844 forced rewinds) 0 wrong; `sp/lwtest.py` 842 addresses
0 wrong; `pslot_t` 780 slots, `pstep_t` 2,000, `pmake_t` 1,800: 0 wrong; `sp/tcheck.py` 0 wrong; `min/strict/gate.sh`
PASS (3,000 loops identical to the oracle); the oracle's four images as `min/grind/oracle.md5`.

**Installed**: `sp/SP.bin` (the one before: `sp/SP-before-skipmove.bin`, edf8b68b...); `pf/PF.bin` =
`pf/PF-before-reclaim.bin` (the 18b image: `pf/PF-before-items123.bin`); the game: `build/min/e` (the 18b one in
`build/min/stage/s20/e-18b/`, the reverted one is `s19/GAME-before-reclaim.rom`); every stage's build in
`build/min/stage/s20/v/`.

**Sources and tools changed**: `min/exile.6502` (plot_object's skip; the flips; the grind), `min/gfx.6502`
(`p_es_forget`), `sp/po.6502`, `sp/mkvars.py` (`sp_ep` gone), `sp/mksp.py` (`HOTBYTES` 3,490), `pf/ipc.6502` (P_EP
comment), `min/cold.txt`, `min/streams.py` (fall-through rule), `min/build.sh` (stops on streams errors; no map
lookup), `min/mkgame.py`, `min/layout.6502`, `min/strict/gate.sh`, the playfield's sources and tools (section 18b
undone), `harness/elk.mjs`, `min/h/elkrun.mjs` (`BRPROF`), `min/grind/mkprofile.py`.  New in `build/min/stage/s20/`:
`p8k.sh`, `tn.sh`, `cmp.sh`, `tryc.sh`, `groups.py`, `mvgroups.py`, `dataprice.py`, `br/br.py`, `elkx-br/mk.sh`,
`BRIEF-s20.md`.

### Not done, or uncertain

- The refill's whole-game saving (about 150 cycles a loop) is an estimate from the profile; on the first 8,000 loops
  it measured 28.  The timing-neutral count cannot show it (it counts instructions, not memory speed).
- Branch flips worth about 60-80 cycles a loop more are listed above, waiting for bytes; the game bank has 19.
- The page-crossing taken branches (47 cycles a loop) were not chased.
- The real-time copy of `SP_GEN` in the skip can only miss hits, but that was argued, not measured.
- Real hardware: everything is the emulator's.

## 21. The column step ground down; the hidden rows' copy moved into the slot (2026-11-24)

Emulated Electron only (our elkx builds); nothing committed; elkgame's engine (&8000-&8CAC) untouched; the thunks
unchanged (min/mkbanks.py, min/mkgame.py pass).  Durable copy of the bank before: `pf/PF-before-colgrind.bin` (md5
4b135eb5...).  **Installed**: `pf/PF.bin` md5 3ce58d2115de8ecb9e1056271c307ab0 (and `pf/pf.ssd`); the game rebuilt
(`build/min/e`: GAME.rom byte for byte as before, LOWIMG differs only in `PF_TAIL`'s address); the game build before is
`build/min/stage/s21/e-before/`.  Runs and scratch tools: `build/min/stage/s21/`.  Cycle figures are pf/sim.py's bare
6502 (no 1 MHz stretching) unless they say Electron.

### Where the worst case went (one column step, unaligned, no blank cell or tile; per-label profile of pf/sim.py)

| part | before | after (copy still in the tail) | saving |
|---|---|---|---|
| head (`pf_jcol`, the tiles' calls) | 284 | 254 | 30 (and it now also does the strip index, the copies' rows and the per-mirror column pages) |
| six tile set-ups with their call and return | 6 x 256 = 1,536 | 6 x 210 = 1,260 | 276 (46 a tile) |
| twenty rows | 3,254 | 3,254 | 0 (163 a row: the kernel and its column patch are the floor here) |
| `cj_dn`, `cj_copy2`, `cj_zero` | 1,110 | 839 | 271 |
| **the slot, measured** (PF_U_COL held at 6) | **6,506** | **5,935** | **571** (the parts sum to 577; the rest is the re-fitted pads) |

The mean saving is the same less the blank tiles' share of the set-up saving (a blank tile skips its set-up, and its
saving was handed on before as now): every column step gets the fixed 571 but 46 a blank tile, and a walk has about
1.3 blank tiles a column step.  Changes, each with its worst-case saving:

1. **KHE: the kernel's eight column pages by EOR** (20 a tile set-up, 120 a column step; 22 a half in the vertical step,
   88 a vertical step).  es_ca and es_cb now start on 8-page boundaries (&9000, &9800: a permutation of whole pages, the
   tables at &A200-&A4FF moved to &8D00-&8FFF), so line l's page is the first line's EOR l (up-down: the first line's is
   OR 7, and 7 - l = 7 EOR l): `STA, EOR #1, STA, EOR #3, STA, EOR #1, STA, EOR #7, ...`, the same code both ways, in place
   of eight `LDA pf_tabv+l,X : STA`.  pf_tabv (32 bytes) and pf_ud16 went.
2. **The set-up keeps Y** (the buffer index) and works with X: the mirrors (`gr_pl AND 3`) index `pf_stepop`, `pf_lrm`
   and a 4-byte per-column table `cj_kv` (the first column page by mirrors, made once in the head: 32 cycles); so no
   `STY cj_y`/`LDY cj_y`, and each call passes the end of its rows (`LDA #8 + 32 : JSR cj_seg`, all ends are constants)
   instead of a length added to cj_y.  The grid index steps by `TXA : ADC #15` on a known carry (the row loop's last
   CPY leaves C = 1).  14 + 4 a tile.
3. **gr_t holds 4 x tile EOR 3 when mirrored up-down** (pf_plot, in the tail: about 16 cycles more for such squares; pf/sqcheck.py
   checks the new form), so the first row wanted is `gr_t EOR j` with j an immediate (patched for the first half tile):
   the `EOR pf_udx,Y` and the cj_j load go, in the column step and in the vertical step.  8 a tile.
4. **The head**: the square column needs only bits 3-6 of the entering column, which are in its low byte (the 16-bit
   shift went); the class test as 2 x class against 2k (`pf_y AND 14`); X1 (class >= k) by `ROL` into X and a table
   that subtracts with C = 0; the line's high byte, cj_c, cj_sx, cj_v, cj_r1, cj_t, cj_j, cj_y, cj_ae, cj_al are gone; the
   strip index is 16 X1 + 8 + 8 (k = 7) (`cj_hra`'s table gone); 8t computed once (`cj_t8`).
5. **cj_dn**: the entering and leaving cells go straight into the engine's `ENG_CIN0`/`ENG_COUT0` and the copy's and
   zeroing's store operands (the engine reads cin0/cout0 and never writes them in this build, so the tail and pf_init
   read them back): 32 cycles of copying went.
6. **One loop for the copies and the zeroing**: `cj_copy2` and `cj_zero` inlined (no JSR/RTS) and their two 8-line loops
   merged (one DEY/BPL a line, `LDA #0` before the zeroes).
7. **The leaving column's seven cells by their rows, not by a switch**: rows 16, 17, 18 by +576 steps (no CLC: the carry
   is known, and the page is wrapped only when stored, so the step is 24 cycles not 28), row 0 is the leaving cell
   itself, row -1 one subtraction, and the two that depend on p = 1 + r1 + d (19 or -3, 20 or -2) one table add each
   (`cz_3l/h`, `cz_4l/h` by 2 r1 + d).  The three ZSW compares, the cj_b sum and the dead row step after the last cell
   went.  (Rows -p..0 and 16..21-p, as before.)

### The copy moved into the slot

The entering column's three wholly hidden rows (t + 17 .. 19, then 0 .. t - 1) are now copied in the slot, in the same
loop as the two visible part-rows and the zeroing: their buffer rows and cell offsets from the top row's cell by t
(`c3_s`, `c3_l`, `c3_h`: 3 x 4 each), 132 cycles of set-up and 27 a line.  **Cost in the slot: 348 bare cycles, plus 66
of 1 MHz stretching on the Electron** (24 screen stores; measured with pfspan: the column step came out 6,840 against
6,774 with the bare-6502 fit).  The tail's `cj_copy3`, `pf_post` and `cj_b` went; `pf_init` works out row 0's cell
itself.  The bank on a bare 6502 (pf/sim.py) therefore now shows the column step **6,440** cycles where it was 6,506: the
difference is exactly the stretching it does not model; on the Electron every path is 6,774 as before.

**What the sprite bank's slot below the window gets** (pf_givu, a column step): worst case 72 -> **228 cycles** (6 -> 19
units) with the copy now inside; mean (walk, pf/sim.py 20,000 fields) 385 -> 441 microseconds (770 -> 882 cycles).
Without the move it would have been 72 -> 642 in the worst case.  A vertical step: 6 -> 12 units (72 more cycles each).

**Re-fit** (pf/sim.py GRP and a by-path fit, then pfspan on the demo): PF_U_COL 6 -> 19, PF_P_COL 0 -> 9, PF_U_V 6 -> 12,
PF_P_V 0 -> 6, PF_U_SEG 14 -> 12 (a blank tile's set-up now saves 144 cycles), PF_P_SB 6 -> 2, PF_U_AL 20 -> 17,
PF_PAD_SEG 13 -> 7.  pf/sim.py: no move 6,760, column step 6,440 (one number with any blank cells and tiles, aligned or
not), vertical step 6,274-6,279; pfspan (demo, 3,000 fields each of right, left, none, down, the host's own): 6,774,
6,774, 6,774, 6,770-6,776, 6,774, the lock held.  The worst case's units are now at most 19 + 17 + 4 x 12 + 140 = 224 (all
blank, aligned), below the 256 a byte holds (an intermediate fit with the copy not yet moved overflowed: 274).

**Bytes**: free at the top 49 -> **246**, plus 10 in the engine's gap G1 (`pf_g1free`, before pf_target's fixed address).
New tables went into the gaps G3 and G4 (cz_3, cz_4, cj_v16m) and the page &8E where pf_tabv was (c3_*; `pi_w` moved to
the top to make room).

### The tail and N1

- pf/sim.py walk, 20,000 fields (same walk): the tail 304-9,694 cycles, mean 2,827 -> **298-9,472, mean 2,592**.
- The edge test's t-h5 scenario (seed 305, particles 0.5, osc/walk/vfast; 60,000 fields each, the edge test's emulator,
  without the oracle: `build/min/stage/s21/n1run.py`, elkx lspan), before -> after:

| | before | after |
|---|---|---|
| fields displayed late (N1) | 74 | **14** |
| the longest tail (`PF_TAIL` to `pf_fr_end`) | 10,247 | **9,675** |
| the tail's mean | 2,519 | 2,391 |
| the tail with a vertical step and a square: mean, longest | 7,981, 10,247 | 7,766, 9,675 |
| after the window to the interrupt's RTI: longest | 13,878 | 13,208 |
| ... 99.9th percentile | 12,622 | 12,050 |
| ... spans over 12,000 cycles | 181 | 66 |

(The scenario runs in real time, so the two runs drift apart: the counts of each path differ by a few per cent.)  N1 is
not gone: the worst after-window span is still above the ~12,400 cycles there are, from a tail with a vertical step and
a square plus `sp_field` with particles; what is left is the tail's vertical step (about 6,500) and `sp_field`'s `kp_forget`.

### Checks (the installed image)

- `pf/sim.py 20000 7`: walk, `KMASK=12`, `NEAR=1`, the corner (`X0=255 Y0=255`): 0 wrong; slot 6,760 / 6,440 /
  6,274-6,279.  `pf/sqcheck.py`: 65,536 squares 0 wrong.  `pf/memcheck.py 3000`: only the stack and the ULA at start-up.
- `harness/pftb.mjs` twelve runs of 20,000 fields (walk; KFIX 0, 2, 1, 8, 4, 10, 9, 6, 5; the corner; FPGA=1): 0 fields
  with ring errors, 0 wrong pictures of 3,999 each, every field `pal 29/712 exit 158/8`; the marker read at h 200-344 as
  before.
- The game: `min/strict/gate.sh` PASS (3,000 loops identical to the oracle); `kbtest` with build/min/elkx 73/73 (the
  grind gate's default `build/min/grind/elkx-kb` fails 53 of 73 on the build before as well: a stale emulator, not this
  change); the grind gate's elkrun step fails at loop 0 on zero page &93/&94/&A4/&A5/&B0-&B3 **identically on the build
  before** (it did in section 20's full run's log too): the trace or that step is out of date, not this change.
- The whole recording in real time (`min/h/elkrun.mjs`, PIC=50, elkx lspan pf_slot -> the engine's setup_frame by path;
  `build/min/stage/s21/full-new/`, and the build before for comparison in `full-old/`): no stop; pictures 1,963 checked, 0
  wrong (before: 2,000, 0); every locked field `pal 29/712 exit 158/8` (the unlocked ones the 174 jumps' restarts and
  start-up, about 21 a jump as before); the slot pf_slot -> setup_frame: no move 6,774, column steps 6,768/6,774,
  vertical steps 6,770-6,776, the rare 7,174/17,110/17,238 of jumps: the same set of lengths as the build before.
- Timing-neutral (build/min/tn/elkx, seed 1): **identical** to section 20's final build (`v/s4/tn.trace`) at all 115,570
  loops.

Not done / unverified: the vertical step's own per-cell patching (item 24); real hardware.

## 22. kp_forget on precomputed keys (2026-11-24)

Emulated Electron only (our elkx builds); nothing committed; elkgame untouched; the thunks unchanged (min/mkbanks.py,
min/mkgame.py pass).  Durable copy of the bank before: `sp/SP-before-kpkeys.bin` (md5 596d9b2e...).  **Installed**:
`sp/SP.bin` md5 0789c518c1e509516e028f46182f7483; the game rebuilt (`build/min/e`: GAME.rom and LOWIMG byte for byte as
before).  The build before: `build/min/stage/s22/e-before/`, `sp-before/`.  Runs and scratch: `build/min/stage/s22/`.

### What was built

- **Two key arrays** in the sprite bank, `kx` and `ky` (32 bytes each, by particle number, after `sp_hh`): kx is the value
  the old column test compared with the column's key (x's low five bits, x low's top three), ky the value the old
  vertical test formed before `SBC kf_c` (8 x half row + class).  kp_c and kp_s are as they were.
- **kp_forget** (sp/partf.6502) is two stride-1 loops with the step's key patched in as an immediate: column
  `LDA kx,X : CMP #key : BEQ hit : DEX : BPL` (**13 cycles a particle**, was ~38); vertical
  `LDA ky,X : SBC #K : CMP #n : BCC hit : DEX : BPL` (**15**, was ~62; the SEC goes because the CMP that did not branch
  leaves C = 1, and the hit path ends with SEC).  A hit clears kp_c+2 of that particle (X x 8 by three ASLs).  The step's
  keys (the column's key turned five, K and n from w_y and the steps, up and down) are worked out exactly as before.
- **No sentinel**: every byte is a possible key (kx is any byte; ky - K < n with K = &FF or &FE takes &FF), so there is
  no "none" value.  The fallback: a particle's keys are only promised right while its kept bits are not 0, and a hit on
  a particle with none clears 0 to 0, which changes nothing.  The particles forgotten are therefore exactly the old
  ones in every case (a particle cleared by the column scan may be "hit" again by the vertical one, at no effect).

### Where the keys are set: untimed, not in the units

The units' slack was measured first (min/h/pcal.mjs, both builds): every way through a unit is 1,035 cycles; the step's
ways (`kt_step`, with and without background) have **pad 0** (KP_STEP = 0): the step is the longest way.  The slots
around them: slot 6's two units have 12 cycles of pad (KP_S6), slot 8's 76, slot 7's 246.  So even 6 cycles more in a
step would break slot 6; the cheapest store (an index and two `STA ,Y`) is over 14, and working out ky in the step is
about 30 more.  The keys therefore do **not** go in the timed code.

Instead `kp_keys` (sp/partf.6502), called by `sp_field` every time before its step, works out the keys of exactly the
particles stepped since it last ran, from kp_s.  A particle's place and whether it has a kept pixel change only in its
own step (st_rm moves the last particle into the place being stepped; a made particle has no pixel until its first
step; a displaced one has none).  A pass steps from the last particle down (the next is kp_left - 1, and kp_idx =
8 (kp_left - 1) always), and a pass begins only when the last has ended.  So with kf_ll = kp_left as kp_keys last found
it, and kf_np = passes begun since (counted by `ku_new`):
- no pass begun: particles kp_left .. kf_ll - 1;
- one: 0 .. kf_ll - 1 (the old pass's end) and kp_left .. kp_n (the new one's start); if they meet, every particle once;
- two or more: every particle (there has been a whole pass).
`kp_init` zeroes kf_np and kf_ll.  The work is at most the particles stepped (or every particle, once).  Cost: 52
cycles, plus 67 a particle (kx 19, ky 33 with the `EOR : AND #&F8 : EOR` merge of the class, the loop 15).

**The only timed change**: `INC kf_np` in ku_new (6 cycles), with KP_NEW 418 -> 412, so the unit is the same length
(pcal: every way 1,035; pslot_t: 780 slots, 0 not of their length).  The KD 412 pad is 2 bytes longer than KD 418's,
so the timed code grew 5 bytes against 3 free: sp/place.py moved KP_TB &B7AD -> **&B7AA**, same block order, tcheck 0
wrong.

Found during the runs: in the edge test sp_field runs in only 44,117 of 60,000 fields (a playfield frame sometimes
takes two fields), so kp_keys sometimes catches up on 10-30 particles; the first version also worked out overlapping
ranges twice in the one-pass case (up to 55 records, sp_field 5,848 in t-h5).  The "if they meet, every particle once"
rule fixed that (3 bytes).

### Cycles (py65, bare 6502; everything kp_forget reads is the bank's, so these are Electron cycles)

| kp_forget | before | after |
|---|---|---|
| 32 live particles, diagonal (column + two vertical steps), none hit (the old worst) | 3,360 | 1,033 |
| 32, column only / vertical only, none hit | 1,335 / 2,053 | 507 / 553 |
| 32, diagonal, every one hit by both scans (the new worst) | 2,144 | 2,189 |
| sp/kftest.py's 20,000 random cases: worst, mean | 2,854, 727 | 1,465, 404 |

Plus kp_keys in every sp_field: 52 + 67 a particle stepped since the last one (5 steps: 397; a full catch-up of 32:
2,206).  The new worst (every particle hit twice) is a contrived case (32 particles in one byte column and in the
cells the vertical step takes); a column hit that set ky out of range would cut it to about 1,700, for ~10 bytes.

### N1 (t-h5: seed 305, particles 0.5, 60,000 fields, `build/min/stage/s22/n1run.py`, edge test emulator)

| | before | after |
|---|---|---|
| fields displayed late | 14 | **0** |
| after the window to the RTI: longest | 13,208 | **11,850** |
| ... 99.9th percentile | 12,050 | 11,308 |
| ... spans over 12,000 / over 11,000 | 66 / 690 | **0** / 163 |
| ... mean | 2,945 | 2,841 |
| sp_field (pf_fr_end to the RTI): longest | 4,444 | 4,358 |
| ... 99.9th percentile, mean | 4,286, 1,519 | 4,068, 1,362 |
| ... with a step (kp_forget): mean | 2,114 | 1,736 |
| ... without: mean, longest | 496, 846 | 713, 1,264 (kp_keys) |

(The before rows equal section 21's run field for field.)  With the oracle (`etrun.py --seed 305 --particles 0.5
--fields 60000`, both builds, `etclass.py`): **no wrong byte caused by a particle** in either (no P5); before 5 N1
events and 34 display-mismatched fields, after **none** and 0; the other classes (H*) are the known plot holes, about
the same counts.

The whole recording in real time (LSPAN on the sprite bank's gate, both builds; the games drift apart after loop
4,456 because the timing differs): sp_field longest 3,894 -> 3,912, 99.9th percentile 2,842 -> 2,440; with a step
mean 1,093 -> 1,076, without 396 -> 536.  So in the real game the worst sp_field is not lower: the catch-ups after
two-field frames eat what the loops save.  The gain is in the step fields' spread, which is what N1 needed.

### Bytes and the hot set

kx, ky 64 bytes; kp_keys about 75; kp_forget about 20 shorter; mkvars: kf_np, kf_ll in place of kf_c, kf_h, kf_n.
`sp/mksp.py` HOTBYTES 3,490 -> **3,330**: hot set 34 images of 24 pairs (3,088 bytes; was 31 of 22, 3,263), coverage
of the recording's plotted bytes **90.7% -> 89.7%**.  Free: 4 bytes in the untimed area (was 10), 1 in the timed (was 3).

### Fields (8,000 loops of build/min/loopkeys.bin, real time, PIC=0)

Before 25,674, after **25,716 (+42, +0.16%)**; the same game (the player's place first differs from the oracle at loop
4,456 in both).  The cost: kp_keys runs every field (about 67 cycles a particle step, ~19 steps a loop), where the old
kp_forget cost only in fields with a step; and the smaller hot set.

### Checks (the installed image)

- `sp/kftest.py 20000 8000` (new): A, 20,000 random tables and steps (column left/right, 1 or 2 vertical steps up/down,
  diagonals, keys wrapping, particles on, next to and off the cells taken), old kp_forget against new: **0
  differences** (28,676 kept pixels forgotten); B, 8,000 fields of the real units on both builds (requests, loop counts,
  0-20 units between sp_fields, random moves): every live particle's keys right after kp_keys, tables, kept pixels and
  screen identical: **0 differences**.
- `sp/ktest.py` 4,000 spans and RW 4,000 (82,844 rewinds) 0 wrong; `sp/lwtest.py` 842 addresses 0 wrong; `pslot_t` 780
  slots 0 not of their length; `pstep_t` 2,000 and `pmake_t` 1,800 0 wrong; `sp/tcheck.py` 0 wrong; pcal: every way
  1,035, slots 1,130 / 832 / 1,194 / 6,656.
- Timing-neutral (build/min/tn/elkx, seed 1) against section 21's `tn-new/tn.trace`: **identical at all 115,570
  loops**.
- Whole recording (`min/h/elkrun.mjs`, PIC=50, LSPAN): no stop; pictures 2,041 checked, 0 wrong; displayed 102, 0 wrong;
  every locked field `pal 29/712 exit 158/8`; slots 1,130 x326,318, 832 x210,850 and the keyboard's x115,468, 1,194
  x326,318, the long slot 6,656 x267,805, each one length.
- `kbtest` (build/min/elkx) 73/73; `min/strict/gate.sh` PASS.

Tools changed: `min/edgetest/etlib.py` (ET_E, ET_SYMS: another build's images and syms.json, for the run before);
new: `sp/kftest.py`, `build/min/stage/s22/n1run.py` (SPSYMS, SPMARKS: sprite-bank marks in the sp_field span),
`build/min/stage/s22/kklog.py`.

Not done / unverified: real hardware; the per-field kp_keys cost could go into the long slot's burnt time (6,656 cycles,
fixed length) in fields where the playfield does not step, which would take it off both sp_field and the foreground,
but it would need kp_keys made fixed-time and about 60-80 bytes; the column-hit ky trick above.

## 23. The particles' timed units ground down; the keys stored by the step; kp_keys gone (2026-11-24)

Emulated Electron only (our elkx builds); nothing committed; elkgame untouched; the thunks unchanged (min/build.sh:
GAME.rom, LOWIMG, LOADER.bin, THUNKS.bin, PF.bin byte for byte as before; only SP.bin differs).  Durable copy of the
bank before: `sp/SP-before-unitsqueeze.bin` (md5 0789c518...).  **Installed**: `sp/SP.bin` md5
0dab9a83d49929bf0f1acdf71489f9ba (and build/min/e).  The build before: `build/min/stage/s23/e-before/`, `sp-before/`,
its sources `src-before/`.  Runs and scratch: `build/min/stage/s23/`.

### Cycles freed, way by way (own length = 1,035 less the pad, pcal; the unit stays 1,035, every slot its length)

| way through a unit | before | after | change |
|---|---|---|---|
| a step (the worst way) | 1,035 (pad 0) | **1,011 with the keys stored** (pad 24) | ground 62 quicker; 38 of it spent on kx (9) and ky (29) |
| ... left up or down (st_rm) | 989 | 1,011 (pad 24) | +22: the keys computed before the test (9) and moved with the last particle (st_rm +20), less the grind |
| ... left across | 923 | 931 | +8 (same) |
| ... died | 857 | 861 | +4 (same) |
| a particle made | 1,021 | 1,017 | -4 (kp_n8 gone) |
| a pass begun | 623 | 609 | -14 (kp_idx, kp_n8 and `INC kf_np` gone) |
| nothing due, held, a request's halves | as before | as before | |

So the worst way is now 1,011 (the step and the up/down leaving tie), **24 cycles under the unit** after paying for
the keys; without the keys the step would be 973 (62 freed).

Where the step's 62 came from (bare 6502 cycles, the step's own way):
1. **The particle by its number** (10): `LDY kp_left : BEQ : DEY : STY kp_left : LDX x8,Y` in place of kp_idx
   (`LDX kp_idx : TXA : SEC : SBC #8 : STA kp_idx : DEC kp_left`).  The particle stepped is always kp_left - 1 (the
   old kp_idx = 8 (kp_left - 1) invariant), so kp_idx went, and with it kp_n8 (st_rm and kp_make no longer keep it;
   `x8`, 32 bytes, gives 8 x n).
2. **The colour's cycle by table** (10): the gravity index is now (type AND &18) + below-water (it was AND &10), so a
   third interleaved table `kp_cyc` (1 where type bit 3 is set) replaces `STA st_ty : AND #8 : CMP #8 : LDA st_ty :
   ADC #0`, and the merge after it uses the original type (the high bits are the same).  The colour is worked out
   before gravity, where C = 0 is known (the index's `ADC #0`), so it needs no CLC; gravity keeps its one.
3. **Known carries** (4): the move down after the column test runs with C = 0 (KMOVE0, no CLC); the column test
   subtracts `cl_xm` = cl_x - 1 with the C = 0 the rotation leaves (no SEC).
4. **The cell address** (22): the column's part is folded in at the column test: E = column-in-clip + cl_c (the
   clip's first cell's low byte / 8; E < 128) turned three left (its low five bits x 8 in bits 3-7, its top two in
   bits 0-1).  After the row test: `LDA st_e : ADC r576l+6,Y : STA st_al : AND #7 : ADC r576h+6,Y : ADC cl_pa+1`, the
   ring wrap, and the line merged into the low byte by `EOR st_al : AND #7 : EOR st_al`.  One carry chain, where the
   old code carried three 16-bit additions through memory (121 -> 99 cycles with the stores).
5. **The pixel's mask by one lookup** (5): `kp_ptx` by (x low AND &10) OR colour (left pixels at 0-7, right at 16-23,
   kc_amod in the gap) instead of a balanced branch.
6. **Background and put** (8): the mask kept in Y, the "met background" way falls into the put (`LDA #1 : STA life :
   LSR A`), and the step's pad box (kt_step) is inline after the screen store: no `JMP kt_step`.
cl_c, cl_xm and cl_r4 are worked out in `kp_clpa` (untimed, ~20 cycles, whenever the clip changes; its call moved to
after cl_r is made).

### The keys in the step

- **kx**: the value the column test already forms before turning it (`EOR x low : AND #&1F : EOR x low`): `LDY kp_left :
  STA kx,Y` (9), before the column test.
- **ky**: after the address, from the row in Y: `TYA : ASL : ASL : ADC cl_r4 : EOR x hi : AND #&F8 : EOR x hi : LDY
  kp_left : STA ky,Y` (29): ((row + cl_r) x 4) AND &F8 is 8 x half row, and x's low three bits the class: exactly what
  kp_keys computed.
- **st_rm** moves the last particle's keys with its record (`LDX kp_n : LDA kx,X : STA kx,Y : ...`; X and Y then
  become 8 x n and 8 x i through x8).  A made particle has no kept pixel until its first step, a displaced one is
  cleared, kp_forget's hits clear: so a particle's keys are right whenever its kept bits are not 0, as before.
- **kp_keys, kf_np, kf_ll and their bookkeeping are gone** (sp_field no longer calls anything before its step).
- kx, ky and x8 moved to a fixed place after the plotter's loops (&8600: none may cross a page, tcheck lists them);
  the colour tables' palettes (ct_p) moved there from page &80 to make room for the new step tables.

### Bytes and the hot set

partf.6502 344 -> 241 bytes (kp_keys 112 gone; kp_clpa +18; kp_forget's hits by x8, -8); timed code 1,963 -> 1,949
(including the step's inline pad); new: x8 32, kp_cyc and the wider tables +18 in page &80, ct_p +16 in the general
area, 4 spare bytes before &8600.  Net about 65 bytes to the images: **HOTBYTES 3,330 -> 3,394** (sp/mksp.py): 33
images of 23 pairs (3,162 bytes), coverage of the recording's plotted bytes **89.7% -> 90.0%** (90.7% before section
22).  Free: 6 bytes untimed, 3 in the timed area; page &80 3.  The game bank, playfield bank and cold area untouched.

### sp_field and N1 (t-h5: seed 305, particles 0.5, 60,000 fields, `build/min/stage/s22/n1run.py`)

| | before (section 22) | after |
|---|---|---|
| fields displayed late | 0 | **0** |
| after the window to the RTI: longest | 11,850 | **11,794** |
| ... 99.9th percentile, mean | 11,308, 2,841 | **10,992**, 2,753 |
| ... over 11,000 | 163 | **58** |
| sp_field (pf_fr_end to the RTI): longest | 4,358 | **2,348** |
| ... 99.9th percentile, mean | 4,068, 1,362 | **2,160, 1,140** |
| ... with a step (kp_forget): mean, longest | ~1,750, 4,358 | 1,480, 2,348 |
| ... without: mean, longest | 712, 1,264 (kp_keys) | **513, 882** |

(The before run is section 22's field for field.)  With the oracle (`etrun.py --seed 305 --particles 0.5 --fields
60000`, `etclass.py`; the edge test's syms.json remade by `min/edgetest/mkdrv.py` for the new bank, the old one kept in
`build/min/stage/s23/et-before-files/`): **no wrong byte caused by a particle** (no P5) in either; display-mismatched
fields 0 in both; the other classes are the known plot holes (H1-H4) at about the same counts (291 events after, 276
before; the before run also has 3 N-stale events, the after none).  Note: a first after-run made with the old
syms.json gave nonsense (the edge emulator reads the sprite bank's variables by address): remake syms.json after any
change of the sprite bank's layout.

The whole recording in real time (LSPAN, `build/min/stage/s18/run.sh`): sp_field (ss_f, the gate's JSR to RTS):
longest **3,912 -> 1,910**, 99.9th percentile 2,440 -> 1,434, mean 855 -> 755 (both builds run the same way,
`full-old/`, `full-new/`; the games drift apart after loop 4,456, so the whole-run field counts are not compared).  The
catch-ups after two-field frames that held section 22's real-game worst at ~3,900 are gone with kp_keys.

### Fields (8,000 loops of build/min/loopkeys.bin, real time, PIC=0)

Before 25,716, after **25,602 (-114, -0.44%)**; the same game (the player's place first differs from the oracle at loop
4,456 in both).  (Section 22's own before was 25,674: the keys now cost less than nothing against it.)

### The picture count (why sections 21 and 22 checked ~2,000 pictures where earlier ones checked ~16,000)

Not a regression: **the PIC setting**.  elkrun takes a picture when the window has been at its target for two loops
and at least PIC loops have passed since the last; its default is PIC=5, which the earlier gates used (section 18's
`run.sh` sets no PIC: 15,906-16,885 pictures); sections 21 and 22 ran with PIC=50 (as they say), which caps the count
at 115,570 / 50 = 2,311 (1,963 and 2,041 were checked).  The grind gate (`min/grind/gate.sh`) also uses PIC=50.  Run
here at the default PIC=5: **16,997 pictures, 0 wrong** (the build before, the same way: 16,943, 0 wrong).

### Checks (the installed image)

- `sp/kftest.py 20000 8000`: A 0 differences (28,676 kept pixels forgotten; the keys now written by the test as the step
  stores them), B 8,000 fields of the real units, the keys of every particle with a kept pixel right after its units
  (141,009 checked; no kp_keys), tables, kept pixels and screen identical to the build before kp_keys: **0
  differences**.  B against section 22's build (`kftest.py 1 8000 build/min/stage/s23/sp-before`): 0 differences (A's
  one "difference" there is that build's stale kx array, which kftest does not fill: not a fault).
- `pstep_t` 2,000 steps 0 wrong (now also checks the stepped particle's kx/ky, and that a particle taken out leaves the
  last one's keys in its place: 743 such); `pmake_t` 1,800 0 wrong; `pslot_t` 780 slots 0 not of their length;
  `sp/tcheck.py` 0 wrong; `sp/ktest.py` 4,000 and RW 4,000 (82,844 rewinds) 0 wrong; `sp/lwtest.py` 842 0 wrong.
- pcal (UNIT=1035): every way 1,035; slots 1,130 / 832 / 1,194 / 6,656.
- Timing-neutral (build/min/tn/elkx, TN="1 30") against section 22's `tn-new/tn.trace`: **identical at all 115,570
  loops**.
- Whole recording (real time, run.sh: PIC=5, LSPAN): no stop; **pictures 16,997 checked, 0 wrong**; displayed 849, 0
  wrong; every locked field `pal 29/712 exit 158/8`; lockr 168 360; slots 1,130 x334,534, 832 x219,027 and the
  keyboard's x115,507, 1,194 x334,534, the long slot 6,656 x274,670, each one length; after a step 101 lengths, each
  250 + 12 X.
- `kbtest` (build/min/elkx) 73/73; `min/strict/gate.sh` PASS.

Tools changed: `min/h/pcal.mjs` (UNIT: the unit's length kept, the pads fitted to it), `min/h/pcases.mjs` (a forced step
is particle kp_left - 1), `min/h/plib.mjs` (kp_n8/kp_idx optional), `min/h/pstep_t.mjs` (left = i + 1; checks the
keys), `min/h/pmake_t.mjs` (kp_n8 optional), `sp/kftest.py` (works on builds with or without kp_keys; NEW=dir),
`sp/tcheck.py` (the new tables' bases), `sp/mkvars.py` (cl_c, cl_xm, cl_r4, st_e; kp_n8, kp_idx, kf_*, st_dc, st_ah,
st_m gone).

Not done / unverified: real hardware; the 24 cycles now free in every unit buy nothing yet (the units and slots keep
their lengths: a sixth unit a field would need ~400 cycles); make, the openings and the request dispatch were only
trimmed where it fell out (kp_n8), not ground; `sp/kftest.py`'s part A no longer exercises a unit's key store (B and
pstep_t do).

## 24. The keys' summary and the few-keys way's keys worked out in slot 7 (2026-11-24)

Emulated Electron only (our elkx builds); nothing committed; elkgame untouched; the thunks unchanged (min/mkbanks.py,
min/mkgame.py pass).  Durable copies before: `sp/SP-before-kbdslot.bin` (md5 0dab9a83...); the game build before
`build/min/stage/s24/e-before/`, the sprite bank's build `sp-before/`, the sources touched `src-before/` (and
`tree-start.tar`).  **Installed**: `sp/SP.bin` md5 e48d4d01d82691b27606c041dbc83ffa; the game (`build/min/e`) GAME.rom
82b4e0a0ae7735b6017d69e168f6a499, LOWIMG 453cb074953f3d54a9adb1788a1c08b0 (PF.bin as before).  Runs and scratch:
`build/min/stage/s24/` (`v/b0` the build before, `v/k1` this one: each with its 8,000-loop profile `prof/` and k1's
timing-neutral `tn.trace`).

### What moved

Section 20's per-instruction profile priced `process_keys` at about 280 foreground cycles a loop, 116 of them the
summary (fifteen ORs of `KB_BUF`, 1 MHz main memory) and 103 the key tests.  The design agreed with the user: slot 7's
keyboard way, which burnt 260 cycles of pad after low's `lw_kbd`, works these out once a read, and the game reads
the results.

**The slot** (`sp/part.6502`: `ss_7k` is now `JSR LW_KBD : JMP kp_kbd`; `kp_kbd` is a new timed block, `#BLOCK keys`,
ending with the keyboard way's pad `KBOX KP_S7K`).  Straight-line, no branch (only the pad's own DEY loop), writing three
bytes of main memory (`pf/ipc.6502`; the game reads them, and the sprite bank is not paged in when the game runs):
- **KB_SO** (&2F5E), the summary: high four bits = (column 13 AND 6) OR columns 0-2, 5-10, shifted four left (the
  shift drops the columns' unused high bits); low four = (columns 3 OR 4 OR 11 OR 12) AND 9.  The two halves are
  kept apart because the game must take them on either side of its `BIT kb_fire` (below).
- **KB_PK** (&2F5F), the eight keys the few-keys way tests, down, in its order, bit 7 to 0: 37 L (column 4 bit 2), 36 P
  and 35 P (both column 3 bit 1: the one key is put in two bits), 34 W (11/1), 33 Q (12/1), 31 S (11/2), 21 ; (3/2),
  20 O (4/1).  Built by a 15-byte interleaved table indexed by (column AND 6): columns 3 and 4 by X and Y, then 11 and
  12 (`kb_tk`, inside the block; `sp/place.py` keeps it in one page, `sp/tcheck.py` knows its bases).
- **KB_PKH** (&2F2E, `KB_PREV`+14), those held: the new KB_PK AND the KB_PK it replaces.  (The design said "keep the
  previous packed byte, held = down AND previous"; storing the AND itself is the same thing and saves the game the
  AND.)

Cost on the Electron: **196 cycles of the 260 the pad had** (with the JMP; 22 main-memory accesses), so `KP_S7K` 260
-> **64**: the keyboard way is still exactly 832 cycles from the inter-bank area's JSR (864 in the field).  The
double-buffered `lw_kbd` fallback was not needed.  On a bare 6502 `kp_kbd` with its pad is 220 cycles every way
(`build/min/stage/s24/kbdx.py`, below).

**The game** (`min/exile.6502`, `process_keys` under `IF MIN`):
- The summary: `LDA KB_SO : CMP #$10 : BCS pk_all` (a key in another column) `: BIT kb_fire : BMI pk_all : AND #$0F :
  BNE pk_all` (bit 0 or 3 of a movement column) `: LDA KB_PK : BEQ` (no key: out).  The game still tests `kb_fire`
  itself (it changes it).
- **The few-keys way**: KB_PK in A, one `ASL A : BCC next` a key (5 cycles for a key not down); a key down is
  `LDX #k : JSR pk_dn8 : LDA pk_t`.  `pk_dn8` (6 + 18 bytes of mask table by X) stores A in `pk_t`, makes C from the
  key's bit of KB_PKH (`LDA KB_PKH : AND pk_hm-20,X : CMP #1`) and falls into `pk_down`, so the key's function returns
  straight to `process_keys`, whose `LDA pk_t` takes A back: **the stack is exactly as deep as before** at every
  function (a `JSR pk_dn8 : ... JSR pk_down` would have put two bytes more on it, and functions under these keys save
  the stack pointer in zero page).
- **The every-key way** (3% of loops) takes the eight keys the same way (KB_PK, saved in `pk_t` around the column
  tests of 32 and of 30-22), and the other 29 by their columns as before.  `pk_b`, `pk_q` and the three `BIT pk_q`
  tests went.
- **V**: each `BIT pk_q` used to clear V at its place, so a key's function was entered with V as that left it.  To be
  exact by construction, not by argument, a `CLV` stands where each one stood (few-keys way: before 31 and before 21;
  every-key way: before 32, before 30, before 19); the BIT kb_fire stays where it was, so the five first keys see the
  same V as before on both ways (the summary's `LDA`/`CMP`/`AND` do not touch V).  A, N and Z at a function are
  overwritten by `pk_down`'s first `LDA`; X = the key; Y is untouched, as before; C = held.
- **The fallback** (no slot 7 since the last `process_keys`: `LSR KB_REQ` found the request): after its copy of the
  columns, `LDA KB_PK : STA KB_PKH`, so every key down counts as held, as before.  The slot still cannot write while
  `process_keys` runs (the request is set only at `pk_exit`).
- Start-up (`min/gfx.6502`): the loop that clears the columns now runs to 15, which clears KB_SO, KB_PK and KB_PKH too
  (same bytes of code).

### Cycles and fields

`process_keys` by part, 8,000 loops of `build/min/loopkeys.bin` in real time (pcprof of `min/grind/prof-cmp.mjs`;
`build/min/stage/s24/pkprof.py b0|k1`), 2 MHz cycles a loop:

| part | before | after |
|---|---|---|
| the age test (`LSR KB_REQ`, the copy) | 12.0 | 12.0 |
| the summary (pk_srv to the first key test) | 116.4 | **29.7** |
| the key tests | 103.2 | **55.8** (few-keys way 42.9, every-key way 12.9) |
| `pk_dn8` | - | 17.3 |
| the exit (`pk_exit` to its RTS) | 40.6 | 40.6 |
| **process_keys without pk_down** | **272.2** | **155.4 (-117)** |
| pk_down (not movable) | 30.5 | 30.8 |

| 8,000 loops, real time (PIC=0) | before (section 23) | after |
|---|---|---|
| fields | 25,602 | **25,517 (-85, -0.33%)** |
| foreground cycles a loop | 38,143 | **38,010 (-133)** |

(The two runs play the same game: both part from the oracle's trace by the same 325 bytes at the last loop, as before.)
The foreground saving is a little more than process_keys' own 117 cycles (the rest is noise and placement; the hot set
lost 0.4 points of coverage, which on section 17's rate costs about 8-10 cycles a loop and is inside these figures).

### Bytes

- **Sprite bank**: the timed code 1,949 -> 2,079 bytes (`kp_kbd` 120, its table 15, the JMP and the pads' changes),
  KP_TB &B7B6 -> **&B737** (sp/place.py, new block order open1 make open2 new out unit keys); paid from the hot set:
  **HOTBYTES 3,394 -> 3,270** (`sp/mksp.py`): 33 images of 22 pairs (3,048 bytes; was 33 of 23, 3,162), coverage of the
  recording's plotted bytes **90.0% -> 89.6%**.  Free: 3 bytes untimed, 0 in the timed area (was 6 and 3).  New variable
  `kb_p` (sp/mkvars.py).
- **Game bank**: 19 -> **23 free** (process_keys and pk_down's surroundings 878 -> 874 bytes: the summary's 83 bytes
  became 15, the eight column tests' 152 became 11 a site and pk_dn8 with its table, pk_b/pk_q and their tests went).
- `low`: unchanged (a comment).  Cold: the start-up's `LDX #15` (same size).  Main memory: the three bytes above.

### How "nothing the game does has changed" was shown

- **Timing-neutral** (build/min/tn/elkx, `TN="1 30"`, `build/min/stage/s24/tn.sh k1`) against section 23's
  `tn-new/tn.trace` (the build before): **identical at all 115,570 loops**, no byte left out.  The recorded keys are
  given as the slot would leave them: `min/h/keys.mjs` now also writes KB_SO, KB_PK and KB_PKH (its `kbsum`, `kbpack`)
  for a build that has them (`pk_dn8` in its symbols), from the columns it writes, KB_PKH from the packed columns before.
  So this proves the game's use of the three bytes; that the slot makes them as `kbsum`/`kbpack` do is shown below.
  (The recorded run answers the request itself, so the fallback is not met in it: `kbtest`'s forced cases cover that.)
- **The slot**: `min/h/pslot_t.mjs` (extended: KB_SO, KB_PK, KB_PKH checked against `kbsum`/`kbpack` of the columns
  read and a random KB_PK before; half the random keys now from the movement columns): 780 slots (and again 2,340, 180 of
  them the keyboard's), **0 not of their length**, every keyboard slot 832 cycles, 0 wrong bytes.
  `build/min/stage/s24/kbdx.py` (new; py65 on the installed image): all 65,536 combinations of the low nibbles of
  columns 3, 4, 11, 12, with random other columns (high bits too) and old KB_PK: **0 wrong, one cycle count (220)**.
- **kbtest** (`min/h/kbtest.mjs`, build/min/elkx): **80 of 80** (the 73 as before and 7 new ones in which every loop
  finds the request still there and ages the columns itself: 63 such loops).  Extended: a key's calls are the sum of its
  two sites (`pk_dK` on the few-keys way, `pk_aK` on the every-key way); KB_SO, KB_PK, KB_PKH are checked at `pk_srv`
  against the columns there (761 loops, 0 wrong); and the carry each function is given is now checked (pk_down replaced
  by `PHP : PLA : STA function_table,X : RTS`): 505 calls, 0 wrong.  A mutant with the fallback's `STA KB_PKH` removed
  fails it (11 carries, 6 loops).  The build before also passes the extended test (73 of 73, 425 carries).
  Found on the way: kbtest counted a loop's calls from pk_srv to pk_srv; elkx stops at a breakpoint only at the end of
  its 32-cycle slice, and now the first key's call (and, on the no-key way, pk_exit itself) is nearer pk_srv than that,
  so calls landed in the wrong loop.  The calls are now counted from one return of `process_keys` to the next; the
  press is still made at pk_srv.  The latencies are as before ({1: 82, 2: 3} on the 73).
- `min/strict/gate.sh` PASS (3,000 loops identical to the oracle); the oracle's four images as `min/grind/oracle.md5`.
- The rest of the sprite bank (its timed code moved): `sp/tcheck.py` 0 wrong (914 instructions, 153 indexed accesses);
  `sp/ktest.py` 4,000 and RW 4,000 (82,844 rewinds) 0 wrong; `sp/lwtest.py` 842 0 wrong; `sp/kftest.py 20000 8000` 0
  differences; `pstep_t` 2,000 0 wrong; `pmake_t` 1,800 0 wrong.
- The edge test: `min/edgetest/mkdrv.py` re-run (27 of syms.json's 135 addresses moved; the old files in
  `build/min/stage/s24/et-before-files/`, the new in `et-new-files/`).  A 6,000-field t-h5 check (seed 305, particles
  0.5) of each build: only the known plot holes (before 20 events: H1 2, H2 5, H3 5, H4b 4, H4d 4; after 25: H1 5, H2 7,
  H2m 2, H3 5, H4b 4, H4d 2), no P5, display-mismatched fields 0 in both.  The runs are real time and the hot set
  differs, so the counts are not like for like.
- **The whole recording in real time** (`build/min/stage/s18/run.sh`: PIC=5, LSPAN; `build/min/stage/s24/full-new/`): no
  stop, 115,570 loops; **pictures 14,954 checked, 0 wrong**, 0 gap bytes; displayed 747, 0 wrong; 0 stores into `low`'s
  or the cold area's code from the banks; every locked field `pal 29/712 exit 158/8`, lockr 168 360; slots 1,130
  x337,874, 832 x222,503 and **the keyboard's 832 x115,371**, 1,194 x337,874, the long slot 6,656 x258,650, each one
  length.  (Real time plays its own game: 341,237 fields, 2.95 a loop, against section 23's 337,838 in its game; the
  player's place parts from the oracle at loop 4,456 in both; not a like-for-like figure, as section 23 said.)

### Files

Sources: `min/exile.6502` (process_keys, pk_dn8, pk_t, pk_hm), `min/gfx.6502` (start-up clear to 15), `min/low.6502` (a
comment), `pf/ipc.6502` (KB_SO, KB_PK, KB_PKH; the playfield bank's image is unchanged), `sp/part.6502` (ss_7k,
`#BLOCK keys`: kp_kbd, kb_tk), `sp/costs.6502` (KP_S7K 64), `sp/sp.6502` (KP_TB, by place.py), `sp/mkvars.py` (kb_p),
`sp/mksp.py` (HOTBYTES 3,270).  Tools: `sp/place.py` (the slots' one-page assertion is a constraint, not checked at its
trial address; kb_tk kept in one page), `sp/tcheck.py` (kb_tk's bases), `min/h/keys.mjs` (kbsum, kbpack; the three bytes
given with the recorded keys), `min/h/pslot_t.mjs`, `min/h/kbtest.mjs` (as above).  New in `build/min/stage/s24/`:
`tn.sh`, `p8k.sh` (as section 20's, for this directory), `pkprof.py`, `kbdx.py`.

### Not done, or uncertain

- The recorded run (and so the timing-neutral proof) never meets the fallback, since its harness answers the request;
  the fallback is covered by kbtest's forced loops (63) and by reading the code (two instructions).
- `kp_kbd`'s 196 cycles are the emulator's model of the 1 MHz accesses (22 of them), like every pad; real hardware not
  tried.  64 cycles of the keyboard way remain spare.
- The 124 hot-set bytes could come back by grinding `kp_kbd` (a loop over columns 5-10 would save 10 bytes for about 30
  of the spare cycles; the summary's temporary could go with a different split) or from elsewhere in the bank; not done.
- The edge test's 6,000-field check is a sanity run, not section 23's 60,000-field N1 measure.

## 25. Deferred sprites: stage 1 measured, stage 2 begun and stopped (2026-11-24)

The study's section 8 (`docs/deferred-sprites-study.md`): measure first (stage 1); build (stage 2) only if the re-estimated
saving is about 0.2 fields a loop or more on the first 8,000 loops. Emulated Electron only (our elkx builds); nothing
committed; elkgame untouched. **Nothing installed**: `sp/SP.bin` e48d4d01d82691b27606c041dbc83ffa and `build/min/e` byte for
byte `build/min/stage/s25/e-before` (checked at the end). Durable copies taken first: `sp/SP-before-defer.bin` (= the
installed image), `build/min/stage/s25d/e-before/`, `sp-before/`, `src-before/tree.tar` (every source touched). All work in
`build/min/stage/s25d/`.

### Stage 1, in brief (the study's section 9 has the tables)

| | the study's model | measured |
|---|---|---|
| a span's byte, fixed time (hot / sheet) | 30 / 45 | 24-26 / 40 bare, plus two 1 MHz screen accesses (about +3) |
| a cell row / a column-row of a span | 180 / 40 | 263-275 / 75-97 (every cell row stores all three loops' operands) |
| the planning of an operation (wanted row, clip, image, alive parts, record) | 450 + 900 an image, fixed time | about 2,000 a call (2,800 an erase-and-draw, 1,200 a region check), variable time |
| the logic outputs, exact | 120-270 a call | about 480 a call (Exile's own: 651); the fast path exact (timing-neutral: identical at 115,570 loops) |
| the wanted row's write | 125 | 350 a loop (0.82 rows a loop, main memory) |
| span work a loop that the long slot takes (simulation on the real per-operation workload) | 65-72% | 56% (the operations are big: mean 5,389 cycles, the player's 7,000-10,000 against an idle slot's 6,456) |
| **net saving, first 8,000 loops** | 0.46-0.52 fields a loop | **0.02 (as measured) to 0.11 (planning trimmed 40%, with the fast path)** |

Under the bar: stage 2 stopped. The order of events matters for reading what follows: the first re-estimate (with the
fast path costed by instruction count at about 250 a call) was 0.25, over the bar, so stage 2 was begun; the fast path,
once built and measured in the game, saves about 300 cycles a loop, not 1,900, and the estimate fell to 0.11.

### What stage 2 built before it stopped (staged, not installed: `build/min/stage/s25d/tree`)

A copy of the port's tree (`tree/`, which rebuilds the installed images byte for byte from the section-24 sources), with:
- `sp/dr.6502` (new): the deferred drawing. Wanted rows in main memory (`DR_W` &2B80, 16 bytes a slot, a sequence byte odd
  while written, a dirty byte; `dr_rec` from sp_po where the plot would have drawn); what is drawn of each slot (`d_*`) and
  a history of the window's places (32), also in main memory (the bank had no room); the operation (`dr_op`): the drawn
  image taken off where it is still alive (the columns every window since has held, and in each column the rows its class
  has held since, from the history's extremes, `dr_fold`/`dr_alive`), the wanted image drawn clipped to the region (the
  columns and cell rows the window and its step in hand both hold); the uncovered-part check after a region change
  (`dr_cover`); a planned queue for the next idle long slot (`dr_fin`, `dr_put`, `dr_xc`'s exact span costs) and a budget
  for the tail by its path (none after a vertical step, less after map squares).
- `sp/ex.6502` (new, in place of `sp/loops.6502` and `q_span`): the span in fixed time (hot upright, hot up-down, the
  sheet's both ways), balanced branches, the background's way storing the screen's byte back, no branch across a page
  (`tools/excheck.py`); `sp_plan`, the idle long slot running the queue then a burn the tail works out (three 12-cycle unit
  loops and a sled). `tools/xtest.py`: 1,500 random spans in py65, every byte against a model, the cost an exact function of
  the shape (residual 0).
- `sp/plot.6502`: `object_needs_redrawing` draws nothing (plotter_x &FF as the loop left it, then `dr_rec`); an unchanged
  object's strip or whole redraw (`p_un`) writes no row; the teleport's shrunk rectangle kept for the row; `q_locate`,
  `q_span` and the image set-up gone. `sp/po.6502`: the fast path (`fp_go`); the slots' old views in main memory.
- `min/low.6502`: the rewind `lw_iq` gone (the foreground no longer reads or writes the screen; `min/mkbanks.py` no longer
  reads `sp_rw`); `lw_sk`: when the playfield's tail is left out but a wanted row has been written, the sprite bank's
  `&8006` (`dr_tsk`) plans. `low` is 50 bytes shorter (&0400-&0552).
- **What it does**: `tools/dtest.py` (py65: the real sp_field and drawing against a model of the playfield's ring: columns
  zeroed when they leave and drawn when they enter, rows drawn when a class takes them; objects at and across the edges,
  out-and-back, runs, diagonals, double vertical steps; every byte of the region and the gap cells checked after every
  field): **0 wrong in 1,200 fields** (three seeds) with all the work drawn in the tail. In the game (all the drawing in the
  tail, one operation a tail, the playfield's tail run every field): **288 pictures checked, 0 wrong** over 2,000 loops
  (`min/h/elkrun.mjs` now waits a loop when the drawing has work in hand: 13 waits). That version is slow (4.0-4.5 fields a
  loop) and its interrupt runs late (N1: light outside the window in some displayed frames), as an unbudgeted tail must.
- **Timing-neutral**: the deferral's logic with the fast path (drawing switched off: `v/f1nd`) is **identical to section 24
  at all 115,570 loops**; with the drawing on, the unbudgeted tail overruns fields, and the run parts at loop 1,237 (the
  interrupt's length now changes where fields fall: a budgeted tail is needed for the proof, as the brief foresaw).

**Why it would not have passed even with the bar met:**
1. **Bytes.** The drawing as written is about 2,800 bytes of code plus 840 of spans and slot code, against about 1,600
   removed: the hot set fell from 3,270 bytes to under 1,000 (coverage about 55%) even with every table moved to main
   memory. The study's estimate was +300 to +500.
2. **Granularity.** Many operations are bigger than an idle long slot and a tail's budget together (a 16 x 32 sheet sprite's
   erase and draw is about 36,000 cycles in fixed time; with a small hot set most images are the sheet's). They need to be
   split across a window, which brings back the torn picture and needs every remaining span clipped again to the region a
   later step makes: not built. In the staged build such an operation is dropped and retried, and starves.
3. **The planning in the slot** would need an exact-cost (accounted or padded) form with its tables in bank RAM; the
   planning in the tail is the game's time, which is where most of the saving went.

### Measured on the way (useful whatever is done next)
- The exact fast path for the logic outputs in today's build (`build/min/stage/s25d/fp24`, the section-24 tree with `fp_go`
  and the places and sizes the drawing needs): 8,000 loops **25,700 fields, 38,294 foreground cycles a loop** against 25,517
  and 38,010: slower (it costs about 600 a call against Exile's 651, plus the fallback, plus 320 bytes of hot set). Not worth
  having. (Its timing-neutral run: identical to section 24 over the first 41,806 loops checked, after a fix: a first version took
  the width for the down axis when its flip sum left C clear, and parted at loop 2,127; the run to 115,570 was left going.)
- The fixed-time span costs above; the per-operation workload logs (`ana/ops8k.json`, `ana/opsall.json`); the per-call logic
  logs (`log/calls8k.txt`); `rec/sim4.py`.
- `min/h/elkrun.mjs`: `ELKCMDS` (a file of extra elkx commands after the start, e.g. the logging emulator's `mlog`/`mpt`),
  and the picture check's wait for a deferred drawing's work (only for a sprite bank that has `rg_ck`: no effect on the
  installed build). `tools/elkx-log` (`tools/mkelkx-log.sh`): elkx with `mlog FILE`, `mpt ID SLOT PC SPEC`, `mlogend`.

### Tests and gates
Stage 2's gates were not reached (nothing to install): no whole-recording real-time run of a budgeted build, no slot-length
calibration (the slot code was written, `sp_plan` and the hook in `ss_long` with `KP_LP` 548 -> 540, but never measured), no
edge test (its DESIGN oracle would need a reference for deferred drawing), no kbtest/ktest/lwtest/kftest runs on the staged
images. `ktest`/`lwtest` no longer apply to the staged tree (the line loops and the rewind are gone). The installed build's
tests are as section 24 left them.

### Files
`build/min/stage/s25d/`: `tree/` (the staged tree: `sp/dr.6502`, `sp/ex.6502`, `sp/plot.6502`, `sp/po.6502`, `sp/sp.6502`,
`sp/part.6502`, `sp/mkvars.py`, `sp/costs.6502`, `sp/tcheck.py`, `min/low.6502`, `min/mkbanks.py`), `fp24/` (today's tree with
the fast path), `v/` (snapshots: `a2` the drawing in the tail, `f1` with the fast path, `f1nd` the same with the drawing off
and its timing-neutral trace, `fp24`), `tools/` (`dtest.py`, `xtest.py`, `excheck.py`, `dbg.py`, `snap.sh`, `tn.sh`,
`mkelkx-log.sh`, `elkx-log`), `ana/` (`calls.py`, `ops.py`, `grp.py`), `rec/` (the slot recorder on this build: `f8k.bin`,
`fall.bin`; `sim3.py`, `sim4.py`), `log/`, `prof/`, `proto/` (the first span prototype), `e-before/`, `sp-before/`,
`src-before/`.

### Not done, or uncertain
- The planning was not trimmed (it could perhaps lose 40%: the D table and wanted rows in bank RAM, fewer region checks);
  that alone does not reach the bar (0.09 by the simulation).
- One pass over the union of a move's two rectangles was not built; in fixed time it is worth about a quarter of a pair's
  span work (in s25's foreground terms it was a wash).
- The deferral would remove the edge test's H1-H4 holes by construction and the rewind; the model test shows the
  bookkeeping is exact, but no budgeted build was run through the edge test. If those holes ever matter more than speed,
  this is the design that removes them, at the bytes and the foreground cost above.
- The game's own view for the logic outputs (the study's suggestion) was not tried, as decided.
- Real hardware.

## 26. The per-image plot set-up trimmed (worklist item 16); the one-pass move measured and not built (item 5) (2026-11-24)

Emulated Electron only (our elkx builds); nothing committed; elkgame untouched.  Only the sprite bank changed: the game
bank, `low`, the thunks and the playfield bank are byte for byte section 24's (min/build.sh: GAME.rom 82b4e0a0...,
LOWIMG 453cb074...).  Durable copy before: `sp/SP-before-setup.bin` (= section 24's, md5 e48d4d01...).  **Installed**:
`sp/SP.bin` md5 26fbf9bb80e8627ba78302d811ac4b29 (and build/min/e, build/sp).  Runs, the sources before (`src-before/`),
the section-24 build (`e-before/`, `sp-before/`) and scratch: `build/min/stage/s25/` (an earlier attempt there was
abandoned and reverted first; `apply.py` re-applies this section's edits to the section-24 sources, and the result was
checked byte for byte against the trial build `v/b3`).

### Item 5, the one-pass move: measured, not built

Every image the plotter drew in loops 0..7,999 was logged at `q_all` (a scratch emulator whose `plog` also reads main
memory, `s25/elkx-plog/`; a temporary `PLOGX` in `min/h/elkrun.mjs`, since removed), with each image's bytes taken from
SP.bin:
- 12,919 images, 6,296 unplot/plot pairs (0.79 a loop): **99.0% of the plotted area is in pairs**, and nearly all pairs
  overlap: the union is 0.64-0.70 of the two rectangles (same image, both hot: 4,130 pairs; different images, both hot:
  1,523).  The commonest moves: (0, 0) (a new sprite in the same place: 758), one line up or down (933), one byte column
  across (704).  No hot image byte has its top bit set, so old exclusive-or new would be exact.
- A cost model (`s25/model.py`), calibrated on the profile (it gives 3,491 cycles a loop for the hot line loop against
  about 3,480 measured; 18.68 column steps and 4.20 cell rows a loop, as measured): a span costs about 100 cycles to
  enter, 151 a cell row and 31 a column step, plus 12 a zero byte and 26 any other; the one-pass loop (`LDA old,Y : EOR
  new,Y : BEQ : EOR scr,Y : BMI : STA scr,Y`) 16 / 30 a byte, about 185 a cell row and 45 a column step.
- One pass over the intersection, with the old-only and new-only parts drawn by the existing loops (up to five spans):
  the byte work falls 2,024 -> 1,434 cycles a loop, but the extra spans' cell rows and entries give most of it back:
  **241 cycles a loop before set-up** (214-398 over the guesses for the new loop's overheads).  By the number of strips
  needed: pairs needing 3 or 4 (0.36 a loop) lose (-81 together); pairs needing 0-2 (0.34 a loop) gain +321.
- Set-up: both images' set-ups are still needed, plus saving the old image's results, the partition and each span's
  parameters: about 250-450 cycles a pair taken and 60-140 a pair checked.  Net, before the hot-set bytes (about 450
  bytes of code, about 1.5 points of coverage, about 35 cycles): **about -80 cycles a loop for the general form,
  -30..+80 for the same-columns form** (`model3.py`).  Not clearly positive, so not built.
- The finding behind it: the plot's cost is not the screen bytes but the per-span and per-cell-row work (151 cycles a
  cell row, 31 a column step), and a one-pass move adds spans.

### Item 16: what was cut

Profiled per instruction (`s25/pci.py`, from `pcprof`).  In section 24's build the set-up (`q_blit` to `q_span`) was 676
cycles an image at 1.61 images a loop, and `plot_sprite` with the views 3,095 a loop.  All in `sp/plot.6502` unless
named.

1. **Plotter temporaries out of zero page.**  The sixteen bytes &57-&66 (`this_object_screen_*`, `this_sprite_a/_b`,
   flipping and part-flip, each a pair or a four indexed by X) are written before they are read in every plot and read
   by nothing else.  They are in the trace comparison's exceptions (`min/h/elkrun.mjs` IGN), and in MIN builds only
   `sp/plot.6502` names them.  They are now a 16-byte block `pz` in the bank, in the same order (`sp/build.sh` no
   longer takes them from the game's zero page).  Zero page on the Electron is 1 MHz: about 6-7 cycles an access
   against 4-5.  **-139 foreground cycles a loop** by itself (8,000 loops, measured: `v/a1`).
2. **plot_sprite's loop**: the X >= 2 size block moved out of line (`ps_size`, now ending with the teleport test that
   used to start `plot_sprite_resize_if_teleporting`), so the loop's branches reach: `DEX : BPL` replaces `BMI : JMP`.
3. **The pair as two calls**: `object_needs_redrawing` calls `do_the_plotting` for X = 1 then X = 0, storing plotter_x
   each time; `DEC plotter_x` at the end leaves &FF, as the original's loop did.  `q_all` falls into `q_span`, whose RTS
   returns, so there is no JSR/RTS/JMP round each span and no loop counter.
4. **No copies at q_all**: `q_tb`, `q_hc`, `q_r0` and `q_n` are now the same bytes as `q_span`'s `q_l0`, `q_cnt`,
   `q_r` and `q_nc` (`sp/mkvars.py` gained aliases, `NAME =OTHER`).  The rare column-at-a-time way (`q_each`) takes its
   own copies (`q_tbx`, `q_r0x`, `q_nx`) first.
5. **Across**: the world column by `ASL q_t : ROL A` three times; the column's byte in the window's first cell row by
   `ASL A` x3 `: EOR #&80 : ADC w_pa` and an 80-byte table of the high byte of 8 x n - 128 (`q_cbh`): 58 -> 33 cycles.
6. **Down**: the view's first line is folded into the window's cached sums (`q_u` = P_V+2 less the first cell row's
   line less 48 lines).  The sums are made again when the window's top line moves, or when the view's first line does:
   `gv_fresh` (`sp/po.6502`) sets `qc_wy + 1` = &FF only when P_V+2 changed (still 0.22 remakes a loop, as before).
   The line / 8 is now `LSR A : ROR q_tb` three times.  One 16-bit subtraction fewer an image.
7. **The window read in place**: no five-byte snapshot.  `fl_seq` is kept at the start (`q_sq`) and compared at `q_all`
   and at every reject (`q_rj`); if a field came between, the set-up is made again from `q_sn`.  `q_wn` reads the
   window's top line once into its key and makes everything from that key, so a key read across a step is whole in
   itself (and the plot made from it is redone by `fl_seq`).  `q_wx` is now a label on `w_x` (`sp/sp.6502`) for the
   harnesses' logs; `q_wy` and `q_wp` are gone.
8. **Smaller things**: the sheet loop's `q_dir` patch is made only on the sheet's way; `q_mul` is called only when the
   first column is not 0 (`LDY q_c0 : BEQ`); the hot loops' image step (`qu_h`, `qd_h`) is patched in `q_locate` (0.4
   times a loop) instead of at every span.
9. **A cell row after the first** (upright): `sp/loops.6502`'s `qh_nc` jumps to `qu_nx` (outside the rewind's page),
   which does `qu_cell`'s work for a cell's first line without its general entry: about 28 cycles a row less.

The rewind's page, `sp_rw` and the loops' read-modify-writes are where they were (`qu_ld` &8402, `qd_ld` &844C,
`q_cd` &84C8, `q_st` &84DD); `min/mkbanks.py` and `low` are unchanged.

### Measured (8,000 loops of build/min/loopkeys.bin, real time, PIC=0; `s25/p8k.sh`, `s18/perbyte.py`)

| | section 24 | zero page only (a1) | + set-up (b1) | + window in place (b2) | installed (c1, = b3) |
|---|---|---|---|---|---|
| fields | 25,517 | 25,428 | 25,308 | 25,277 | **25,258 (-259, -1.02%)** |
| foreground cycles a loop | 38,010 | 37,871 | 37,682 | 37,633 | **37,602 (-408, -1.07%)** |
| set-up an image (q_blit to q_span) | 676 | 676 | 530 | 491 | **489** |
| line loop, cycles a loop | 3,734 | | 3,756 | 3,758 | 3,740 |
| hot coverage | 89.6% | 89.5% | 88.8% | 88.8% | 88.5% |

The `sprite` context fell 3,095 -> 3,020 cycles a loop.  The line loop is a little dearer only because of the lost
coverage (sheet bytes 5.4 -> 6.5 a loop).  Both runs play the same game: the player's place parts from the oracle at
loop 4,456, as before.

### Bytes

The code grew about 200 bytes (the 80-byte `q_cbh`, `qu_nx`'s 68, the moved blocks' branches, `pz`'s 16, and one byte
more for each instruction that used zero page), paid from the hot set: **HOTBYTES 3,270 -> 3,060** (`sp/mksp.py`): 27
hot images of 19 pairs (2,862 bytes; was 33 of 22, 3,048), **coverage 89.6% -> 88.5%** (about 25 cycles a loop at
section 17's rate, and inside the figures above).  Free: 0 bytes untimed (was 3), 0 timed.  Variables: three more
(`q_tbx`, `q_r0x`, `q_nx`), and `q_sq` in place of `q_wx`, `q_wy`, `q_wp` (37 bytes left in kp_c's gaps).

### Checks (the installed image)

- **Timing-neutral** (build/min/tn/elkx, `TN="1 30"`, `s25/tn.sh c1`) against section 24's `s24/v/k1/tn.trace`:
  **identical at all 115,570 loops**.
- **The whole recording in real time** (`build/min/stage/s18/run.sh`, PIC=5, LSPAN; `s25/full-c1/`): no stop, 115,570
  loops; **pictures 17,101 checked, 0 wrong**, 0 gap bytes; displayed 855, 0 wrong; 0 stores into `low`'s or the cold
  area's code from the banks; every locked field `pal 29/712 exit 158/8`.  Slots 1,130 x330,909, 832 x215,430 and the
  keyboard's 832 x115,479, 1,194 x330,909, the long slot 6,656 x275,403: each one length.  sp_field longest 1,928
  cycles (section 24's run: 1,924).  334,406 fields, 2.89 a loop (its own game: not like for like).
- **The edge test**: `min/edgetest/mkdrv.py` re-run, since the bank's variables moved (the files before are in
  `s25/et-prev-files/`, the new ones in `et-new-files/`).  `etrun.py --seed 305 --particles 0.5 --fields 6000` was run
  on each build the same way; the before run (`runs/s26old`) reproduces section 24's exactly (25 events, the same bad
  bytes by region).  Result: **only the known plot holes**, no new class, display-mismatched fields 0 in both.  Before
  25 events (H1 5, H2 7, H2m 2, H3 5, H4b 4, H4d 2); after **14** (H1 1, H2 6, H3 1, H4b 5, H4d 1).  The after run's W
  bad-byte count is higher (5,633 against 2,343, counted in field-bytes): one H4b episode of 45 bytes lasted 410 fields,
  and 4 bytes were still wrong at the run's end.  Its G count is much lower (219 against 9,802).  The runs are real
  time, so the byte counts are not like for like.
- `sp/ktest.py` 4,000 spans and RW 4,000 spans (82,844 forced rewinds): 0 wrong.  `sp/lwtest.py` 842 addresses (6 sent
  back): 0 wrong.  `sp/tcheck.py` 0 wrong (914 instructions).  `sp/kftest.py 20000 8000`: 0 differences.  `pslot_t` 780
  slots, 0 not of their length.  `pstep_t` 2,000: 0 wrong.  `pmake_t` 1,800: 0 wrong.  `kbtest` (build/min/elkx) 80 of
  80, PASS.  `min/strict/gate.sh` **PASS**.  The oracle's four images as `min/grind/oracle.md5`.
- Hot-set coverage (`sp/mksp.py report`): 88.5% (89.6% before).

### Files

Sources: `sp/plot.6502` (above), `sp/loops.6502` (`qh_nc`), `sp/po.6502` (`gv_fresh`), `sp/sp.6502` (`q_wx`),
`sp/mkvars.py` (aliases; `q_sq`, `q_tbx`, `q_r0x`, `q_nx`), `sp/build.sh` (the zero page it takes), `sp/mksp.py`
(HOTBYTES 3,060).  Tests: `sp/ktest.py` (sets the hot loops' image step, which `q_span` no longer patches).
`min/h/elkrun.mjs` is as the deferred-sprites work (section 25) left it.  New in `build/min/stage/s25/`: `pci.py`
(per-instruction cycles from pcprof), `pairs.py`, `model.py`, `model2.py`, `model3.py` (item 5), `elkx-plog/` (plog
that also reads main memory), `apply.py`, `mk.sh`, `p8k.sh`, `tn.sh`.

### Not done, or uncertain

- Caching the old image's set-up from the slot's last plot: 57% of old images would have the same results.  Priced at
  about +100 cycles a loop at best, and its validity argument is not simple; not built.
- About 1.5 of the 3 plot calls a loop draw nothing (`psf_rts`: both images off the screen), at roughly 550-600 cycles
  each with the thunk: about 900 cycles a loop.  A sharper off-screen test in the game bank would save much of that,
  but the game bank has 23 bytes free (new worklist item 27).
- The `q_odd` index (`LDY q_odd`, with the second image pointer 16 bytes on) would save about 9 cycles a loop; not done.
- Real hardware.

## 27. The code read's candidates, first batch: items 28, 29, 33, 34, 36 (low's parts) and the zero_velocities inline (2026-11-30)

Emulated Electron only (our elkx builds); nothing committed; elkgame untouched.  The sprite bank and the playfield bank
are byte for byte section 26's (`sp/SP.bin` 26fbf9bb..., `pf/PF.bin` 3ce58d21...); the game bank, `low` and the game's
patched copy of the playfield image changed.  Durable copies before: `build/min/stage/s28/e-before/`, `sp-before/`,
`pf-before/`, `src-before/` (min, sp, pf whole).  **Installed**: `build/min/e` = `build/min/stage/s28/v/c2/e` (GAME.rom
6ceba9e0..., LOWIMG aeb5fef6...); its sources as built are in `s28/src-c2/`.  Every stage's build, its 8,000-loop profile
and the timing-neutral traces are in `build/min/stage/s28/v/NAME/`; scripts `s28/mk.sh`, `p8k.sh`, `tn.sh`, `cmp.sh`,
`pic.sh`, `full.sh`, `gate.sh`, `jumps.py`, `jt2.mjs`.

### What was built (worklist numbers; each premise checked first)

- **Bytes** (the game bank had 23 free).  `handle_background_stone_door` / `handle_background_door` (78 bytes, the
  weakest refill group) went back to `min/cold.txt`.  The cold area was full to the byte (`cold_x_end` &26FF under the
  memo's page at &2700), so the 78 bytes pushed the memo's tables a whole page up, to end at &2C80, over the edge
  test's driver (&2C00).  `min/memo.6502` now aligns to half a page (`ALIGN &80`: a table of 128 read by `abs,Y` from
  &xx00 or &xx80 crosses no page): the cold area ends at &2C00.
- **28, the wind's angle for no wind** (`min/exile.6502` `wind_h2`).  Checked: `velocity_x` is 0 on every way to
  `wind_h2` (set at `p_nw_go`; the y pass writes `velocity_y` only); with `velocity_y` 0 too the inlined
  calculate_angle leaves `some_kind_of_velocity` 0, `angle` &1F (`angle_modification_table` + 7 is 0), the sign bits 7,
  V = 0, and always skips the wind.  A, X, Y, C, N, Z are dead at `no_wind` (loaded there; `CPY #0` before the handler);
  V is not known dead, so the fast path ends `CLV : BVC no_wind`, and the slow path keeps its dead `LDA this_object_x :
  SBC #$9B` (its V can survive four skipped subtractions).  `ca_tmp` and `wia_or + 1` are scratch written before every
  read and are not stored.  +22 bytes.
- **29, the unchanged-object skip compares the low bytes as the plotter reads them** (`p_po_sp`: `EOR : AND #$F0` across,
  `AND #$F8` down, against the old values and against the kept ones).  Checked in `sp/plot.6502`: outside a teleport
  the low bytes are read only at `plot_sprite_continued` through `used_in_redraw_0ba1` (&F0, &F0, &F8, &F8), and
  `consider_whether_object_has_changed` compares the same bits; a teleporting object never reaches the skip.  +12 bytes.
  Thunk calls 2.99 -> 2.25 a loop.
- **33, single callers by JMP.**  `plot_object`: `JMP` in from `L1DFA`, its three returns `JMP pon_cpx`; A is dead there
  (the next slot's `LDA`, or `plot_background_strip_from_cache` and `scroll_screen`, which load it), so the returns' `LDA
  #$FF` went and the change is 0 bytes.  `determine_what_supporting`: `JMP` in, and the three returns of
  `do_object_wall_collisions` (after `csr`'s tail, `L306B`, `L30FB`: the only ways out; the supporting scan leaves only by
  `leave_supporting`) are `JMP dws_ret`; flags pass as they did (the caller reads C).  +6 bytes.  `do_object_wall_collisions`
  was not moved after `leave_supporting` (16 cycles a loop left there).
- **43, `zero_velocities` in line** at the anti-gravity call.  +3 bytes.
- **36, the tail and the stub** (`min/low.6502`, `min/mkbanks.py`; the playfield image itself is not changed):
  - *the skipped tail's way out and the unused result*: in the game's copy of the playfield image the frame's `JSR
    pf_tail` is `JMP lw_tail`, and its closing `JMP pf_fr2` an `RTS`; `lw_tail` drops one return address, not two, and
    ends `JMP pf_fr_end`; `STA lw_arr` is gone (nothing read it; `lw_arr` and `lw_fld` are now spare bytes).
  - *no trailing tail*: `lw_nq` = job OR busy OR `pf_tv` OR request, not `pf_done`.  Checked: `pf_done` is read by
    nothing but `pf_fr2`'s result; the tail it kept alive found nothing and the sprite bank's field only counted itself
    (`fi_5`); `pf_tv` must keep the next tail, for `sp_field` to say the tail's own step is shown; `fl_seq`'s readers
    (`sp/plot.6502`) use it only to see that a field came between.
  - *X and Y in the exit's immediates*: `STX lw_rx+1 : STY lw_ry+1 : NOP` is ten cycles in main memory, as `TYA : PHA :
    TXA : PHA` were, so the lock read is where it was (every locked field `pal 29/712 exit 158/8`, below); the exit is
    `LDX # : LDY #`.  The rewind's stack offsets are &0102/&0103; `sp/lwtest.py` and the edge test's `et_block.cpp`
    follow.  `min/h/elkrun.mjs`'s watch for stores into `low`'s code now counts stores by any instruction after those
    two (they are the stub's own).
  - not built here: the `pf_fill` skip (playfield bank: next batch).
- **34, the two redraws of a teleport** (`min/gfx.6502` `gs_far`).  Traced (`s28/jt2.mjs`, the first teleport, loops
  2,318-2,322; a teleport is 32 main loops inside one loop of the recording, since `process_keys` is not called while
  the player teleports): at the timer's &11 the player is put at y = &11 for one main loop, and at &10 where he arrives.
  `gfx_sync` saw a far target in each of the two loops and jumped twice: the first `pf_init` (25 fields) drew the
  window about square row &10, which was then up for the 4-5 fields of that one loop, and the second (24 fields) drew
  the arrival.  **Now** a far target is not taken at once: the window stays where it is for that loop, and the next loop
  jumps to wherever the target is then (`gf_up` = 0 is "jump at this loop").  +11 bytes.
  - *Displayed, before*: departure window; about 25 fields with no picture (`pf_init`, the display unlocked); the window
    at square row &10 with the shrunken player for 4-5 fields; about 24 fields with no picture; the arrival window.
  - *Displayed, after*: departure window, the player's image gone from it, for the 4-5 fields of the hidden loop; about
    25 fields with no picture; the arrival window.  The same two loops took 25 + 24 fields before and 5 + 25 after.
  - A far move that is not a teleport's is now made one loop later (the old window is up one loop longer).  The
    start-up still redraws twice (the second target is far from the first).  Jumps in the whole recording: 172 -> 82.
  - A first form of the rule ("jump at the second loop only if the target is still far") let a short teleport arrive by
    seeking instead of by a redraw, and the picture check then found the player's image wrong (11 bytes, one line out,
    lasting while he stood: loop 716 of the real-time run).  Not traced further: the rule as built always redraws the
    arrival, as before, and 0 pictures are wrong; recorded in the worklist as an open finding.

### Measured (8,000 loops of build/min/loopkeys.bin, real time, PIC=0: `s28/p8k.sh`), each stage on top of the one before

| stage | fields | foreground cycles a loop | the interrupt, cycles a loop |
|---|---|---|---|
| section 26 (installed before) | 25,258 | 37,602 | |
| a0: the door handlers cold | 25,262 | 37,608 (+6) | 88,803 |
| a1: + item 28 | 24,798 | 36,885 (**-723**) | |
| a2: + item 29 | 24,500 | 36,417 (**-468**) | |
| a3: + `plot_object` by JMP (33) | 24,417 | 36,295 (**-122**) | |
| a4: + `zero_velocities` in line (43) | 24,384 | 36,243 (**-52**) | |
| a5: + `determine_what_supporting` by JMP (33) | 24,341 | 36,174 (**-69**) | 85,627 |
| b1: + the tail's way out, the unused result (36) | 24,281 (-60) | 36,171 | 85,331 |
| b2: + no trailing tail (36) | 24,238 (-43) | 36,169 | 85,117 |
| b3: + X and Y in immediates (36) | 24,207 (-34) | 36,165 | 84,967 |
| c2: + item 34 (**installed**) | **24,051** (-156) | **35,379** (-786, of it `pf_init` 1,633 -> 845) | 84,971 |

Against section 26: **-1,207 fields (-4.8%), -2,223 foreground cycles a loop (-5.9%)**.  The stub and tail items do not
show in the foreground figure (their time is the interrupt's); by fields b1-b3 are 137 fields, about 200
foreground-equivalent cycles a loop (estimate 170-200 for those parts).  Estimates against measures: 28 640 / 723; 29
250-300 / 468; 33 175-190 / 191; the inline 50 / 52; 34 165 averaged over the whole run / 786 on this stretch, which has
seven teleports or far moves (sixteen redraws before, nine after, with the start's two).

### Bytes

Game bank **47 free** (16,305 of 16,352; +56 used, 78 freed by the doors).  `low` 388 bytes, as before.  Cold &05B0-&2C00
(9,808 bytes; was 9,680 to &2B80).  Main memory &2C00-&2F1F is free of the product (800 bytes; the edge test's driver
sits there).  Sprite bank and playfield bank unchanged (0 and about 246 free).

### Checks (the installed build, `v/c2`)

- **Timing-neutral** (`s28/tn.sh c2`, `cmp.sh`) against section 26's `s25/v/c1/tn.trace`: **identical at all 115,570
  loops** (a4, the game-bank items alone, also identical).
- **The whole recording in real time** (`s28/full.sh c2`: `s18/run.sh`, PIC=5, LSPAN; `s28/full-c2/`): no stop, 115,570
  loops; **pictures 15,894 checked, 0 wrong**, 0 gap bytes; displayed 794, 0 wrong; every locked field `pal 29/712 exit
  158/8`.  Slots 1,130 x326,698, 832 x211,334 and the keyboard's 832 x115,364, 1,194 x326,698, the long slot 6,656
  x256,875: each one length.  `sp_field` longest 1,966 cycles (1,928).  **328,384 fields, 2.84 a loop** (section 26's
  run: 334,406, 2.89; each its own game).  Stores into `low`'s code: 653,356 in this run, which was made before the
  watch was narrowed: two for each of the 326,678 interrupts, the stub's own; with the watch as it is now, 20,000
  loops: 0.
- **The edge test**: `min/edgetest/mkdrv.py` re-run (it now makes `pon_cpx` an `RTS` in the driver's private copy of the
  game bank: the driver calls `plot_object` by `JSR`); `et_block.cpp` reads the rewind's return address at its new place
  (`elkx-et` rebuilt; the one before is `build/min/edgetest/elkx-et-before-s28`).  `etrun.py --seed N --particles 0.5
  --fields 6000`, the build before and this one run the same way, seeds 305, 306, 307: **only the known classes**, no
  late interrupt, display-mismatched fields 0 in all six.  Events before 14 / 67 / 86, after 25 / 76 / 89 (seed 305 after:
  H1 5, H2 9, H3 5, H4b 4, H4d 1, H4m 1; before: H1 1, H2 6, H3 1, H4b 5, H4d 1, as section 26 had it).  The runs are
  real time, so the counts are not like for like.
- `sp/ktest.py` 4,000 spans and RW 4,000 spans (82,844 forced rewinds): 0 wrong.  `sp/lwtest.py` 842 addresses (6 sent
  back): 0 wrong.  `sp/tcheck.py` 0 wrong (914 instructions).  `sp/kftest.py 20000 8000`: 0 differences.  `pslot_t` 780
  slots, 0 not of their length.  `pstep_t` 2,000: 0 wrong.  `pmake_t` 1,800: 0 wrong.  `kbtest` 80 of 80, PASS.
  `min/strict/gate.sh` **PASS**.  The oracle's four images as `min/grind/oracle.md5`.  Logs: `s28/gate-c2/`.
- Hot-set coverage 88.5% (the sprite bank is unchanged).

### Files

`min/exile.6502` (28, 29, 33, the inline), `min/gfx.6502` (34), `min/low.6502`, `min/mkbanks.py` (`PF_TV`, `PF_FREND`;
the two patches), `min/memo.6502` (`ALIGN &80`), `min/cold.txt`, `sp/lwtest.py`, `min/h/elkrun.mjs` (the watch),
`min/edgetest/mkdrv.py`, `min/edgetest/et_block.cpp`.

### Not done, or uncertain

- The wrong picture of the first form of item 34's rule (above) is not explained.
- The edge test's emulator is given the driver in main memory before the loader copies `low` and the cold area down
  from &1D00: the driver's bytes lie inside that copy's source, so in the edge test's machine the cold area holds the
  driver's bytes at its address less &1900.  Nothing the driver calls runs or reads cold code, and it has always been
  so; noted, not changed.
- Real hardware: everything is the emulator's.

## 28. Second batch: the wall lookup's hit in line (32), gfx_sync's early out (38), the hash search kept with the memo (30) (2026-11-30)

Emulated Electron only; nothing committed.  Game bank and cold area only; `low`, the sprite bank and the playfield bank
are section 27's.  The build is `build/min/stage/s28/v/d1` (GAME.rom 82b6b220...), its sources as built `s28/src-d1/`;
it passed its gate and was then superseded the same day by section 29's build, which contains it.

### What was built

- **Bytes.**  Section 27 left 47.  Three more refill groups went back to cold: `set_object_x_y_tx_ty_to_square_x_y`,
  `do_momentum_exchange`, `alter_velocity_in_collision`, `speed_limit` (with `spl_*`, `L3225_*`): 181 bytes; and
  `compare_extra_with_a_and_f` with `get_biggest_velocity`, `get_biggest_of_a_and_y`, `return_sign_as_01_or_ff`: 76
  bytes (by section 20's pricing about 0.1-0.25 cycles a byte a loop over the whole game: the weakest left).  The cold
  area now ends at &2D00 (the memo at &2880).  The edge test's driver moved from &2C00 to &2D20 and its mailbox from
  &2E00 to page 3 (&0300: nothing uses pages 2 and 3 once the game has started, but the vector at &0204).
- **32** (`do_object_wall_collisions`): the first `get_wall_start_7c_7f` call's memo hit in line, for X = 0: the same
  stores in the same order, A = HI(wall_base_y_lookup) at the end; a miss or a background object's square calls the
  routine.  The set-up was reordered so that `square_y` is in A for the place.  +76 bytes.  Section 20's two rare-way
  stubs `p_wl_dex2` and `p_wl_ldx` were out of their branches' reach behind the longer code and now sit in the routine,
  after the in-line hit's always-taken branch.
- **38** (`min/gfx.6502` `gs_t`): when the view's four bytes are as they were at the last loop that made a target, and no
  jump is put off (`gf_up`), `gfx_sync` returns at once.  Checked on the trace: the four bytes are unchanged in 63% of
  the first 8,000 loops (71% of all).  +48 bytes.
- **30** (`bg_lt16`): the hash search's result (the index it ends on: an entry, or the sentinel's place) is kept with the
  square's memo place (`mm_h`, 128 bytes in the game bank: the index EOR &FF, 0 = none; cleared in `dbg_post` whenever
  the place is given a square).  Checked: `background_objects_x_lookup` and `background_objects_range` are written by
  nothing but the search's own sentinel; Y is the place at `bg_lt16` on both ways in; the handler still runs every
  time.  The sentinel's old byte is still fetched, so the undo rewrites what is there.  +34 bytes of code.
- **37 not built**: the support scan's reads cross a page because `object_stack_x` is at &8975; only an array at
  &xxF0 escapes, and the arrays' order is fixed (the original's block, asserted in `min/layout.6502`), so the whole
  block would have to move by 123 bytes, `map_data` with it, which changes a traced pointer's low byte; and only the
  x array's read (86 of the 100 cycles) would gain.  Dropped.
- **41 not built**: moving the five flags off zero page changes where traced state lives (the comparison's byte list),
  for about 60 cycles and 20-40 bytes.  Dropped.

### Measured (8,000 loops, as section 27)

| stage | fields | foreground cycles a loop |
|---|---|---|
| section 27 (c2) | 24,051 | 35,379 |
| e0: 181 bytes back to cold | 24,065 | 35,398 (+19) |
| e1: + item 32 | 23,997 | 35,291 (**-107**; estimate 175) |
| d0: + item 38 | 23,951 | 35,225 (**-66**; estimate 90; `gfx_sync` 276 -> 207) |
| d1: + item 30, 76 more bytes cold | **23,758** | **34,920** (**-305**; estimate 300; `determine` 1,190 -> 915) |

Against section 27: -293 fields (-1.2%), -459 cycles a loop (-1.3%).  The evictions cost more over the whole game than
on this stretch (about 60 cycles a loop by section 20's pricing).

### Bytes

Game bank **20 free** (16,332 of 16,352).  Cold &05B0-&2D00 (10,064 bytes).  Main memory &2D00-&2F1F is free of the
product (the edge test's driver is at &2D20-&2F1E).  Pages 2 and 3 (but &0204/&0205) are not used by the port either.

### Checks (`v/d1`)

- **Timing-neutral** against section 27's build: **identical at all 115,570 loops**.
- **The whole recording in real time** (`s28/full-d1/`): no stop; **pictures 15,969 checked, 0 wrong**, 0 gap bytes;
  displayed 798, 0 wrong; every locked field `pal 29/712 exit 158/8`; slots 1,130 x319,812, 832 x204,659 and the
  keyboard's 832 x115,153, 1,194 x319,812, the long slot 6,656 x252,010: each one length; `sp_field` longest 1,960;
  **321,579 fields, 2.78 a loop** (jumps 86).
- **The edge test** (`mkdrv.py` re-run; seeds 305, 306, 307, 6,000 fields each): only the known classes, no late
  interrupt, display-mismatched fields 0; events 24 / 73 / 70 (section 27's build: 25 / 76 / 89).
- ktest 4,000 and RW 4,000 (82,844 rewinds) 0 wrong; lwtest 842, 0 wrong; tcheck 0 wrong; kftest 0 differences; pslot_t
  780, 0; pstep_t 2,000, 0; pmake_t 1,800, 0; kbtest 80 of 80; strict gate PASS; the oracle's images as
  `min/grind/oracle.md5`; hot coverage 88.5%.  Logs `s28/gate-d1/`.

### Files

`min/exile.6502` (32, 30, `mm_h`), `min/gfx.6502` (38), `min/cold.txt`, `min/edgetest/driver.6502`, `etlib.py`,
`mkdrv.py`, `README.md`.

## 29. Third batch: the tail's pf_fill skip (36), the ring clear (42), sp_field's shifts (40) (2026-11-30)

Emulated Electron only; nothing committed.  The playfield bank and the sprite bank changed; the game bank and `low` are
section 28's (GAME.rom 82b6b220...; LOWIMG differs only by the banks' addresses).  Durable copies before:
`pf/PF-before-fillskip.bin` (3ce58d21...), `sp/SP-before-wyonce.bin` (26fbf9bb...).  **Installed**: `pf/PF.bin`
d7b145d6..., `sp/SP.bin` 964a4c58..., `build/min/e` = `build/min/stage/s28/v/p2/e` (and build/sp, build/pf); sources as
built `s28/src-p2/`.

### What was built

- **36, the last part** (`pf/pf.6502` `pt_0`): before the tail's two `pf_fill` calls, the five tests `pf_fill` itself walks
  to its RTS when there is no strip under way and the rectangle is whole where it is wanted (`pf_fm` 0, `pf_vx` =
  `pf_tx`, `pf_vw` >= PF_TW, `pf_vy` = `pf_ty`, `pf_vh` >= PF_TH) are made once, and both calls skipped.  All five, not
  the three the review proposed: `pt_bnd` trims only at a boundary, so the two equalities are not implied.  +28 bytes.
- **42** (`pf_init`'s ring clear): four pages a turn (`STA abs,Y` x 4, the four high bytes patched each turn).  +20
  bytes.  The gain is smaller than estimated: a store to the ring is two 1 MHz accesses, so a byte went from about
  12-13 cycles to about 9, not to 6.
- **40** (`sp/sp.6502` `sp_field`): the window's top line's cell row (w_y / 8, low byte) is kept (`cl_rn`, set by
  `sn_3` and `sp_init`); `sn_1` and `fi_4` read it instead of shifting it out of `w_y` again, and `sf_pub` makes the
  half row from it and the line's high byte.  -41 bytes of sprite-bank code (41 free, untimed; the hot set was left at
  3,060 bytes).
- **43's `q_puts` counter not removed**: the harness's summary and the edge test still read it (26 cycles a loop).

### Measured (8,000 loops)

| stage | fields | foreground cycles a loop | the interrupt, cycles a loop |
|---|---|---|---|
| section 28 (d1) | 23,758 | 34,920 (`pf_init` 842) | 83,965 |
| p1: + the pf_fill skip and the ring clear | 23,714 (-44) | 34,882 (`pf_init` 797: the clear, -45) | 83,784 |
| p2: + sp_field's shifts (**installed**) | **23,663** (-51) | **34,869** | 83,540 |

By fields: the `pf_fill` skip about 35 fields (about 50 foreground-equivalent cycles a loop; estimate 60-75), the ring
clear 45 cycles a loop on this stretch (nine redraws in 8,000 loops; about 30 over the whole run; estimate 47-69),
`sp_field` 51 fields (about 75 cycles a loop; estimate 70-100).

**Sections 27-29 together, against section 26: 25,258 -> 23,663 fields (-6.3%), 37,602 -> 34,869 foreground cycles a
loop (-7.3%); the whole recording 334,406 -> 310,912 fields (2.89 -> 2.69 a loop; each its own game).**

### Bytes

Game bank 20 free; sprite bank 41 (untimed), 0 timed; playfield bank 186 below the inter-bank area (235 by `mkpf.py`'s
count at the top); `low` 388 bytes; cold &05B0-&2D00.

### Checks (the installed build, `v/p2`)

- **Timing-neutral** against section 28's build: **identical at all 115,570 loops**.
- **The whole recording in real time** (`s28/full-p2/`): no stop; **pictures 17,579 checked, 0 wrong**, 0 gap bytes;
  displayed 878, 0 wrong; **0 stores into `low`'s code** but the stub's own two (the narrowed watch, the whole run);
  every locked field `pal 29/712 exit 158/8`; slots 1,130 x309,114, 832 x194,351 and the keyboard's 832 x114,763, 1,194
  x309,114, the long slot 6,656 x257,957: each one length; `sp_field` longest 1,818 cycles (1,960); **310,912 fields,
  2.69 a loop**; jumps 92.
- **The playfield bank**: `pf/sim.py 20000 7`: walk, `KMASK=12`, `NEAR=1`, the corner: 0 wrong; slot 6,760 / 6,440 /
  6,274-6,279 as before.  `pf/sqcheck.py`, `pf/memcheck.py 3000`: as before.  `harness/pftb.mjs` five runs of 20,000
  fields (still; KFIX 2, 8, 10, 5): 0 fields with ring errors, 0 wrong pictures of 3,999 each, every field `pal 29/712
  exit 158/8`.  Logs `s28/gate-pf/`.
- **The edge test** (`mkdrv.py` re-run for the new banks; seed 305, 6,000 fields): only the known classes (17 events: H1
  2, H2 6, H3 2, H4b 6, H4d 1), no late interrupt, display-mismatched fields 0.
- ktest 4,000 and RW 4,000 (82,844 rewinds) 0 wrong; lwtest 842, 0 wrong; tcheck 0 wrong (914 instructions: the timed
  code is where it was); kftest 0 differences; pslot_t 780, 0; pstep_t 2,000, 0; pmake_t 1,800, 0; kbtest 80 of 80;
  strict gate PASS; the oracle's images as `min/grind/oracle.md5`; hot coverage 88.5%.  Logs `s28/gate-p2/`.

### Files

`pf/pf.6502`, `sp/sp.6502`, `sp/mkvars.py` (`cl_rn`).

### Not done of the code read's list

35 (sheet images at one alignment), 39 (sheet rectangles or rare code in main memory) and 31 (the game-side dry plot)
were not started.  Their premises as found here: main memory free of the product is &2D00-&2F1F (544 bytes, shared
with the edge test's driver, which needs 510) and pages 2 and 3 (about 500 bytes, never used by the port so far and
not proved free on a real machine); 31 and 39 would both want it.  The rest of 43 (the `plot_sprite_continued` grind,
the thunks' immediates, static objects sent again, the byte reclaims) was not built.

## 30. Cycles before the window (worklist item 44), first step: the particles' unit trimmed to its work (2026-11-30)

Emulated Electron only; nothing committed; the engine untouched.  Only `sp/costs.6502` changed (the pads), so only the
sprite bank's timed code: `sp/SP.bin` 290ee938... (the one before: `sp/SP-before-unittrim.bin`, 964a4c58...); the game
bank, `low` and the playfield bank are section 29's.  **Installed.**  The list this starts on is
`build/min/stage/s27/cand-prewindow.md` (twelve priced items); this is its item 3, without the `p_hold` test.

- **Why every way's pad was at least 18**: not a property of the pad (`KD` makes 0 or any length from 2; from 12 on it
  spoils Y, which no way needs afterwards).  Section 23 ground the unit's ways down and kept the unit's length
  (`pcal`'s `UNIT`), so what was saved stayed in the nine pads.
- **Done**: the nine ways' pads and `KP_HELD` each 16 lower (`KP_MAKE` and `KP_O2` are now 2); the three small slots'
  own pads take what the units gave up.  `pcal` rewrote the pads unevenly (it only refits the ways a run happens to
  see) and did not settle, so the values were set by hand and `pcal` used to prove them.

| | before | after |
|---|---|---|
| a unit | 528 | **512** |
| slot 6's pad (two units), `KP_S6` | 12 | **44** |
| slot 7's pad (one unit), `KP_S7` | 246 | **262** |
| slot 7's keyboard way, `KP_S7K` | 64 | 64 (it runs no unit) |
| slot 8's pad (two units), `KP_S8` | 76 | **108** |
| slots' lengths | 1,130 / 832 / 1,194 / 6,656 | the same |

**Freed: 16 cycles a unit, 80 a field in the five units' slots (32 + 16 + 32), each slot's share in one piece at its
end.**  Nothing uses it: the foreground figures are section 29's exactly (8,000 loops 23,663 fields, 34,869 cycles a
loop).  The long slot and its leftover after a step are untouched (worst leftover after a column step 368, after a
vertical step 284, as the review measured).  **What is available now**: slot 7 has 262 spare cycles beside its unit
(64 in the keyboard field), slot 6 44, slot 8 108.  A second unit (512) does not fit slot 7: it is 250 short, in still
fields as in any other, until the strip build's still-field way (the list's item 1, an engine change) is made.

### Checks (the installed image)

- `pcal`: every way through a unit one length; slots 1,130 / 832 / 1,194 / 6,656.  `pslot_t` 780 slots, 0 not of their
  length.  `tcheck` 0 wrong (910 instructions, &B737-&BF44).  pstep_t 2,000, pmake_t 1,800, kftest, ktest 4,000 and RW
  4,000, lwtest 842, kbtest 80 of 80: 0 wrong.  Strict gate PASS; the oracle's images unchanged; hot coverage 88.5%.
- **Timing-neutral** against section 29's build: identical at all 115,570 loops.
- **The whole recording in real time** (`s28/full-q1/`): the same game as section 29's run, field for field (310,912
  fields; pictures 17,579 checked, 0 wrong; displayed 878, 0 wrong; 0 stores into `low`'s code; every locked field `pal
  29/712 exit 158/8`); slots 1,130 x309,114, 832 x194,351 and the keyboard's 832 x114,763, 1,194 x309,114, the long slot
  6,656 x257,957; after a step 99 lengths, each 250 + 12 X.
- The edge test (seed 305, 6,000 fields): the same 17 events as section 29's build, known classes, no late interrupt.

### Not done of item 44

Everything else on the list: the fixed entry gate for each small slot (item 4), the `p_hold` test (its "held" way is
still in `pcases.mjs` and `pslot_t`), the stub's head (5), `KP_MV` folded into counted units (10), `lw_kbd` without the
`KB_PREV` copy (2), `pf_jidle` once (8), `pf_slot`'s dispatch (9), and all four engine items (1, 6, 7, 11).  None was
started; the engine sources were not touched, so the playfield demo and the world scroller are as they were.

## 31. Item 44, second step: the dead hold test gone, KP_MV folded into counted units (2026-11-30)

Emulated Electron only; nothing committed; the engine untouched.  The sprite bank's timed code and three constants of
the playfield bank changed; the game bank and `low` are section 29's.  Before-copies: `sp/SP-before-holdtest.bin`,
`pf/PF-before-mvfold.bin`, sources `build/min/stage/s28/src-before5/`.  Build `s28/v/r1`.  **Installed**: `sp/SP.bin` 88f88fb3..., `pf/PF.bin` 447b8f45....

- **The `p_hold` test** (`sp/part.6502` `kp_unit`): `LDA p_hold : BNE` began every unit (6 cycles); nothing in `sp/` or
  `min/` raises `p_hold` (the one store, `sp/partf.6502`, clears it).  The test, its `ku_held` way and `KP_HELD` are
  gone; `min/h/pcases.mjs`, `pcal.mjs` and `pslot_t.mjs` no longer force or mark a held unit (`pslot_t` times 750 slots
  where it timed 780).  The timed blocks were placed again (`sp/place.py`: KP_TB &B760).
- **`KP_MV`** (the pad after a step's leftover units, 126 cycles): 120 of it is ten of the leftover's own 12-cycle units.
  `PF_U_COL` 19 -> 29, `PF_U_V` 12 -> 22 (`pf/pf.6502`), `KP_MV` 126 -> 6, and the playfield's own no-sprite-bank pad
  `PF_GIVU_PAD` 180 -> 60.  No time moves: the slot after a step is the same length in every case.

| | section 30 | now |
|---|---|---|
| a unit | 512 | **506** |
| slot 6's pad | 44 | **56** |
| slot 7's pad (keyboard way 64, unchanged) | 262 | **268** |
| slot 8's pad | 108 | **120** |
| leftover after a column step, least: counted units + pad | 19 units (228) + 126 | **29 units (348) + 6** |
| leftover after a vertical step, least | 12 units (144) + 126 | **22 units (264) + 6** |
| slots' lengths | 1,130 / 832 / 1,194 / 6,656 | the same |

**Freed before the window so far (sections 30 and 31): 22 cycles a unit, 110 a field (44 + 22 + 44), in one piece at
each small slot's end.**  The worst leftover after a step is the same time as it was (about 354 cycles after a column
step, 270 after a vertical one, with the pad), but all but 6 cycles of it are now units a job can count.  **Slot 7
still does not fit a second unit**: 268 spare against 506, in still fields as in others; the strip build's still-field
way (about 240, an engine change) would bring it to about 508, which is a unit with nothing over.

### Checks (`v/r1`)

- `pcal`: every way one length; slots 1,130 / 832 / 1,194 / 6,656.  `pslot_t` 750 slots, 0 not of their length.
  `tcheck` 0 wrong (898 instructions, &B760-&BF56).  pstep_t, pmake_t, kftest, ktest and RW, lwtest, kbtest: 0 wrong.
  Strict gate PASS; the oracle's images unchanged; hot coverage 88.5%.
- The playfield bank: `pf/sim.py 20000 7` walk, `KMASK=12`, the corner: 0 wrong, slot 6,760 / 6,440 / 6,274-6,279 as
  before (its no-sprite-bank way: `PF_GIVU_PAD`); `sqcheck`, `memcheck` as before; `harness/pftb.mjs` five runs of
  20,000 fields: 0 ring errors, 0 wrong pictures, every field `pal 29/712 exit 158/8`.
- **Timing-neutral** against section 30's build: identical at all 115,570 loops.
- **The whole recording in real time** (`s28/full-r1/`): the same game as section 30's, field for field (310,912 fields;
  pictures 17,579 checked, 0 wrong; displayed 878, 0 wrong; 0 stores into `low`'s code; every locked field `pal 29/712
  exit 158/8`); slots 1,130 x309,114, 832 x194,351 and the keyboard's 832 x114,763, 1,194 x309,114, the long slot 6,656
  x257,957; after a step the same 99 lengths, each 250 + 12 X.
- The edge test (seed 305): the same 17 events, known classes, no late interrupt.

### Not done of item 44, and why it stopped here

- No-engine items left: a fixed entry gate for each small slot (about 30 cycles a slot: new inter-bank entries in the
  playfield and sprite banks, and every tool that times a slot from &BFD2 to &BFDA to follow); the stub's head (about
  42: the playfield's burn constants and the demo's `d_irq` to be calibrated with it); `lw_kbd` without the `KB_PREV`
  copy; `pf_jidle` once; `pf_slot`'s dispatch.
- Engine items (the strip build's still-field way, `frame_tail`'s delays, `setup_frame` in still fields, the slot
  merge): not started; no elkgame file was touched, so the playfield demo and the world scroller are as they were.
- The remaining sprite-bank items (35, 39, 31, the rest of 43): not started.

## 32. Item 44, third step: a gate for each slot, the stub's head, the idle job's cells once, the dispatch (2026-11-30)

Emulated Electron only; nothing committed; the engine untouched in this section.  The playfield bank, the sprite
bank's timed code, `low` and `min/mkbanks.py` changed; the game bank's own code did not.  Before-copies:
`build/min/stage/s32/e-before/`, `sp-before/`, `pf-before/`, `src-before/` (min, sp, pf whole), `h-before/` (the
harness), `elkgame-before/` (the engine's sources), `sp/SP-before-gates.bin`, `pf/PF-before-gates.bin`.  Build
`s32/v/g1` (sources as built: `s32/src-g1/`): `sp/SP.bin` 536b63ac..., `pf/PF.bin` 35157c53..., GAME.rom 8955c883...,
LOWIMG 099acb4b....  **Installed** (and then replaced by section 33's).

### What was built

- **A gate for each slot** (the list's item 4, and the same for the slot below the window).  The inter-bank area
  (`pf/ipc.6502`) has six eight-byte gates under `IPC`: `LDA #sprite bank : STA &FE05` in the playfield's copy, `JMP
  the slot's code` in the sprite bank's; a slot ends `JMP ipc_back`.  The engine's three JSRs for the slots above
  the window go straight to `GATE6`, `GATE7`, `GATE8`; the slot below the window ends at `GATE_LQ` (idle), `GATE_LF`
  (idle, the strip's cells worked out) or `GATE_MV` (after a step, X = the units left).  Gone: `pf_ha` -> `pf_give`
  -> `IPC` -> `sp_slot` -> `ss_j` and its store, the `C`/`Y` tests, the microseconds nobody read.  `IPC` itself is now
  only the field's end (`JSR ss_f`).
- **Linked and unlinked ways are written into the code, not tested.**  `pf_link` (and `pf_init`, which unlinks: it runs
  at every jump) exclusive-ors fourteen bytes (`pl_al`, `pl_ah`, `pl_x`): the engine's three JSR operands, the idle
  job's two ends, `pf_givu`'s end and the two unit counts.  The playfield's own burns (`pf_ha`..`pf_hc`, `pf_give`,
  `pgu_none`) are now the demo's alone and its constants (`PF_BURN_IDLE`, `PF_US_*`, `PF_GIVU_PAD`) no longer have
  anything to do with the game.
- **The stub's head** (item 5): `LDA &FE00 : AND #4 : BNE` gone, the step by way of 12 gone (the loader pages out of
  BASIC by 12 itself; the keyboard is paged only inside slot 7, which leaves by 12), and the stub calls the engine's
  `frame_irq` itself (`PF_FIRQ`, read from the image by `min/mkbanks.py`), then the tail, then `pf_fr_end`: `lw_tail` is
  in line, and a field whose tail is left out needs no `PLA : PLA : JMP`.  The demo's `d_irq` is as it was: the two are
  now calibrated apart (`PF_U_LKC`, `PF_U_LKV`: the units a linked step's slot has more).
- **`pf_jidle` once** (item 8) and **the dispatch** (item 9): the jobs' entries are in the bank's last page with the
  gates, so `pf_slot` looks up one byte; `pf_jl`'s first entry is written: a column step makes it the idle job that
  works the strip's cells out, that job makes it `GATE_LQ` itself (an idle field then runs no playfield code past the
  dispatch).
- **Tools.**  elkx has `espan` (`min/h/mkelkx.sh`): spans from several start PCs to their ends, continuous across
  fields, by marked PCs; the slots are now measured as the engine sees them, from its JSR to the return
  (`min/h/slotlen.json`: 1,171 / 874 / 1,235, as before the gates; below the window 6,821 idle, least 6,815 after a
  column step, 6,817 after a vertical one), and the whole from the stub's entry to the lock read's fetch (7,190 and
  7,318 by the field's length, as before).  `min/h/plib.mjs` stops before a slot at the engine's `setup_frame` or the
  slot before's return (there is no common hand-over any more); `pcal`, `pslot_t`, `sp/tcheck.py`, `sp/place.py`
  follow.  `pcal`'s length of a unit had ended at `ss_7 + 8`, which since section 24 was not the unit's return: it
  measured the wrong span (section 30 saw it "not settle"); it ends at `ss_7r` now and every way is 506.
- **The strict gate** builds with section 31's playfield image, kept in `min/strict/pf-r1/`: its records-layer sprite
  bank takes its slots by the inter-bank call the gates replaced.

### What it freed (cycles a field, where)

| | section 31 | now |
|---|---|---|
| slot 6's pad | 56 | **100** |
| slot 7's pad (keyboard way) | 268 (64) | **312 (108)** |
| slot 8's pad | 120 | **164** |
| the stub's entry to the long slot | 100 | **53** |
| idle long slot: the sprite bank's burn | 6,060 + 548 | 6,060 + **646** (one piece) |
| least leftover after a column step | 29 units + 6 | **37 units + 0** |
| least leftover after a vertical step | 22 units + 6 | **31 units + 0** |
| the engine's slots, JSR to return | 1,171 / 874 / 1,235 | the same |
| stub's entry to the lock read | 7,190 / 7,318 | the same |

132 cycles a field in the three small slots' pads (44 each); 98 in the idle long slot's burn; 90 after a step (8
units; the vertical step's 31st unit is the dispatch's).  After the window the stub is about 25 cycles shorter in a
field whose tail is left out, which is foreground time: **8,000 loops 23,663 -> 23,638 fields**; foreground 34,867
cycles a loop (34,869: the same but for `pf_init`'s share).  Bytes free: game bank 20, sprite bank 57 and 0 timed,
playfield bank 3 (and 14 in the engine's first gap); `low` 388 -> 370 bytes.

### Not built: lw_kbd without the copy (item 2)

- **(a) the copy at 2 MHz from the sprite bank**: a 1 MHz access from 2 MHz code costs 2 cycles and one to fall in
  step, so `LDA abs : STA abs` is 12 cycles a column against 16 in `low`: 56 cycles saved in the keyboard field, not
  84-90, for 84 bytes of the sprite bank, which has 57: the hot set would give up 0.3 points of coverage (about 7
  foreground cycles a loop) for 19 cycles a field of pad.  A loop is slower than `low`'s unrolled copy.
- **(b) two buffers and an index**: `process_keys`' every-key way has sixty absolute reads of the two; with X or Y
  they need a register it does not have free, in a bank with 20 bytes.  Without touching them, every scheme that
  saves the copy pays in the foreground: e.g. the game copying only after a loop with another key down (4.6% of
  loops, by `build/min/loopkeys.bin`) is about 20 foreground cycles a loop.  Not worth 224 cycles in one field in
  three while nothing wants them.

### Checks (`v/g1`)

- **Timing-neutral** against section 31's build: identical at all 115,570 loops.
- **The whole recording in real time** (`s32/full-g1/`): pictures 17,439 checked, 0 wrong; displayed 871, 0 wrong; 0
  stores into `low`'s code; every locked field `pal 29/712 exit 158/8`, the marker read at h 168-360 as before;
  the engine's slots 1,171 x311,779, 874 x196,411 and the keyboard's 874 x115,368, 1,235 x311,779, the strip build 399
  x311,779, slot to lock 316 / 444 by the field's length; below the window 6,821 x257,067 idle, 6,815 or 6,821
  after a column step (27,008), 6,817-6,823 after a vertical one (27,621).  It is **not the same game** as section
  31's run (313,286 fields against 310,912; 83 jumps against 92): the stub's exit is shorter, so the fields fall
  elsewhere in the loops, and a real-time run diverges from there; the two runs' field counts do not compare (the
  8,000-loop profile does: 25 fields fewer).
- `pcal`: every way 506; slots as the table.  `pslot_t` 750 slots, 0 not of their length (a first run counted one
  wrong: a jump's first field, whose slots the playfield burns unlinked, taken for a slot 7; `plib` now passes those
  over).  `tcheck` 0 wrong (885 instructions).  pstep_t 2,000, pmake_t 1,800, kftest, ktest 4,000 and RW 4,000, lwtest
  842, kbtest 80 of 80 (with the forced fallbacks): 0 wrong.  Strict gate PASS.  Oracle images unchanged.  Hot
  coverage 88.5%.
- **The playfield bank and the demo**: `pf/sim.py 20000 7` walk, `KMASK=12`, `NEAR=1`, the corner: 0 wrong; slot
  6,760 / 6,440 / 6,277-6,282 (the vertical step's count was 6,274-6,279: `sim.py` counts no 1 MHz stretching; on the
  machine it is as it was, below).  `sqcheck` 65,536 squares 0 wrong; `memcheck` only the stack and the ULA at
  start-up.  `harness/pftb.mjs` five runs of 20,000 fields: 0 ring errors, 0 wrong pictures, every field `pal 29/712
  exit 158/8`, the marker read within h 200-344 as before.  `s32/demospan.mjs` (the demo's slots by elkx espan,
  against section 31's image): every length the same in every category (6,774 idle; 6,768 or 6,774; 6,770-6,776;
  1,171 / 874 / 1,235).
- **The edge test** (`mkdrv.py` re-run; seed 305, 6,000 fields): only the known classes (26 events: H1 4, H2 9, H3 5,
  H4b 6, H4d 1, H4m 1; section 31's run had 17: the fields fall elsewhere), no late interrupt, 0 display mismatches.

### Left behind

- `sp/driver.6502` (the sprite bank's old test driver, `SPR=1`): its stub is still the demo's, so with a linked
  sprite bank its lock read is about 47 cycles late.  Not in any gate; not rebuilt.
- The world scroller builds from the same engine sources and is byte for byte what the sources before give.

## 33. Item 44, the engine's part: the strip build in the slot below the window; a second unit in slot 7 (2026-11-30)

Emulated Electron only; nothing committed (the engine's working tree has one file changed: `src/raster.s`; the
sources before are in `build/min/stage/s32/elkgame-before/`, the change in `s32/elkgame-raster.diff`).  The
playfield bank, the sprite bank's timed code, `low` and the loader changed; the game bank's code did not (GAME.rom
differs from section 32's only in the playfield's image it carries).  Before-copies: section 32's build is `s32/v/g1`
and its sources `s32/src-g1/`.  Build `s32/v/h2`: `sp/SP.bin` 7a86f1ae..., `pf/PF.bin` 4407edfb..., GAME.rom
10d6420b..., LOWIMG 20d3d549....  **Installed.**

### The idea: no still-field way of the build; the build in another slot

The list's item 1 wanted a quicker strip build for a field whose window has not moved (about 240 of its 390 cycles).
Reading `strip.s`: the build reads only `wy`, `cin0`, `cout0` and its own `hkprev`; what it writes (the gadgets'
operands, `VRET`, the entry tail, the exit hook) is next read at the palette line.  So it may run any time after the
slot below the window has left those three as they will be: and in a field whose window has not moved that slot has
6,600 cycles it burns.  The whole build goes there, with no second way of it, and the 399 cycles it took between the
writes on lines 9 and 19 are slot 7's: all of them, not 240.

- **The engine** (`raster.s`, `PF` builds only): the `jsr build` after line 9's write is gone; the slot there
  (`pfhb_j`) is `CAL_TB + CAL_PFB` and the build's 399: 1,273 cycles, and the bank calls the build.  Nothing else of
  the engine changed; without `PF` the source assembles to the bytes it did (the world scroller's engine is byte for
  byte the same from the sources before and after).
- **The playfield bank**: unlinked (the demo), `pf_hb` calls the build first: the same instructions in the same
  order as before, nothing to calibrate.  Linked, the engine's JSR goes to one of two gates, by its low byte, which
  the slot below the window writes every field: `GATE7` (the playfield's copy calls the build, then the sprite bank's
  `ss_7`, as section 32) after a step (`pf_givu` writes it: six cycles of what were the steps' pads, `PF_P_COL` 9 -> 3,
  `PF_P_V` 6 -> 0: no unit lost); `GATE7S` (the sprite bank's `ss_7s`, the whole 1,273) in an idle field, whose own
  gate `GATE_LQ` calls the build and writes the byte before it pages the sprite bank (`pf_lf` does the same for the
  idle job that works the cells out).  Slot 7's kind is so a function of this field's job alone.
- **The sprite bank**: `ss_7s` runs **two units** (pad 194), or, when the game has asked for the keyboard, **a unit
  and the read** (pad 8).  For that to fit: the still field's keyboard way is laid before `kp_kbd` and falls into it;
  the request is cleared in the bank (`LDA #0 : STA KB_REQ`, out of `low`); `lw_kbd` pages the sprite bank again by
  an immediate (the loader writes it with `lw_sp`).  `kp_kbd`'s two tables are in the sprite bank's copies of two
  gates' first bytes, which are never run there (15 bytes found).
- **Bytes** (the playfield bank had 3): the unlinked burn's fixed pad is in its callers' microseconds (`pf_give` is
  `JMP P% + 3` and `pf_burn`: 19 bytes back); `pf_ha`, `pf_hc`, `pf_palfix` moved into the engine's gaps; `pf_slot`,
  two of the link tables and `pf_sq` fill a hole that keeps the step code where it was.
- **Two things found on the way.**  `src/espad.6502`'s `ESPADS` assembles one NOP for a pad of 0 and for the NOPs of
  a pad of 3 (a `FOR` that runs once for none), so those two pads are written out.  And **the vertical step's time
  depends on where its code is**: moved by a few bytes it is 3 cycles longer on a bare 6502 (branches that cross a
  page) and 6 on the machine; `pf_bcol` to `vj_do`'s end are therefore kept at section 31's addresses plus two, with
  never-run bytes where a pad shrank.

### What is available now (per field, by kind)

| | window still (82% of fields) | window moved |
|---|---|---|
| slot 6 (1,171) | two units + 100 | the same |
| slot 7 (1,273 with the build's 399) | **two units + 194**; keyboard field: **the read, a unit + 8** | the build, one unit + 312; keyboard field: the build, the read + 118 |
| slot 8 (1,235) | two units + 164 | the same |
| below the window | the build, then **6,346 cycles burnt in one piece** (`KP_LQ` + 12 x 505 + `KP_LP`) | the step, then at least 37 units of 12 (column) or 31 (vertical), no pad |
| units a field | 6 (5 with the keyboard) | 5 (4) |

Slot 7 fits a second 506-cycle unit in still fields with 194 to spare, and it is added.  **What it changes**:
particles are demand-limited (62% of all units find nothing due), so little: in the whole recording the loops whose
pass had to wait for the one before fell from 7.1% (section 32's run) to 3.3%, requests dropped at a full ring from
437 to 139 (two different real-time games: indicative only).  Nothing in the foreground: 8,000 loops 23,638 fields,
34,870 foreground cycles a loop (section 32: 23,638, 34,867).

### Not built of the engine items, and why

- **`setup_frame` skipped in still fields** (item 7, about 215 cycles): they would join the 6,346 already burnt.  The
  price: the tail sometimes makes a vertical step and then finds no square for the next slot's move, so an idle field
  can follow a change of `wy`; the idle job would need telling (a store in the tail: about 5 foreground cycles a
  loop), or a third idle gate chosen by a test of `pf_tv`; and the playfield bank has 10 bytes.  Foreground cycles
  for more burn: not taken.
- **`frame_tail`'s 40 cycles** (item 6): not a spare delay.  The top mode's write is at h 744-888 of line 311
  (latest allowed about 888) and the lock's marker read at h 168-360 of line 0 (earliest allowed 152): both ends of
  that stretch are at their limits, so its length is pinned by the fields' jitter.  It can be filled, not given away:
  the field-parity toggle (10 cycles) and the lead-in half of `setup_frame` (about 75, bank memory only) could run
  there if the write moved 40 cycles earlier in line 311.  About 40 cycles a field (3 units after a step); it is a
  re-ordering on the lock's own path and was left.
- **The 313-line field's 128 cycles**: usable only if the slot is told the parity: 8 cycles of every short field's
  slot, or a store a field; ten units in every other field for a unit less in the rest.  Not taken.
- **The slot merge by band phase** (item 11): not started.  Slot 7 already has the build's time in still fields; a
  merge would add the two writes and two gates' overhead (about 90 cycles) in phases 0 and 3 and make one piece of
  about 3,680, at four calibrated slot plans.

### Checks (`v/h2`)

- **Timing-neutral** against section 32's build (itself identical to section 31's): identical at all 115,570 loops.
- **The whole recording in real time** (`s32/full-h2/`): 304,926 fields (again a different real-time game from the
  runs before: not to be compared); pictures 17,390 checked, 0 wrong; displayed 869, 0 wrong; 0 stores into `low`'s
  code; every locked field `pal 29/712 exit 158/8`, the marker read at h 168-360.  The engine's slots: 1,171
  x303,413; **1,273 in each of slot 7's four ways** (the build and a unit x39,100; two units x148,925; the build and
  the keyboard x13,688; a unit and the keyboard x101,700); 1,235 x303,413; slot to lock 316 / 444; below the
  window 6,821 x231,338 idle and x19,287 with the cells worked out, 6,815 or 6,821 after a column step, 6,817-6,823
  after a vertical one.  The stub's entry to the lock read (3,000 loops, `s32/gate-h2/es-whole.log`): 7,190 / 7,318 and
  the same values after each kind of step as sections 31 and 32.
- `pcal`: every way 506; the slots as above.  `pslot_t` 1,040 slots (slot 7 forced to each kind: either gate is right
  in any field), 0 not of their length; the keyboard's way 60 slots, columns, summary and packed keys right.  `tcheck`
  0 wrong (906 instructions).  pstep_t 2,000, pmake_t 1,800, kftest, ktest 4,000 and RW 4,000, lwtest 842, kbtest 80 of
  80: 0 wrong.  Strict gate PASS (it has its own loader now, `min/strict/loader.6502`: the present one writes a byte
  of the present `low`).  Oracle images unchanged.  Hot coverage 88.5%.
- **The playfield bank and the demo**: `pf/sim.py 20000 7` walk, `KMASK=12`, `NEAR=1`, the corner: 0 wrong; slot
  6,760 / 6,440 / 6,277-6,282 as section 32.  `sqcheck`, `memcheck`: as before.  `harness/pftb.mjs` five runs of
  20,000 fields: 0 ring errors, 0 wrong pictures, every field `pal 29/712 exit 158/8`, the marker read within h
  200-344.  `s32/demospan.mjs`: the long slot's every category as section 31's image; the three above 1,171 / 1,273
  (874 and the build's 399, now one JSR) / 1,235.
- **The edge test** (`mkdrv.py` re-run; seed 305, 6,000 fields): 17 events, only the known classes (H1 2, H2 8, H3 1,
  H4b 4, H4d 2), no late interrupt, 0 display mismatches.
- 8,000 loops: 23,638 fields, 34,870 foreground cycles a loop.  Bytes free: game bank 20; sprite bank 11 and 0 timed;
  playfield bank 10, and about 40 in holes before page-aligned tables and in the engine's gaps (12, 13, 10, 6); `low` 364 bytes
  (68 free under the cold area).

### The sprite-bank items (35, 39, 31, the rest of 43): not built

- **Main memory really free** (asked for 39 and 31): 68 bytes between `low` and the cold area, 50 between the cold
  blocks and the memo; &2D00-&2F1F is the edge test's driver's (510 of 544).  So 39 (about 900 bytes of sheet
  rectangles or rare code) has no room; nor 31(b) (170 bytes).  31(a) (85 bytes: the teleporting far/far dry plot)
  would fit only if the cold area began 68 bytes lower; not started.
- **35** (sheet images at one alignment): the premise holds (4,924 bytes for two alignments).  Read for the design: a
  stored byte is two byte columns (pixels p0 p1 at bits 6,4 / 2,0 and p2 p3 at 7,5 / 3,1; `q_hf` shifts for the second);
  the odd alignment's byte column is (p1, p2) of one stored byte or (p3, p0) of two neighbours, each with its pixels in
  other bit places: so two more interleaves of the colour-table cache (256 bytes each, `ct_get` making them), a
  two-read form of the sheet loop for alternate columns (its restart for `low`'s rewind at the first read), and the
  first and last columns' edges.  Net about 2,000 bytes to the hot set rather than 2,750.  A batch of its own; not
  started.
- **43**: the thunks' two main-memory reads as immediates save about 6 cycles a loop if the bytes stay where they are
  (a NOP in the hole), not 20; the rest not looked at.

## 34. Housekeeping after section 33; the thunks' immediates and the plotter's kept low byte (item 43) (2026-11-30)

Emulated Electron only; nothing committed; the engine untouched (its one uncommitted file is still section 33's
`src/raster.s`).  Work area `build/min/stage/s34/` (the scripts of `s32` with their paths changed; before-copies of
the sources `src-before/`, of the engine `elkgame-before/`, of the builds `e-before/`, `sp-before/`, `pf-before/`).
Starting state checked: `sp/SP.bin` 7a86f1ae..., `pf/PF.bin` 4407edfb..., GAME.rom 10d6420b..., 8,000 loops 23,638
fields, 34,870 foreground cycles a loop.

### Housekeeping

- **The world scroller** (`port/world`): it builds, and its engine and disc are byte for byte the same from the
  engine's sources before section 33, from the engine's committed HEAD and from the working tree (`world.ssd`
  9370cece..., `WORLD` 1c4bd9cb...; `s34/world/`).  **Its own check does not pass, and did not before sections 32-33
  either**: `WORLD=1 KMASK=15 PICEVERY=5 node harness/worldtb.mjs 20000`: 1,134 of 19,910 fields wrong, 1,805 of
  3,982 pictures wrong, no field at the standard timing (`pal 28/472 exit 156/1016` where it wants `pal 29/712 exit
  158/8`).  The same result with the engine at its committed HEAD: the scroller's sources are of 21 November 00:41
  and the engine's commits from 21 November 21:34 on (56 wide at character 16, the one-read lock) came after; its
  tail (`W_TOPFIX`) was never calibrated again.  `world/world.ssd` (f3f610e1..., the copy of 21 November) is not what
  the sources build now.  Not fixed here: "keeps building" is true, "keeps working" is not.
- **`sp/driver.6502`** (the old `SPR=1` test driver): its header now says it is stale (not rebuilt since section 31,
  the demo's stub, lock read about 47 cycles late with a linked sprite bank, knows none of the gates) and what
  bringing it in line would take.  Cheaper than doing it: nothing uses it.

### Built (build `s34/v/t1`, sources `s34/src-t1/`): **installed**

- **The thunks' bank numbers as immediates** (`pf/ipc.6502` `TH_FG`; the list's "thunk immediates").  `TH_SPDRAW`,
  `TH_PFTARGET` and `TH_RET` began `LDA TH_SPB` / `TH_PFB` / `TH_HOME`: a read of main memory from a bank, 5 to 6
  cycles.  They are `LDA #n` now, the three operands written into every bank's copy by the loader (`min/loader.6502`
  `ld_go`, which every harness enters).  `TH_SPDRAW` and `TH_PFTARGET` stay at &BFDB and &BFEA (the profilers know
  them); `TH_RET` is &BFF5; three bytes of the area are spare.  Measured per instruction: the load 5.0-5.9 -> 2.0
  cycles, 5.26 loads a loop.  A foreground bank switch is now 13 to 14 cycles (`LDA #` 2, `STA TH_CUR` 5-6, `STA
  &FE05` 6); it was 17.
- **`plot_sprite_continued` keeps the screen's low byte in Y** (`sp/plot.6502`): `TAY` after its store, `TYA` where
  it was loaded again, and at `L0DBC` (5.03 passes a loop) `TYA` for `LDA this_object_screen_y_low-2,X`.  The dead
  second store of `screen_address+1` is left: it is the game's zero page.

| 8,000 loops | section 33 | now |
|---|---|---|
| fields | 23,638 | **23,619** |
| foreground cycles a loop | 34,870 | **34,838** |
| the plotter outside its line loops ("sprite") | 2,454 | 2,425 |

`sp/SP.bin` 47a4c734..., `pf/PF.bin` 58ab05ba..., GAME.rom 2235e4aa..., LOWIMG 20d3d549... (unchanged).
Before-copies `sp/SP-before-thunkimm.bin`, `pf/PF-before-thunkimm.bin`.  Bytes free: game bank 20, sprite bank 14
and 0 timed, playfield bank 10.

### Checks (`v/t1`, `s34/gate-t1/`, `s34/full-t1/`)

- **Timing-neutral** against section 33's build: identical at all 115,570 loops.
- **The whole recording in real time**: 303,760 locked fields, every one `pal 29/712 exit 158/8`, the marker read at
  h 168-360; pictures 17,541 checked, 0 wrong; displayed 877, 0 wrong; 0 stores into `low`'s code; the engine's slots
  1,171 x303,761, 1,273 in each of slot 7's four ways (39,327 / 149,067 / 13,765 / 101,602), 1,235 x303,761, slot to
  lock 316 / 444; below the window 6,821 idle, 6,815 or 6,821 after a column step, 6,817-6,823 after a vertical one:
  `min/h/slotlen.json`'s.  Stub's entry to the lock read 7,190 / 7,318 and the values after a step as before.
- `pcal` every way 506, the slots as the table of section 33; `pslot_t` 1,040 slots 0 wrong; `tcheck` 0 wrong;
  pstep_t, pmake_t, kftest, ktest and RW, lwtest, kbtest: 0 wrong.  Strict gate PASS.  Oracle images unchanged.  Hot
  coverage 88.5%.
- The playfield bank (its image changed: the thunks): `pf/sim.py` four runs 0 wrong; `sqcheck`, `memcheck` as before;
  `harness/pftb.mjs` five runs of 20,000 fields: 0 ring errors, 0 wrong pictures, every field `pal 29/712 exit 158/8`;
  `demospan`: every length as section 33's.
- The edge test (seed 305, 6,000 fields): 19 events, known classes only (H1 5, H2 8, H3 2, H4b 3, H4m 1), no late
  interrupt, 0 display mismatches.

## 35. Item 35 built and measured: the sheet kept once (hot coverage 88.5% -> 96.0%); gated, **not installed** (2026-11-30)

Build `s34/v/s1` (on section 33's banks) and `s34/v/u1` (on section 34's); sources `s34/src-s1/sp`, `s34/src-u1/`; the
change as a patch against section 34's `sp/`: `s34/item35.diff` (`sp/loops.6502`, `plot.6502`, `sp.6502`, `mksp.py`,
`mkvars.py`, `ktest.py`).  The sprite bank only: the game bank, `low` and the playfield bank are untouched.

### The design as built (simpler than section 33's read)

- **One stored image a sprite** (`mksp.py` `coldrect`): an empty pixel, then the row's pixels, four to a stored byte.
  Pixel k of the four has its two bits at bits 7 - k and 3 - k.  A byte column of the screen is two neighbouring
  stored pixels (m - 1, m); m goes up by 2 a column (down, mirrored across), and both alignments and both ways round
  are the same data: upright m = 2 x the byte column + 2 - the alignment; across m = pixels + alignment - 2 x the
  byte column.
- **One colour-table interleave, not three.**  With that bit layout three of the four pairs are one shift from the
  same four bits (6, 2 the left pixel; 5, 1 the right): pixels (0,1) by `LSR A`, (1,2) as stored, (2,3) by `ASL A`:
  the sheet loop is what it was with `q_hf` one of three opcodes and `AND #&66`.  `sp_ct` is still 256 bytes (table
  number at bits 7, 4, 3, 0).
- **The fourth pair** (pixel 3 of one stored byte, pixel 0 of the next) is two reads: `q_cd` is then patched to `JMP
  q_xd`, a head outside the loop's page (`LDA cur,X : LSR : LSR : AND #&22`, `LDA prev,X : ASL : ASL : AND #&44`, `ORA`),
  which comes back to `q_ct` or `q_s`.  The loop's addresses do not move, the restart of an interrupted store is
  still `q_cd` (it re-runs the JMP), so `low` and `min/mkbanks.py` are unchanged.  About 20 cycles a byte more, on a
  quarter of sheet bytes.
- **No edge columns.**  The leading empty pixel covers the left edge.  The one pair that reads past an image's last
  stored column (sprites whose width is 3 more than a multiple of 4) reads the next image's first column, whose
  pixel 0 is its empty one: the images are stored lowest first so that it has rows enough (`mksp.py` checks every
  one, and pads after the last).
- `sp_sl`/`sp_sh` are one entry a sprite (250 bytes back); `q_cold` works out m; the column step (`qs_col`) and the
  column-at-a-time path (`q_cy`, by `q_kcp`) are shorter than what they replace.

Sheet data 4,924 -> 2,667 bytes; with the tables and code, **2,383 bytes** to the hot set: `HOTBYTES` 3,060 -> 5,440,
27 -> 46 hot images (19 -> 30 pairs).

### Measured

| | section 33 | + item 35 (`s1`) | section 34 | + item 35 (`u1`) |
|---|---|---|---|---|
| hot coverage (the recording's plotted bytes) | 88.5% | **96.0%** | 88.5% | **96.0%** |
| 8,000 loops: fields | 23,638 | 23,615 | 23,619 | 23,594 |
| 8,000 loops: foreground cycles a loop | 34,870 | **34,832 (-38)** | 34,838 | **34,797 (-41)** |
| sheet bytes a loop / their cost | 6.52 / about 322 | 2.61 / about 155 | | |
| whole recording, the same game (timing-neutral run's foreground cycles) | 3,244,639,954 | 3,240,466,322 (**-36 a loop**) | 3,242,713,842 | 3,238,559,154 (-36) |

**The gain is 36 to 41 cycles a loop: under the bar of about 50 set for this item, so it is not installed.**  It costs
no timed-path cycle (the timed code is byte for byte the same) and passes the whole gate (below); installing it is
`cp build/min/stage/s34/v/u1/sp/SP.bin sp/SP.bin` on section 34's banks, or `patch -p2 < item35.diff` in `sp/` on
later sources.  Why less than the 160-200 estimated: the estimate took section 17's 20-25 cycles a point of
coverage, but the sheet's bytes are only 6.5 of 112 plotted a loop (5.8%; the whole path costs 322 cycles a loop),
and a hot byte still costs about 27 with its share of the set-up.  **The ceiling of sprite coverage**: at 100% the
last 155 cycles of sheet path would be about 70 of hot path: at most about 85 cycles a loop beyond this build.

A measure found on the way: **the timing-neutral run's `free_cycles`** (in `tn.log`) is the foreground's time over
the whole recording in the one game every build plays (the same 123,424 images): the like-for-like figure the
real-time whole runs cannot give (theirs: 305,250 fields for `t1`, 320,255 for `u1`, different games: 82 and 89
jumps).  Section 33 -> 34: -17 cycles a loop over the whole recording.

### Checks (`u1`: `s34/gate-u1/`, `s34/full-u1/`; `s1`: the compare, 3,000 loops of pictures)

- **Timing-neutral** against section 33's build: identical at all 115,570 loops (`s1` and `u1`).
- The whole recording in real time (`u1`): 318,637 locked fields, every one `pal 29/712 exit 158/8`; pictures 16,058
  checked, 0 wrong (the check draws every sprite from the reference images: it is the test of the new sheet path);
  displayed 802, 0 wrong; 0 stores into `low`'s code; slots 1,171 / 1,273 (four ways) / 1,235, 316 / 444.
- `ktest` (its model and its sheet cases rewritten for the pairs; a build before is compared on hot spans only)
  4,000 and RW 4,000: 0 wrong; lwtest, tcheck, kftest, pslot_t 1,040, pstep_t, pmake_t, kbtest, pcal: as section 34.
  Strict gate PASS; oracle images unchanged; playfield checks and the demo as section 34 (its image is the same);
  edge test 15 events, known classes (H2 7, H3 2, H4b 3, H4d 3), no late interrupt, 0 display mismatches.
- Bytes free with it: sprite bank 12 (9 on section 33's) and 0 timed.

## 36. Item 31 (a): the dry plot of a teleporting object that is off the screen (2026-11-30)

Emulated Electron only; nothing committed.  The game bank and the cold area changed (`min/exile.6502`,
`min/layout.6502`, `min/cold.txt`); the sprite and playfield banks are section 34's.  Before: `s34/v/t1`, sources
`s34/src-t1/`.  Build `s34/v/a1` (sources `s34/src-a1/`): GAME.rom f8495244..., LOWIMG 52dfa6cc....  **Installed**
(`build/min/e`; `sp/SP.bin` 47a4c734... and `pf/PF.bin` 58ab05ba... as section 34).

### What was sent to the plotter for nothing

`plot_object`'s off-screen test sent every teleporting object to the real plotter (`p_rj_a0`): `plot_sprite`
shrinks a teleporting object's rectangle and moves its x low and y low (the game's zero page, read afterwards), so
the dry plot could not stand in.  0.43 of the 2.25 thunk calls a loop were these (sprites that sit far from the view
with their timer running), each about 780 cycles to draw nothing.

### The dry plot

- **The test is the one already there, unchanged.**  The shrunk rectangle is inside the whole one (its top moves down
  by half of what its height loses), and the test's bands are for the whole rectangle whatever the low bytes are: far
  is still off the screen, the inside band still uncut, after the shrink and after its carry into x or y.  So the
  teleport test at `p_rj_a0` is gone (it ran 4.88 times a loop) and a teleporting object takes the same far test;
  where the test ends in a dry plot (`p_rj_w`, 2.73 a loop) the flag is looked at, and a teleporting object goes
  through `tp_dry` first.  The skip flags and the on-screen flag are the test's: the real plot's are the same
  (&0F, &0E, &0B by the same rotations).
- **`tp_dry`** (71 bytes, in the cold area: `min/cold.txt`): `ps_size`'s height, then
  `plot_sprite_resize_if_teleporting` for the new image, down then across, instruction for instruction but for
  three things: `this_sprite_a`/`_b` (the plotter's own; 0 there, so the add of them is a `CLC`); the shifts by a
  counted loop, not a patched branch; the masks from its own three bytes.  It leaves the height and width shrunk by
  the timer, x low and y low moved, the carry into x or y, `zp_various_9c`: what the plotter left.
- **Room**: `COLD_ORG` &05B0 -> &056C (the 68 bytes that were free under the cold area); the game bank takes 3 bytes.

| | section 34 | now |
|---|---|---|
| 8,000 loops: fields | 23,619 | **23,521** |
| 8,000 loops: foreground cycles a loop | 34,838 | **34,687 (-151)** |
| thunk calls a loop | 2.25 | 1.82 |
| the plotter outside its line loops / the game | 2,425 / 24,769 | 2,069 / 24,962 |
| whole recording, the same game (timing-neutral run's foreground cycles) | 3,242,713,842 | 3,224,396,722 (**-158 a loop**) |

Bytes free: game bank 17, sprite bank 14 and 0 timed, playfield bank 10; the cold area's code ends at &2851 (47
bytes before the memo at &2880); `low` 364 bytes, nothing free under the cold area now.

### Checks (`v/a1`, `s34/gate-a1/`, `s34/full-a1/`)

- **Timing-neutral** against section 33's build: identical at all 115,570 loops: every byte of the traced state the
  shrink writes is what the plotter wrote.
- The whole recording in real time: 310,810 fields (a different game again: 85 jumps); 309,244 locked fields, every
  one `pal 29/712 exit 158/8`, the marker read at h 168-360; pictures 17,250 checked, 0 wrong; displayed 862, 0
  wrong; 0 stores into `low`'s code or the cold area's; slots 1,171, 1,273 (four ways), 1,235, 316 / 444; below the
  window 6,815-6,823 as `min/h/slotlen.json`; stub's entry to the lock read: the same values as section 34.
- `pcal`, `pslot_t` 1,040, `tcheck`, pstep_t, pmake_t, kftest, ktest and RW, lwtest, kbtest: 0 wrong.  Strict gate
  PASS.  Oracle images unchanged (`tp_dry` is empty without `MIN`).  Hot coverage 88.5%.  Playfield checks and the
  demo: as section 34 (the same image).
- The edge test (`mkdrv.py` re-run: the cold area moved; seed 305, 6,000 fields): 20 events, known classes only (H2
  9, H3 5, H4b 4, H4d 2), no late interrupt, 0 display mismatches.

### Where the three batches leave the build

8,000 loops: 23,638 -> **23,521 fields**, 34,870 -> **34,687 foreground cycles a loop** (sections 34 and 36; with
section 35's sheet, not installed, 34,797 on section 34's banks: about 34,646 on these, not measured).

## 37. A fourth 16K bank (the user's ruling of 2026-11-30): what it would take, what a switch costs, what it buys (2026-11-30)

Nothing built with a fourth bank.  The pricing, from the measurements of sections 34-36:

### Taking a fourth bank

- **elkx**: all of slots 0-7 and 12-15 are writable sideways RAM (tested: a byte stored and read back in each;
  `scratchpad t4`); the harness loads banks by `rom SLOT 0 FILE`.  The port's slots are 6 (playfield), 5 (sprites), 4
  (game); a fourth would be 7.
- **The loader** (`min/loader.6502`): it already searches 4, 5, 6, 7, 0-3, 12-15 for banks that hold a write and
  are not a ROM image; a fourth is a count, a fourth entry of `ld_bank` and a fourth file.  Since section 34 it also
  writes the banks' numbers into the thunks, where a fourth bank's would go.
- **Tools that name the three slots**: `min/h/elkrun.mjs`, `kbtest.mjs`, `plib.mjs`, `min/grind/prof*.mjs`,
  `min/edgetest/etlib.py` (each: one more `rom` line and a fourth byte of the banks file); `min/mkbanks.py` only
  copies the images.
- **A switch costs** (measured, section 34's thunks): in the foreground `LDA #n : STA TH_CUR : STA &FE05` = 13 to 14
  cycles (both stores are 1 MHz accesses), so a call into another bank and back is two switches and a JSR/RTS more:
  about 55 cycles (`TH_SPDRAW` + `TH_RET` as they stand).  In the interrupt a gate is `LDA #n : STA &FE05 : JMP`: 11,
  and the sprite bank's slots already pay it: a slot could go to the fourth bank instead for nothing, but two banks
  in one slot is 22 cycles and 16 bytes of gate more.  The interrupt's exit pages `cur_bank` whatever it is; `low`'s
  rewind of an interrupted screen store knows only the sprite bank's loop page.
- **What a bank cannot do**: code in one bank cannot read another's bytes.  The plotter's line loops read the image
  from the bank they run in, and write their own operands; the plotter's variables, views and window are sprite-bank
  bytes; the game's rare code needs the game bank's arrays.  So a fourth bank holds only (a) data fetched through a
  copy, (b) code that touches nothing but zero page and main memory, (c) a second complete copy of something.

### Sprites (the direct route to 100% hot)

| split | what it needs | hot coverage | estimate against section 34, cycles a loop |
|---|---|---|---|
| section 35 as built: compact sheet in the sprite bank, no fourth bank | built | 96.0% | **-36 to -41, measured** |
| + the sheet's data in the fourth bank, fetched an image at a time into a 160-byte buffer (the sheet loop stays) | fetch about 800 cycles a sheet image; 2,750 bytes more of hot set | 98.6% | about -65 (-30 more: the 1.6 sheet bytes a loop that go hot save about 50, the fetches cost about 20) |
| hot set over two banks (the loops, the cell set-up and their variables in both; one switch an image) | a second plotter state, or its variables in main memory; 14-27 cycles x 1.65 images a loop | 100% | about -80 +25 to +45 of switches: about -40: no better than the first row |
| the particles and the slots' code in the fourth bank, the sprite bank all plotter | the window's place published to main memory every field (about 30 cycles a loop), the plotter's reads of it 1 MHz (about 20) | 99.1% | about -75 +50: about -25 |
| no sheet path at all: a cache of rendered hot images in the sprite bank, filled from the fourth bank on a miss | a renderer and its sheet in the fourth bank (about 2.5K), a cache and its tables, the sheet loop and `ct_get` gone | 99% static + the scene's own | about -100 to -120 if misses are rare (a miss is 5,000-25,000 cycles) |

The prize is small because the sheet is already rare: **everything beyond section 35's build is at most about 85
cycles a loop** (0.25%), and each way of reaching another bank's bytes costs most of it.  Only the last row could
earn it, and it is a rebuild of the plotter's image lookup with a new failure mode (a scene that cycles more images
than the cache holds).  Not built.  If sprite-bank bytes are wanted for anything else (below), section 35's build is
where they come from: 2,383 bytes at no cost.

### The items dropped for want of bytes, looked at again

- **Item 31 (a)**: built without a fourth bank: section 36.
- **Item 31 (b)** (one axis far, the other in an edge band: about 0.7 calls a loop that draw nothing, about 570
  cycles each): the game needs one axis of `plot_sprite_continued` exactly (the flag, and the width an edge leaves):
  about 130 bytes of game code that reads the game's zero page and the view: it must be in the game bank or the cold
  area, not a fourth bank.  The cold area has 47 bytes after section 36, the game bank 17.  **The real blocker is the
  edge test's driver**, which sits in the product's free main memory (&2D20-&2F1F, 510 bytes): moved (a fourth bank
  in the edge test's machine could hold it behind main-memory trampolines, or half of it in pages 2-3, which are
  fine for a test), the memo's tables go up a page and the cold area has 256 bytes more.  Estimate about 230 cycles
  a loop.  Not started: the next thing to build.
- **Item 39** (sheet rectangles or rare sprite-bank code elsewhere): moot: section 35's build frees more than it
  asked for, in the bank.  The rare code it named (`sp_init`, `po_init`, `kp_init`, `q_each`, `ct_get`) writes
  sprite-bank variables: it cannot run from another bank.
- **`lw_kbd` without the copy** (84 sprite-bank bytes, 56 cycles in the keyboard field's slot): needs section 35's
  bytes, not a fourth bank (the read runs in main memory with the keyboard paged; the copy would run in the sprite
  bank's slot).  Still slot time nothing asks for.  Not built.
- **Game-bank inlines**: the game bank's shortage is a main-memory shortage (rare game code goes to the cold area,
  not to a bank it cannot see its arrays from).  Same blocker as 31 (b): the edge test's driver.
- **Item 43's static objects sent again because SP_GEN moved**: priced, not built.  Game side it needs the view kept
  at the last plot and a band test against both views: about 110 bytes of game bank or cold area (as above), for
  0.065 calls a loop (about 60 cycles).  Sprite-bank side (an early out in `sp_po` when the object is unchanged and
  whole in the slot's view and in the new one; the slot's view may stay stale: the clips are the same while the image
  is whole in both) it needs the compare chain on every call that passes its first tests: about 50 cycles a loop of
  tests for about 65-100 saved.  Under the noise; left.

### The slot merge by band phase (item 44's last engine piece): priced, not built

The writes on lines 9 and 19 (`fw9`, `fw19`) change the mode only when the band ends there: with no band or a band
to line 29 both are no-ops (the three slots could be one: 1,171 + 1,273 + 1,235 and about 90 cycles of two writes
and two gates: about 3,770), with a band to line 9 the last two could be one (about 2,550), to line 19 the first two
(about 2,490).  What it frees: 45 or 90 cycles a field of slot time, and the three pads in one piece (458 + 90 = 548
in a still field, 576 + 90 where the window moved): **one more 506-cycle unit a field in two phases of four**.  The
particles do not want it (62% of units find nothing due; requests dropped in the whole recording 139-228), and the
keyboard's read fits already.  What it costs: four calibrated slot plans chosen a field by `setup_frame`, three more
gates and their slot code in the sprite bank (timed bytes free: 0) and the playfield bank (10 free), every timing
tool taught the plans.  Nothing can use it today; the one job that would (a sprite plotted in the interrupt wants a
long piece) is not built.  Left.

## 38. Item 35 installed: the sheet kept once (2026-11-30)

Emulated Electron only; nothing committed; the engine untouched (its one uncommitted file is still section 33's
`src/raster.s`).  Work area `build/min/stage/s38/` (the scripts of `s34` with their paths changed; before-copies of the
sources `src-before/`, of the engine `elkgame-before/`, of the builds `e-before/`, `sp-before/`, `pf-before/`).
Starting state checked: `sp/SP.bin` 47a4c734..., `pf/PF.bin` 58ab05ba..., GAME.rom f8495244..., 8,000 loops 23,521
fields, 34,687 foreground cycles a loop.

Section 35's build was held back by a bar of about 50 cycles; the bar is lifted (it costs nothing, and its bytes are
what sections 39 and 40 are built with).  `s34/item35.diff` applied to `sp/` on section 36's sources gives the image
section 35 gated (`sp/SP.bin` 0af5e2cf..., byte for byte `s34/v/u1`'s); the game bank and the playfield bank are
section 36's.  Build `s38/v/u2`, sources `s38/src-u2/`.  **Installed**; before-copy `sp/SP-before-item35.bin`.

| | section 36 | now |
|---|---|---|
| 8,000 loops: fields | 23,521 | **23,491** |
| 8,000 loops: foreground cycles a loop | 34,687 | **34,635 (-52)** |
| hot coverage | 88.5% | **96.0%** |
| whole recording, the same game (timing-neutral run's foreground cycles) | 3,224,396,722 | 3,220,332,946 (**-35 a loop**) |

Checks (`s38/gate-u2/`, `s38/full-u2/`): timing-neutral against section 36's build identical at all 115,570 loops.  The
whole recording in real time: 327,669 locked fields, every one `pal 29/712 exit 158/8`, the marker read at h 168-360;
pictures 15,705 checked, 0 wrong; 0 stores into `low`'s code or the cold area's; slots 1,171, 1,273 (four ways), 1,235,
316 / 444; below the window 6,815-6,823.  `ktest` and RW 4,000, lwtest 842, `tcheck`, kftest, `pslot_t` 1,040, pstep_t,
pmake_t, kbtest, `pcal`: 0 wrong.  Strict gate PASS; oracle images unchanged; playfield checks, `pftb` five runs and
the demo's spans as section 34; the stub's entry to the lock read as section 36.  Edge test (seed 305, 6,000 fields): 16
events, known classes only (H1 2, H2 5, H3 5, H4b 3, H4d 1), no late interrupt, 0 display mismatches.  Bytes free:
sprite bank 12 and 0 timed.

## 39. `lw_kbd` without the copy: the columns' history copied in the sprite bank (item 44) (2026-11-30)

Section 32 priced it and had no bytes for it: `lw_kbd` (in `low`, main memory, 1 MHz) copied each of the fourteen
columns it last read to `KB_PREV` before reading the matrix: 16 cycles a column.  The copy is now the slot's own, in
the sprite bank before it calls `lw_kbd` (`sp/part.6502`, `kp_kbc`: fourteen `LDA KB_BUF + c : STA KB_PREV + c`, 12
cycles a column from 2 MHz code), and both kinds of field's keyboard way run the one copy of it (`ss_7k` is its pad
and `JMP kp_kbc`).

- **56 cycles of the keyboard field's slot 7 are pad**: `KP_S7K` 8 -> 64 (a still field: a unit, the read, 64 over);
  a field whose window moved: `KP_S7KE` 110 -> 111 with it: the build, the read and 175 over (it was 118).  Nothing
  wants them yet: a second unit needs 506.  (Not `pcal`'s `WRITE=1`: with the pads' floor at 2 it shortens every
  unit by 2 and sends the slots after it; the two constants were set by hand and `pcal`, `pslot_t` prove them.)
- **`low` is 84 bytes shorter** (364 -> 280: &0400-&0517), and the cold area begins at &0518 (`COLD_ORG`): 84 bytes of
  main memory to the product.
- The sprite bank pays 79 bytes (the copy's 84, less the second way's own `LDA #0 : STA KB_REQ : JSR`): `HOTBYTES` 5,440
  -> 5,370; hot coverage 96.0% -> 95.8%.

Build `s38/v/k1` (sources `s38/src-k1/`): `sp/SP.bin` 9f04c3d7..., GAME.rom 9893825f... (its code moved with the cold
area's start; nothing of it changed), LOWIMG eae26a45....  **Installed**; before-copy `sp/SP-before-kbcopy.bin`.

| | section 38 | now |
|---|---|---|
| 8,000 loops: fields | 23,491 | **23,474** |
| 8,000 loops: foreground cycles a loop | 34,635 | **34,616** |
| whole recording, the same game | 3,220,332,946 | 3,220,192,276 (-1 a loop) |

(The foreground's 19 cycles on the first 8,000 loops are the cold area's code 84 bytes lower: branches and indexed
reads that crossed a page; over the whole recording nothing.)

Checks (`s38/gate-k1/`, `s38/full-k1/`): timing-neutral identical at all 115,570 loops.  The whole recording in real
time: 316,962 locked fields, every one `pal 29/712 exit 158/8`, the marker read at h 168-360; pictures 15,339 checked,
0 wrong; 0 stores into `low`'s code (&040C-&0518) or the cold area's; slots 1,171, **1,273 in each of slot 7's four
ways** (54,882 / 146,659 / 20,206 / 95,216), 1,235, 316 / 444; below the window 6,815-6,823.  `pslot_t` 1,040 slots 0
not of their length, the keyboard's way 60 slots with `KB_PREV`, `KB_BUF`, `KB_REQ`, `KB_SO`, `KB_PK`, `KB_PKH` right;
kbtest 80 of 80; `pcal` every way 506; `ktest` and RW, lwtest, `tcheck` (929 instructions), kftest, pstep_t, pmake_t:
0 wrong.  Strict gate PASS; oracle images unchanged; playfield checks, `pftb`, the demo's spans and the stub's entry
to the lock read as before.  Edge test: 17 events, known classes only (H1 2, H2 5, H3 5, H4b 4, H4d 1), 0 display
mismatches.  Bytes free: sprite bank 1 and 3 timed.

## 40. Item 31 (b) in the sprite bank; the edge test's driver out of the product's main memory; `tp_dry` back in the bank (2026-11-30)

One batch, build `s38/v/f1` (sources `s38/src-f1/`; all of this section's and the two before's changes as patches
against section 36's sources: `s38/sp-s38.diff`, `min-s38.diff`, `pf-s38.diff`): `sp/SP.bin` ecdde629..., `pf/PF.bin`
58ab05ba... (unchanged), GAME.rom 6101137f..., LOWIMG 76efc71f....  **Installed**; before-copy `sp/SP-before-ebdry.bin`
(section 39's build is `s38/v/k1`).  The parts were measured apart: `v/e1` is the sprite bank's part alone.

### Item 31 (b): where it went, and why not the game bank

Section 37 planned about 130 bytes of game code in the cold area, once the edge test's driver was out of the way.
Two measurements changed that (section 41): cold code runs at half speed (the calculation there would cost about what
the plotter's does), and a game-bank byte costs about a cycle a loop.  The sprite bank's bytes cost a thirtieth of
that since item 35, the plotter's views and the sprite tables are there already, and the call is paid anyway.  So:

- **`sp_eb`** (`sp/po.6502`, 186 bytes, 198 with `sp_po`'s test of the skip flags for &A0 on its way in, 6 cycles a call,
  and the plotter's shrink made a subroutine).  An
  object with no old image whose square is clear of the view along one axis (the game's own far test, against the
  plotter's view: `gv_fresh` first if SP_GEN has moved) draws nothing whatever the other axis does; of what
  `plot_sprite` leaves that the game reads only that other axis is to be worked out: its skip flag, and the width a
  cut by the view's edge leaves.  That is `plot_sprite_continued` for the new image, instruction for instruction (X =
  0 or 2), less the screen position.  A teleporting object is shrunk first by the plotter's own loop (now a
  subroutine, `tpr_loop`: 12 cycles more in a real teleporting plot).  The slot is left with no old view, as after
  the game's dry plot.  Far along neither: the real plotter, as before.
- **The game bank is not touched by it**: no marker, no byte.  (A marker in `P_RJ` set by the game's test was
  designed, 17 bytes: the sprite bank's own far test costs about the same as reading it.)
- **Both axes worked out when neither is far** (`v/e2`: the 0.2 calls a loop that are near two edges and still draw
  nothing) was built and measured: 34,501 against 34,500, and over the whole recording 5 cycles a loop worse: two
  axes of this are what the real plotter mostly is.  Not kept.
- **`sp/ebtest.py`** (new, in the gate): 20,000 random plots on a bare 6502, the bank as built against the bank with
  the test's branch taken out: any sprite, any low bytes, both widths and heights of view, the near axis at and
  around both edges, a third teleporting: the game's zero page the same after every one (but the plotter's own
  bytes), nothing stored on the screen: 0 wrong.

Of the 0.64 plots a loop that drew nothing, 0.44 are dry now (0.20 are near two edges); `plot_sprite` runs 1.38 times
a loop, not 1.82; a dry plot here is about 200 cycles where the plotter's nothing was about 405.  Measured: **-116
cycles a loop** (8,000 loops), **-125 over the whole recording**; section 37 estimated 230 for the game-side form.

### The edge test's driver

`min/edgetest/driver.6502` sat at &2D20-&2F1F, the last free main memory of the product.  It needs neither a bank nor
pages 2-3: **it is assembled where the game keeps the square memo's tables** (`mm_x` on, 1,152 bytes: the memo is
`determine_background`'s and `get_wall_start`'s, which nothing the driver calls runs), and `mkdrv.py` writes it into
the test's own copy of the image the loader copies down (`build/min/edgetest/LOWIMG-et`); `etlib.py` loads that.  The
driver's code and timing are what they were (main memory, 510 bytes).  In the product the memo's tables are now at
the top (`MEMO_ORG` &2A80-&2EFF, `min/layout.6502`) and everything from the cold code's end to them is free.

### `tp_dry` in the bank

The whole-recording profile (section 41) showed one piece of cold code far warmer than the rest: section 36's
`tp_dry`, 71 bytes, **191 cycles a loop of main-memory time** (0.41 calls a loop: it was put in the cold area for
want of bytes).  It is in the bank again, paid for by the two cheapest groups the bank had (`has_object_been_hit_by_rcd_beam`
with `has_object_been_hit_by_other`, and `do_wind_motion_hot`: 59 bytes, 24 cycles a loop in the bank) going to the
cold area (`min/cold.txt`).  Measured: **-90 cycles a loop** on the first 8,000 loops, **-23 over the whole recording**.

| | section 39 | + `sp_eb` (`e1`) | + `tp_dry` in the bank, the driver moved (`f1`) |
|---|---|---|---|
| 8,000 loops: fields | 23,474 | 23,403 | **23,350** |
| 8,000 loops: foreground cycles a loop | 34,616 | 34,500 (-116) | **34,410 (-90)** |
| `plot_sprite` entered, a loop (thunk calls 1.82 in all three) | 1.82 | 1.38 | 1.38 |
| hot coverage | 95.8% | 95.5% | 95.5% |
| whole recording, the same game (timing-neutral run's foreground cycles) | 3,220,192,276 | 3,205,749,844 (-125 a loop) | 3,203,036,212 (**-148**) |

Bytes free: game bank 5; sprite bank 1 and 3 timed (`HOTBYTES` 5,172); playfield bank 10; `low` 280 bytes
(&0400-&0517); **main memory: 655 bytes between the cold code's end (&27F1) and the memo (&2A80), and &2F00-&2F1F**.

### Checks (`v/f1`, `s38/gate-f1/`, `s38/full-f1/`)

- **Timing-neutral** against section 39's build: identical at all 115,570 loops (`e1`, `e2`, the game's part alone
  with `e2` (`g1`), and `f1`).
- The whole recording in real time: 312,156 locked fields, every one `pal 29/712 exit 158/8`, the marker read at h
  168-360; pictures 15,858 checked, 0 wrong; displayed 792, 0 wrong; 0 stores into `low`'s code or the cold area's;
  slots 1,171, 1,273 in each of slot 7's four ways (52,159 / 144,853 / 19,470 / 95,675), 1,235, 316 / 444; below the
  window 6,815-6,823.
- `ebtest` 20,000, `ktest` and RW 4,000, lwtest 842, `tcheck`, kftest, `pslot_t` 1,040 and the keyboard's 60, pstep_t,
  pmake_t, kbtest 80 of 80, `pcal`: 0 wrong.  Strict gate PASS.  Oracle images unchanged.  Playfield checks, `pftb`
  five runs of 20,000 fields (0 ring errors, 0 wrong pictures, every field `pal 29/712 exit 158/8`), the demo's spans
  and the stub's entry to the lock read: as section 36.
- The edge test from its new place (seed 305, 6,000 fields): 18 events, known classes only (H1 2, H2 8, H3 4, H4b 2,
  H4d 2), no late interrupt, 0 display mismatches; seeds 306 and 307: 69 and 108 events, known classes only (H1, H2,
  H2m, H3, H4b, H4d, H4m), 0 display mismatches.  (One H3 stray of seed 305 stayed 367 fields: two column steps
  during a three-field sheet plot, the class's own cause; its persistence in the report's runs is up to 1,545.)

### Where sections 38-40 leave the build

8,000 loops: 23,521 -> **23,350 fields**, 34,687 -> **34,410 foreground cycles a loop** (-277); the whole recording,
the same game: **-185 cycles a loop**.  Three banks, as before.

## 41. What a byte is worth in each place; the game-bank candidates priced against it; no fourth bank (2026-11-30)

Nothing built here beyond section 40's swap.  A whole-recording profile of section 39's build
(`s38/pcfull/pc-full.bin`, 115,576 loops) priced both directions; `s38/hotprice.py` lists the game bank's movable code
groups coldest a byte first (as `min/grind/refill.py` groups them), `refill.py` the cold area's warmest.

| bytes | what the next ones cost or earn, cycles a loop a byte (whole recording) |
|---|---|
| game bank | **the cheapest 68 bytes that can go to the cold area cost 0.32-0.47; after them 0.77 and then 1.0-1.3** (`focus_on_player_maybe` 207 bytes 160 cycles, `consider_objects_on_secondary_stack` 166 / 159, `copy_object_onto_secondary_stack` 76 / 78 ...).  `key_just_rts` (79 bytes, 0.04) holds keys' functions and cannot go |
| cold area (main memory) | 655 bytes free now, and nothing to put there: the warmest cold code after `tp_dry` earns 0.24 a byte coming back (`get_angle_between_objects` 44 bytes, 21 cycles of main-memory time, half of it won back) and has nowhere to come back to |
| sprite bank | about 0.03 (section 35: 2,383 bytes of hot set were 36-41 cycles): thirty times cheaper than the game bank's |
| a call into another bank and back | about 55 cycles: `TH_SPDRAW` and `TH_RET` |

So the game bank's shortage is no longer a main-memory shortage: **main memory is free and the bank's next byte costs
about a cycle a loop**.  Against that:

- **Static objects sent again because SP_GEN moved** (item 43; game side about 110 bytes for about 60-70 cycles): the
  bytes cost more than it saves.  Not built.  (Sprite side: section 37's price stands: tests on every call for about
  the same saving.)
- **The support scan unrolled sixteen ways** (`cand-game.md` 13: 350-450 cycles for "about 200 bytes"): written out,
  it is not 200.  The immediates are the object's own (`CMP #x - 2`, `CMP #x + 2`), so sixteen copies need them in
  registers (`CPX objects_x + k : BCC : CPY objects_x + k : BCS`, with the two ends of the range that wrap handled by the
  rolled loop); a slot that passes must still reach the shared body with its index and come back to the next slot:
  about 21-28 bytes a slot, 340-450 in all, for about 545 cycles at best: 100-200 net at a cycle a byte, on the game's
  most delicate loop.  Not built.
- **The water level worked out once** (`cand-game.md` 9: 80-100 cycles, 15-20 bytes): five places write
  `water_level` (the object loop's own, `get_water_level_for_x` from the door handler, the particles and the redraw,
  the particles' own copy at `p_pt_lvl`), so a memo of "range 2's level stands" must be cleared at each: about 26
  bytes for about 70 cycles, and right only if those are every writer.  Open; not built.
- **The square memo's key tables in the bank** (10: 256 bytes for 50 cycles): no.
- **Sheet images or hot images in main memory** (item 39's other half): the 655 bytes would hold three more hot
  images (coverage +1.2 points: about 24 cycles a loop), for a hot set built across two images (`sp/mksp.py`, the
  game's `LOWIMG`) and every model that reads `SP.bin` alone.  Not built.

**No fourth bank**: the product is still three banks, 48K of sideways RAM.  What section 37 kept it for (the edge
test's driver) needed no bank (section 40), and nothing that could run in one pays a 55-cycle call: the game's rare
code reads the game bank's arrays, the cheapest groups above are entered 0.14-0.65 times a loop (a call each would
cost as much as their whole time in main memory, or more), and item 31 (b) went into the sprite bank, whose bytes are nearly
free.  The loader, `min/mkbanks.py` and the harnesses are unchanged.

## 42. The rendered-image cache priced (section 37's last row) (2026-11-30)

Not built.  Section 37 put it at "-100 to -120 if misses are rare", against section 34's build.  Firmer:

- **The ceiling is 85 cycles a loop, not 100-120.**  Section 37's figure was against the build before item 35; 36-41
  of it is installed now (section 38).  What is left is section 35's: the sheet path costs about 155 cycles a loop for
  4.2% of plotted bytes, and the hot path would cost about 70 for the same bytes.
- **What the recording asks of a cache** (`s38/cachesim.py` on the plot log `build/min/stage/s13/u1/pl.log`: 137,787
  images, the present hot set): 4,912 images are not hot (3.6%; 0.04 a loop), of 61 kinds (sprite, palette, way
  round); all 61 kept hot would be 6,903 bytes.  Twenty of them are one sprite (&17, 247 bytes at both alignments) in
  ten palettes and both ways round, which the game cycles through: a small cache thrashes.

| cache | misses in the recording | bytes rendered | render time, cycles a loop (45 a byte + 2,000 an image) | net of the 85 |
|---|---|---|---|---|
| 1,024 bytes | 735 | 135,453 | 66 | about -20 |
| 2,048 | 447 | 74,496 | 37 | about -50 |
| 3,072 | 300 | 46,786 | 23 | about -60 |
| 4,096 | 200 | 29,270 | 15 | about -70 |
| 7,000 (everything) | 61 | 6,903 | 4 | about -80 |

- **Where the cache's bytes come from.**  The sprite bank is full: a cache taken from the hot set gives back most of what
  it earns (the hot set's last 2,000 bytes are 6.7 points of coverage, 95.5% -> 88.8%: section 35's 36-41 cycles,
  against the 2,048-byte row's 50).  So the cache is worth having only with the
  sheet and its loop out of the bank: the sheet's data (2,667 bytes), `sp_sl`/`sp_sh` (250), the colour-table cache
  and `ct_get` (about 420), the sheet loop and its set-up (`q_cold`, `q_xd`, `q_cy`: about 300): about 3,600 bytes,
  which is the 3,072-byte row with room for its tables.  **That is the fourth bank's job** (the renderer and the sheet
  there, about 3.2K of its 16K), and the product would need 64K.
- **What the rebuild is.**  (1) `q_locate`: after the static hot pairs, a search of the cache's kinds (16 entries: sprite,
  palette, way round, address; a hit is the hot path as it is); a miss calls the renderer and takes the oldest
  entries' room (a compacting or fixed-pitch store: 247 bytes is the largest image at both alignments, most are
  under 140).  (2) The renderer in the fourth bank: the sheet's pixels through the palette to screen bytes, a column
  at a time, both alignments, into a buffer in main memory (it cannot write the sprite bank), about 300 bytes of
  code; then a copy from the buffer into the cache by the sprite bank (about 15 cycles a byte).  (3) Out of the sprite
  bank: the sheet loop, its three restart addresses in `low`'s rewind (`SP_QE`, `SP_QS`, `SP_QC`) and in
  `min/mkbanks.py`, `ct_get`, the sheet cases of `ktest.py` and `lwtest.py`; `mksp.py` builds two images.  (4) The
  loader, `mkbanks.py`, `elkrun.mjs`, `plib.mjs`, `kbtest.mjs`, the profilers and `etlib.py` take a fourth bank
  (section 37's list), and a fourth thunk goes in the inter-bank area (3 bytes spare there: the area moves).
- **The new failure mode**: a miss is 2,000 + 60 a byte: 5,000 to 17,000 cycles in one loop (the foreground has about 11,800 a field: up to a field and a half)
  where the sheet path took about 30 a byte more than the hot one; 300 times in the recording at 3,072 bytes, most of
  them the palette-cycling sprite.  A scene with more kinds than the cache holds renders every plot.
- **Net: about 55-60 cycles a loop (0.17%)** for a fourth bank, about 500 bytes of new code, the plotter's lookup
  and its tests rebuilt, and a stall of up to a field and a half on a miss.  The decision is the user's; on these figures it
  does not earn its keep, and there is no cheaper form of it: without the fourth bank the cache is paid for out of the hot set and nets 10-15.

## 43. All sprite drawing in interrupt context installed: design D1, finished (2026-12-05)

The user's ruling (docs/irq-sprites-design.md sections 18-33): every sprite image is drawn in the display-end interrupt's tail
(interrupts on), not in the foreground, so that the scroll and sprite artefacts go; about +300 timing-neutral cycles a loop
accepted, and sprites one field late.  Built and gated in `build/min/stage/s47/` (tree-22); installed by
`build/min/stage/s47/install-22.sh`, before-copies in `build/min/stage/s47/install-before/`.  Nothing committed.

- **What changed.**  The foreground's plot sets up only the new image, in world terms, in a per-slot record, and queues the slot
  (`sp/dx.6502`, `sp/plot.6502`); the executor (`sp_exec`, &8006, from the stub's tail: `min/low2.6502`) takes each drawn record
  off and draws the pending one, cut to what the ring holds.  An L job redraws what each step brings into the ring of every drawn
  record, so that erases are exact (the edge test's H2, H2m, H4b, H4m cannot happen).  A time rule keeps ops that would run past
  display end for the next tail.  The playfield bank postpones its step while a tail's drawing is interrupted (`pf_hold`).
  `sp_init`, `po_init`, `kp_init`, `st_swap` are main memory (`build/sp/SPLOW.bin` at &2800, in LOWIMG).
- **Images**: `SP.bin` 7df3a7e7..., `pf/PF.bin` 163c324a..., `GAME.rom` ea86f1a2..., `LOWIMG` a297f97e..., `LOADER.bin` 08018ba7...,
  `build/min/e/PF.bin` 0be786d7..., `SPLOW.bin` c877d2ff....  The installed sources rebuild them byte for byte.
- **Cost**: the whole recording, timing-neutral, identical trace; 28,013.2 cycles a loop against 27,724.3: **+288.9 (1.0%)**.
  8,000 loops real time: 24,030 fields, 35,203 cycles a loop (fg 30,276 + tail 4,927) against 23,350 and 34,410 (not like for
  like: the games part at loop 4,456).  Hot set 3,092 bytes (was 5,172): coverage 88.6% (was 95.5%).  Sprite bank 0 free;
  main memory: 332 bytes at &2800, cold free 15.
- **Checks**: the whole recording in real time 0 wrong pictures, every locked field `pal 29/712 exit 158/8`, slots as before by
  kind; `pcal`, `pslot_t` (with `min/h/plib.mjs`'s stop for the tail-drawing stub), `pstep_t`, `pmake_t`, `tcheck`, `kbtest`,
  `kftest` (loads `SPLOW.bin`), `ebtest`, `lwtest`; strict gate PASS; oracle images unchanged; `sim.py`, `sqcheck`, `memcheck`,
  `pftb`; the edge test's display checks; `world/worldtb.mjs`.  `ktest` no longer applies (no foreground span loop).
- **Bed** (`world/bed`, 50,000 fields a main seed; its contract now in main memory, `mkbed.py --mm`): main mix 25,280 wrong frames
  per 100,000 against the foreground's 30,568; lit, BG, N1 0; throughput 0.704 against 0.767 (load max 1.268 against 1.449):
  lower, for the per-op and per-tail work of drawing in the tail (irq-sprites-design 27.1).  Edge lag remains (the part of an
  object outside Exile's clip appears at its next plot); the fix was built and not installed (irq-sprites-design 32).

## 44. The sprite bank's byte grind, batch 1: 880 bytes to the hot set (2026-12-05)

The user's directive: the sprite bank is full, so grind its code size and give every byte to the hot set (about 10.5
timing-neutral cycles a loop per 100 bytes).  Work area `build/min/stage/s48/` (`tree` = the installed sources; `tree-w` the
working sources; `bld.sh NAME [SRC]`, `fit.sh NAME` (the largest `HOTBYTES` that fits, the best coverage within 40 bytes under
it), `tn.sh`, `tnp.sh`, `full.sh`, `chkfull.sh`, `p8k.sh`, `gate.sh`, `bedb.sh`, `bedq.sh`, `bedrun1.sh`, `install.sh`).  Nothing
committed.  Batch 1 is tree `w5f`.

### 44.1 Inventory

`s48/t/inv.py TREE PROF:NORM` lists every label of the bank with its bytes, its file, its free cycles a loop and its runs a loop
(the free-cycles-only profile of the whole recording, `s48/tnp-base`, s45's elkx: the even words are free cycles x 8, the odd
ones executions).  The bank at the start: &8000-&8660 fixed tables, variables and loops; data 5,549 bytes (hot 2,882 + sheet 2,667);
tables 600; code and records &9F61-&B6C5 (5,988 bytes); timed code &B6C5-&BF13 (2,126) and `kp_tab`.  `sp_field` and all under it
run with I set: they cost nothing timing-neutral, only real time.  The timed code was left alone: its ways are full (pads of 2-8
cycles in the step, open and make ways), so it has no cycles to trade, and its byte-neutral shrinks are a few bytes each.

### 44.2 What was done (bytes of the bank's code area freed, in order)

| change | bytes |
|---|---|
| **Variables out of the code area**: the dead single variables (the foreground plotter's `q_*` left from before s46, `fc_r`/`fc_n`, `qc_wy`, `gf_v*`, `q_puts`: 34 bytes) dropped from `sp/mkvars.py` (the names kept as aliases for the harnesses); sp/dx.6502's 78 single variables put in `kp_c`'s gaps; `D_c`, `D_b`, `D_lp` and nine singles in the 57 spare bytes before `x8` | about 140 |
| **Exile's strip without its sums** (`p_cw_ok`): of the strip's sums only `this_sprite_width` is the game's (the rest are the bank's `pz`), so the full clip is set up as it stands and the strip's width made after (`on_st`); `q_sv`, `st_swap` and every `P_SX` write gone | about 60 |
| **The view's constants**: `gf_vxl`/`gf_vx`/`gf_vyl`/`gf_vy` were always `P_VL`/`P_VH`/`P_VL+2`/`P_VH+2`; `P_AH+2`/`+3` are always 4 and `P_LL`/`P_LH` 0 and 2 always 0 (in the image now); `gv_fresh`'s compare with the last view (for `qc_wy`, which nothing read) gone | about 60 |
| `q_puts` (a harness count of images) not counted; `sp_field`'s `fc_r`/`fc_n` (nothing read them); a dead table, a dead RTS; `plot_sprite_after_calculations` (one of 5 and &0A without the other) | about 40 |
| **The executor**: `xi_c` loads the record's row, column and lines once for both ways; `xi_r`'s min (it always reaches past `cl`'s end); the rare cuts placed so the common one falls through; `xe_cut` without `x_cbw`/`x_cpw` (x_span changes neither `x_cb` nor `x_cp`); `xe_img` no longer keeps X (no caller wants it): `x_span`, `qu_cell`, `qd_cell` tail-called; `xc_nx`'s sheet way shares the hot add; `xr_cost`, `xe_slot`, `xl_draw`, `xl_drop` in line; `sp_exec` falls into `xe_run`, whose ends `JMP LW_EP`; the bands' sum shortened | about 170 |
| `gv_ax` in line (across only), the old view read where it is (`gf_ol`/`gf_oh` gone) | 23 |
| `sp_field`: `sf_step` and `xl_mk` in line, `ss_f` falls into it; `sf_pub`'s first column from `cl_x` | about 30 |
| small tables in the inter-bank area's spare bytes (the sprite bank's copies of the playfield's gates, never run there: `used_in_redraw_0ba1`, `eb_b`, `eb_d`, `m_dx`, `m_dy`, `iq`), and `pz` in the first page | 26 |
| JMPs that are branches with known flags, `qs_down` into `qs_cell`, `ct_get`'s hit near its loop, `object_needs_redrawing`'s order, the sheet pair's sum, `q_pal`'s constant 0 | about 30 |
| **The hot set's tables by image** (sprite + &80 across, palette, two rectangles: 6 bytes an image instead of 10 a pair; `sp/mksp.py` packs by it) | about 35, and a better packing |
| **Rare code to main memory**: `xl_run` and `dl_rm` (the L job's draw, 0.005 a loop) and `on_st` in `SPLOW` (now &2800-&299F: `sp_init` shortened by 26 bytes, `po_init`/`kp_init` in line to make room); xe_img's two rare cuts and `ct_used` in **`SPLOW2`**, &04AD-&0508, the free bytes between low's code and the cold area (`pf/ipc.6502` `SPLOW2_ORG`, `min/layout.6502`; `sp/kftest.py` and `sp/ebtest.py` load both pieces) | 257 |
| **total** | **880** |

### 44.3 Measured

| [M] | installed (tree-22) | **batch 1 (`w5f`)** |
|---|---|---|
| sprite bank free / hot set | 0 / 3,092 bytes | 0 / **3,982 bytes** (`HOTBYTES`) |
| hot coverage | 88.6% | **92.7%** |
| timing-neutral trace, whole recording | | **identical at all 115,570 loops** |
| ... `free_cycles` | 3,237,490,791 (28,013.2 a loop) | **3,219,888,423 (27,860.9: -152.3)** |
| 8,000 loops real time: fields; fg + tail a loop | 24,030; 35,203 (30,276 + 4,927) | **23,768; 34,947 (30,176 + 4,771)** |
| whole recording real time: pictures | 15,619, 0 wrong | **14,597 checked, 0 wrong, 0 gap bytes** |
| ... raster, slots, stores into low's code | every locked field `pal 29/712 exit 158/8` | **every locked field (320,361) `pal 29/712 exit 158/8`; slot lengths by kind as installed; 0 stores** |
| main memory | SPLOW 332 bytes, cold free 15 | SPLOW 416, SPLOW2 92 (15 free after it), cold free 15 |

An earlier cut of the batch (`w2f`: everything before the image tables and the main-memory moves, hot set 3,690, 91.3%) was
measured too: trace identical, 27,866.8 a loop, whole recording 16,149 pictures 0 wrong.

### 44.4 The gate (`s48/gate-w5f/`, `gate-w5f.out`, `full-w5f/`, `tn-w5f/`, `prof-w5f/`, `wtb/`)

- Timing-neutral identical, -152.3 a loop; 8k as 44.3; whole recording 0 wrong, raster and slots as installed.
- Calibration: `pcal` every unit way 506, slots 6/7/8 and the long slot of their lengths; `pslot_t` 1,040 slots, 0 not of their
  length; `pstep_t` 2,000, 0 wrong; `pmake_t` 0 wrong; `tcheck` 930 instructions 0 wrong; `kbtest` PASS; `kftest` 0 differences;
  `ebtest` 20,000, 0 wrong; `lwtest` 842, 0 wrong.  `ktest` does not apply (as since section 43: no `q_span`).
- Strict gate PASS; oracle images as `min/grind/oracle.md5`.
- Playfield: `sim.py` four ways, `sqcheck` 0 wrong, `memcheck` stack and ULA only, `pftb` five runs 0 ring errors, 0 wrong pictures,
  every field `pal 29/712 exit 158/8`.  `world/worldtb.mjs` 20,000 fields: 19,700 standard, exit 0.
- Edge test (regenerated driver and symbols, seeds 305-307, 6,000 fields each): 0 display mismatches, 0 late fields, 0 margin or
  gap bytes (G, g 0), border lit 0.
- Bed (5,000 fields a run, the same seeds on the installed image set `s47-22` and on `s48-w5f`; per 100,000 frames):

| run | installed: S / SL / ST; completed a field | batch 1 |
|---|---|---|
| main (101) | 23,071 / 4,448 / 11,881; 0.800 | 24,066 / 4,488 / 11,901; **0.813** |
| main (102) | 24,893 / 2,839 / 10,517; 0.749 | 24,362 / 2,879 / 10,292; **0.767** |
| hfast | 21,933 / 7,169 / 35,500; 0.417 | 22,705 / 7,372 / 35,764; **0.425** |
| load16 | 5,101 / 788 / 13,933; 1.373 | 4,749 / 830 / 13,418; **1.395** |
| still | 81 / 20 / 10,085; 0.723 | 81 / 40 / 9,175; **0.731** |
| follow | 17,515 / 252 / 22,035; 0.698 | 18,406 / 252 / 22,402; 0.698 |
| vert | 20,715 / 1,718 / 14,572; 0.764 | 22,171 / 1,738 / 14,410; **0.771** (and BG 1, lit 1: below) |

  Throughput is up in every class (load16 1.373 -> 1.395); N1 0 everywhere.  The S class moves by a few per cent either way with
  the timing (the scenario is per loop, and a faster build runs more of it in the same fields).  Two things looked at more closely:
  - **One frame of BG and lit in `vert`** (field 3,032: 3,057 bytes, the displayed window not the ring's, `disp_bad` at field 3,033):
    a display fault in the playfield's domain, not a sprite's.  Twenty-thousand-field vert runs on four more seeds on both builds:
    the **installed build shows the same kind of frame** (seed 221: BG 1, lit 1, one `disp_bad` field) and batch 1 does not there;
    batch 1 shows it on seed 203.  So it is an existing rare event that the timing moves about, not this batch's.  (Not chased
    further: it is the playfield bank's and elkgame's, which this work does not change.)
  - **Seed 213, vert, 20,000 fields**: S 17,226 against the installed build's 12,548 a hundred thousand; loops 0-2,000 alike, the
    difference all in loops 2,000-2,500, which the faster build reaches earlier and spends more fields in.  Seeds 203, 221, 222,
    223: S within 2% (23,147 / 23,122; 20,750 / 20,382; 16,246 / 15,945; 20,598 / 20,573).

### 44.5 Installed

`s48/install.sh w5f 1` (before-copies in `s48/install-before-1/`, `sp/SP-before-1.bin`).  The installed sources, copied over a clean
tree and built, give the images byte for byte.

| image | md5 |
|---|---|
| `sp/SP.bin`, `build/sp/SP.bin`, `build/min/e/SP.bin` | c54e60bfab6d4cd959fd7a94ac2ad5de |
| `pf/PF.bin` (unchanged) | 163c324ad0f7f0a47d91679025508ca6 |
| `build/min/e/GAME.rom` (unchanged) | ea86f1a2e91da6cecd28ae2dfeaaf150 |
| `build/min/e/LOWIMG` | a48691c7c1737613c0ba43b828736c58 |
| `build/sp/SPLOW.bin`, `SPLOW2.bin` | 7ec2d4b29c857e464763bf76a6f98c39, 94a949653003627aa3052df6c116895f |

Still three banks (48K of sideways RAM): no fourth bank (section 46).

## 45. Batch 2: the plot's calls, `lw_hold`, the colour tables counted (2026-12-05)

Tree `s48/tree-w6f`: batch 1 and the following.  Bytes are not the point of this batch (the bank's code area 4 bytes smaller, the
hot set unchanged at 3,982 bytes); cycles are, at no cost in bytes.

- **`gfx_keep` before the plotter, the plotter tail-jumped** (`sp/po.6502`): `gfx_keep` reads the view the slot was worked out
  against and writes `s_v*`, which nothing under `plot_sprite` reads, so it runs between `gfx_view` and the plotter, and
  `plot_sprite` is entered by a JMP: its own RTS is the plot's.  `gfx_view` is in line in `sp_po` (its four exits go on to
  `gfx_keep`); `sp_eb`, now out of the BEQ's reach, is reached by a trampoline (3 cycles on its way).  About 20 cycles a plot
  saved, 1.6 plots a loop.
- **`object_needs_redrawing` around `dp_new`** (from sp/dx.6502 into sp/plot.6502): no JSR, no RTS, the strip falling into it.
- **`lw_hold`** (min/low2.6502, 22 bytes nothing called): gone; `LOW2_ORG` is &29C6 and `LW_RXI`, `LW_RYI`, `LW_EP` keep their
  addresses (`pf/ipc.6502`).  The 22 bytes are `SPLOW`'s: 38 bytes of main memory free at &29A0-&29C5.
- **The colour-table cache's forced overwrite** (`ct_get`: after sixteen tries a table is made anew even if a live record
  uses it; `docs/engine-api.md` 2.7 asked whether it ever happens): counted over the whole recording with a label at the try
  (`cg_j`) and elkx's XHITS: **`cg_n` 456, `cg_j` 456: every try reached `ct_used`, so it never happened** (456 tables made in
  115,570 loops).  Not impossible in principle (32 records could all be sheet images in sixteen palettes), so the code stays.
- Comments: `D_e` (gone since tree-17) and `sp/ex.6502` (s44's) in `sp/dx.6502` and `min/low2.6502`.

| [M] | installed (tree-22) | batch 1 | **batch 2 (`w6f`)** |
|---|---|---|---|
| timing-neutral trace | | identical | **identical at all 115,570 loops** |
| ... `free_cycles` a loop | 28,013.2 | 27,860.9 (-152.3) | **27,828.6 (-184.6)** (3,216,146,151) |
| 8,000 loops: fields; fg + tail | 24,030; 35,203 | 23,768; 34,947 | **23,722; 34,871 (30,112 + 4,759)** |
| whole recording: pictures | 15,619, 0 wrong | 14,597, 0 wrong | **16,852 checked, 0 wrong, 0 gap bytes** |
| ... raster, slots | | as installed | **every locked field (313,593) `pal 29/712 exit 158/8`; slot lengths by kind as installed; 0 stores into low's code** |
| hot set; coverage | 3,092; 88.6% | 3,982; 92.7% | 3,982; 92.7% |

Gate (`s48/gate-w6f/`): `pcal` every way 506 and the slots of their lengths; `pslot_t` 1,040, 0 not of their length; `pstep_t`,
`pmake_t`, `tcheck`, `kbtest`, `kftest`, `ebtest`, `lwtest` 0 wrong (`ktest` does not apply); strict gate PASS; oracle images as
`min/grind/oracle.md5`; `sim.py` four ways, `sqcheck`, `memcheck`, `pftb` five runs (0 ring errors, 0 wrong pictures, every field
`pal 29/712 exit 158/8`); edge test seeds 305-307: 0 display mismatches, 0 late fields, 0 margin or gap bytes, border lit 0;
`worldtb` as section 44 (elkgame and the world build untouched).  Bed, the seven runs of 44.4 (5,000 fields; per 100,000 frames):

| run | S / SL / ST | completed a field (installed; batch 1) |
|---|---|---|
| main (101) | 24,614 / 4,509 / 11,596 | **0.812** (0.800; 0.813) |
| main (102) | 24,137 / 2,920 / 10,231 | **0.770** (0.749; 0.767) |
| hfast | 22,441 / 7,474 / 36,556 | **0.427** (0.417; 0.425) |
| load16 | 4,956 / 892 / 13,273 | **1.407** (1.373; 1.395) |
| still | 81 / 40 / 9,256 | **0.733** (0.723; 0.731) |
| follow | 18,797 / 273 / 22,624 | 0.698 (0.698; 0.698) |
| vert | 22,130 / 1,718 / 14,753 | **0.772** (0.764; 0.771) |

N1, BG and lit 0 in every run.

**Installed**: `s48/install.sh w6f 2` (before-copies `s48/install-before-2/`, `sp/SP-before-2.bin`); the installed sources rebuild
the images byte for byte.  `sp/SP.bin` e34321d671bdae985e877e79e60b2762, `pf/PF.bin` 163c324a... (unchanged), `GAME.rom`
ea86f1a2... (unchanged), `LOWIMG` 515e2b89116462128fbfeae81085bda6, `SPLOW.bin` 0fdfcfa9b9dede381a6dfc29dbc42b5c, `SPLOW2.bin`
228f30d32a0d1eccc5ba1c56a7789a87.

## 46. What the grind leaves, and why it stops here (2026-12-05)

The stop rule: stop when the remaining candidates are each worth under about 20 bytes.  What is left, priced:

- **The timed code** (`sp/part.6502`, 2,126 bytes and `kp_tab`): its ways have no cycles to trade (the step, open and make ways
  have pads of 2-8 cycles), so subroutines for its macros (`KRND` four times, 23 bytes each; `KMOVE`) would overrun the 506-cycle
  unit; the byte-neutral shrinks (merging the longest pads' tails) are 2-3 bytes each, each needing `pcal`.  Not done.
- **`qu_nx`** (89 bytes, the upright loop's next cell row): replacing it by the generic `qh_cell` path frees 97 bytes (89, and 8
  of the loops' page) but costs about 12 cycles at each of 0.96 runs a loop: about +11.6 against the bytes' -10.2.  A loss, and
  the loops' one-page rule leaves no layout that saves the extra jump.  Not done.
- **More rare code to main memory**: the colour-table build (`ct_get`'s miss path, about 112 bytes, 0.005 a loop) and `xe_cut`
  with `xc_nx` (about 245 bytes, about 10 cycles a loop, which main memory would double) would each pay: 112 bytes for about +5
  cycles, 245 for about +10.  But main memory has no room left for them: 38 bytes free at the end of `SPLOW` (&29A0-&29C5, since
  `lw_hold` went), 15 after `SPLOW2` (&0509-&0517), 15 before `SPLOW` (cold free).  Pieces under 20 bytes would fit; none of
  those is worth a trampoline.  Not done.
- **Tables**: `sp_hx` (125 bytes, a sprite's first hot image) and the sheet's addresses `sp_sl`/`sp_sh` (250) can be replaced
  by searches or sums, at 20-90 cycles a loop for 100-125 bytes (10-13 cycles' worth): losses.  The sheet in sprite order with
  a pair table would save about 100 bytes for about 1.5 cycles, but the sheet's order is what keeps the two-read head's next
  column empty (`mksp.py`); in sprite order it needs padding of about the same size.  Not done.
- **Records** (`R_*`, 416 bytes): each field is needed per record; `R_k` and `R_ct` (the sheet's) need nine bits together.
- **The fourth bank** (section 37): nothing of the sprite bank's code can run there (all of it reads or writes the bank's
  variables), so it could hold only data reached through a copy.  The sheet (2,667 bytes, and `sp_sl`/`sp_sh`) is the only
  candidate: about 2,900 bytes to the hot set (about -290 cycles a loop at the measured rate) against a copy of each sheet image
  through main memory (which has no 160-byte buffer free) in the tail, about 2,000-3,000 cycles at 0.05-0.1 sheet images a loop
  (+100 to +300), and the sheet loop reading main memory.  At best a wash, with a new buffer and a fourth bank's loader, harness
  and thunk changes.  **Not used: the product is still three banks, 48K of sideways RAM.**

## 47. Sound effects: an Electron driver for Exile's sounds (2026-12-05)

The user's request: "go get the missing features from the game ... audio".  This section is the game's ordinary sound
effects (the sampled sounds of the enhanced version and the water's display are another agent's: `build/min/stage/au/`,
`wa/`).  Work area `build/min/stage/sfx/` (`tree-w` the working sources, `bld.sh`, `tn.sh`, `full.sh`, `gate.sh`, `install.sh`,
`COORD.md`; `tools/`: the models, captures and measures).  Nothing committed.

### 47.1 What the BBC does, and what the Electron has

- **Exile's sound engine** (the original's interrupt, `min/exile.6502` 4573-4772, `IF MIN=0`): four SN76489 channels, 0 the
  noise and 1-3 tones.  `play_sound` / `play_sound2` (the noise channel's) take four bytes after the JSR: two envelopes
  (amplitude and pitch), each a table index into `sound_data_big_lookup_table`, a start value and a count.  Once a field the
  interrupt steps both envelopes of every channel (`process_sound`), maps the pitch byte to the SN's 10-bit divider N
  (125,000 / N Hz) by a four-piece map, and sets each channel's volume to its amplitude less 16 x its distance from the screen's
  centre in squares.  A channel is picked by `play_sound`: a free one, else one already playing the same sound, else one
  playing something no nearer.  40 distinct sounds at 49 call sites (`build/min/stage/sfx/effects.json`, names in `names.json`);
  three are noise (white, shift rates 7,812 / 3,906 / 1,953 Hz): the waterfall and wind, explosions, a pistol bullet's hit.
- **The Electron**: one square wave, `&FE06` the divider S (31,250 / (S + 1) Hz: the flip-flop toggles every (S + 1) x 16 us,
  the user's measurements, `~/electron-audio`), on while `&FE07` bits 1-2 are 01.  No volume, no noise.  The engine writes
  `&FE07` several times a line (the window's modes), with bits 1-2 clear: sound was off.

### 47.2 The design

- **The game is not changed.**  `play_sound` already writes the original's tables (it was kept for its traced zero page); the
  tables are the request queue.  What the original's interrupt did with them is done by `min/snd.6502`, once a field:
  `snd_proc` is `process_sound` instruction for instruction, the tick's loop is the original's (with its carries: the volume's
  borrow), and only the chip writes are replaced, by a choice and one divider.
- **The choice**: the loudest channel by the original's level (amplitude less distance, AND `volume`), tones from &60 (6 steps
  of 15, -18 dB), the noise from &10 with &40 added (a noise is not hidden by a tone of its level).  Ties to the higher channel.
- **Tone**: S + 1 = N / 4, rounded: the BBC's pitch (a few cents; up to ~70 cents at the top, where S is small).
- **Noise**: two random dividers a field (an 8-bit LFSR), in the band of the SN's noise rate (S 3-63, 7-127, 15-255: about
  500-7,800, 250-3,900, 120-1,950 Hz), the first at the tick, the second after the tail (`snd_w2`, from `lw_dr`).
- **Silence**: S = 0 (31.25 kHz, above hearing).  `&FE06` is written only when S changes.
- **Volume**: none (the user's repo shows levels need a 128-cycle frame of their own, which the frame has no room for).  A sound
  plays at full level while it is at or above the threshold: quiet tails are cut, crescendos start late.  Tried and dropped:
  the noise's loudness as its density (fields silent with a chance that falls with the level, the Electron original's trick):
  at two values a field it measured worse (47.5).
- **Where it runs**: `snd_tick` from the stub just after the engine's frame returns (line 158, I set, every field, nested or
  not), so the envelopes step at a fixed point in the field as the BBC's did; `snd_w2` at `lw_dr`.  Not in the frame's slots
  (they are exact and the sprite bank, which owns them, is full) and not in the tail with interrupts on (the tick's time would
  move about, and a display end could nest into it).
- **Where it lives**: main memory that nothing uses once the game is loaded, since every bank is full (the game bank 5 bytes
  free, the sprite bank 7, the playfield bank 15) and so is `low`/cold: `snd_tick` and `snd_w2` in page 2 (&0236-&02F0: the
  OS's workspace; the MOS's interrupt entry touches only &FC), `snd_proc`, `snd_nr`, `snd_out` at the stack page's foot
  (&0100-&0176: the whole recording's deepest stack is &01D8, elkx `spmin`: 97 bytes clear; ASSERTed in `min/snd.6502`), the
  driver's bytes in zero page &E0-&E7 and &E9-&F0 (the game uses &00-&DF and `strip_axis`, &E8: found by a store watch,
  47.4).  They travel at LOWIMG's tail (`SND.bin`, `SND1.bin`, after the zero page) and `ld_go` copies them down and sets the
  zero page; every harness that starts the game through `ld_go` (elkrun, the TN run, kbtest, plib, the edge test, the bed)
  gets them unchanged.  1 MHz code, interrupt time only.
- **The engine**: `SNDBIT=1` (elkgame `tools/gen.py`, `Makefile`; `pf/build.sh` passes it): every mode value the engine
  writes carries bits 1-2 = 01, so the ULA's sound stays on; the playfield bank's boot `&FE07` write likewise (&22).  The
  exact-time code is byte for byte as long as before (only immediates change): `pcal`, `pslot_t` and the whole-recording slot
  lengths are as installed.
- **Suspend/resume** for the sample player: `docs/engine-api.md` 2.10.

**The mapping, sound by sound** (alone, at distance 0: the engine's model, `sfx/tools/maptable.py`; "sounding" counts fields; a
tone's Electron pitch is the BBC's within the divider's rounding; at a distance d squares every level is d steps lower, so a
tone is heard to about 9 squares and the noise to about 14):

| # | effect | call | BBC: channel, envelope | BBC: sounding (fields, level > 0) | BBC: pitch (Hz) | Electron: rendering | Electron: sounding (fields) | Electron: divider S (Hz) |
|---|---|---|---|---|---|---|---|---|
| 0 | middle beep (weapon energy readout) | play_sound | tone (3), peak level 13 | 23 | 452-452 | tone, on while level >= 6 | 8 | 68-68 (452-452) |
| 1 | high beep | play_sound | tone (3), peak level 7 | 6 | 2717-2777 | tone, on while level >= 6 | 2 | 10-11 (2604-2840) |
| 2 | low beep (plasma gun) | play_sound | tone (3), peak level 14 | 13 | 123-197 | tone, on while level >= 6 | 6 | 157-253 (123-197) |
| 3 | squeal | play_sound | tone (3), peak level 15 | 52 | 631-3205 | tone, on while level >= 6 | 22 | 9-21 (1420-3125) |
| 4 | teleporting (player) | play_sound | tone (3), peak level 14 | 44 | 2272-2659 | tone, on while level >= 6 | 19 | 11-13 (2232-2604) |
| 5 | scream 1 (hurt) | play_sound | tone (3), peak level 15 | 52 | 188-718 | tone, on while level >= 6 | 22 | 43-76 (405-710) |
| 6 | scream 2 (hurt) | play_sound | tone (3), peak level 15 | 52 | 175-771 | tone, on while level >= 6 | 22 | 40-82 (376-762) |
| 7 | waterfall / wind (noise) | play_sound2 | noise (0), peak level 12 | 187 | white noise, shift 1953 | noise: 2 random S a field in 15-255 | 187 | 122-1953 |
| 8 | object forced off-screen | play_sound | tone (3), peak level 15 | 15 | 127-127 | tone, on while level >= 6 | 10 | 245-245 (127-127) |
| 9 | view scroll / switch press | play_sound | tone (3), peak level 15 | 25 | 1453-1488 | tone, on while level >= 6 | 11 | 20-21 (1420-1488) |
| 10 | whistle note 1 | play_sound | tone (3), peak level 15 | 13 | 2083-3787 | tone, on while level >= 6 | 10 | 7-12 (2403-3906) |
| 11 | whistle note 2 | play_sound | tone (3), peak level 15 | 13 | 1041-2314 | tone, on while level >= 6 | 10 | 13-25 (1201-2232) |
| 12 | icer fire | play_sound | tone (3), peak level 15 | 25 | 123-1315 | tone, on while level >= 6 | 12 | 23-157 (197-1302) |
| 13 | pistol fire | play_sound | tone (3), peak level 15 | 26 | 140-2659 | tone, on while level >= 6 | 12 | 11-84 (367-2604) |
| 14 | door lock toggled | play_sound | tone (3), peak level 14 | 79 | 919-1488 | tone, on while level >= 6 | 54 | 20-33 (919-1488) |
| 15 | object retrieved from pocket | play_sound | tone (3), peak level 7 | 6 | 1329-1344 | tone, on while level >= 6 | 2 | 22-23 (1302-1358) |
| 16 | mushroom daze | play_sound | tone (3), peak level 14 | 44 | 128-3787 | tone, on while level >= 6 | 19 | 18-239 (130-1644) |
| 17 | squealing explosion / bird | play_sound | tone (3), peak level 15 | 26 | 2659-3289 | tone, on while level >= 6 | 17 | 9-11 (2604-3125) |
| 18 | explosion (noise) | play_sound2 | noise (0), peak level 15 | 39 | white noise, shift 7812/3906/1953 | noise: 2 random S a field in 3-63, 7-127, 15-255 | 39 | 488-7812, 244-3906, 122-1953 |
| 19 | fluffy | play_sound | tone (3), peak level 7 | 56 | 127-2659 | tone, on while level >= 6 | 16 | 11-245 (127-2604) |
| 20 | grenade claxon | play_sound | tone (3), peak level 15 | 26 | 573-1059 | tone, on while level >= 6 | 17 | 36-52 (589-844) |
| 21 | remote control device | play_sound | tone (3), peak level 15 | 26 | 1582-2118 | tone, on while level >= 6 | 17 | 14-19 (1562-2083) |
| 22 | energy capsule flash | play_sound | tone (3), peak level 11 | 19 | 1315-2659 | tone, on while level >= 6 | 2 | 15-19 (1562-1953) |
| 23 | destinator thruster | play_sound | tone (3), peak level 15 | 62 | 248-446 | tone, on while level >= 6 | 39 | 69-125 (248-446) |
| 24 | destinator flash | play_sound | tone (3), peak level 15 | 51 | 140-140 | tone, on while level >= 6 | 21 | 221-221 (140-140) |
| 25 | hover ball hit | play_sound | tone (3), peak level 15 | 51 | 123-123 | tone, on while level >= 6 | 21 | 253-253 (123-123) |
| 26 | teleport | play_sound | tone (3), peak level 12 | 150 | 1582-3205 | tone, on while level >= 6 | 110 | 9-17 (1736-3125) |
| 27 | pistol bullet hit (noise) | play_sound2 | noise (0), peak level 15 | 39 | white noise, shift 7812 | noise: 2 random S a field in 3-63 | 39 | 488-7812 |
| 28 | unfed imp | play_sound | tone (3), peak level 13 | 38 | 856-1712 | tone, on while level >= 6 | 32 | 17-24 (1250-1736) |
| 29 | hovering robot | play_sound | tone (3), peak level 14 | 44 | 1760-1984 | tone, on while level >= 6 | 19 | 15-17 (1736-1953) |
| 30 | clawed robot | play_sound | tone (3), peak level 15 | 40 | 791-1179 | tone, on while level >= 6 | 12 | 26-37 (822-1157) |
| 31 | chatter's song | play_sound | tone (3), peak level 13 | 43 | 563-563 | tone, on while level >= 6 | 18 | 55-55 (558-558) |
| 32 | switch effect | play_sound | tone (3), peak level 11 | 36 | 123-146 | tone, on while level >= 6 | 26 | 213-253 (123-146) |
| 33 | nothing to pick up | play_sound | tone (3), peak level 13 | 23 | 563-563 | tone, on while level >= 6 | 8 | 55-55 (558-558) |
| 34 | object collected | play_sound | tone (3), peak level 14 | 108 | 563-631 | tone, on while level >= 6 | 68 | 49-55 (558-625) |
| 35 | nest creature | play_sound | tone (3), peak level 14 | 43 | 197-233 | tone, on while level >= 6 | 19 | 133-157 (197-233) |
| 36 | switch effect 2 | play_sound | tone (3), peak level 11 | 36 | 140-171 | tone, on while level >= 6 | 26 | 181-221 (140-171) |
| 37 | supporting (attraction) | play_sound | tone (3), peak level 15 | 26 | 131-3205 | tone, on while level >= 6 | 17 | 9-237 (131-3125) |
| 38 | worm 1 | play_sound | tone (3), peak level 14 | 44 | 771-1543 | tone, on while level >= 6 | 19 | 20-28 (1077-1488) |
| 39 | worm 2 | play_sound | tone (3), peak level 14 | 44 | 833-1623 | tone, on while level >= 6 | 19 | 19-26 (1157-1562) |

### 47.3 Measured

| [M] | installed (s48 batch 2) | **sfx (`tree-s8`)** |
|---|---|---|
| timing-neutral trace, whole recording | | **identical at all 115,570 loops** |
| ... `free_cycles` | 3,216,146,151 (27,828.6 a loop) | **3,216,149,707 (27,828.6: +0.03)** |
| whole recording, real time: pictures | 16,852 checked, 0 wrong (s48) | **16,822 checked, 0 wrong, 0 gap bytes** |
| ... raster, slots, stores into low | every locked field `pal 29/712 exit 158/8` | **every locked field `pal 29/712 exit 158/8`; lock h 168-360; slot lengths as installed; 0 stores** |
| ... fields (the same elkx and elkrun on both builds) | 315,184 | **312,405** |
| interrupt time a field (elkx lspan, 8,000 loops) | | `snd_tick` 392 mean (about 300 idle), 1,950 most; `snd_w2` 38 |
| main memory used | | page 2 187 bytes, page 1 119, zero page 16, low2 6, loader 54; LOWIMG 306 longer |
| the banks | | unchanged but the playfield bank's mode immediates |

The foreground's cost is what `play_sound`'s path now costs: with the envelopes run down it finds free channels (on the
oracle's path every channel stayed busy, so every call searched by distance).  The real time's cost is the interrupt's, about
430 cycles a field (1.1% of a field).  Real-time field counts over parts of the recording move by more than that either way
(the two builds' games diverge from loop 4,456: plan section 12), so the per-field figure is the measure.

An earlier cut (s7) also wrote the second divider at `lw_ep`, with an SEI around it: the whole recording had three fields
locked 2 us late (`lock 0/576`, `0/608`: a display end that waited on it, at the end of the tail's drawing, which runs with
interrupts on).  s8 writes it at `lw_dr` (I set, before the drawing): its whole-recording raster is as installed.

### 47.4 The gate (`sfx/gate-s8/`, `gate-s8.out`, `tn-s8/`, `full-s8/`)

- **Timing-neutral**, the whole recording: the trace **identical to s43's `tn-i` at all 115,570 loops**; `free_cycles`
  3,216,149,707 against 3,216,146,151: **+3,556 cycles, +0.03 a loop** (`play_sound`'s path).  (s7, with the write at `lw_ep`:
  +13.7 a loop, its I-clear cycles counted as foreground.)
- **The whole recording in real time** (`full-s8`): 16,822 pictures checked, **0 wrong**, 0 gap bytes; 841 displayed checks, 0
  wrong; 0 stores into low's code; **every locked field `pal 29/712 exit 158/8`**, the lock read at h 168-360 as installed; slot
  lengths by kind as installed (long 6,815-6,823, 1,171, 1,273, 1,235; 316/444); the deepest stack &01D8; 312,405 fields (the
  installed build on the same tools: 315,184).
- **Zero page**: two 30,000-loop runs with a store watch on &E0-&E7 and &E9-&FB from all code at &0400 and up: no store (the
  game's `strip_axis`, &E8, is the only other user; s4-s6 had the noise bands at &E8, and the game overwrote them).
- **Calibration**: `pcal` every unit way 506, slots 6/7/8 and the long slot of their lengths; `pslot_t` 1,040 slots, 0 not of
  their length; `pstep_t` 2,000, 0 wrong; `pmake_t` 0 wrong; `tcheck` 930 instructions 0 wrong; `kbtest` PASS; `kftest` 0
  differences; `ebtest` 20,000, 0 wrong; `lwtest` 842, 0 wrong (`ktest` does not apply, as since section 43).
- **Strict gate PASS** (its frozen layout has no driver: `mkgame.py` appends none); oracle images as `min/grind/oracle.md5`.
- **Playfield**: `sim.py` four ways; `sqcheck` 65,536, 0 wrong; `memcheck` stack and ULA only; `pftb` five runs, 0 ring errors, 0
  wrong pictures, every field `pal 29/712 exit 158/8`.
- **Edge test** (regenerated driver, seeds 305-307, 6,000 fields each): 0 display mismatches, 0 late fields, G and g 0, border lit 0.
- **`world/worldtb.mjs`** (rebuilt with the installed elkgame: the world image byte for byte as before, `3ddf5747...`): 20,000
  fields, 3,981 pictures 0 wrong, 19,700 of 19,700 standard, exit 0.
- **Bed** (5,000 fields a run, the seven of 44.4; image sets `s48-w6f` and `sfx-s8`, the bed's variant `tree-s8b` refitted to
  HOTBYTES 3,951; per 100,000 frames):

| run | installed: S / SL / ST; completed a field | sfx |
|---|---|---|
| main (101) | 24,614 / 4,509 / 11,596; 0.812 | 22,893 / 4,306 / 11,680; **0.794** |
| main (102) | 24,137 / 2,920 / 10,231; 0.770 | 25,240 / 2,900 / 10,619; **0.746** |
| hfast | 22,441 / 7,474 / 36,556; 0.427 | 24,634 / 6,885 / 36,231; **0.410** |
| load16 | 4,956 / 892 / 13,273; 1.407 | 4,831 / 850 / 14,120; **1.369** |
| still | 81 / 40 / 9,256; 0.733 | 81 / 40 / 9,277; **0.714** |
| follow | 18,797 / 273 / 22,624; 0.698 | 17,144 / 252 / 22,045; **0.683** |
| vert | 22,130 / 1,718 / 14,753; 0.772 | 20,958 / 1,718 / 14,572; **0.762** |

  N1, BG and lit 0 in every run.  Throughput is 1.3-4.0% lower: the driver's ~430 cycles a field come out of the tail, ahead
  of the drawing (3.4% of a 12,500-cycle tail).  The S class moves either way as before (the scenario runs by loops).

### 47.5 Listening, and the Electron original

WAVs in `build/min/stage/sfx/out/`: `effects/fxNN-*.wav` (each effect alone, ours), `stretch/` (a real-time stretch, loops
1,496-2,458 of the recording, 296 `play_sound` calls: `ours-stretch.wav` 74.9 s; `bbc-stretch.wav` the same loops on the BBC,
40 s, beebjit; `elk-orig-stretch.wav` 90 s of the Electron original's demo version walking out of the ship), `compare/`
(per effect the BBC's, the Electron original's and ours, `fxNN-triple.wav`, `metrics.json`, `summary.md`).

How the WAVs were made:
- **elkx**: a private build (`sfx/elkx/mkelkx-snd.sh`) with `sndlog` (every `&FE06` write and `&FE07` sound-bit change with
  its raster time), `wav` (Clock Signal's speaker), media (a tape or disc image), `romw`/`ramw`, `spmin`.  The WAVs are the
  `sndlog` played through the ULA model (`tools/render_ula.py`).  Clock Signal's own sound generator gets the period wrong
  (S x 16 us instead of (S + 1) x 16 us) and resets its counter on a mode change; corrected in the private build
  (`SoundGeneratorFix.cpp`), but its speaker path also gave 2.2 times too many samples in a bare test program, so it is not used.
- **beebjit**: a private build (`sfx/bj`, `mk.sh`) whose headless sound driver writes the SN76489's rendered output to a WAV
  (`BJ_WAV`), fast mode included.  The BBC reference is the oracle build with the original's sound engine switched back on
  (`sfx/tree-bbc`: the two NOSOUND lines out), driven by the recording's keys (`tools/bbcrun.mjs`) or with effects written into
  its tables (`tools/fxbbc.mjs`, cut by `tools/fxcut.py`: 20 onsets fitted, residuals under half a field).
- **Each effect alone** (`tools/fxcap.py`, `tools/fxbbc.mjs`): the game left standing, its `play_sound` made inert (its
  distance test always "too far"), the effect's envelopes written into the tables as `play_sound` would for distance 0.

**The Electron original** (Superior Software, 1988; the TOSEC UEF from the Internet Archive, `disc/elk-orig/Exile_Elk.uef`; its
copy protection answered wrongly once, so it runs as its demo version): disassembled from the running game (its sound routine
at &135D-&1475, `play_sound` at &14E5).  It keeps the BBC's engine and table, makes all four channels alike (a noise flag each)
and writes them with interrupts off; it picks the loudest by amplitude less distance (noise +&50, threshold &64); a tone's
divider is (N AND &FF) / 2, which drops N's top bits (every tone an octave or more off; those under 488 Hz wrap to wrong
notes); its noise is a random divider re-made from eleven places in the game's code (about 22 writes a field), silent at random
by its loudness.  Measured against the BBC (spectral distance, 40 bands, 20 ms frames; pitch error where both sound):

Mean spectral distance 8.6 dB (Electron original) against 5.3 dB (ours); ours closer in 38 of 40.  Tones' median pitch error 1275 cents against 16.  Ours is behind on two of the three noises (the waterfall 9.8 against 6.4 dB, the bullet's hit 11.0 against 9.8), ahead on the explosion (10.9 against 15.4).  Full table, per effect with the span and envelope correlation and why: `out/compare/summary.md`.

| # | effect | Electron original: spec dB / pitch cents | ours | closer |
|---|---|---|---|---|
| 0 | middle beep (weapon energy readout) | 6.1 / 3205 | 5.0 / 0 | ours |
| 1 | high beep | 7.7 / 1292 | 5.8 / 58 | ours |
| 2 | low beep (plasma gun) | 9.1 / 2249 | 6.9 / 0 | ours |
| 3 | squeal | 4.9 / 1238 | 2.6 / 51 | ours |
| 4 | teleporting (player) | 5.9 / 1150 | 2.5 / 34 | ours |
| 5 | scream 1 (hurt) | 8.0 / 1257 | 4.7 / 57 | ours |
| 6 | scream 2 (hurt) | 7.5 / 1253 | 4.1 / 54 | ours |
| 7 | waterfall / wind (noise) | 6.4 / - | 9.8 / - | Electron original |
| 8 | object forced off-screen | 10.7 / 1516 | 6.4 / 316 | ours |
| 9 | view scroll / switch press | 6.1 / 1257 | 2.9 / 28 | ours |
| 10 | whistle note 1 | 7.8 / 1684 | 4.2 / 74 | ours |
| 11 | whistle note 2 | 10.5 / 1563 | 6.0 / 75 | ours |
| 12 | icer fire | 8.5 / 1832 | 6.8 / 0 | ours |
| 13 | pistol fire | 8.5 / 2415 | 6.5 / 16 | ours |
| 14 | door lock toggled | 11.1 / 1200 | 5.1 / 0 | ours |
| 15 | object retrieved from pocket | 9.1 / 1231 | 6.2 / 30 | ours |
| 16 | mushroom daze | 8.5 / 1573 | 6.0 / 0 | ours |
| 17 | squealing explosion / bird | 6.5 / 1233 | 2.3 / 89 | ours |
| 18 | explosion (noise) | 15.4 / - | 10.9 / - | ours |
| 19 | fluffy | 14.8 / 1516 | 12.7 / 16 | ours |
| 20 | grenade claxon | 10.4 / 1081 | 4.7 / 0 | ours |
| 21 | remote control device | 10.1 / 1239 | 4.3 / 26 | ours |
| 22 | energy capsule flash | 5.6 / 1252 | 4.6 / 33 | ours |
| 23 | destinator thruster | 8.0 / 1833 | 6.1 / 0 | ours |
| 24 | destinator flash | 9.4 / 2249 | 5.7 / 0 | ours |
| 25 | hover ball hit | 9.2 / 1365 | 5.4 / 0 | ours |
| 26 | teleport | 7.5 / 1250 | 1.8 / 35 | ours |
| 27 | pistol bullet hit (noise) | 9.8 / - | 11.0 / - | Electron original |
| 28 | unfed imp | 11.5 / 1251 | 4.8 / 28 | ours |
| 29 | hovering robot | 6.2 / 1157 | 2.4 / 23 | ours |
| 30 | clawed robot | 5.0 / 1431 | 3.0 / 0 | ours |
| 31 | chatter's song | 10.1 / 1200 | 3.8 / 0 | ours |
| 32 | switch effect | 9.8 / 2624 | 4.8 / 0 | ours |
| 33 | nothing to pick up | 5.9 / 1275 | 4.2 / 0 | ours |
| 34 | object collected | 9.8 / 1235 | 5.2 / 0 | ours |
| 35 | nest creature | 8.6 / 2111 | 5.7 / 0 | ours |
| 36 | switch effect 2 | 10.4 / 933 | 5.2 / 0 | ours |
| 37 | supporting (attraction) | 9.2 / 1200 | 5.9 / 46 | ours |
| 38 | worm 1 | 7.2 / 1371 | 3.2 / 27 | ours |
| 39 | worm 2 | 7.1 / 1354 | 3.0 / 0 | ours |

Borrowed: the noise's priority bonus, the threshold, more than one noise value a field (two: its twenty come from calls in the
game's code, which would cost foreground cycles and game-bank bytes).  Not borrowed: loudness as density (measured worse at two
values a field), the SEI in `play_sound` (it would move the timing-neutral run's fields).

### 47.6 Installed

`sfx/install.sh s8` (before-copies in `sfx/install-before/`, `pf/PF-before-sfx.bin`; it refuses if the installed images differ from
`sfx/installed-base.md5` or if elkgame's `gen.py`/`Makefile` changed since sfx copied them).  The installed sources, built afresh
with the installed elkgame, give the images byte for byte (`sfx/inst-rebuild.txt`).

| image | md5 |
|---|---|
| `sp/SP.bin` (unchanged) | e34321d671bdae985e877e79e60b2762 |
| `pf/PF.bin`, `build/pf/PF.bin` | 04e564e9ea89ff0698659f00f91ef9b3 |
| `build/min/e/GAME.rom` (unchanged) | ea86f1a2e91da6cecd28ae2dfeaaf150 |
| `build/min/e/LOWIMG` | 968f52eb77590fab1b3b79ca7bb206e4 |
| `build/min/e/PF.bin` | 86217a02303ecde25d8c1c4eae3c503c |
| `build/min/e/LOADER.bin` | b1ae7a6bf2d795f26e72eac93f1565cb |
| `build/sp/SPLOW.bin`, `SPLOW2.bin` (unchanged) | 0fdfcfa9..., 228f30d3... |

Sources: `min/snd.6502` (new), `min/low2.6502`, `min/layout.6502`, `min/loader.6502`, `min/mkgame.py`, `pf/build.sh`, `pf/pf.6502`;
elkgame `tools/gen.py`, `Makefile` (uncommitted, like `src/raster.s`).  `min/exile.6502` is not changed.  For the water and sample
agents: `sfx/COORD.md` (the shared files).

## 48. The water: a palette split at the waterline in the window's raster code, and a fourth bank (2026-12-05)

The user's request: "go get the missing features from the game.  Water level (find room in the per scan line code) ...".
Work area `build/min/stage/wa/` (`tree-m` the working sources, `tree-g5` the installed build, `elk` the engine's copy,
`bld.sh`, `tn.sh`, `full.sh`, `gate.sh`, `install.sh`; `tools/elkrun.mjs` with the water check; `harness-w/` the demo's
harness).  Nothing committed.

### 48.1 What the original does, and what the port had

The BBC's interrupt splits the palette at the waterline (O:3913-3951): logical colour 0 (black) becomes blue on every line
under the water, and the surface line itself shows cyan (a line of colour 0 → cyan: its green and blue).  Where the line is
comes from the window's first world line and `water_level` (`get_water_level_for_x`: the level of the window's x range, or
the endgame's range 1 if that is higher), as D = level - (8 × line + 1), unsigned: 8 levels a screen line.  The port showed no
water at all; the levels reached only the particles (`pq_tick`, every eighth loop).

### 48.2 The design

- **The engine (elkgame `tools/gen.py`, option `WATER=1`, `WPAGE`):**
  - Y holds `hrow` all window long (`backP: ldy hrow`, `src/raster.s`; the A0/B6 blocks add `tay` after their hrow add; the
    high byte of the ring's address is looked up by X, `ldx v : lda WRAPHI,x`).  Every line's tail loads X (`ldx vav`), not A,
    and stores it to `&FE07`: as before, but one per field can be patched.
  - **The patched tail** is the one whose iteration first touches the waterline's window line n (iteration 29 + n; its
    block's tail is (idx - 2 + n) mod 16, idx = 8 × the row's parity + (wy & 7) + 1).  It becomes `ldx STEP,y` and either
    `stx &FE08` (u ≥ 2: the lead-in's blip is a no-op, so the blip's store can be the blue) or stays `stx &FE07` (u < 2: the
    blip is MODE 5; the step table gives M5 above and M5+1, an otherwise identical mode value with bit 0 set, at and below).
  - **The step tables** in `WPAGE` (&BD00-&BEFF, 512 bytes in the playfield bank): STEP is placed (its operand `WPAGE + c - Y`)
    so that the Y this tail sees on the waterline's line reads the step at c, and on every other line it runs (each sixteen
    lines, with another row's Y) a value that leaves the palette as it should be there: unchanged above, blue below.
  - **The window's variants** (`wvariant(u)`): u ≥ 2 writes `&FE09` from `T9X[X]` (cyan on the surface line, the palette's own
    green elsewhere); u < 2 branches on X = M5+1 (blue, and cyan for u = 0).  Same lengths as the plain variants; the
    corrections `CAL_W{u}`/`CAL_WN{u}`/`CAL_L{u}` (`src/cal.inc`) were found by measurement (exit 158/8 in every field over
    pftb's walk of every lead-in).  The palette line's own variants moved into holes of the line blocks (`VSP_SLOT`) and the
    segment kept its 269 bytes: nothing after it moved.
  - Without `WATER` every engine build is byte for byte as before (pf, world, the mode 1/2 demos: checked).
- **The playfield bank (`pf/water.6502`)**, at fixed lengths (no branch but balanced ones):
  - `pf_water` (300 cycles, in the slot below the window after `pf_slot`: `pf_slw`): the window's range from `pf_x`, the level
    (fresh, or the last field's if the game is half-way through writing a pair: `WL_SEQ` odd), D and n with the original's
    unsigned borrow, the class (0 the whole window under water, 1 the surface on line 0, 2 on lines 1-127, 3 below), the tail
    and the Y it will see;
  - `pf_haw` (48 cycles, at the start of slot 6): the tails' kind (u < 2 or not, from `wx & 7` and the lead-in schedule) and
    the palette line's two values (line 0's blue/cyan);
  - `pf_hcw` (156 cycles, at the start of slot 8): the step table chosen, the last field's patched tail put back, this
    field's patched (page-patched `STA page*256+k,X` stores).
  - The levels: the game keeps a copy of its four ranges' levels in main memory (`WL_L` &2F08, `WL_H` &2F0C, `WL_SEQ` &2F10:
    `wl_pubh` in `min/exile.6502`, ~8 cycles when a high byte changes, 4 a loop otherwise); the loader publishes them first.
    The particles now get the level from `pf_water` (`PQ_WL`, `PQ_WSEL` 0) every field, and `pq_tick` is only `INC PQ_LOOP`.
- **Room: the fourth bank.**  The playfield bank had 10 bytes free; the water needs about 1,500 bytes of code and tables
  and the 512-byte step page.  The map lookup (`pfmap`, 2,662 bytes: square type and orientation by x, y) moved to a fourth
  bank, `AUX` (bank 7 by the loader's choice), entered through a 21-byte thunk `TH_MAP` (&BF20, in both the playfield bank and
  AUX: page AUX, `JSR AUX_MAP`, page back, `JMP pf_plot`).  `pf_sq` is still 9 bytes (`JMP TH_MAP`), so nothing timed moved;
  the lookup is about 12 cycles a call dearer (sqcheck: mean 474 against 486 before a cheaper thunk; the slots' units absorb it).
  AUX holds 2,662 bytes of map and the thunk: about 13.5K free, enough for the samples (section 49).

### 48.3 Cost

| where | cycles a field | from |
|---|---|---|
| the slot below the window | 300 | the step's leftover units (`PF_U_COL` 28 → 6, `PF_U_V` 22 → 0, `PF_U_LKC`/`LKV` 8 → 5) and the idle burn (`PF_BURN_IDLE` − 150 µs): the sprite bank's executor time |
| slot 6 | 48 | the sprite bank's pad (`KP_S6` 100 → 52) |
| slot 8 | 156 | the sprite bank's pad (`KP_S8` 164 → 8) |
| foreground | about −8 a loop | `pq_tick`'s waterline gone, `wl_pubh` added: the TN run's free cycles +7.6 a loop |

So the water takes 504 cycles a field of interrupt time, all of it out of burns and pads; none of the raster timing moved.
In foreground terms only the long slot's 300 can cost anything (the leftover there is the sprite executor's: deferred
drawing that the foreground otherwise waits for at `gfx_sync`); the two pads were burnt.  Measured:

- **8,000 loops in real time** (the convention of section 32): installed 24,684 fields, this build 24,711: **+27 fields
  (+0.11 %), about 44 foreground-equivalent cycles a field** on average.
- **The timing-neutral run**: free cycles 3,216,149,707 (sfx's s8) → 3,216,946,345: +6.9 cycles a loop for the foreground.
- **The bed** (seven 5,000-field runs, against sfx's s8): throughput 0.794/0.794, 0.746/0.744, 0.411/0.411, 1.369/1.363,
  0.714/0.714, 0.683/0.682, 0.762/0.761 requests a field: the same within 0.4 %.
- **pftb's foreground count** (the demo, which gives its burns to nobody): 401.6 → 396.7, 604.3 → 600.3, 248.3 → 243.2,
  232.6 → 226.1 a field (4-6 counts: the map lookup's thunk in the steps).
- Bytes: playfield bank 10 → 1,135 free (+ the 512-byte step page); game bank 5 → 72 free (`pq_tick`'s waterline gone);
  AUX 2,683 used, 13,498 free; the engine's segments as long as before.

### 48.4 Checks

All on `tree-g5`, the installed build (`wa/gate-g5.out`, `wa/full-g5/`, `wa/tn-g5/`, `wa/waterat-g5.log`, `w1/bed/logs/wa-g5-*`):

| check | result |
|---|---|
| timing-neutral whole recording (`min/h/tracecmp.mjs` against s43's) | **IDENTICAL at all 115,570 loops** |
| real-time whole recording | 15,480 pictures checked, **0 wrong**; 337,826 locked fields, **all pal 29/712 exit 158/8**; slot lengths as installed; 0 stores into code; displayed 774 checked, 0 wrong; water on screen in 0 pictures (it never is in this playthrough) |
| forced water (`WATERAT="200 300 64" WATEREVERY=1`, 8,000 loops: from loop 200, every 300 loops, the water put 64 lines below the window's top) | **1,394 pictures with water, each checked (every line's background colour and the margins): 0 wrong**; 1,438 map pictures 0 wrong; every locked field 158/8 |
| pftb (the demo with fake levels, 9 × 20,000 fields: walks, every move kind, both lead-in schedules, FPGA) | 0 ring errors, 0 wrong pictures (every pixel's colour from the previous field's levels, water on screen in 1,536-3,698 pictures a run), every field 158/8 |
| espan (the slots, JSR to return) | 1,171 / 1,273 / 1,235 as before; the long slot as before |
| pslot (1,040 slots), pstep, pmake, kbtest, kftest, ebtest, lwtest, tcheck, pcal | all 0 wrong |
| strict gate | PASS |
| edge test (305-307; and seeds 320-359) | 0 lit, 0 mismatched on 305-307.  Over 40 more seeds the installed build and this one each show a rare single late field (installed: 3 of 80 seeds, this build: 1 of 40; each one field in 6,000, a long tail with its own vertical step running into display end): not new |
| sim (four ways), sqcheck (65,536 squares, `pf_sq` mean 474 cycles), memcheck | 0 wrong; memcheck allows the paging register (the thunk), the levels read and `PQ_WL` written |
| bed (seven runs) | as sfx's s8 (48.3) |
| worldtb | the world scroller's binaries are byte for byte the same with the new elkgame (rebuilt: `build/world/*`), so its earlier pass stands (3,981 pictures, 0 wrong) |
| oracle images | as `min/grind/oracle.md5` |

### 48.5 What the user should know

- Below the waterline the margins outside the window turn blue too (lines n-1's right edge, n and n+1's left margin), as
  colour 0 is the border's colour; and at line 158 the first pixels after the window take the palette of the last window line.
- For u = 1 (the FPGA's lead-in schedule only) the surface line shows no cyan; nor does line 0 when u < 2: there is no time
  for a second palette write there.  Everywhere else the surface is cyan as on the BBC.
- The water is never on the screen in this playthrough (a scan every 50 loops: always below the window; the player stays at
  y 1,900-2,600 lines and the water is near 6,178), so the whole-recording check proves the split invisible-when-absent, and the
  forced-water run (`WATERAT`) and pftb's fake levels prove the split itself.
- **The product is now four banks (64K of sideways RAM)**, against section 41's "no fourth bank".  The alternative, finding
  2K in the playfield bank, was not available without slowing the engine.

### 48.6 Installed

`wa/install.sh g5` (before-copies in `wa/install-before/`, `pf/PF-before-wa.bin`; it refuses if the installed images differ from
`wa/tree-i1/md5.txt` or if elkgame's four files changed since wa copied them).  The installed sources, built afresh in a copy with
the installed elkgame, give the images byte for byte (`wa/inst-rebuild.txt`).

| image | md5 |
|---|---|
| `sp/SP.bin`, `build/sp/SP.bin` | b30c4957d2e5bbab3f2579ea4a94bbdc |
| `pf/PF.bin`, `build/pf/PF.bin` | 24177d66fe93024976c3d8d9bfef2d5b |
| `pf/AUX.bin`, `build/pf/AUX.bin`, `build/min/e/AUX.bin` (new) | 43ff1d1e4896a2d34a06883147e4248e |
| `build/min/e/GAME.rom` | d9d89e3c28ee9f5dfc46f4067f63c0af |
| `build/min/e/LOWIMG` | 85f2b93d7c3a920e19b1827a682e47c2 |
| `build/min/e/PF.bin` | fb58fd1ab92fd71842c9a9a34fecc4bc |
| `build/min/e/LOADER.bin` | 36d3ffd4ac5b82311002da2f0c4353e7 |
| `build/sp/SPLOW.bin`, `SPLOW2.bin` (unchanged) | 0fdfcfa9..., 228f30d3... |

Sources: `pf/water.6502`, `pf/aux.6502` (new), `pf/pf.6502`, `pf/ipc.6502`, `pf/mkpf.py`, `pf/build.sh`, `pf/demo.6502`, `pf/sim.py`,
`pf/sqcheck.py`, `pf/memcheck.py`, `min/exile.6502`, `min/gfx.6502`, `min/loader.6502`, `min/mkbanks.py`, `min/mkgame.py`,
`sp/costs.6502`, `sp/sp.6502` and `sp/part.6502` (`sp/place.py`'s new order, `KP_TB` &B6C8); harnesses loading AUX into bank 7:
`min/h/{elkrun,kbtest,plib,video}.mjs`, `min/grind/prof*.mjs`, `min/stim/{ctl,play}.mjs`, `min/edgetest/etlib.py`,
`harness/{elk,pftb}.mjs`, `harness/water.mjs` (new), `world/bed/{mkbed,bedlib}.py` (AUX if present).  elkgame: `tools/gen.py`,
`Makefile`, `src/raster.s`, `src/cal.inc` (uncommitted).  The whole-recording tool with the water check is staged:
`build/min/stage/wa/tools/elkrun.mjs`.

## 49. The enhanced version's samples: what they are, a player for them, not built (2026-12-05)

The user's request (extra credit): "get the sampled audio from the enhanced version and implement a version of that by doing a
per scanline (15kHz) on off modulation of a 32kHz carrier.  You'll need to take the rest of the game offline to play samples
(but keep the playfield running)."  Work area `build/min/stage/au/`.  **Studied and modelled; not built.**

### 49.1 What the enhanced version has

- **The data**: `$.ExileSR` on `disc/Exile.ssd` (sector 298, 4,141 bytes; a 132-byte loader, then 3,992 bytes of samples that
  load to &8100 in the sideways RAM bank: a table of seven offsets, then the samples to &90A5).  Decoded: `au/x/ExileSR.bin`,
  `au/x/ticks.json`.
- **The format**: each byte two run lengths, silent ticks (high nybble) then sounding ticks (low); a low nybble of 15 makes
  the whole byte a silent run; 0 ends.  **One bit deep**: the voice is on or off.  A tick is 128 µs (7,812.5 Hz: the user VIA's
  T1, one interrupt a run).  The BBC sounds it by the SN76489's tone channel at period 1 (a steady level) at the volume
  `&90 | distance / 2`, fixed when the sample starts, and silences it with `&9F`.
- **The samples**:

| id | what | bytes | seconds | trigger (the enhanced `exile.6502`) |
|---|---|---|---|---|
| 0 | "welcome to the land of the exile" | 1,068 | 1.93 | once, the second player update after the start (`handle_player_object`) |
| 1-4 | screams | 328, 307, 148, 383 | 0.37, 0.38, 0.26, 0.51 | `scream` (id `(increment_timers AND 3) + 1`): `take_damage` for the player (always on large damage, sometimes on small), `scream_if_damaged` for the crew |
| 5 | "DESTROY" | 894 | 0.88 | `handle_clawed_robot`, 2/256 a chance after it teleports near the player |
| 6 | "ALIEN DIE" | 864 | 1.05 | `handle_hovering_robot`, when `timer_4 >> 1 = 0` |

  `smp_play`: a lower id pre-empts a higher (0 wins); nothing farther than &20 from the screen's centre; the sample takes
  channel 3 (`sound_max_channels` 2 while it plays).  It runs from the interrupt: on the BBC the game goes on.

### 49.2 The Electron version

- **The carrier**: `&FE06` = 0, the flip-flop toggling every 16 µs: 31.25 kHz, above hearing and above the speaker's response;
  turning sound mode on and off (`&FE07` bits 1-2) once a scanline gates it at 15.625 kHz.  The speaker's low-pass turns the
  gated carrier into the voice's envelope.
- **Depth: one bit a line**, two lines a tick.  The source is one bit at 7.8 kHz, so a line's bit reproduces it exactly in time;
  more depth would need part-lines (a duty within the line), which the window's lines cannot give (their `&FE07` writes are
  the engine's, at fixed places) and the source does not need.  The original's distance volume could be a duty outside the
  window only; not proposed.
- **In the window** the engine writes `&FE07` four times a line (the blip at S-3, MODE 3 at S+9, the lead-in at S+15, the
  variant at S+23+u); a line can carry the bit in the blip's and the variant's values (sound bits on or off) and the other two
  are off: an "on" line is on for 50-u of its 64 µs, about 3 dB down, and it changes nothing timed if the values are chosen by
  table (the tails would load X from a per-line buffer: the mechanism the water uses for one tail a field, for all 128).
- **Outside the window** (184 lines a field) a write a line at a fixed point is needed while a sample plays: the slots below
  and above the window become the player's.  That is where "the rest of the game offline" comes in: the foreground stops (the
  game loop held at `gfx_sync`, as a jump holds it), the sprite bank's executor and particles are not run, and the long slot and
  slots 6-8 run a line-timed loop of `&FE07` writes in place of their burns; the engine's own raster code (lock, palette line,
  window) runs as now.
- **The model**: `au/tools/model.py` renders each sample as the player above would make it (the ULA model of the user's
  measurements: the 16 µs counter, the gate, a 7 kHz low-pass for the speaker), with the BBC's for comparison:
  `au/model/{0..6}-{name}-electron.wav` and `-bbc.wav` (u = 4).  Against the BBC's, 200 Hz-4 kHz: correlation 0.92-0.96.
- **Bytes and banks**: the samples 3,992 bytes, the player about 1K: both fit in the AUX bank's free 13.5K (section 48).  **No
  fifth bank: the product stays at four (64K).**  (Without AUX, they would need it: no other bank has 4K.)
- **Triggers**: the same five places in `min/exile.6502` would call a stub (`smp_play`'s choice: id, priority, distance) that
  only queues the id in main memory; with samples off the stub returns at once and its traced effects are none, so the TN
  compare holds.

### 49.3 Why it is not built

- The window's tails now carry the water's patch (one a field, section 48); a sample needs every tail's X from a buffer, so
  the two must share the tail (`ldx BUF,y` with the water's step folded into the buffer) and a second variant set (MODE 3 and
  the lead-in with the sound bits, the window's variants with the bit): about 270 more bytes in the engine's segments, which
  have no room without moving the line blocks (every timing recalibrated).
- The 184 lines outside the window in four slots of different lengths, each line's write cycle-exact, with the playfield's
  own work (a column or vertical step in the long slot) still done: a second calibrated player for each slot and each step
  kind.  A sample of 1-2 s is 50-100 fields of the game held.
- That is a new raster batch of the size of sections 31-33, not a feature on the side; it was not started, so that the water
  could be finished, checked and installed.  The study, the decoded data and the WAVs are the start for it.

### 49.4 For the user to decide

- Whether to hold the game for the samples (up to 1.9 s for the welcome, 0.3-1 s for the others), or to play them only where
  the game is held anyway.
- Whether the in-window "on" lines (50-u of 64 µs) are acceptable, or the window should carry no sound (the gate off for 128 of
  312 lines: the voice is then cut off for 41 % of every field, a 50 Hz buzz).

## 50. Colour 8 for the background, colour 0 black always: "swap colours 8 and 0" (2026-12-05)

The user's instruction: "I think you need to swap colours 8 and 0 at all points in the program, so we get black in the border
always."  Below the waterline the water turned logical colour 0 blue, and with it the margins (gap cells: zero bytes) and the
lead-in (a 1-bit mode, where a zero pixel is colour 0).  Now the window's background is colour 8, the water turns colour 8 blue,
and colour 0, which every zero byte shows, is never touched.  Work area `build/min/stage/sw/` (`tree-m` the working sources,
`tree-g3` the installed build, `tree-z1` the same sources with `BG8=0`, `elk` the engine, `elkx` the emulator, `bld.sh`, `gtree.sh`,
`gate.sh`, `full.sh`, `tn.sh`, `install.sh`, `tools/elkrun.mjs` with the water check and `RINGDIG`, `tools/shot.py`).  Nothing
committed.

### 50.1 What the original does with colours 0 and 8

- The BBC's palette (O:2871 `palette_register_data`) gives logical 8-15 the colours of 0-7: 8 is black like 0.  Its water
  interrupt (O:3159-3185) writes only logical colour 0: `&01` (cyan, the surface line, for about 60 µs), `&03` (blue), `&07`
  (black, at the top of the next field).  **Colour 8 is a distinct colour to the water: it stays black under it.**
- Colour 8 is used: Exile's tiles draw their "in front of sprites" pixels in colours 8-15 (the plotter's `EOR screen : BMI` leaves a
  byte alone when its left pixel's bit 3 is set; the particles' test is `AND #&C0`).  Of the map's 34 palettes, 27 have a pixel value
  of colour 8 (black in front): on the BBC those pixels stay black under the water while the background turns blue.
- The background flash (O:5288-5300: colour 0 white for a few frames) is not shown by the port; were it added, it would now be
  colour 8's.

### 50.2 The design: every window pixel's bit 3 flipped

Colours 0-7 and 8-15 look alike (the port's palette, `pf_palfix`, as the BBC's), so flipping bit 3 of every pixel the window shows
(each byte EOR `&C0`) changes nothing seen but colours 0 and 8, which are exchanged.  It also commutes with everything the programs
do to the screen: the sprites and particles are drawn by exclusive-or (their images have no bit 3, and stay as they are); the two
background tests are flipped (the same decisions on the flipped bytes); the tiles' bytes are the old ones EOR `&C0`.  So the screen
of the new build is, byte for byte, the old build's with bit 3 of every window pixel flipped, and every overlap colour is as it was.
A literal 0 <-> 8 renaming would not be closed under exclusive-or (an image over a tile would come out another colour).

The switch is one environment variable, `BG8` (default 1) in `pf/build.sh` and `sp/build.sh`: beebasm `-D BG8`, `mkpf.py`, and the
engine's `WBG8`.  **`BG8=0` gives the images installed before, byte for byte** (checked after every change).

### 50.3 Inventory: every place colours 0 and 8 appear, and what changed

| place | what it does with 0 / 8 | change (BG8) |
|---|---|---|
| `pf/mkpf.py` palette tables `es_pt` (the kernel's pixel-pair -> byte, 68 x 16) | pixel value 0 -> colour 0; 8-15 are the tiles' front pixels | every byte EOR `&C0` (the only tile data the window's bytes come from) |
| `pf/pf.6502` `cj_blank` (a column step's blank cell, into the strip buffer) | stored A = 0 (the column number) | `LDA #PF_BGB` (&C0) in the NOP's two cycles, `BNE cj_rn` in the JMP's three: as long, as many bytes |
| `pf/pf.6502` `vj_blank` (a vertical step's blank cell, into the ring) | `LDA #0` | `LDA #PF_BGB` |
| `pf/pf.6502` `vj_zs` (four gap cells a vertical step), `cz_z` (the leaving column outside the window's rows), `pi_s` (the ring cleared at `pf_init`) | zero: gap cells | unchanged: gap cells stay 0 |
| engine strip (`gA`/`gB`: `lda #0 : sta out`, the leaving cell) | zero: the cell becomes a gap cell | unchanged |
| engine idle strip (both cells one gap cell: the entering byte, then 0) | net 0 | unchanged |
| `pf_cprows`, `cz_a`..`cz_c` (strip buffer rows to the ring) | copies of tile bytes | unchanged (the bytes are the new ones) |
| `sp/loops.6502` `qu_eor`, `qd_eor`, `q_eor` (`EOR screen : BMI skip`) | bit 7 set: the background's in front | `BPL skip` (same timing) |
| `sp/part.6502` `st_e2` (a particle meeting background: `AND #&C0 : BEQ`) | either bit 3 set: background | `CMP #&C0 : BCS st_plain` (not background when both bits are set; same length) |
| sprite images, `ct_*`, `sp/mksp.py` hot set and sheet | exclusive-or data, no bit 3 | unchanged |
| particle pixels (`kp_ptx`) | exclusive-or, no bit 3 | unchanged |
| the game bank, low, the loader | never touch the window's bytes (the loader's buffer is cleared by `pf_init`) | unchanged: GAME.rom, LOWIMG, LOADER as before |
| palette: `pf_palfix`, `ENG_PAL9V` (&DF), `ENG_PAL8V` normal (&F7), VX (&FF, &FF) | 8-15 as 0-7 | unchanged |
| the water's &FE08 values | colour 0 blue `&E7`, surface tag `&E6`; &FE09 cyan `&CF` | colour 8 blue `&B7` (bit 6), cyan `&B3` (bits 6 and 2): **all in &FE08** (50.4) |
| the edge test's DESIGN/IDEAL oracle (`min/edgetest/etoracle.py`), the bed's (`world/bed/bedoracle.py`) | exact map bytes, background 0 | the ring's window bytes EOR `&C0` before comparison (the oracle stays in the map's terms); `etlib.BG8` from `build/pf/symbols.txt`, `bedlib.BG8` from the image set (`mkbed.py`: the engine's `ENG_TAILB`) |
| the whole-recording checker (`min/h/elkrun.mjs`; the staged one with the water check, `sw/tools/elkrun.mjs`) | sprites taken off where bit 7 is clear; background = logical 0 | the test flipped; background = logical 8; colour-0 pixels must show black on every line; outside the window nothing may be lit |
| `harness/water.mjs`, `harness/pftb.mjs` (`harness/sptb.mjs`) | logical 0 the background; margins may show its colour | `bgl(E)` = 8; `outside()` allows nothing; u < 2 surface blue |
| `min/h/pstep_t.mjs` (the particles' model), `sp/kftest.py` (against the old kp_forget on a shared screen) | background = bit 7 or 6 set | flipped; kftest gives the new build the screen EOR `&C0` and compares it so |
| `pf/sim.py`, `pf/sqcheck.py`, `pf/memcheck.py` | physical colours (bit 3 ignored), gap cells zero | unchanged; new `pf/simx.py` (50.6) |
| `min/mkbanks.py` | checks the hot loops' bytes (`BMI` = &30) | accepts `BPL` (&10) |
| the world scroller (`world/`) | its own engine build (WATER=0) and data | not shared: its binaries are byte for byte as before with the new elkgame |

Which stores write window cells and which write margins: the tile paths (the kernel, both blank paths, the strip's entering byte,
the copies of the strip buffer) write window cells and the rows a step prepares; they now give `&C0` for background.  The gap-cell
stores (`vj_zs`, `cz_z`, the strip's leaving zero, the idle strip, `pf_init`'s clear) write the margins and stay 0.  The vertical
step's stores outside the window's columns go to a far row that is redrawn before it is shown (as before).

### 50.4 The water with colour 8

Colour 8's red is &FE09 bit 2, its green &FE08 bit 2, its blue &FE08 bit 6.  So the surface's cyan and the blue below are both in
&FE08, and the section 48 design (the patched tail writes &FE08 = blue, each line's variant writes &FE09 = cyan or not) cannot make
a one-line cyan: two changes of &FE08 are needed, at lines n and n + 1, and a tail patched once runs every sixteen lines.

- **Two patched tails** (u >= 2): tail A (line n) `ldx STEP,y : ... : stx &FE08` with a table normal / cyan at n / blue below, and
  tail B (line n + 1) with normal / blue from n + 1 on.  Class 1 (the surface on line 0): the palette line gives cyan, tail B at line 1
  blue.  For u < 2 (the blip a MODE 5 write) tail A's tag M5+1 on line n only, which the variant turns into colour 8 blue
  (`vw0b8`, `vw1b8` = &B7); tail B's table is M5 throughout.  **No cyan for u < 2** (before: u = 0 had it; u = 1 never did).
- **The tails in one page** (elkgame `WBG8=1 WTAILB=0xBC00`): each line block ends `DELAY BLK_LEN-c-3 : jmp TAILB+12 i` and the sixteen
  tails are the playfield bank's (`pf_tails`, &BC00-&BCBF, a dummy at &BCC0): the block's delay is three cycles shorter, so every
  access is where it was.  Putting back two tails and patching two then needs no page set up: `pf_hcw` is 156 cycles as before.
- **The variants write no palette register**: their `sta &FE09` became `bit &FE09` (a read, as long), so a window line makes no
  palette write in its lead-in (50.7).
- `pf_water` works out tail B's block and both tails' Y and places (324 cycles, was 300); `pf_haw` both step tables' operands
  (96 cycles, was 48).  Step tables (`mkpf.py`, the water page): A at 143/168 (u >= 2) and 142/169 (u < 2), B at 141/170 and 139/171;
  every Y every tail sees, every window start, checked at build time: no read crosses a page, every read is written.

### 50.5 Cost

| where | before | now | from |
|---|---|---|---|
| slot 6 (`pf_haw`) | 48 | 96 cycles | the sprite bank's burnt pad `KP_S6` 52 -> 4 |
| slot 8 (`pf_hcw`) | 156 | 156 | (two tails for one: the tails' page) |
| the long slot (`pf_water`) | 300 | 324 cycles | `PW_R` 3 -> 5: the linked steps' leftover units `PF_U_LKC`/`LKV` 5 -> 3, the idle burn `KP_LP` 431 -> 406, `PF_W_PAD` 21 -> 16 (measured) |
| window lines | — | — | identical (the tails' JMP inside the block's own delay) |
| foreground | — | **0** | the whole recording in real time: **339,525 fields, as before, the trace byte for byte the installed build's** |
| bytes | playfield bank: `pf_end` &BAD0 -> &BBE0, the tails' page &BC00-&BCCB (`mkpf`: 1,328 -> 1,056 bytes free at the top); engine: 144 bytes freed in the line blocks; sprite bank: as before; game bank: unchanged |

### 50.6 Checks
All on `tree-g3`, the installed build (`sw/gate-g3/`, `gate-g3.out`, `full-g3/`, `tn-g3/`, `waterat-g3.log`):

| check | result |
|---|---|
| timing-neutral whole recording (`min/h/tracecmp.mjs` against s43's) | **IDENTICAL at all 115,570 loops** |
| real-time whole recording | 15,480 pictures, **0 wrong**; 774 displayed, 0 lit outside the window; every locked field **pal 29/712 exit 158/8**; slot lengths as installed (6 1,171, 7 1,273, 8 1,235, the long slot 6,821 idle, 6,815+ after a column step, 6,817+ after a vertical one: the same histograms); **339,525 fields, as the installed build's; the trace byte for byte the installed build's; at all 15,480 picture checks the window's bytes, bit 3 flipped back, and the gap's bytes are the installed build's** (`RINGDIG` digests: `full-g3/ring.dig` = `full-z1/ring.dig`) |
| forced water (`WATERAT="200 300 64"`, 8,000 loops) | **1,394 pictures with water, 0 wrong**: every line's background (logical 8) in its colour, colour 0 black on every line, **nothing lit outside the window** (the check is now strict); 1,438 map pictures 0 wrong; slot lengths exact with water on the screen too (`ESPAN`); raster histogram as wa's |
| pftb (9 x 20,000 fields, fake levels, every lead-in, FPGA) | 0 ring errors, 0 wrong pictures (water in 1,536-3,698 pictures a run), every field 158/8.  (The demo's lock read is up to 1 µs earlier than before: its unlinked burn's 1 MHz phase; within line 0's fetches) |
| simx (new: the bank with BG8 against the bank with BG8=0, 3 x 20,000 fields) | **0 wrong**: every ring byte the same or EOR &C0; every window byte the old EOR &C0; gap cells zero |
| sim (four ways), sqcheck, memcheck | 0 wrong |
| pslot (1,040 slots), pstep, pmake, kbtest, kftest (against the old build on the screen EOR &C0), ebtest, lwtest, tcheck, pcal | all 0 wrong |
| strict gate | PASS |
| edge test 305-307 | 0 border-lit fields, 0 display-mismatched; DESIGN counts byte for byte wa's (W 116,923 / 117,024 / 54,009, H 20,416 / 30,909 / 23,620) |
| bed (seven 5,000-field runs, image set `sw-g3`) | throughput and the DESIGN oracle's counts the same as wa's g5 in all seven (0.794, 0.744, 0.411, 1.363, 0.714, 0.682, 0.761 requests a field) |
| world scroller | its binaries byte for byte the same with the new elkgame (not shared data) |
| oracle images | as `min/grind/oracle.md5` |

### 50.7 The palette leak (ULA-NOTES 15.4)
elkx's leak check now covers &FE08 and &FE09 as well as &FE07 (`elkemu/elkx.cpp`, `leak`: the writes in the fetches of lines 29-158,
and how many were made with RAM[&7E00 + register] non-zero, by place).  Whole recording, the installed build before / now:

| register | writes in the fetches | with the byte non-zero | where |
|---|---|---|---|
| &FE09 | 43,241,729 / **337,827** | 12,543,754 / 188,356 | before: **every window line's lead-in** (the variants) and line 158 (VX); now line 158 only |
| &FE08 | 337,827 / 337,827 | 97,762 / 215,825 | VX at line 158 (+ with water: tails A and B in the right margin of lines n-1, n every 16, the u < 2 tag) |
| &FE07 | 80,646,217 / 80,646,216 | 23,749,836 / 46,480,304 | the lead-in's end and the blip, every line (the port leaves &7E07 alone: section 7) |

- **Real**: by ULA-NOTES 15.4 each such write shows that byte.  The swap removes the worst of it at no cost: the window's lines make
  no palette write in the lead-in any more (128 a field before, each showing RAM[&7E09] in the left margin).
- **Not zero**: the port never kept &7E07 zero (`src/strip.s`: "the playfield bank lets the leak byte be", decided in section 7), and
  &7E07-&7E09 are ring bytes like any other: map, sprite or, now, the background byte &C0.  A leaked &C0 shows colour 8 (black above
  the water, blue below it); any other byte its colours.  So on a real Electron the margins still carry the &FE07 specks every line,
  and the &FE08/&FE09 ones at line 158 (and with the surface on the screen at 16 places in the right margin).
- **Not built**: keeping the three bytes zero.  Designed and priced: zero them at the end of slot 7 (after the strip build; the
  keyboard way has 64 cycles of pad), leave sprites and particles to exclusive-or into them (they are re-zeroed every field), and
  point the strip buffer's byte at zero for the rare field whose entering column crosses them; about 20 cycles of a burnt pad, no
  foreground cost.  The price is in the picture: lines 7 of the cell at &7E00 and 0-1 of the cell at &7E08 always black where they
  are in the window (six pixels), which section 7 chose not to pay for &7E07.  For the user to decide (50.9).

### 50.8 Installed
`sw/install.sh g3` (taken under `build/min/stage/INSTALL.lock`; before-copies in `sw/install-before/`, `pf/PF-before-bg8.bin`,
`sp/SP-before-bg8.bin`; it refuses if the installed images differ from wa's g5 or elkgame's files changed).  The installed sources,
built afresh with the installed elkgame, give the images byte for byte (`sw/inst-rebuild.txt`).

| image | md5 |
|---|---|
| `sp/SP.bin`, `build/sp/SP.bin`, `build/min/e/SP.bin` | 3350bf8d20eb95087860e32b841d36c5 |
| `pf/PF.bin`, `build/pf/PF.bin` | a061a2dc326d3137be38f7a531ddf21b |
| `build/min/e/PF.bin` | 6173778cae041378730397c3801caa40 |
| `build/min/e/GAME.rom`, `LOWIMG`, `LOADER.bin`, `AUX.bin`, `SPLOW.bin`, `SPLOW2.bin` | unchanged (d9d89e3c..., 85f2b93d..., 36d3ffd4..., 43ff1d1e..., 0fdfcfa9..., 228f30d3...) |

Sources: `pf/pf.6502`, `pf/water.6502`, `pf/mkpf.py`, `pf/build.sh`, `pf/simx.py` (new), `sp/loops.6502`, `sp/part.6502`, `sp/sp.6502`,
`sp/costs.6502`, `sp/costs-bg0.6502` (new: the BG8=0 pads), `sp/build.sh`, `sp/place.py`, `sp/kftest.py`, `min/mkbanks.py`,
`min/h/pstep_t.mjs`, `min/h/elkrun.mjs`, `min/edgetest/etlib.py`, `min/edgetest/etoracle.py`, `world/bed/{mkbed,bedlib,bedoracle}.py`,
`harness/{pftb,water,sptb}.mjs`; `elkemu/elkx.cpp` and `elkemu/elkx`, `build/min/elkx(.cpp)` (the leak check).  elkgame:
`tools/gen.py` (`WBG8`, `WTAILB`), `Makefile`, `src/raster.s` (uncommitted).  The whole-recording tool with the water check and
`RINGDIG` is staged: `build/min/stage/sw/tools/elkrun.mjs`.  Screenshots: `build/min/stage/wa/shots3/` (`water-mid.png`, `water-under-t7.png`, `water-top-vstep.png`: the forced water, h 0-639,
lines 22-165, x2 across and x4 down, red and blue put right; `bbc-original-water.png`, the genuine game on beebjit, as in `shots2/`).

### 50.9 For the user

- The margins and the lead-in are black under the water now (in the emulator; on a real Electron, 50.7).
- The surface line is cyan for u >= 2 (six of the eight horizontal places on the real ULA's schedule) and blue for u < 2: before,
  u = 0 had it too.  Two palette changes on consecutive lines cannot both come from one u < 2 tag; giving u = 0 its cyan back would
  need a store in its variant (a self-modified immediate), at a recalibration of `CAL_W0`.
- Whether to keep &7E07-&7E09 zero (50.7), at six black pixels in the picture.
- `BG8=0` in the build scripts' environment builds the images as before section 50.

## 51. The background flash, the earthquake's shudder, and the game clock (2026-12-05)

The user's instruction: build the two missing features: the background flash and the earthquake's shudder (the original's interrupt
palette writes and CRTC R2), and the game clock `game_time`, which the port's interrupt never advanced.  Work area `build/min/stage/fx/`
(`tree-m` the working sources, `tree-f5` the build gated and installed, `tree-mc`/`tree-c1` the installed build with only the clock,
`orc` s43's tree with the clock (the first corrected oracle), `elk` the engine (unchanged), `bld.sh`, `tn.sh`, `tno.sh`, `full.sh`,
`gate.sh`, `bed*.sh`, `install.sh`; `tools/elkrun.mjs` with the `FXFLASH`/`FXQUAKE` tests, `tools/elkrun-min.mjs`, `tools/bbcshot.mjs`,
`tools/fxshot.py`; `shots/`).  Nothing committed.

### 51.1 What the original does

**The flash** (O:5284-5300, O:3176-3185, O:10129-10136).
- `flash_screen_background` sets `screen_background_flash_counter` (&2A) to &0B.  It is called from two places only: a coronium
  boulder or crystal exploding, and the maggot machine's destruction (`L41E5`, O:10781); and `copy_object_onto_secondary_stack` when
  the secondary stack is full ("flash the background to warn the developer", O:1752).  **It is not called when the player is
  damaged** (the instruction's premise).
- `process_screen_background_flash`, once a game loop: while the counter runs (ten loops) it chooses, by the RNG's bit 5, colour 0
  white (`palette_register_data` entry 0 = &00) or black (&07), stores it and increments `palette_register_data_updated`; when the
  counter reaches 0 it stores black.
- The vsync interrupt sets colour 0 black (&07, the water's reset) every field and then, if `palette_register_data_updated` is set,
  pushes all sixteen palette entries and clears it.  So **a white loop shows colour 0 white for exactly one field**, the field after the
  loop's choice, and every other field is black; under the waterline the water's timer interrupt writes colour 0 cyan then blue as
  ever (the flash never reaches the water).  Colour 8 (logical 8 = black, &87) is not touched: the tiles' "in front" black stays black.
- In the recording the counter is never set (the trace's &2A is 0 at all 115,570 loops: no coronium explodes, the maggot machine
  stays): **the whole recording has no flash**.

**The shudder** (O:6341-6363, O:13456).
- While `earthquake_triggered` bit 7 is set (the maggot machine destroyed above the water), each game loop: A = (`earthquake_triggered`
  << 1 AND &10) << 1 OR (A >= `timer_3`); in the phases where it is 0 or 1 (bit 3 of `earthquake_triggered` clear) the loop writes
  CRTC R2 = &5A or &5B at random (`increment_timers` bit 0).  The counter steps on in 1 of 8 loops (`loop_counter_every_08`), from
  &80 to &FF, then the earthquake ends.
- R2 is the horizontal sync's position: &5B is the game's own (`crtc_data`: 98 - (80 - 64) / 2 + 1); &5A puts the sync a character
  (0.5 us, two MODE 2 pixels) earlier, so **the whole picture moves one character right**.  It stays wherever the last write left it
  (also after the earthquake: one chance in two that the picture stays a character right until the game is restarted).
- In the recording `earthquake_triggered` never has bit 7 set: **the whole recording has no earthquake**.

**The clock** (O:3206-3209, O:3106-3110).  The vsync interrupt, after the keyboard, `BIT game_paused : BPL leave` and then
`increment_game_time_X` with X = 0: game_time (4 bytes, &07FF) counts fields, 50 a second, except while the game is paused (and the
same skip leaves the sound alone while paused).  The Electron's field is 50 Hz too.

### 51.2 Who reads game_time

- **No game logic reads it.**  By name only `increment_game_time_X` (the clock, and X = 4 for `player_deaths`, the next bytes).  A scan
  of every indexed access in `min/exile.6502` whose base lies within 255 bytes below game_time found: the strip caches (index at most
  8, below it), `background_objects_handler_lookup+N,Y` (object-type indexes, below it), two accesses at `background_strip_cache_sprite,Y`
  and `keys_collected,Y` whose Y is "other object - 16" (they wrap into `object_stack_vel_x`/`_y`, as the original's comments say), and
  the intro's decryption pass and Shift-F9's save (`f9_pressed`, O:3578): the save encrypts the state block from &07F8, game_time with
  it, into the saved position, and the load's decryption restores it.  The port's F9 is a stop (section 4.7 of the API), so the clock
  is only data for a future save/restore (the ui agent's).
- **The dynamic proof**: the port with the clock (fx `f1`, `f2`, `f5`) against s43's oracle trace (no clock) is identical in every
  traced byte but game_time's at all 115,570 loops: nothing that reads game_time changes state anywhere in the recording.
- So the port's logic was never wrong for the want of the clock, and the stimulus matches as before (no better, no worse: nothing reads
  it).

### 51.3 The design

**The game's side** (`min/exile.6502`, `min/gfx.6502`; main-memory bytes in `pf/ipc.6502`):
- `process_screen_background_flash` (MIN): after its own stores, `FL_W` (&2F11) = 16 when it chose white (A = 0), else 0
  (`CMP #1 : LDA #0 : SBC #0 : AND #16 : STA FL_W`, 12 cycles, only in the ten loops of a flash; A and the flags at its RTS are no
  caller's).
- The shudder (MIN): `STA QK_R2` (&2F12) in place of the R2 write: the original's value, &5A or &5B.
- `min_start` clears both (no flash; R2 as the game's own).
- Neither byte is traced; the trace is unchanged (51.6).

**The clock** (`min/snd.6502`, `snd_tick`): the sound driver's tick runs once a field with the game bank paged (from the stub, at the
window's exit, nested fields included).  At its head: `BIT game_paused : BPL : INC game_time : BNE : LDX #1 : JSR
increment_game_time_X` (15 bytes, the last of page 2).  Every field, unless paused, as the original.

**The stub** (`min/low2.6502`: `JSR lw_fx` after `JSR PF_FIRQ`; `min/lowfx.6502`, 15 bytes at &29A0 in SPLOW's free bytes below
LOW2_ORG), every field, I set, the playfield paged:
- `JSR PF_QK`: the playfield bank's `pf_qk` (the shudder, below);
- `pw_fx` = `FL_W`, `FL_W` = 0: the game's flash is taken for the next field's window, which shows it; the field after shows none
  unless the game asks again.  The original's push is at its next vsync; here it is a field later (the stub runs after the window
  that follows the game's loop), the same one-field white.

**The flash in the window** (`pf/water.6502`, `pf/mkpf.py`).  After section 50 the background is colour 8, whose red is &FE09 bit 2
and whose green and blue are &FE08 bits 2 and 6.  White is &FE08 = &B3 (as the surface's cyan) with &FE09 = &DB; colour 0 is
untouched, so the margins stay black.  The water's tails (two patched a field, section 50) must still give cyan at the surface and blue
below:
- the kind of a field (`pw_b4`, twice over: u < 2 = 8, the class 2 x 0-3, the flash 16) is worked out in `pf_haw` (slot 6), now
  including `pw_fx`; every table that the palette line and the two tails use is indexed by it (`pw_p8`/`pw_p9` interleaved, `pw_cc`,
  `pw_cb`, `pw_sva`/`pw_svb` interleaved: filled by `mkpf.py`);
- palette line: &FE08 white's (&B3) and &FE09 = &DB when the window's top is above the water (class 2, 3); class 0 and 1 as before
  (blue, cyan: the flash does not reach the water);
- class 2, u >= 2: tail A (line n) stores **&FE09**, from a step table "&DB above n, &DF from n" (red off at the surface: cyan, as &FE08
  is already white's &B3); tail B (line n + 1) stores &FE08 from "&B3 above, &B7 from n + 1" (blue below);
- class 2, u < 2: **no flash** (the palette line and the tails as without it).  Both tails must keep the blip's &FE07 store (MODE 5 at
  S - 3 us, the row's alignment), so colour 8's red cannot be turned off at the surface; a flash there would show a magenta sea.  The
  flash is lost in those fields only: u < 2 is one horizontal place in eight on the real ULA's schedule, and only with the surface in
  the window;
- the new step tables need residues of their own (a step "below the split" uses every entry of its residue): the upper steps of the
  existing tables moved from 168-170 to 160-162 (they serve the same Ys: `mkpf.py`'s check of every Y every tail sees, every window
  start), freeing residues 8 and 9 for the flash's lower steps (136, 137) and 3, 4 for its upper ones (163, 164); `mkpf.py` places them
  and checks all of them;
- `pf_hcw` (slot 8) writes the palette line's &FE09 (`ENG_PAL9V`) from the table: 8 cycles more (below).

**The shudder** (`pf/pf.6502` `pf_qk`, 48 bytes at &BCCC after the tails' page's dummy, and its tables at &BF00).  The Electron's
window is placed by its lead-in: t = (16 - wx) AND 7 characters of a 40-column mode, then MODE 2, so screen character 16 shows map
column wx.  With wx one less, t is one more and the window's content moves one character (two pixels, 0.5 us) right, exactly the BBC's
R2 = &5A.  The screen start does not change: the ULA takes it in 64-byte steps, and the engine's sum (pa0 less the lead-in's offset) is
then 8 bytes over, which it drops.  So the shudder is only the engine's `wx` (whose low three bits alone it reads, in `setup_frame`;
`pf_haw` reads them for the water's kind):
- `pf_qk` (from the stub, every field): if `QK_R2` = &5A, `ENG_WX` = pf_x - 1, else pf_x;
- **not where pf_x = 1 mod 8**: the lead-in is then 7, the longest, and one more is none (t = 0), whose line shows 17 cells to the left
  of the window where the ring has 16 gap cells: the row before's last window cell would show at the screen's left edge (seen in the
  forced test, then removed).  There the shudder is not shown (one horizontal place in eight);
- a column step in the next long slot adds `pw_dx,X` (not `cj_xl,X`) to wx: `pf_qk` works out, for a step right and a step left, the
  change that keeps wx = the displayed pf_x less the shudder's lag there.  The same instruction, the same cycles;
- the strip's per-line stores land a few microseconds after S, long before the beam reaches the moved window; the blip (u < 2) lands
  at h about 600, after the moved window's last pixel (h 584).

Options considered: a vertical shake (the band's rows, wy) would move the strip's rows and the water's tails: the long slot's step and
`pf_water` would both change, at a cost the slots do not have; a shift of the window's start line likewise.  The lead-in costs nothing
in the slots.

### 51.4 Cost

| where | before | now | from |
|---|---|---|---|
| the slot below the window (`pf_water`) | 324 | 324 cycles | tail A's range bit (`pw_ra`) moved here from `pf_haw`: 10 cycles of `PF_W_PAD` (16 -> 6) |
| slot 6 (`pf_haw`) | 96 | 96 cycles | the flash in the kind, the range bit gone: its pad 3 -> 5 cycles; `KP_S6` 4 as before |
| slot 8 (`pf_hcw`) | 156 | 164 cycles | the palette line's &FE09: the sprite bank's pad `KP_S8` 8 -> 0 |
| the slots' lengths, JSR to return | 1,171 / 1,273 / 1,235; long 6,815-6,823 | the same (espan) | |
| the column step | | the same | `ADC pw_dx,X` for `ADC cj_xl,X` |
| the stub (I set, after the window, every field) | | `lw_fx` + `pf_qk` about 60 cycles; the clock in `snd_tick` about 20 | interrupt time, from the foreground's |
| foreground | | the flash's 12 cycles in a flash's loops; one STA a shuddering loop | |
| bytes | | game bank 72 -> 52 free; low2 7 -> 4; page 2 15 -> 0; &29A0-&29C5 38 -> 23; playfield bank: `pf_qk` 48 at &BCCC (4 left there), 26 at &BF00, the kind's tables within `pf_end` (&BBE0 as before) | |

Measured: the timing-neutral run's foreground count (`free_cycles`) 3,216,946,349 (c1, the installed build with the clock) ->
3,216,301,155 (f5): -5.6 cycles a loop (0.02 %).  Real time (the convention of section 32, loops 0-7,999 of the whole recording):
3.09 -> 3.12 fields a loop (+1 %), about the stub's 110 cycles a field (`lw_fx` and `pf_qk` from 1 MHz main memory, and the clock),
which come out of the foreground's ~12,000.  (The whole recording in real time took another path through the game from loop 4,456 on,
as every build that moves the foreground's timing does: 312,988 fields against 339,525; not comparable.)  The bed (seven 5,000-field
runs against sw's g3): 0.783/0.794, 0.740/0.744, 0.407/0.411, 1.355/1.363, 0.707/0.714, 0.677/0.682, 0.758/0.761 requests a field:
0.4-1.4 % fewer, the same stub time; no late field, no gap byte in any.

### 51.5 The tests: FXFLASH and FXQUAKE

`fx/tools/elkrun.mjs` (the whole-recording tool with section 50's water check), new hooks, harness only:
- **`fxcheck`**: the last field's displayed picture against the ring as it is, under the state the field's own register writes show
  (elkx `io`): the palette line's &FE09 (&DB: a flash) and line 40's variant write (its h gives u, so whether the window stood a
  character right).  Every window line's background (colour 8 in the ring) must show white above the water in a flash, black otherwise,
  the water's colours at and below; colour 0 black on every line; nothing lit outside the window's box (moved 8 samples right in a
  shudder).  Checked when the window stood still across the field (else counted apart).
- **`FXFLASH="FROM EVERY [GAME]"`**: the protocol: `FL_W` = 16 written at process_keys (after the field's stub), then four fields, each
  checked: the flash in the third alone (`0010`), or in none where the water leaves it nothing to show (class 0 or 1, or class 2 with
  u < 2: `0000`); with GAME, then the game's own flash: &2A = &0B, as a coronium explosion sets it, and the game's random white fields
  follow.
- **`FXQUAKE="FROM [DIRECT]"`**: at DIRECT the protocol: `QK_R2` = &5A, four fields checked (the shudder from the third: `0011`), then
  &5B; at FROM the game's own earthquake: `earthquake_triggered` = &80, as the maggot machine's destruction sets it.
- With `WATERAT` (section 48) the water is put in the window, so the flash and the shudder meet the water's tails at every class.

### 51.6 Checks

All on `tree-f5`, the installed build (`fx/gate-f5.out`, `fx/gate-f5/`, `fx/full-f5/`, `fx/tn-f5/`, `fx/fxt-f5{A,B,C}/`,
`w1/bed/logs/fx-f5-*`):

| check | result |
|---|---|
| timing-neutral whole recording, against s43's trace (game_time masked, as before) | **IDENTICAL at all 115,570 loops** |
| timing-neutral whole recording, against the corrected oracle (`fx/tn-c1`), game_time compared (`GTA`/`GTB`) | **IDENTICAL at all 115,570 loops, game_time included** |
| real-time whole recording | 17,221 pictures checked, **0 wrong**; 311,391 locked fields, **all pal 29/712 exit 158/8**; slots 1,171 / 1,273 / 1,235, the long slot 6,815-6,823 as before (espan); displayed 861 checked, 0 wrong; no flash and no earthquake in it (51.1) |
| forced flash with the water (`WATERAT="200 300 64" FXFLASH="210 7"`, 6,000 loops) | 4,519 displayed pictures under their own field's state, **0 wrong**, 497 of them flashing; 802 protocol sequences, **0 wrong** (306 of them where the water leaves nothing to flash: class 0/1, or class 2 with u < 2); the water check 1,058 pictures, 0 wrong |
| forced earthquake and game flash (`FXQUAKE="300 250" FXFLASH="2000 37"`) | 1,847 pictures, **0 wrong**, 827 shuddering, 104 flashing; 101 sequences, 0 wrong |
| all three (`WATERAT`, `FXQUAKE="300 250"`, `FXFLASH="1000 23"`) | 2,814 pictures, **0 wrong**, 1,358 shuddering, 144 flashing; 219 sequences, 0 wrong |
| every forced run's locked fields | all 158/8 |
| pftb (nine 20,000-field runs, water on screen) | 0 ring errors, 0 wrong pictures, every field 158/8 |
| espan, pslot (1,040 slots), pstep, pmake, kbtest, kftest, ebtest, lwtest, tcheck, pcal | all 0 wrong |
| strict gate | PASS |
| sim (four ways), simx (three, against the BG8=0 build: every ring byte differs by EOR &C0 only), sqcheck, memcheck | 0 wrong |
| `BG8=0` | the playfield and sprite images byte for byte section 48's (b30c4957..., 24177d66...) |
| edge test 305-307 (`fx/gate-f5/et2-*.log`, against tree-f5) | 0 border-lit, 0 display-mismatched fields |
| bed (seven runs) | as 51.4: no late field, no gap byte |
| worldtb (4,000 fields) | 781 pictures, 0 wrong; every field standard (elkgame unchanged: the world scroller's binaries as before) |
| oracle images | as `min/grind/oracle.md5` |
| the installed sources rebuilt afresh | the images byte for byte (`fx/inst-rebuild.txt`) |

### 51.7 The corrected oracle for the clock

- `fx/orc` is s43's tree (rebuilt byte for byte first) with the original interrupt's count put back in its stub (`orc_firq`: the frame,
  then `BIT game_paused : INC game_time`...).  Its timing-neutral trace (`fx/tn-orc`) is identical to s43's in every traced byte, and the
  port's (f1, f2, f5) to both; but **game_time differs from loop 52,310 on, by 1, and by 2 from loop 52,722**: two fields more in the
  port.  The timing-neutral emulator counts a field whenever its interrupt's time with I set runs past the next display end, and since
  s43 the interrupt has grown (the sound driver, the water: hundreds of cycles a field); twice in the recording a long one (a long tail)
  reaches the next field in the newer builds and not in s43's.  The logic is identical; the clock counts real fields of a different
  interrupt.
- So the corrected oracle is the build this batch is gated against: **`fx/tree-c1` = the installed build of section 50 with only the
  clock** (`fx/tn-c1`: trace and `gt.bin`).  f1, f2 and f5 are identical to it at all 115,570 loops with game_time compared
  (`fx/tn-f5/cmpgt.txt`).  The interrupt time this batch adds (about 110 cycles a field) moved no field in the recording.
- Tools: `GTOUT=file` in `min/h/elkrun.mjs` (and the staged `fx/tools/elkrun.mjs`) writes game_time's four bytes at each
  process_keys; `GTA=a GTB=b node min/h/tracecmp.mjs ...` compares them and game_time + 1 .. + 3 in the traces.  Without them the
  trace and tracecmp are as before (game_time masked), so older traces still compare.
- The stimulus: nothing reads game_time (51.2), so it plays exactly as before: no better, no worse.

### 51.8 Screenshots

`build/min/stage/fx/shots/` (`fx/tools/fxshot.py`: the elkx dumps' h 0-639, lines 22-165, red and blue put right, x2 across, x4 down,
nearest neighbour; beside them the BBC original on beebjit, `fx/tools/bbcshot.mjs`: the recorded stimulus to sample 300, then the
original's own flash (&2A = &0B, until its routine chose white) and earthquake (`earthquake_triggered` = &80, 40 samples), its screen
memory drawn as its 6845 and ULA show it, pixels 8 wide and lines 2 high):
- `flash-port-vs-bbc.png`: the field before, the flash field, the BBC original's white field;
- `flash-water-port-vs-bbc.png`: the same with the water in the window: white above, the cyan surface line, blue below, the margins
  black;
- `shudder-port-vs-bbc.png`: the field before (R2 &5B's place), the shudder field (the window two pixels right), the BBC original with
  R2 = &5A.
The BBC's scene is the stimulus's at sample 300, the port's the real-time run's at its loops 332-460 (another place in the ship: real
time is not the recording's).

### 51.9 Installed

`fx/install.sh f5`, under `build/min/stage/INSTALL.lock` (before-copies in `fx/install-before/`, `pf/PF-before-fx.bin`,
`sp/SP-before-fx.bin`; it refuses if the installed images differ from sw's g3 or elkgame changed).  elkgame is not changed.

| image | md5 |
|---|---|
| `sp/SP.bin`, `build/sp/SP.bin`, `build/min/e/SP.bin` | c1331318b40cff8be352f0283247b870 |
| `pf/PF.bin`, `build/pf/PF.bin` | e9c0ddf1ef33d4987737aec3d8f22fc3 |
| `build/min/e/PF.bin` | c7da76dc6f305ac30ffdb5f75b4368ab |
| `build/min/e/GAME.rom` | d0b6f7a7331aed9212ea490cf8f7c535 |
| `build/min/e/LOWIMG` | e5109dbf76f67488a0ee90252ef1cac9 |
| `build/min/e/LOADER.bin` | f122dabe72101271cca308c4f69f9bca (the sound driver's copy length) |
| `AUX.bin`, `SPLOW.bin`, `SPLOW2.bin` | unchanged (43ff1d1e..., 0fdfcfa9..., 228f30d3...) |

Sources: `min/exile.6502`, `min/gfx.6502`, `min/low2.6502`, `min/lowfx.6502` (new), `min/layout.6502`, `min/snd.6502`, `min/mkbanks.py`
(`PF_QK`, `PF_PWFX`), `min/h/elkrun.mjs` (`GTOUT`), `min/h/tracecmp.mjs` (`GTA`/`GTB`), `pf/ipc.6502` (`FL_W`, `QK_R2`), `pf/pf.6502`,
`pf/water.6502`, `pf/mkpf.py`, `sp/costs.6502` (`KP_S8` 0).  Also `min/edgetest/etlib.py`: section 50's install had left its `ROOT`
pointing at `build/min/stage/sw/tree-g3` (the gate's tree), so the installed edge test ran that tree; it is the port's again.  The
whole-recording tool with the fx tests is staged: `build/min/stage/fx/tools/elkrun.mjs`.

### 51.10 For the user

- **The flash is not the player's damage.**  In the original it comes only from a coronium boulder or crystal exploding, the maggot
  machine's destruction, and the full secondary stack (a developer's warning).  Built as the original does it.
- **Neither effect happens in the recorded playthrough** (no coronium explosion, no earthquake): the forced tests are their proof.
- **Gaps**: no flash in a field with the water's surface in the window and u < 2 (one horizontal place in eight on the real ULA); no
  shudder where pf_x = 1 mod 8 (one in eight).  The alternative for the second is a shudder there with a two-pixel copy of the row
  above's last window column at the screen's left edge; say if that is preferred.
- **Faithful quirks kept**: after an earthquake the picture may stay a character right (R2 keeps its last value), as on the BBC; a
  flash shows one field in a white loop (here a field later than the BBC's, the same length).
- **Cost**: about 110 cycles of interrupt time a field (+1 % fields in real time, the bed 0.4-1.4 % slower); the stub's code could be
  moved into the playfield bank (2 MHz) to halve it.
- The clock now counts; a save/restore (the ui agent's) should save it, as the original's Shift-F9 does.

## 52. The disc as the product: a filing system in elkx, the loader, the title and Supervisor, save and restore (2026-12-06)

The user's instruction: build the two missing pieces: f9's save and restore (the port had a stop there), and the title, intro and
loader (the port started straight into play; its disc's first stage had never run anywhere, as elkx had no filing system).  Work area
`build/min/stage/ui/` (`tree-m` the working sources, `tree-v1` the installed build, rebased on section 51's install (`tree-u1`..`u5` the same work on the build before it, gated there too), `elkx/` the emulators with a filing system,
`roms/`, `bbc/` the original's screens from beebjit, `ref/` the original Supervisor's disassembly, `tests/`, `tools/`, `shots/`, the
scripts `bld.sh`, `gtree.sh`, `gate.sh`, `tn.sh`, `full.sh`, `bedb.sh`, `bedset.sh`, `install.sh`).  Nothing committed.

### 52.1 What the original does

- **Disc, title, loader.**  `!BOOT` runs a BASIC loader (`!B`): MODE 5, colours 1 and 2 magenta and blue, `*LO.EXILE` (the loading
  screen: Superior Software / Acornsoft's picture), shown until a key or 8 seconds, then `*RUN EXILEL`: the **Supervisor**
  (level7.org.uk, "Exile disk protection and supervisor disassembly", kept as `ui/ref/sup.txt`).  It is a 17K program that holds a
  copy of much of the game (its sprite plotter, the map generator, the object tables) to draw its screens.
- **The Supervisor's options** (in its custom 128-pixel MODE 2, the text in a sprite font, yellow with a red shadow, under a title bar
  with the EXILE logo): F0 Run Game, F1 Status, F2 See position, F3 Catalogue, F4 Load position, F5 Save position, F6 Score
  Breakdown, F7 Default position; below them the position's state: "Default", "Unsaved", or File :"name".  F0 asks "May I use your
  Sideways Ram ? (y/n)" and runs ExileSR (enhanced) or ExileB (standard).
- **f9.**  SHIFT+f9 in the game (`f9_pressed`, O:3578) copies zero page &D9-&DF to &07F8, encrypts &07F8 onwards (a key worked by a
  decimal ADC, carried on the cipher bytes; two checksums in place: `possible_checksum` over the plain bytes, `maybe_another_checksum`
  over the cipher bytes; `timers_and_eor` set first) into &2C00-&7FFF, wipes &01C4-&28C3 (so a BREAK keeps memory) and stops.  The
  player presses SHIFT+BREAK; the Supervisor finds the position at &2C00 ("Unsaved"); F5 saves it.
- **The file**: OSFILE, &400 bytes, load address &2C00: the encrypted state, &37E bytes (rnd_state .. game_state_checksum_two: zero
  page &D9-&DF then the game's &07FF-&0B75), then the rest of the 1K.  F4 checks the length (&400, else "Bad file"), decrypts, and
  checks the fallback teleport (&99, &3C) and the first checksum (seeded &DC); a bad position is replaced by the default.
- **Restart after death or completion**: none.  The game has no game over (the player is carried to a teleport); completion does not
  end it.  The only way out is SHIFT+f9 or BREAK, to the Supervisor.

### 52.2 The filing system in elkx, and the machine

- **Clock Signal's Electron already emulates the Plus 3** (`Acorn::Floppy::Floppy1770` at &FCC0-&FCC7, `has_dfs`).  The ROM it asks for,
  `DFS-1770-2.20.rom` (`~/elite-electron-roms`, the one the user's electron-audio `clkh` uses), is **ACP's 1770 DFS**, the Plus 3's
  DFS for the Electron (it signs on "ACP 1770 DFS"); `electron_plus3.zip` holds ACP 1770 DFS 2.00/2.10 and Acorn's ADFS (1.13, 1.15),
  `electron64.zip` the MOS 3.00 (Master) and BASIC.  **Chosen: a DFS (`.ssd` discs), on Plus 3 hardware**: the product disc stays a
  DFS disc, which is what the user's real machine reads (below), and DFS's PAGE is &1D00, which the loader's buffer was laid out for.
- **elkx** (`ui/elkx/mkfs.py`, a patch over any elkx source): with `ELKDISC=FILE.ssd` in the environment the machine has the Plus 3's
  controller, the DFS in slot `ELKFS` (default 7) and sideways RAM only in the slots `ELKRAM` lists (default 0-6); the disc image is
  written back when elkx quits.  New commands: `shiftbreak` (SHIFT held through a power-on reset until the disc is first read: the
  boot), `break`, `quit`.  **Without `ELKDISC` the machine is made by the same call as before**: the patched emulators run the whole
  recording with the same result (52.6).  Built: `elkx-fs` (the min elkx), `elkemu-fs` (port/elkemu's), `elkx-tnfs` (s43's
  timing-neutral emulator, with `tnrng [VAL]` (read or set the TN sequence's state) and `tnoff` (back to real time)).
- **The machine** the default models is **the user's own Electron: the ElkSD128** (a Plus 1 cartridge: MMFS, DFS-compatible, `.ssd`
  images on SD; its filing system ROM in slot 7, sideways RAM in 0-6; the electron-audio discs ran on it, 3 December), with the Plus
  3's controller standing in for the SD card (as `clkh` does).  The loader then finds banks 4, 5, 6 and 0.  **A period machine** that
  fits: a Plus 3 with ACP's 1770 DFS (in its ROM socket, slot 4) and a Plus 1 with two 32K sideways RAM cartridges (e.g. ACP's
  Advanced Battery-backed RAM, slots 0-3): `ELKFS=4 ELKRAM=0123` boots the same disc (banks 0-3 found).  Either way four 16K banks plus
  the filing system's ROM, keyboard and BASIC: 7 of the 16 slots.

### 52.3 The loader, the title and the Supervisor

**The disc** (`min/mkgame.py`, from `min/build.sh`: the product disc): `!BOOT` (`*RUN EXILE`), `EXILE` (the loader's first stage,
`min/boot.6502`, &5D00), `GO` (its second, `min/loader.6502`, &5D00: LOADER.bin, which the harness still loads), `SUPER` (the
Supervisor, `min/super.6502`, &1D00), `TITLE` (the original's loading screen, 10K for &5800), `PF`, `SP`, `GAME`, `LOW`, `AUX` (with the
AUX bank's share: below).

| stage | where | what |
|---|---|---|
| `EXILE` (`bt_start`) | &5D00-&5F52, MODE 6 | the banks: each of 4, 5, 6, 7, 0-3, 12-15 with no ROM image ("(C" at (&8007)) whose &8000 and &BFFF hold what is written; then an alias test (each tagged at &BFF0, read back: electron-audio's); **"RAM banks: 4 5 6 0 1 2 3" shown**, "Exile needs four sideways RAM banks" if fewer; the first four kept in zero page &70-&73; loads AUX, GAME, SP, PF ("Loading map game sprites playfield"), each to &1D00 and copied up; `*RUN SUPER` |
| `SUPER` | &1D00-&2D5D (674 bytes free below MODE 2's &3000) | the title (first entry only): MODE 5 dark, `*LOAD TITLE`, magenta, blue, white, until a key or 800 cs; the options screen (MODE 2): the original's title bar (its 1,536 bytes from the BBC's screen, run-length coded, 727 bytes), the options in the original's words and colours (each character drawn twice, the red shadow a pixel right and down, VDU 5), the position line; F0 F3 F4 F5 F7 as the original's; F1, F2, F6 say "Not in the Electron's Supervisor" |
| `GO` (`ld_run`) | &5D00-&5F6D, MODE 6 | the banks from &70-&73; `GAME` loaded again if the game bank has run (`CT_DIRTY`); `LOW`; the position from AUX (`AUX_P`) into the game bank's state block and LOW's zero page image; **the OS's main memory &0000-&1CFF kept in AUX** (`AUX_OS`), for SHIFT+f9's way back; then `ld_go` |
| `ld_go` | as before | as before, and `f9_ax`'s immediate (AUX's number) |

What is reclaimed: the loader and Supervisor live only where the game later has its cold area, its ring and LOAD_BUF; **no byte of the
game bank** is used (GAME.rom is byte for byte as installed), and in main memory the game keeps only 25 bytes (`f9_arm` at
&0509-&0513 after SPLOW2, `f9_save` at &29AF-&29BC after section 51's `lw_fx`, all free before).  The AUX bank's share (`min/uiaux.6502`, laid into the disc's AUX by `mkgame.py`; the harness's
`AUX.bin` is as before): `AUX_OS` &8C00-&A8FF, `AUX_CTL` &B000-&B01F (the position's kind and state, the game bank dirty, entered from
the game, the file's name), `AUX_F9` &B040- (the way out) and its copier at &B200, `AUX_P` &B400-&B8DF (the position: the block and zero
page), `AUX_D` &BA00-&BEDF (the default position: init.bin).

**Fidelity**: the title is the original's picture pixel for pixel (MODE 5 is the same on both machines); the title bar is the
original's bytes (MODE 2 stores a pixel alike); the text is the OS's font (20 columns), not the original's sprite font, which needs
the game's spritesheet and plotter; the layout follows the original's (the bar at the top, eight options, the state line).  Left out:
F1 Status, F2 See position, F6 Score Breakdown (about 10K of the original's 17K: its sprite plotter, map generator and scoring), the
"May I use your Sideways Ram?" question (the Electron's version needs it), the disc protection and the decryption of the program
files (not needed: the files are plain), and the original's `*FX200,3`.  The encryption of the position is kept: it is the file's
format.

### 52.4 Save and restore

**f9** (`min/exile.6502` `f9_pressed`, MIN: its stop replaced by `JMP f9_arm`; still SHIFT+f9, the Electron's 9):
1. `f9_arm` (main memory &0509) rewrites main_loop's first instruction, `JSR gfx_sync`, to `JSR f9_save`, and returns: the loop
   finishes as it would.
2. At the next loop's top (**the position is taken at a loop's boundary**, where the game would carry on from it) `f9_save`: SEI,
   pages AUX, `JMP AUX_F9`.
3. `AUX_F9`: the copier into main memory (&7F00) copies the state block (&383 bytes) out of the game bank; back in AUX, zero page
   &00-&DF and the block into `AUX_P`; "Unsaved"; **the OS put back**: &0000-&1CFF from `AUX_OS` (zero page, stack, vectors, the VDU's
   and the DFS's workspace, the Plus 3's NMI code at &0D00), the ULA as the OS keeps it (&FE07 from &0282, the interrupt enables from
   &025B into &FE00, pending interrupts cleared), &F4 = AUX, CLI, MODE 6, `*RUN SUPER`.  The playfield, sprite and sound interrupt is
   gone (IRQ1V is the OS's again); F0 later starts everything afresh (`ld_run`, `ld_go`, `min_start`: the jump starts both banks,
   `pf_init` and `sp_init`; the sound driver is copied down and its zero page set).

**The file** (`min/super.6502`; `ui/tools/posfile.py` decrypts it independently): **bytes &000-&3FF are the original's format**:
the original's &37E plain bytes (zero page &D9-&DF, then the block from `game_time`), `timers_and_eor` set as SHIFT+f9 sets it,
encrypted by SHIFT+f9's algorithm with its two checksums worked in place, zeros to &3FF; OSFILE load address &2C00.  **Bytes &400-&4FF
are this port's**: zero page &00-&DF, the block's bytes the original does not keep (+0..+8, +&380..+&382) and the three it changes as it
saves (+&37, +&35C, +&37F, as they were), "ELKEXILE", 1, an XOR of the &FF before it.  F4 accepts &400 bytes (a BBC Micro's: restored as
the original's intro does: zero page &D9-&DF from it, the rest of zero page the default's, the checksums as the intro leaves them,
every object but the player marked unplotted) or &500 (this port's, signed: restored whole); a bad position gives the default, as the
original's.  Truncated to &400 bytes, the port's file is a BBC Micro file.

**The proof** (`ui/tests/proof.sh v1 3000 3000` and `v1 20000 1000`, timing-neutral on `elkx-tnfs`, the TN sequence "1 30"; results in `ui/pr3000v/`, `ui/pr20000v/`):

| check | result |
|---|---|
| a real boot to loop 3000 against the harness's TN run (`tn-v1`) | **identical at all 3,001 loops** (the boot is the harness's start) |
| the file's position against the game's state at the save (`tests/posmatch.py`) | **the same bytes**: the block (&383) and zero page (&00-&DF) at the save, at both save points (3,000, 20,000) |
| the file decrypted by the BBC Micro Supervisor's algorithm (`tools/posfile.py`) | fallback teleport &99,&3C, first checksum right, the port's &100 signed |
| **save, then F0 at once** (the game goes on from the Supervisor) **against a fresh boot, F4, F0** | **identical at every loop**: 3,000 loops after the save at 3,000; 1,000 after the save at 20,000 (no byte left out) |
| the restored game against the run that was never saved (`tn-v1`, loops 3,001-6,000 and 20,001-21,000) | not identical (below): the first difference at loop 0 or 1 after the restore at every save point tried (1,000, 3,000, 8,000, 20,000) |

**Why the restored game is not the never-saved one, byte for byte.**  The position is the whole game state (posmatch), and a restore
in a fresh boot is exactly a save followed by F0 in the same session.  What neither carries is the display: F0 starts the playfield
and sprite banks with a jump (as a teleport does), the window placed at its target's square and seeking the target from there, every
slot without an old view.  Since section 12 the game's plotter outputs (the on-screen flag, `object_stack_flags` bit 0, and
`skip_sprite_calculation_flags`) are worked out against the displayed window (the "deliberate divergence" of plan 12), so for the
few loops while the window settles an object at the window's edge can be on the screen in one run and off it in the other
(`object_stack_flags`+15 at loops 1-4 after the restore at 3,000 and 8,000), and the game's course can then part (it did at 3,000 and at 20,000; at 1,000 and 8,000 the two runs met again within 400 loops but for those flags).
The game bank also holds state the original's save leaves out, which a restore takes from the fresh image (`ui/tests/statediff.py`
on the save at 20,000: `scroll_offset_x`/`_y` (the pan), `screen_offset_*`, `water_level_low`, `player_east_of_76`,
`door_data_pointer_store`, `L161C`, `autofire_timeout`, `player_can_move`, `nearest_object`, `can_we_scroll_screen` and some
self-modified operands, besides the caches (`mm_*`, `p_es_*`, the square memo) and the sound tables): at 20,000 the logic's view
(`screen_start_square_*`, &C7-&CA) parts at loop 1.  The other differences are scratch the game writes before it reads (`f3_xy`, `f2_xy`, `map_address` &0F, &10, &A4-&A5: the last map
lookup's; `plotter_x` &AE), and the old image's bits of &6E (MASK6E).  The original's own save is further from exact (it keeps 7 of
the 224 zero-page bytes).  Making the restore match the never-saved run exactly needs both the whole of the game bank's and the cold area's mutable state in the
file (about 28K, which the Supervisor cannot buffer: DFS saves only from main memory) and either the window and sprite banks' state
or logic that does not read the window (docs/engine-api.md 0, recommendation 4): **a decision for the user**.

### 52.5 Tests

| test | what | result |
|---|---|---|
| `ui/tests/firstloop.py` | the boot (SHIFT+BREAK, title, F0) against the harness's start at the first `process_keys`: zero page, low and cold, the sound driver's pages, the whole game bank (bank numbers aside) | **equal** in every byte compared (ElkSD layout, banks 4 5 6 0, against the harness's 6 5 4 7) |
| `ui/tests/uiflow.py` | the disc in real time: four banks found and shown; the title (MODE 5, the original's bytes); the options (MODE 2, the original's bar); F0 to the game; **SHIFT+9 pressed** (the real keys): back to the options, "Unsaved"; F5, name, drive: saved; F7 default; F4 the file: loaded; F3 the catalogue; F1 not ported; F0 the loaded position runs; the file checked by posfile.py | **PASS** (13 checks), on the ElkSD layout and on the Plus 3 + Plus 1 one (`ELKFS=4 ELKRAM=0123`: banks 0-3) |
| `ui/tests/proof.sh` | 52.4 | above |

### 52.6 Gate

All on the installed images (GAME.rom, PF, SP, AUX as installed by section 51, byte for byte; LOWIMG and LOADER.bin with the f9 bytes;
logs `ui/tn-v1/`, `ui/full-v1/`, `ui/gate-v1.out`, `ui/gate-v1/`, `w1/bed/logs/ui-v1-*`, `ui/wtb/`):

| check | result |
|---|---|
| timing-neutral whole recording | **IDENTICAL at all 115,570 loops** against s43's (game_time masked, `tn-v1/cmp.txt`) and against section 51's installed build with game_time (`fx/tn-f5`, `tn-v1/cmpgt.txt`) |
| the TN run from a real boot (52.4, loops 0-3,000 and 0-20,000) | identical to the harness's (`ld_go`) TN run: the boot is equivalent to the harness's start |
| real-time whole recording | 17,221 pictures, **0 wrong**; 861 displayed, 0 lit outside the window; every locked field **pal 29/712 exit 158/8**; slot lengths as installed (6 1,171, 7 1,273, 8 1,235, the long slot as before); **312,988 fields, as section 51's; the ring digest at every picture byte for byte its** (`fx/full-f5/ring.dig`) |
| pslot (1,040), pstep, pmake, kbtest, kftest, ebtest, lwtest, tcheck, pcal | all 0 wrong |
| strict gate | PASS |
| edge test 305-307 | 0 border-lit, 0 display-mismatched fields; DESIGN counts as section 51's (`fx/gate-f5/et2-*`: W 113,974 / 120,495 / 51,110, H 21,592 / 31,763 / 20,561) |
| sim (four ways), simx (three), sqcheck, memcheck | 0 wrong |
| pftb (9 x 20,000 fields) | 0 ring errors, 0 wrong pictures, every field 158/8 |
| bed (seven 5,000-field runs, image set `ui-v1`) | throughput and the DESIGN oracle's counts the same as section 51's (`fx-f5`) in all seven (0.783, 0.740, 0.407, 1.355, 0.707, 0.677, 0.758 requests a field) |
| worldtb (on the filing-system elkx, `elkemu-fs`) | 3,981 pictures 0 wrong, 19,700 of 19,700 fields standard, exit 0 |
| oracle images | as `min/grind/oracle.md5` (`ORACLE=1 min/build.sh`: `min/uilow.6502`, `uilow2.6502` given to streams for the name) |
| firstloop, uiflow (both machines), proof | 52.4, 52.5 |

### 52.7 Installed

`ui/install.sh v1` (took `build/min/stage/INSTALL.lock`; refused unless the installed images were ui's base, `ui/rebase.md5`: section 51's;
before-copies in `ui/install-before/`).  Sources: `min/loader.6502`, `min/layout.6502`, `min/mkgame.py`, `min/build.sh`, `min/exile.6502`;
new `min/ui.6502`, `min/uilow.6502`, `min/uilow2.6502`, `min/uiaux.6502`, `min/super.6502`, `min/boot.6502`, `min/ui/` (the original's bar and title).
`build/min/e` from `tree-v1` (GAME.rom unchanged; LOWIMG, LOADER.bin, the disc, new BOOT.bin, SUPER.bin, AUXUI.bin, AUXD.bin).  elkx:
`elkemu/elkx.cpp` and `build/min/elkx.cpp` patched by `elkemu/mkfs.py` (new) and rebuilt (no change without `ELKDISC`).  Staged, not
installed: `ui/tools/elkrun.mjs` (the whole-recording tool with `BOOTDISC`, `LOADPOS`, `TNRNG`, `KEYOFF`, `SAVEAT`, `CONTINUE`), the TN
emulator with a filing system (`ui/elkx/elkx-tnfs`), the tests, `tools/render.py` (screens from memory), `tools/eshot.py`.  Screenshots:
`ui/shots/` (each screen, and the BBC Micro's title and options beside the Electron's).

## 53. Clipping with one owner each: the logic against Exile's own view, whole-image records cut by the engine (2026-12-06)

The user's decision ("Do 2 and 3", `docs/engine-api.md` 5): the engine alone clips for drawing, each record holding the object's whole
image in world terms; Exile computes only what the game's logic reads (the on-screen flag, `this_sprite_width`, `plotter_x`, the
skip flags, the teleport shrink), against its own view, as the BBC original does; the published view (`SP_GEN`/`SP_V*`, `sf_pub`) and
the per-slot view bookkeeping go.  Work area `build/min/stage/clip/` (`tree-i` section 50's installed sources, `tree-k` sections 51-52's, the base installed on; `tree-w3` the working
sources; `clip.patch` the difference; `bld.sh`, `fit.sh`, `tn.sh`, `full.sh`, `gate.sh`, `bedb.sh`, `bedbase.sh`, `p8k.sh`, `install.sh`).
Nothing committed.

### 53.1 The first question: is the published view the game's own in the timing-neutral run?

**No, and it is not meant to be.**  `SP_V*` is the ring's guaranteed-held region at the previous tail: the clip's 56 columns (55
while a column step is in hand) from the *displayed* window, and the 18 cell rows (144 lines) every class holds, from the half row
at or above the window's top (16 rows in the field a step changes the half row).  Exile's own view E is 56 columns × 128 lines from
`screen_start_square_*`.  So V is 16 lines taller than E, its top is snapped to a half row, and it follows the window, which lags
the target within a loop in the timing-neutral run too (one stall a loop at `gfx_sync`, and the window seeks a column or two lines
a field).  The installed build's timing-neutral trace differs from the BBC oracle's from **loop 118** (an on-screen flag, &08D1)
and in 113,550 of the 115,570 loops (`clip/tn-i0`, against the pan-1 oracle; the trace since deleted).

**With the logic against E the view's differences all go**, and what is left between the Electron's game and the BBC oracle is older
and has nothing to do with clipping:
1. **The pan** (section 16: `maximum_scroll_x_offset` 1 under `MIN`, 2 in the oracle).  An oracle built with 1
   parts from the true oracle at loop 8,521.
2. **The plotter's zero-page by-products, read back by the game** (since section 12, when the port stopped making them):
   - `this_sprite_width` as the background strip's plots leave it (`plot_background_strip_from_cache`, which the port no longer
     runs), read by `recalc_called_from_bob_up_and_down` for an NPC turned before its own plot: first at **loop 2,338** (traced: an
     extra `plot_sprite` store of width &70, sprite &60, in the oracle's player turn; the RNG `timer_1` then takes another A);
   - `velocity_signs_OR_pixel_colour` (&99), a pixel colour of the original's line loop, whose bit 7 `calculate_object_centre_deltas`
     takes as the carry into its x subtraction: first at **loop 6,537** (`support_delta_x_low` one less);
   - the rest of the by-products (&00 &01 &02 &10 &11 &20 &22 &69 &6C &9D &A0 &A1) by the same mechanism, wherever read.
   An oracle with those neutralised (`clip/tree-op3`: pan 1; the strip plots nothing, as the port's; `plot_sprite`'s by-products
   saved and restored round it in `plot_object`), trace `clip/otrace-p1b.bin`, is the original's logic less exactly the port's two
   known departures.

**The clip build's timing-neutral trace is identical to that oracle at all 115,570 loops** (zero page and the state block,
`min/h/tracecmp.mjs`, the exemptions of section 14: &0F &10 &A4 &A5 &93 &94 &B0-&B3 &71 &72, &31 in bit 7; `clip/tn-c5`, `tn-c7`, `tn-c12`).
So 3 keeps the comparison with the original, in a stronger form than the build had since section 12: the game is the original's
in everything sprites touch.  And because nothing the logic reads now depends on the window, **the real-time game is the
timing-neutral game**: the whole recording in real time (`clip/full-c12`) leaves a trace identical, at all 115,570 loops, to the timing-neutral run's and
so to the oracle's.

To match the unmodified oracle as well, the port would have to reproduce the by-products: the background strip's last square plot
(its `this_sprite_width`, a palette decode and the across clip, about 150 bytes of game code and some hundred cycles a strip) and the
line loop's pixel colours and counts in zero page (a palette decode a plotted image, about 60 cycles a plot).  Not done: for the
user (53.9).

### 53.2 The design as built

**The logic** (`sp/po.6502`, `sp/plot.6502`; `min/exile.6502`).
- `sp_po` → `plot_sprite`.  The views are the original's (`e_view`): the new image's is E from the game's zero page (7 × 4
  squares); the old image's, per axis, E ∩ (E − the scroll's velocity), the original's sums after `L169F` instruction for
  instruction (`scroll_square_*_velocity_*`).  They are worked out again only when `E_GEN` (main memory &2F7A) moves: the game
  counts it in `elk_soff_done` at a refocus that scrolls and at the first after one that did, and at every start (`min_start`:
  a restored position's start too, since the loader puts back low's `E_GEN` with low).
- Exile's per-axis clip makes only what the logic reads (`plot_sprite_continued`, `L0DD3`, `L0DF0`): on or off, and what the view's
  edges leave of the size.  No screen place, no `this_sprite_a/b` adjustment, no partflip.
- The original's strips (across and down) are logic only: skip flags &0A, the strip's width across, `plotter_x` &FF; nothing drawn.
  (The port's earlier `P_SY` test, an addition for the window's rows, is gone: the down strip is the original's again.)
- The game's off-screen reject (`p_rj_a0`) reads E from zero page; the skip of unchanged objects is keyed on `E_GEN`.  `P_RJ`, the
  per-slot old views (`s_v*`, 96 bytes), `gfx_view`, `gfx_keep`, `gv_fresh`, `gv_ax`/`gv_no` and `sf_pub` (with `v_h`) are gone.

**The record and its life** (`sp/plot.6502`).  `dp_new` makes the whole image: first byte column (x, x low)/32, first line (y, y low)/8,
all rows, all byte columns, the image's first row (0, or rows−1 up-down) and first stored column; a teleporting object's is its shrunk
rectangle (saved by the resize, `d_t*`).  The drawing decides for itself, at every plot:
- Exile's op: the slot's record becomes the whole image if the new image is on E, else none (`on_draw`, `on_nn`: queued only if the
  slot has an image drawn or queued);
- Exile does nothing because both images are off E: an image the slot still has is taken off (`psf_rts` → `on_draw`);
- Exile does nothing because the object is unchanged (or makes a strip): nothing, unless a jump emptied the records (`on_chk`).
A record is not empty exactly while its object's last plot had the new image on E.  The game's reject and its `&F0` path skip only
objects whose record is already empty, so a record cannot go stale: leaving E or becoming invisible takes it off at that plot.  The
L job no longer drops records.

**The engine's cut** (`sp/dx.6502`, `sp/sp.6502`).
- Across (`xi_p`, back in the bank from `SPLOW2`): wholly in; cut at the right; cut at the left, where a hot image's stored column
  is moved on and the fast path still applies (`xi_sl`).
- Down: the fast path when every row is one every class holds now and after the prepared step; otherwise **runs of one class's
  columns** (`xe_rn`: a square's columns share a band, so at most three spans an image, not one a column), or column by column in
  the L job (`xe_cut`, as before).  An image beginning above the bands' origin (less than 256 lines) is cut there (`xi_in`), so its
  lower part is drawn and erased.
- **A latent fault found and fixed**: the L job's scan tested a second strip (the tail's own vertical step) against the first strip's
  lines `xl_w1` even when there was no first strip, so with a stale `xl_w1` equal to the strip's lines it skipped every record
  (`xq_3`).  Harmless with Exile-clipped records (their rows were all in the band every class holds, which the strips never touch);
  with whole images it left the entered strip undrawn, and the later erase put the image into fresh map: ghosts in the bed's
  vertical scrolling (7,805 stale-byte frames per 100,000 in `vert`, 0 after).

### 53.3 Measured

**Whole recording, timing-neutral** (`free_cycles` a loop; `clip/tn-*`).  The installed build plays another game (its logic followed
the window), so its figure is not like for like; `e2` is: the installed drawing (Exile-clipped records, the views' sums, Exile's
full set-up) with the logic against E, the views cached by `E_GEN` (`clip/tree-e2`), playing exactly this build's game.

| [M] | installed (section 51's, `fx/tn-f5`) | `e2` (on section 50's sources): installed drawing, the logic against E | clip on section 50's sources (`tn-c7`) | **clip (`tn-c12`)** |
|---|---|---|---|---|
| trace | parts from the oracle at loop 118 | identical to the oracle variant | identical to the oracle variant | **identical to the oracle variant at all 115,570 loops** |
| `free_cycles` a loop | 27,829.9 (3,216,301,155) | 26,221.6 (3,030,426,289) | 26,184.8 (3,026,172,177) | **26,186.9 (3,026,419,883)** |

So on the same game the division costs nothing: `c7` is 36.8 cycles a loop under `e2`.  Against the installed build the whole recording
is 5.9% cheaper, most of it because the game is another (the original's), which this cannot separate.

**8,000 loops in real time** (`clip/p8k.sh`; s48's profile tool with the AUX bank; the real-time game is the timing-neutral one for
`e2` and clip, another for the installed build):

| [M] | installed (section 51's) | `e2` (section 50's) | clip (`c7`, section 50's) | **clip (`c9`)** |
|---|---|---|---|---|
| fields | 24,981 | 24,483 | 24,176 | **24,447** |
| foreground + tail a loop | 34,909 (30,126 + 4,783) | 34,558 (29,796 + 4,762) | 34,288 (29,489 + 4,798) | **34,307 (29,496 + 4,811)** |
| `sprite` context (`TH_SPDRAW`), a loop | 1,760 + 434 | 1,483 (1.84) + 431 | 1,255 + 430 | **1,255 (1.84 calls) + 430** |
| tail line loops (`irq>exec>xspan`) | 304 | 303 | 396 | **392** (whole images draw more bytes: the parts outside E the window shows) |
| game logic | 24,930 | 24,883 | 24,811 | **24,815** |

By label on the same game (`e2` → clip, `s45/pcattr.py`): Exile's clip arithmetic less its screen places and the strip's b sums
about −220, `sf_pub` −138 (interrupt time), the per-image prologue and the edge cut about −40; `dp_new`'s whole image about +20,
`on_draw`/`on_chk`/`on_nn` about +55, `e_view` once a view change about +50 (it was 575 of view bookkeeping in the installed build).

### 53.4 The bed (50,000 fields a main seed; `world/bed/baseline.sh`'s seeds and options; installed image set `clip-i0`, this `clip-c7`)

| run (per 100,000 frames) | installed `clip-j0`: wrong / S / SL / ST / BG, lit; completed a field | **clip `clip-c9`** |
|---|---|---|
| main | 25,795 / 16,676 / 2,466 / 8,033 / 0, 0; 0.689 | **18,506 / 8,330 / 2,506 / 8,256 / 4, 4; 0.717** |
| osc | 38,401 / 24,060 / 7,080 / 10,432 / 0, 0; 0.729 | **24,290 / 7,961 / 7,204 / 10,134 / 0, 0; 0.756** |
| hfast | 47,357 / 19,122 / 6,085 / 26,544 / 0, 0; 0.455 | **35,188 / 6,189 / 5,924 / 24,560 / 0, 0; 0.455** |
| vert | 34,967 / 22,913 / 1,123 / 11,587 / 0, 0; 0.669 | **38,650 / 25,376 / 1,123 / 12,690 / 4, 4; 0.696** |
| part | 18,860 / 11,050 / 2,734 / 6,314 / 0, 0; 0.680 | **16,854 / 7,208 / 3,062 / 7,030 / 0, 0; 0.695** |
| follow | 21,726 / 8,662 / 606 / 12,728 / 0, 0; 0.731 | **20,169 / 7,022 / 640 / 12,653 / 0, 0; 0.747** |
| load16 | 29,006 / 9,641 / 3,197 / 17,612 / 0, 0; 1.257 | **25,188 / 4,124 / 3,939 / 18,002 / 0, 0; 1.384** |
| load8 | 23,157 / 7,339 / 3,473 / 13,693 / 0, 0; 1.194 | **17,589 / 2,553 / 2,938 / 12,598 / 0, 0; 1.211** |
| still | 9,343 / 16 / 8 / 9,327 / 0, 0; 0.718 | **10,005 / 0 / 8 / 9,997 / 0, 0; 0.725** |

(The bed's images: section 51's installed build, `clip-j0`, against clip on it, `clip-c9`: its sprite bank and game bank are the
installed `c12`'s; `c12` differs only in low's and the loader's section-52 code and one store in `min_start`.)
- **S falls by half in the main mix** (16,676 → 8,330 a hundred thousand frames) and by two-thirds where objects straddle the side
  edges (osc, hfast, load16, load8); `still` 0.  The edge lag of the old design is gone: a drawn record is the whole image, and every
  cell a step brings in is drawn from it by the L job.  **Throughput is up or equal in every run** (main 0.689 → 0.717 completed a
  field; load16 1.257 → 1.384; hfast 0.455 both).
- **What S still is** (the bed's oracle split by the game's view, `clip/bedx`, 3,000 fields of main s101 and 25,000 of vert, on
  section 50's base): `Son`, an object on the camera's view whose next plot has not yet come (the camera moved, the window followed,
  the object's turn is later in the loop: traced at fields 265-268 of main s101, where the window showed column 1,177 three fields
  before slot 12's plot), and `Soff`, an object off the new view where the window, lagging, still shows it.  No `Sx` (a stale byte,
  no object due).  Main s101 3,000 fields: S frames 717 → 568 (`Son` bytes 8,760 → 5,878, `Soff` 247 → 110).
- **vert is the exception**: S 22,913 → 25,376.  Its camera runs far ahead of the window up and down (up to 80 lines), so more
  objects are off the game's view where the window still shows them (25,000 fields: `Soff` frames 540 → 1,304; `Son` frames
  5,562 → 5,368, bytes 181,246 → 218,763).  That is the original's semantics: the game does not draw what is off its view.  (Before
  the L job's fault was fixed, vert also had stale bytes, `Sx`, 7,805 frames a hundred thousand; 0 after.)
- **The stale-image hole** (irq-sprites-design 27.2): a record is emptied at the plot that leaves its object off the game's view or
  invisible, and drawn again at the next plot that brings it back (or at the first after a jump, `on_chk`); no record outlives its
  object's last plot.  No stale byte in any run.
- **BG and lit, for the user**: single frames in which the whole displayed window is wrong (the bed's `disp_bad`: the picture not
  the ring's, light in the margins) with the window still: clip 7 in the main mix's 197,500 frames (s101 fields 16,580, 17,116,
  21,618, 48,548; s102 26,732; s104 16,478, 40,998) and 1 in vert (13,138); the installed build 0 here (section 50's 1 in main and 1
  in load16).  N1 0 everywhere.  The playfield's rare event of plan section 44.4 is of this kind; the larger tails of whole images
  (more display ends nesting in the tail's drawing) may be what makes it commoner.  Not traced: the whole recording's displayed
  checks (815) found none.

### 53.5 The gate

- **Timing-neutral**: identical to the oracle variant (`clip/otrace-p1b.bin`) at all 115,570 loops (`clip/tn-c12/cmp-oracle.txt`),
  and to `tn-c5`/`tn-c7` (the same logic); 26,186.9 (3,026,419,883) a loop.
- **Whole recording in real time** (`clip/full-c12`): 16,316 pictures checked, 0 wrong (0 wrong bytes), 0 gap bytes; displayed 815 checked, 0 wrong; every locked field `pal 29/712 exit 158/8`; slot lengths the
  installed set by kind (long slot 6815-6823, 1,171, 1,273 four ways, 1,235, 316/444); 0 stores into low's or the cold area's code;
  its trace identical to the timing-neutral one.
- **Every-loop record check** (`RECPIC`, 4,000 loops of c5, the drawing as c7's but the two faults below): 3,445 pictures of the
  window's interior against the slots' drawn records, all images, 0 wrong; `RECCHK` (hot records) 3,607 loops, 0 wrong.
- **Calibration**: `pcal` every unit way 506, slots 6/7/8 and the long slot of their lengths; `pslot_t` 1,040 slots, 0 not of their
  length; `pstep_t` 2,000, 0 wrong; `pmake_t` 0 wrong; `tcheck` 927 instructions 0 wrong; `kbtest` PASS; `kftest` 0 differences;
  `ebtest` 20,000, 0 wrong (now against the game's view and velocities); `lwtest` 842, 0 wrong.
- **Strict gate PASS**; oracle images as `min/grind/oracle.md5` (after `e_vl` moved to main memory as `E_VL`: in the game bank the
  oracle's banked build refused it, "cold write ... data across banks").
- **Playfield** (unchanged image): `sim.py` four ways, `sqcheck` 65,536 squares 0 wrong, `memcheck` stack and the known writes only,
  `pftb` nine runs 0 ring errors, 0 wrong pictures, every field locked `pal 29/712 exit 158/8`; `simx` 20,000 fields 0 wrong against a
  BG8=0 build (`clip/tree-z1`).  `world/worldtb.mjs` 20,000 fields: 19,700 standard, exit 0.
- **Edge test** (regenerated driver, which now counts `E_GEN`; seeds 305-307, 6,000 fields each): 0 display mismatches, 0 late
  fields, 0 margin or gap bytes (G, g 0), border lit 0.  Its DESIGN oracle and classifier still do not apply to tail drawing.

### 53.6 Bytes and coverage

- Sprite bank: the views' code and the slots' views out (about 590 bytes), the edge cut and the drawing's decision in (about 360);
  **hot set 3,982 → 4,214 bytes, coverage 92.7% → 93.3%** (`sp/mksp.py` `HOTBYTES`; `fit.sh`).
- Main memory: `SPLOW` 416 → 301 bytes (153 free at its end, was 38); `SPLOW2` 92 → 33 (74 free, was 15: `xi_pm` is in the bank
  again); &2F30-&2F3F (`P_RJ`) and &2F7C-&2F7F free; `E_GEN` &2F7A, `E_VL` &2F7B.
- Game bank: 72 → 71 bytes free.  Cold area unchanged.

### 53.7 Installed

`clip/install.sh c12` (taken under `build/min/stage/INSTALL.lock`; it refuses if the installed images are not sections 51 and 52's
(`clip/base.md5`) or if a source it replaces changed; before-copies in `clip/install-before/`, `sp/SP-before-clip.bin`).  Rebased twice
while gating: onto section 51's sources (`tree-j`), then section 52's (`tree-k`): the sprite and game banks of `c9` and `c12` are those
the bed ran on.  The installed sources, copied over a clean tree and built afresh with the installed elkgame, give the images byte for
byte (`clip/inst-rebuild.txt`); after the install 3,000 loops in real time: 457 pictures, 0 wrong (the staged picture check,
`clip/tools/elkrun.mjs`; the port's `min/h/elkrun.mjs` reports a few wrong pictures under objects on the build before this one too: its
check has not followed sections 50-51).

| image | md5 |
|---|---|
| `sp/SP.bin`, `build/sp/SP.bin`, `build/min/e/SP.bin` | 8a829e4dbe7ce4a7f1d63522509d0e55 |
| `build/min/e/GAME.rom` | 1a7dc6779a220f19002abcfb8bc72f00 |
| `build/min/e/LOWIMG` | 46f039f2bce700238e92417b748025e5 |
| `build/min/e/LOADER.bin` | 5233d86f617e5083bfc99f8b113288dd |
| `build/sp/SPLOW.bin`, `SPLOW2.bin` | 26fdc8bf836fffc906147a2597a9d2a2, ef8c4e29ac96163eeae64dffd9d40f9b |
| `pf/PF.bin`, `build/min/e/PF.bin`, `AUX.bin` | unchanged (e9c0ddf1..., c7da76dc..., 43ff1d1e...) |

Sources: `pf/ipc.6502` (`E_GEN`, `E_VL`; `SP_GEN`/`SP_V*` and `P_RJ` gone), `min/exile.6502`, `min/gfx.6502`, `sp/po.6502`,
`sp/plot.6502`, `sp/dx.6502`, `sp/sp.6502`, `sp/mkvars.py`, `sp/mksp.py`, `sp/build.sh`, `sp/ebtest.py`, `min/edgetest/driver.6502`,
`min/edgetest/mkdrv.py`, `world/bed/driver.6502`, `world/bed/mkbed.py`.  elkgame untouched.

### 53.8 Files and tools

- `clip/tools/oracle.mjs` (OR=a build's `build/min`), `clip/tools/oww.mjs` (an oracle's stores into one address in one loop, by
  beebjit's `xww`), `clip/tools/firstdiff.py` (each byte's first differing loop between two traces); oracles `tree-op` (pan 1; deleted)
  and `tree-op3` (and the strip and the plot's by-products neutralised: the reference), trace `otrace-p1b.bin`
  (the pan-1 trace and an intermediate with only the strip's width neutralised were deleted).
- `clip/tools/elkrun.mjs` (sw's, with `RECCHK` (every loop: the window's interior against the map and every drawn hot record) and
  `RECPIC` (every loop: the picture check against the slots' drawn records instead of the game's flags)); `clip/bedx/` (the bed's
  Python with S split by the game's view: `Son` the object due there is on E, `Soff` off it, `Sx` no object due: a stale byte;
  `BED_SXDUMP`, `BED_SONDUMP`, `BED_PSLOG`, `BED_WATCH`, `BED_WF` debugging dumps).
- Builds: `tree-e1` (step 1's prototype: the installed drawing, the logic against E), `tree-e2` (the same with the views cached:
  the like-for-like reference for the drawing's cost), `tree-c1`..`c12` (`c12` installed: `c7` with the game's one byte of `elk_soff_done` in main memory, `E_VL`, for the oracle build's streams (`c8`), rebased on sections 51 and 52's installed sources (`tree-k`, `tree-w3`), and `min_start` counting `E_GEN` (`c12`: the save-and-restore proof's find)).
- The bed's driver and the edge test's driver count `E_GEN` when their camera moves (`world/bed/driver.6502`,
  `min/edgetest/driver.6502`; `mkbed.py`, `mkdrv.py` define it); `sp/ebtest.py` sets the game's view and velocities.

### 53.9 For the user

1. **The timing-neutral reference has changed.**  The game's logic is the original's again (against its own view), so the
   installed build's timing-neutral trace is no longer the earlier builds' (they part at loop 118).  Later changes are to be compared
   with `build/min/stage/clip/tn-c12/tn.trace` (and so with the oracle variant `clip/otrace-p1b.bin`).  The other agents' `tn.sh`
   scripts compare with `s43/tn-i/tn.trace`: that comparison now fails by design.
2. **Matching the unmodified BBC oracle** would need the plotter's zero-page by-products made again: the background strip's last
   square plot (for `this_sprite_width`: its palette decode and across clip, about 150 bytes of game code and 150-400 cycles a loop
   by count) and the line loop's colours and counts (&00-&02, &10, &11, &20, &22, &69, &6C, &99: a palette decode an image drawn, about
   60-80 cycles an op).  Estimated +250 to +450 cycles a loop and 250 bytes; not built.  Today's reference neutralises them in the
   oracle instead (`clip/tree-op3`).
3. **What S still holds** in the bed: an object the window shows before the game has plotted it under its new view (the camera has
   moved, the window has followed, the object's turn comes later in the loop: `Son`, traced at fields 265-268 of main s101), and the
   few frames an object off the new view is still where the window shows it (`Soff`).  Both follow from the logic's view being the
   game's (the original's semantics); the edge lag of the old design (the part of a drawn object outside Exile's clip) is gone.
4. **Objects outside Exile's view are not drawn**, even where the window, lagging its target, still shows them, as on the BBC.
5. The edge test's DESIGN oracle and hole classifier still do not apply to tail drawing (as since section 43).
6. **Save and restore** (section 52's proof, `ui/tests/proof.sh` on this build: `clip/pq3000`, `clip/pq20000`): the restored game is
   identical to save-and-continue at every loop (3,000 after the save at 3,000; 1,000 after 20,000), and **the on-screen-flag
   difference at loop 1 is gone**: the game no longer reads the window.  Against the run never saved it is identical for 47 loops after
   the save at 3,000 and parts at loop 48, and after the save at 20,000 it parts at loop 1, both in the view's line and its velocity
   (&C9, &CD-&CE, &D1): the scroll decision.  The state the restore lacks there is the game bank's pan, `scroll_offset_y`
   (`ui/tests/statediff.py`, `clip/pqdump`: saved non-zero, the fresh image's 0), which the original's save leaves out (52.4's list,
   with `screen_offset_*`, `water_level_low`, `player_east_of_76`, `door_data_pointer_store`, `autofire_timeout` ...).  Putting the pan
   (2 bytes) and those few in the position would be the next step; the caches (`mm_*`, `p_es_*`, the memos) need not be.
   (The proof also found a fault of this work, fixed before the gate: the sprite bank's views were cached by `E_GEN`, which the
   loader resets with low, so a restored game's first plots could use views of before the save; `min_start` now counts `E_GEN`.)

## 54. The Supervisor's text in the original's own font (2026-12-06)

The user asked why the menu's font was wrong, and wanted it right.  Section 52 drew the Supervisor's text with the Electron OS's
characters, each drawn twice for a shadow (20 columns, VDU 5).  The original uses its own font.  Work area
`build/min/stage/ui/font/`: `bbc/` (beebjit RAM dumps of the original at each step, `mk.mjs`, `mk2.mjs`), `tools/` (`sfont.py`
decodes the font and re-runs the original's text layout, `mkfont.py`, `mkshots.py`), `tests/fontcmp.py`, `gate/`, `install.sh`;
sources `ui/tree-f0`, build `ui/tree-f1`; screenshots `ui/shots2/`.  Nothing committed.

### 54.1 How the original draws its text

- **Everything goes through OSWRCH.**  The Supervisor points WRCHV at `oswrch_handler` (&2F0C), which passes each character to
  `plot_character` (&3001).  In the options and prompt screens no OS character is drawn.  The catalogue is the exception: it
  switches to a custom two-colour MODE 6 (`initialise_mode_six_screen`), and the OS draws `*CAT`'s text.
- **The glyphs are sprites in the game's sprite sheet.**  Character c (&20-&7E) is sprite &7D + (c - &20), which is
  `SPRITE_CHARACTER_20`.  The Supervisor plots it with its copy of the game's sprite plotter: an object is placed in slot 0 and
  drawn by `update_objects`.  The sheet is at &45E0, 32 bytes a row in four colours; its tables are at &5400 (width and horizontal
  flip), &54EE (height and vertical flip), &55DC and &56CA (position in the sheet).  Some glyphs are stored mirrored (for
  example A, F, B and C) and are flipped back by the plotter.
- **Size.**  Each glyph is 1-7 pixels wide and 8 rows high.  The one exception is "-", which is 5 rows high.  The text uses rows
  0-6 at most, and lower-case letters (sprites &BE-&D7) are drawn one pixel lower.
- **Colours and the shadow.**  Text pixels are sprite colour 3 and shadow pixels are colour 1; colour 2 is never used.  The
  shadow is exactly the text one pixel lower, wherever there is no text: this was checked on all 95 glyphs.
- **The palette byte.**  The code `&11 n` sets the palette: colour 3 = n's high nibble, and colours 1 and 2 come from the table
  at &1DA0, indexed by n's low nibble.  The palettes used are:

  | text | palette | colours |
  |---|---|---|
  | options | &31 | yellow, red shadow |
  | "Default" | &17 | red, green shadow |
  | "Unsaved" | &6A | cyan, blue shadow |
  | `File: "name"` | &21 | green, red shadow |
  | prompts and "Drive?" | &21 | green, red shadow |
  | the typed name and drive | &77 | white, green shadow |
  | errors | &71 | white, red shadow |
  | the cursor "_" | &6A | cyan, blue shadow |

- **Spacing and position.**  The frame is the BBC's custom MODE 2 window, 128 x 160 pixels at &5800.
  - Each character advances by its width plus one pixel; a space is 1 pixel wide, so it advances 2.
  - CR goes to x 0.  LF moves 10 lines down; at line 160 the screen is wiped and the text starts again at the top.
  - DELETE redraws the last character with the same plot (EOR), which takes it off; the last 32 characters and their palettes
    are kept for this.
- **The options screen.**  The text starts at line 30, with lines 10 apart.  Each option is 10 spaces, then "F" and the
  number, then its words at x 38.  An empty line follows, then the position line.
- **The prompts.**  The original's strings are `&11 &21 LF "Save Filename? " CR LF LF "?"` and
  `&11 &21 CR LF "Drive?" &11 &77`.
- **Input.**  The name is read by OSWORD 0: up to 14 characters, " " to &7F.  Each echo goes through the handler with the cursor
  on: DELETE (which takes the cursor off), the character, then the cursor again.  RETURN takes the cursor off, then sends CR and
  LF.  The drive is 0-3, or RETURN for the last one used.
- **Errors.**  An error's message is written as LF CR, the message, LF CR, in palette &71.

### 54.2 What was built

- **The font: `min/ui/font.bin`, 774 bytes**, made by `font/tools/mkfont.py` from the beebjit RAM dump.  It holds:
  - 96 offsets;
  - 96 bytes of width, first text row and offset high bits;
  - 582 text rows, 1 bit a pixel.  The shadow is not stored: the plotter works it out.

  `min/ui/font-c1.bin` (16 bytes) is the original's colour-1 table.
- **Where it lives.**  The font is part of `SUPER`'s file, inside `sv_buf`.  `super_start` copies it to **&0400-&0705**, the
  language's workspace, before anything else runs; after that, `sv_buf` is free for saving and loading.  The line of kept
  characters is at &0740-&077F.  GO's LOW load then writes over the whole area, and the game takes it back.  The game bank and
  the game's memory gain no bytes.
- **The plotter: `min/super.6502` `sv_put`** (with `sv_meta`, `sv_draw`, `sv_row`, `sv_px`, `sv_cursor`, `sv_echo`, `sv_puts`,
  `sv_cls`, about 600 bytes of code; zero page &50-&6B).  It follows `plot_character`'s rules in the original's 128 x 160 frame,
  placed at (16, 56) in MODE 2, where section 52 put the title bar.
- **The screens now follow the original's code**:
  - the options;
  - the prompts, on a wiped screen without the bar;
  - the name: 14 characters, spaces dropped from the kept name as in `set_current_filename`; an empty name goes on to the filing
    system, as in the original;
  - "Drive?", with the original's sequence of DELETE, CR and LF;
  - error messages;
  - the catalogue: "Drive?" on a wiped screen, then MODE 6 with the OS's characters, as in the original.  Errors in MODE 6 also
    use the OS's characters;
  - `File: "name"` (it was `File :"`);
  - the "Not in the Electron's Supervisor" notice, in the font, green with a red shadow.
- **`min/layout.6502`.**  The gap from `uilow`'s end to `LOW2_ORG` is now filled with zeros, as the cold gap already was.  The
  longer Supervisor is assembled over those addresses, and without the fill its bytes ended up in LOWIMG's free bytes.  With the
  fill, LOWIMG is byte for byte as installed.
- **`SUPER`** is &1D00-&2EFA: 4,603 bytes, 18 sectors, with 261 bytes free below MODE 2's screen.

**A finding for anyone who makes `SUPER` larger.**  A 19-sector `SUPER` (4,613 bytes) made the title's 8-second wait end after
5.4 seconds in elkx: OSBYTE &81 timed out after 272 fields instead of 400.  Neither the copy nor the font's place caused it:
copying zeros did the same, and the same code made 30 bytes shorter did not.  The cause was not found, so `SUPER` is kept at 18
sectors or fewer.

### 54.3 Pixel comparison with the original

`font/tests/fontcmp.py` runs the product disc in real time in elkx and goes through the Supervisor screen by screen.  At each step
it compares the frame with the BBC Micro original's screen at the same step, taken from beebjit RAM dumps (`font/bbc/*.bin`, the
original's disc).  It also checks that nothing is lit outside the frame.

| screen | differing pixels (of 20,480) | lit in the original |
|---|---|---|
| options, "Default" | 0 | 3,226 |
| options, "Unsaved" (after SHIFT+f9) | 0 | 3,230 |
| F5 "Save Filename?" | 0 | 339 |
| the name typed (POSX, DELETE, 1) | 0 | 455 |
| "Drive?" | 0 | 593 |
| saved, `File: "POS1"` | 0 | 3,276 |
| F4, a missing file: "Not found" | 0 | 809 |
| back to the options after the error | 0 | 3,276 |
| loaded, `File: "POS1"` | 0 | 3,276 |
| F3 "Drive?" | 0 | 144 |
| F7 "Default" | 0 | 3,226 |

- **The colours match exactly.**  The logical colours are equal too (0 differences without masking), so the screen bytes in the
  frame are the original's.
- **The screen mode.**  The BBC shows only its 128 x 160 window.  The Electron's MODE 2 stores a pixel the same way but shows all
  160 x 256 pixels, so the frame sits at (16, 56) with black around it.
- **The catalogue** uses the OS's characters on both machines.  The BBC's custom MODE 6 has 8-line rows and the Electron's has
  10-line rows, and the two DFSs print different headers.
- **F1, F2 and F6** have no ported screen.

Side-by-side pictures, ours beside the original, are in `ui/shots2/` (true colours, drawn from screen memory, 2x nearest):

| file | screen |
|---|---|
| `01-options-default.png` | options, "Default" |
| `02-options-unsaved.png` | options, "Unsaved" |
| `03-save-prompt.png` | F5 "Save Filename?" |
| `04-save-name.png` | the name typed |
| `05-save-drive.png` | "Drive?" |
| `06-saved.png` | saved |
| `07-load-error.png` | the load error |
| `08-loaded.png` | loaded |
| `09-catalogue-drive.png` | F3 "Drive?" |
| `10-catalogue.png` | the catalogue |
| `11-default.png` | F7 "Default" |
| `12-not-ported.png` | the notice, beside the BBC's F1 Status |

### 54.4 Gate

| check | result |
|---|---|
| game images | **byte for byte the installed ones** (GAME.rom, LOWIMG, LOW.bin, LOADER.bin, AUX.bin, GAME.bin, BOOT.bin, AUXD.bin, AUXUI.bin, SND, SND1, THUNKS, ZP, PF, SP, SPLOW, SPLOW2; `font/inst.md5`).  The timing-neutral trace is therefore that of `clip/tn-c12`, and the whole recording is unchanged |
| a real boot to loops 3,000 and 20,000 (proof's first run) against `clip/tn-c12/tn.trace` | **identical** at all 3,001 and 20,001 loops (tracecmp) |
| save/restore proof, saves at 3,000 and 20,000 (`font/gate/pr*`) | the file's position equals the game's state (posmatch); posfile passes; save then F0 against a fresh boot, F4, F0: **identical** for 3,000 and 1,000 loops |
| firstloop (the boot to the game) | **EQUAL** |
| uiflow (the title flow), ElkSD layout and Plus 3 + Plus 1 (`ELKFS=4 ELKRAM=0123`) | **PASS** on both |
| fontcmp | **PASS** (54.3) |

### 54.5 Installed

`ui/font/install.sh` took `build/min/stage/INSTALL.lock`.  It refused unless the port's sources and images matched `font/base.md5`
and the game images matched `font/inst.md5`.  Before-copies are in `ui/font/install-before/`.
- **Sources**: `min/super.6502` and `min/layout.6502`; new `min/ui/font.bin` and `min/ui/font-c1.bin` (noted in
  `min/ui/README`).
- **Images**: `build/min/e` from `tree-f1`.  `SUPER.bin` and `exile-min.ssd` change; the game images do not.
- **Docs**: engine-api 2.12 and its md5 paragraph.

## 55. The pan in the save; the shudder as a real column step; the clock's cost (2026-12-06)

The user's instructions: (1) put the pan in the save, so that a restored game is the game never saved; (2) "can shudder be a genuine
hscroll, not a screen move?"; (3) what the stub's new cycles are, and what a save without the clock would lose on a BBC Micro.  Work
area `build/min/stage/pan/` (`tree-m` the working sources on section 53's install, `tree-m2` the same rebased on section 54's (the Supervisor's font), `tree-c0`
section 53's installed build rebuilt byte for byte, `tree-p1` the first candidate (gated), `tree-p3` the build installed (`p1` with the
sixth byte and the rebase: its GAME, PF, SP and LOWIMG are `p1`'s byte for byte); `bld.sh`, `tn.sh`, `proof.sh`, `pk.sh`, `full.sh`, `fxt.sh`/`fxt2.sh`, `gate.sh`, `install.sh`;
`tools/elkrun.mjs` (ui's, with `POKES`, the pan's shudder protocol and checks), `tools/posfile.py`, `tools/posmatch.py`,
`tools/panshot.py`, `tools/titletime.py`; `shots/`).  Nothing committed.

### 55.1 What a restore was missing

The proof of section 52 (`pan/proof.sh`, timing-neutral, a real boot of the disc, SHIFT+f9's effect at loop L, F5, then a fresh boot,
F4, F0) on the installed build, with an experiment hook (`POKES`: chosen bytes put back from the save's dump at the restored game's
first `main_loop`, `pan/pk.sh`):

| restored with | against the run never saved (save at 3,000, 300 loops) |
|---|---|
| nothing more (the installed build) | the logic parts at loop 48 (section 53.9); `game_time` drifting |
| the pan (`scroll_offset_x`, `scroll_offset_y`) | identical but for &0F &10 &A4 &A5 and `game_time` |
| the pan and the memo caches (`mm_*`, `p_es_*`, the square memo &2A80-&2EFF: 1.4K) | identical but for `game_time` |

and to the end of the recording, the pan alone put back: **identical at all 112,569 loops after a save at 3,000 and all 95,569 after a
save at 20,000**, but for those two (`pan/k4`, `pan/k5`).  The first candidate (`p1`: the pan and three more) was identical to the end
after saves at 3,000, 20,000 and 60,000, but **after the save at 100,000 it parted 10,580 loops later** (the recording's loop 110,581:
the RNG and the objects).  Put back one by one from the save's dump: **`retrieve_object_marker`** (`pk.sh`, `k100-m5`; with it,
identical to the end).  It is SHIFT's pocket retrieval pending: `retrieve_object` clears its bit 7, `actually_retrieve_object` sets it
again only once `create_child_object` has made the object, so a retrieval that found no room stays pending, for as long as it takes;
the fresh image has &FF (none pending).  It is the sixth byte carried.

- **&0F &10 &A4 &A5** are the last map lookup's address and scratch (`map_address`, the square memo's): the game writes them before it
  reads them, and which lookup was the last before `process_keys` depends on what the memo caches held (a hit skips the lookup).  With
  the caches put back they are identical too.  The caches are 1.4K: they do not fit in the file's &100, and they change no state the game
  reads.
- **`game_time`**: the timing-neutral emulator counts a field whenever the interrupt's time runs past the next display end (section
  51.7).  After F0 the engines start afresh (the playfield and sprite banks' jump, empty records, the hot images, no particles, the sound
  driver's channels), so their interrupt time differs from the never-saved run's for a long time, and the count wanders (after the
  save at 3,000: -4 to +261 fields over the rest of the recording, +140 at its end).  Save-and-continue (F0 straight after the save, the
  same restart, no file) is identical to the restore, `game_time` included: the clock counts what the restart makes, not what the file
  lacks.  In real time it counts the machine's fields, as the original's does.  No save can carry the engines' state.

### 55.2 The file, version 2

The original's first &400 bytes are unchanged (a BBC Micro's Supervisor still loads the file, `tools/posfile.py`).  This port's &100
had 7 bytes free (&4EF, &4F9-&4FE); **&4F9-&4FE** now hold, in this order, `scroll_offset_x`, `scroll_offset_y` (the pan),
`autofire_timeout`, `player_east_of_76`, `door_data_pointer_store`, and `retrieve_object_marker` EOR &FF; the signature's version byte
is 2.  &4EF is the only free byte left.

- **Why these.**  The proofs need the pan and the marker.  `autofire_timeout`, `player_east_of_76` and `door_data_pointer_store` are
  the rest of the game bank's state the original's save leaves out (52.4's list) that the game reads before it writes in a loop
  (`autofire_timeout` is decremented at the top of the player's turn and fires at 0; `player_east_of_76` is read by other objects'
  handlers before the player's turn sets it; `door_data_pointer_store` is compared before it is set and stops a door being toggled
  twice): the recording has no save where they matter, but a save with fire held, or beside a door, would part without them.  The rest
  of 52.4's list (`screen_offset_*`, `water_level_low`, `nearest_object`, `L161C`, `player_can_move`, `can_we_scroll_screen`, the
  self-modified operands) is not carried: left as the fresh image has it, it changed nothing in four whole-recording runs (written
  before it is read), and the caches change only the four scratch bytes.
- **Where, and SUPER's size.**  SUPER is held at 18 sectors (section 54: at 19 the title's wait ended early, cause unknown), and had 5
  bytes to spare.  So the Supervisor gains no code: the six bytes sit in the position at `AUX_P` + &4F9 (`PX_OFF`), the same place in
  its zero-page page as in the file.  F5 already copies that page whole into the file; F4's kind-1 copy now takes the whole page back
  (its `CPY #&E0` gone: SUPER 2 bytes shorter, 4,601).  `AUX_F9`'s copier (game bank paged) stores them at `CP_BUF` + &4F9 and
  `aux_f9b` moves them into the position (AUX: copier +38, `aux_f9b` +11 bytes); `ld_run` (`min/loader.6502`, +45 bytes) stores them in the game bank after
  the block, **for kind 1 only** (a BBC Micro's file leaves the fresh game bank's values, as before).  The marker is kept EOR &FF, so
  that zeros are the fresh image's values everywhere: a version 1 file (nothing wrote `AUX_P` + &4F9 before) and the default position
  (`AUX_D` + &4F9, zeros on the disc) restore exactly as before.  The title's wait is 400 fields (8.00 s) with this SUPER, as with the
  installed one (`tools/titletime.py`, a breakpoint before and after its OSBYTE &81).
- Main memory and the game bank's own code: unchanged.

### 55.3 The proof

`pan/proof.sh p1 L 0` (to the end of the recording), on the installed build, the TN sequence "1 30":

| save at loop | the file (`tools/posfile.py`, `tools/posmatch.py`) | restore against save-and-continue | restore against the run never saved |
|---|---|---|---|
| 3,000 | the original's checks, the port's signature; block, zero page and the six bytes equal to the game's at the save | **identical at all 112,569 loops, `game_time` included** | **identical at all 112,569 loops** but for &0F &10 &A4 &A5 and `game_time` (55.1) |
| 20,000 | as above | **identical at all 95,569 loops, `game_time` included** | **identical at all 95,569 loops**, the same exceptions |
| 60,000 | as above | **identical at all 55,569 loops, `game_time` included** | **identical at all 55,569 loops**, the same exceptions |
| 100,000 | as above | **identical at all 15,569 loops, `game_time` included** | **identical at all 15,569 loops**, the same exceptions (`p1`, without the marker, parted at 10,580) |

Every run goes to the end of the recording (`pan/q3-*`; the first candidate's in `pan/q1-*`).  So **the restored game is the game
never saved, to the end of the recording, in everything the game reads**.  What still differs is the four scratch bytes the memo
caches decide (1.4K of caches: not in the &100) and the clock's count of fields in the timing-neutral emulator (the engines' restart:
no file can carry it).

### 55.4 The engine's horizontal scroll

- **The ring**: 320 rows of 72 eight-byte cells (576 bytes, nine of the ULA's 64-byte screen-start steps), &3000-&7FFF.  Each row holds
  the window's 56 cells and 16 **gap cells**, kept zero.  Map column x of row y is at &3000 + (576 y + 8 x) mod &5000, so a step across
  moves nothing in memory: the window slides one cell along the tape, the cell entering at one edge was a gap cell, the one leaving
  becomes one (the strip stores the entering byte and a zero on every window line, ahead of the beam; `colop` the rows above and below).
- **The screen start** can move only in 64-byte (8-character) steps: `setup_frame` takes `pa0` (the ring address of the window's first
  cell) less 8 (16 - t) and the ULA drops the low six bits.
- **The lead-in**: each window line starts in a 40-column mode (mode value 7) and switches to MODE 2 after t = (16 - wx) AND 7
  characters, so the line's address falls t characters behind and screen character 16 shows map column wx.  t is the engine's finest
  step: **one character, two MODE 2 pixels, half a microsecond**.  On the real ULA the switch is at u = t + 1 µs (u = 0 when t = 0); a
  MODE 5 "blip" at S - 3 µs when u < 2 keeps the line's fetch below 640 bytes.
- **The margins** show the ring too: the left margin the 16 - t cells before the window (the row before's last gap cells), t of them
  double width in the lead-in, the right margin the 8 after it.  They are black only because those cells are zero.

So the picture's frame is the window's own content: the 56 lit cells of each row, wherever the ring is read from.  Any change of the
screen start or the lead-in moves the whole read-out, frame and margins with the content: section 51's shudder (wx one less, t one
more) moved the window two pixels right, frame and water box included; moving `pa0` by 8 with the same lead-in is dropped by the ULA's
64-byte step, or (at a step boundary) moves the read-out the same way.  **A shift of the content inside a fixed frame needs the ring's
content to change**: one column in, one out.  That is a column step.

### 55.5 The shudder as a column step

- **The design**: the playfield bank's tail works out the moves wanted toward the target (`pt_re`); its column subtraction now takes
  one more while the game's R2 (`QK_R2`) is &5A: `LDA QK_R2 : EOR #&5A : CMP #1` (C = 0 exactly for &5A) for `SEC`.  So the window's
  column target is the game's less one, the window steps a column left (the content moves one character right inside the window's
  fixed frame, the map's next column coming in at the left edge, the last column leaving at the right) and steps back when R2 is &5B.
  The game's store (`min/exile.6502`, MIN) also sets `lw_nq` (`STY lw_nq`, Y = 2) so that the stub runs the tail in the next field even
  when the target has not changed (as `gs_jump` does).
- **Gone**: section 51's `pf_qk` (48 bytes) and its tables `pq_e`, `pq_d0`, `pq_d1`, `pw_dx` (26 bytes), the column step's `pw_dx,X`
  (`cj_xl,X` again), and the stub's main-memory `lw_fx` (15 bytes).  The flash's pickup is `pf_fl` in the playfield bank (11 bytes at
  &BCCC), called by the stub itself (`JSR PF_FL` where `JSR lw_fx` was).  `ENG_WX` is `pf_x` always again.
- **What comes in at the edge**: the map's column, background and the parts of objects whose images reach into it (the records are
  whole images, cut by the engine at the window: section 53).  An object wholly in that column and off the game's view is not drawn,
  as on the BBC (which shows nothing there).  **The original's look**: R2 = &5A moves the BBC's whole picture a character right inside
  its black surround, so its left edge shows black and its rightmost column stays.  Here the frame stays and the content moves:
  the left column shows the map, the rightmost column is hidden.  The user's choice; the BBC's own look was section 51's.
- **Timing**: the shift shows in the first or second field after the game's write (by whether the write comes before or after that
  field's tail), and goes the same way; section 51's showed in the second.  As before the picture stays shifted while R2 stays &5A:
  after an earthquake the game may leave it at &5A (one chance in two), and the window then stays a column left of the game's view
  until the next earthquake, as the BBC's picture stays a character right.
- **No gap**: a column step works at every `pf_x`; section 51's gap at `pf_x` = 1 mod 8 is gone.
- **Slots**: the step is the long slot's ordinary column step (fixed length); slots 6/7/8 unchanged.

**Cost**:

| | section 51 | section 54 |
|---|---|---|
| the stub, every field (measured, elkx `lspan`, 2 MHz cycles) | `JSR lw_fx` 12 + `lw_fx` 94 (`pf_qk` and its call 54, the flash 40) = **106** | `JSR PF_FL` 12 + `pf_fl` 29 = **41** |
| the tail | | +8 cycles in `pt_re` (one 1 MHz read), in the fields it runs |
| a shudder's change | none (the lead-in) | one column step each way: the long slot's (fixed time), the sprite bank's L job for the entering column, the strip |
| bytes | | playfield bank -57 (`pf_qk` and tables 74 out, `pf_fl` 11 in, `pt_re` +6); main memory -15 (`lw_fx`); game bank +3 |

**The forced tests** (section 51's three runs, 6,000 loops each, on the installed build `p3`: `pan/fxt2.sh`, `pan/fxt-p3{A,B,C}`; the
staged tool's shudder checks: `fxcheck` takes the lead-in as always the window's own (else wrong), the frame never moving, and the
shudder as the window one column left of the game's target with R2 &5A; the protocol writes `QK_R2` = &5A with `lw_nq`, seven fields
(&5B again before the fifth) and wants the shift to show from the second or third field and go one or two fields after &5B; the
picture check against the map runs with the target less one while R2 is &5A, and only with the sprite bank's view equal to the
playfield's (the earthquake's steps out and back can leave the window where it was at three `process_keys` running while a step is in
hand); the water's check also takes the level the playfield used for the field, `pw_sl`/`pw_sh`, the game having moved it mid-field):

| run | pictures against the map | displayed fields under their own state | protocol sequences | locked fields |
|---|---|---|---|---|
| A: flash with the water (`WATERAT="200 300 64" FXFLASH="210 7"`) | 1,096, **0 wrong** | 3,675, **0 wrong** (479 flashing) | 798, **0 wrong** | 21,725, all 158/8 |
| B: the game's earthquake and flash (`FXQUAKE="300 250" FXFLASH="2000 37"`) | 286, **0 wrong** | 691, **0 wrong** (306 shuddering, 114 flashing) | 110, **0 wrong** | 25,314, all 158/8 |
| C: all three (`WATERAT`, `FXQUAKE="300 250"`, `FXFLASH="1000 23"`) | 395, **0 wrong** | 1,370, **0 wrong** (558 shuddering, 160 flashing) | 219, **0 wrong** | 22,574, all 158/8 |

Two faults of the checks themselves were found on the way and corrected (both reproduced, both checker-only): the picture check ran
twice in B with a step in hand (the sprite bank's view a column behind the playfield's; 6,236 bytes "wrong" in the entering column), and
one displayed field in C (loop 5,693) was judged against the water level before and after it while the game moved the level through
the field (the surface shown at line 1, between the samples' lines 8 and 0).

Screenshots (`pan/shots/`, `tools/panshot.py`: the elkx dumps' h 0-639, lines 22-165, red and blue put right, x2 across, x4 down; the
BBC original from section 51's `bbc-quake.bin`, drawn as its 6845 shows it):
- `shudder-port-vs-bbc.png`: the Electron's field before and its shudder field (the water in the window: its blue box stays put, the
  content moves a character right), the BBC original at R2 &5B and &5A (its whole picture moves);
- `shudder-old-vs-new.png`: section 51's shudder (the whole window, the water's box with it, two pixels right) beside this one.

### 55.6 The clock's cost, and what a BBC Micro would lose without it

Measured on the installed build (elkx `lspan`, 2,000 loops in real time, 6,500 fields; 2 MHz cycles):

| piece | cycles a field |
|---|---|
| the clock (`BIT game_paused : BPL : INC game_time : BNE`; `snd_tick` pages the game bank already) | **28** (62 in the 1 field in 256 that carries into `increment_game_time_X`) |
| `JSR lw_fx` | 12 |
| `pf_qk` with its `JSR` and `RTS` (the shudder) | 54 |
| the flash's pickup in `lw_fx` (`FL_W` to `pw_fx`, `FL_W` = 0, RTS) | 40 |
| **total** | **134** (section 51 estimated about 110) |

So the clock is 28 of 134 (21%); the shudder 54 (40%), the flash 40 + the shared `JSR` 12.  After this section the stub's new cycles
are 28 + 41 = 69.

**The original's Supervisor** (`ui/ref/sup.txt`) reads both counters:
- **F1 Status** (`status_screen`, &34F2): `plot_game_time` shows `game_time` / 50 as days, hours, minutes, seconds; `plot_score`
  shows the total score (below); `plot_competition_code` prints a code mixed from `game_time` / 50, the score, the keys collected, two
  doors' states, the Triax lab's waterline, the crew rescued and the engine's state.
- **F6 Score Breakdown** (&33EF; `calculate_score` &26ED): Kills +, Kills -, Bonuses +, **Time -** (one point a second:
  `game_time` / 50), **Deaths -** (100 a death: `player_deaths`), Total (never below 0).
- Without the clock `game_time` would stay at its value in the position (0 from the start): F1 would show 0 days 00:00:00, F6's Time
  would be 0 and the score too high by a point a second played, and the competition code wrong.  `player_deaths` is counted by the
  game's logic (`increment_game_time_X` with X = 4 when the player dies), not by the clock: it would be right either way.  The
  Electron's own Supervisor shows neither screen (52.3).

### 55.7 The gate

On `p3`, the build installed (its GAME, PF, SP and LOWIMG byte for byte `p1`'s, so the gate's bank-level tools ran on `p1`); logs
`pan/tn-p3`, `pan/full-p3`, `pan/fxt-p3{A,B,C}`, `pan/gate-p1.out`, `pan/gate-p1/`, `pan/ui-p3/`, `pan/q3-*`, `w1/bed/runs/pan-*`, `pan/wtb/`:

| check | result |
|---|---|
| timing-neutral whole recording against section 53's reference (`clip/tn-c12/tn.trace`) | **IDENTICAL at all 115,570 loops** (`tn-p3/cmp.txt`) |
| against the oracle variant (`clip/otrace-p1b.bin`, section 53's exemptions) | **IDENTICAL at all 115,570 loops** |
| `game_time` (GTOUT) against the installed build's (`tn-c0/gt.bin`) | **identical at all 115,570 loops** (the files byte for byte; `tn-p3/cmpgt.txt` against `tn-p1`, the same) |
| `free_cycles` | 3,026,419,883 → 3,026,893,421 (+4.1 a loop: the stub's 65 cycles a field fewer) |
| real-time whole recording | 16,325 pictures, **0 wrong** (0 gap bytes); 816 displayed, 0 lit outside the window; 323,376 locked fields, **all pal 29/712 exit 158/8**; slots 1,171 / 1,273 / 1,235, 316 / 444, the long slot 6,815-6,823 (espan) as installed; 0 stores into low's or the cold area's code; 324,962 fields (section 53's 326,672: -0.5%, the same game) |
| forced flash, water, earthquake | 55.5's table: **0 wrong** everywhere, every locked field 158/8 |
| calibration: pcal, pslot (1,040 slots), pstep, pmake, kbtest, kftest, ebtest, lwtest, tcheck | all 0 wrong / of their length |
| strict gate | **PASS** |
| edge test 305-307 | 0 border-lit, 0 display-mismatched fields, G and g 0 |
| sim (four ways), simx (three, against the BG8=0 build), sqcheck | 0 wrong |
| memcheck | only the known accesses; the tail's read of `QK_R2` (&2F12) is new and now on its list (`pf/memcheck.py`) |
| pftb (9 × 20,000 fields) | 0 ring errors, 0 wrong pictures, every field 158/8 |
| bed (`pan-c0` against `pan-p2`, 10,000-field main seeds; p2's images are p3's but for LOADER) | no late field, no BG or lit frame in either; throughput up in eight of nine runs (main 0.722 → 0.725, load16 1.480 → 1.492, load8 1.275 → 1.305), follow 0.697 → 0.695; wrong frames within 1% |
| `world/worldtb.mjs` 20,000 fields | 3,981 pictures 0 wrong, 19,700 of 19,700 fields standard, exit 0 |
| oracle images | as `min/grind/oracle.md5` |
| the disc: uiflow (both machines), firstloop | PASS (12 checks each, as the installed disc), firstloop equal |
| the title's wait | 400 fields (8.00 s), as the installed disc's (`tools/titletime.py`) |
| the save proof | 55.3 |

### 55.8 Installed

`pan/install.sh p3` (under `build/min/stage/INSTALL.lock`; it refuses unless the installed images are section 54's, `pan/base54.md5`,
and the sources it replaces are those `pan` was based on; before-copies in `pan/install-before/`, `pf/PF-before-pan.bin`; the installed
sources rebuilt afresh give the images byte for byte, `pan/inst-rebuild.txt`).  elkgame is not changed.

| image | md5 |
|---|---|
| `sp/SP.bin` | 8a829e4dbe7ce4a7f1d63522509d0e55 |
| `build/sp/SP.bin` | 8a829e4dbe7ce4a7f1d63522509d0e55 |
| `build/min/e/SP.bin` | 8a829e4dbe7ce4a7f1d63522509d0e55 |
| `pf/PF.bin` | 7352b9fdbb73c7409d76ae2cfca97f17 |
| `build/pf/PF.bin` | 7352b9fdbb73c7409d76ae2cfca97f17 |
| `build/min/e/PF.bin` | ff2b5eaf20ecc90eb71598ea1ff7708a |
| `build/min/e/GAME.rom` | ee85ae8b532a2e1994b9ee7b089bb03d |
| `build/min/e/LOWIMG` | 56e858ba47aa9e9a7c99b399abf62e4d |
| `build/min/e/LOADER.bin` | cb6216009a7851187c7fddc3ff203de9 |
| `build/min/e/AUX.bin` | 43ff1d1e4896a2d34a06883147e4248e |
| `build/min/e/SUPER.bin` | 736a8f068a485bd68b4936e13c9bc4b8 |
| `build/min/e/AUXUI.bin` | 11d50043c3ba68b86460c6d17e2d978c |
| `build/min/e/exile-min.ssd` | 21bc3f65c8134ee6fbaf151b3b6e8cd2 |
| `build/sp/SPLOW.bin` | 26fdc8bf836fffc906147a2597a9d2a2 |
| `build/sp/SPLOW2.bin` | ef8c4e29ac96163eeae64dffd9d40f9b |

Sources: `pf/pf.6502` (`pt_re`; `pf_fl`; `pf_qk` and its tables gone; the column step's `cj_xl,X`), `pf/memcheck.py`, `min/low2.6502`
(`JSR PF_FL`), `min/lowfx.6502` (empty), `min/mkbanks.py` (`PF_FL`), `min/exile.6502` (the shudder's `STY lw_nq`), `min/layout.6502`,
`min/uilow.6502` (comments), `min/ui.6502` (`PX_OFF`, `PX_N`), `min/uiaux.6502`, `min/super.6502`, `min/loader.6502`.  Staged, not
installed: `pan/tools/elkrun.mjs` (the whole-recording tool with `POKES`, the shudder's protocol and checks, the water's used level),
`pan/tools/posfile.py`, `pan/tools/posmatch.py` (version 2's six bytes), `pan/tools/panshot.py`, `pan/tools/titletime.py`, `pan/proof.sh`,
`pan/pk.sh`.

## 56. The Supervisor's F1 Status, F2 See position and F6 Score Breakdown: the original's own code, in an overlay (2026-12-06)

The user's instruction: port the three Supervisor screens that still said "Not in the Electron's Supervisor", pixel-exact where
the machine allows, with the sprite plotter and map generator they need, without game-bank bytes or memory the game keeps; check
them against the BBC Micro original for several positions.  Work area `build/min/stage/sv/` (`tools/sup.py` the original as data,
`tools/conv.py` the converter, `sv.6502` the overlay's glue, `gen/` the converted code, `tree-s0` the build, `tools/bbc.py` the
original on beebjit, `tests/svcmp.py` the pixel comparison, `tests/uiflow.py` uiflow with the new screens, `proof.sh`, `pos/` the
position files, `bbc/` the BBC's RAM dumps, `g1/` the gate's logs, `shots/`, `install.sh`).  Nothing committed.

### 56.1 What the three screens are (the original's code, `ui/ref/sup.txt`)

- **F1 Status** (`status_screen`, &34F2).  The title bar, then:
  - `plot_game_time`: `game_time` / 50 as seconds, split by 60, 60, 24 and 100 into "days hrs min secs" (the headings are sprite
    characters &80-&83, red), the digits `000.00.00.00` white with a magenta shadow;
  - `plot_score`: "Score :" and the total (below), centred;
  - `plot_competition_code`: "Comp. :" and eight digits: a 32-bit number seeded with `game_time` / 50, mixed (`permute_number`, a
    chain of ADCs) with the score total's four bytes, keys &03 and &04 collected, the west stone door's state (tertiary data +&83),
    Triax's lab waterline flag (`waterline_x_ranges_desired_y` + 1, bit 7), the crew rescued (`object_count_in_top_spaceship`) and the
    ship's engine state (tertiary data +&28), then printed as four two-digit numbers, each the remainder of a division by 97;
  - "Fuel" and the jetpack's energy bar, then a bar for each weapon (pistol, icer, blaster, plasma gun, protection suit), each
    weapon collected drawn as its object's sprite in its palette, centred on its bar; the bars are sprite characters &84-&89 (left,
    right, 1, 2, 4 and 8 units: energy / 4 units of 31, in the weapon's colour, the rest black);
  - "Pockets" (a bar of five slots) and each pocket's object as its sprite, centred in its slot; "Keys" and each key collected (sprite
    &4D in the key's palette), 16 pixels apart.
- **F6 Score Breakdown** (&33EF): "Score Breakdown:", then Kills +, Kills -, Bonuses +, Time -, Deaths - and Total, the words
  right-aligned at x 60.875 and the values at x 108.5 (sixteenths of a pixel: the plotter rounds), 12 lines apart.  The values are
  `score_elements`, made by `calculate_score` (&26ED):
  - **Kills + / Kills - / Bonuses +**: for each of 46 object types (`objects_to_check_for_scoring_types`) the number fewer than in
    the default position (counted in primary, secondary and tertiary objects, nests and pipes included; the default counts are the
    original's own, made at its start) times its score (`objects_to_check_for_scoring_scores`) times 25: types &02-&03 (allies)
    under Kills -, types from &4A (the items) under Bonuses +, the rest under Kills +; and 5,000 under Kills + for each clawed robot
    destroyed; under Bonuses +, 9,000 for the west stone door destroyed, 20,000 for each crew member in the top spaceship, 20,000 for
    the destinator returned (the engine's invisible switch), 20,000 for the bottom of the world flooded;
  - **Time -**: `game_time` / 50 (a point a second); **Deaths -**: 100 x `player_deaths`;
  - **Total** = Kills + − Kills − + Bonuses + − Time − − Deaths −, 0 if negative (the score F1 shows).

  The original works the score out only when the position changes (load, default, its start: `calculate_score` at &2AF6, &31E7,
  &337B); F1 and F6 show the last result, which is always the current position's.  The overlay works it out as it starts.
- **F2 See position** (&3381): the world around the player, the game's own view (8 x 5 squares, 128 x 160 pixels: the whole frame):
  `plot_screen` plots each square's tile (the map generator with the Supervisor's differences, among them its missing RTS that
  removes some features, and its tertiary objects: doors, switches, transporters, bushes made primary), then
  `consider_promoting_secondary_objects_to_primary_objects` and `update_objects` plot the primary objects with the sprite plotter
  (the update routines that the Supervisor keeps: doors, transporter beams, switches).  T moves to the next remembered teleport
  (`use_next_teleport_position`); SPACE goes back.  In the default position Triax (object 1) is not shown (`good_position`).
- **Where they read the position.**  The original decrypts its copy of the position (&0400) into `temporary_copy_of_game_state`
  (&1A20-&1D9D: zero page &D9-&DF, then the game's &07FF-&0B75) each time.  Here the position is `AUX_P` (section 52.4: the block
  and zero page, plain, the original's format with the port's extra bytes): the overlay copies zero page &D9-&DF and the block from
  +9 into the same layout (`ov_state`), for a position of either kind (a BBC Micro's &400 file or this port's &500).

### 56.2 How it is built: the original's own code, relocated

`tools/conv.py` takes the original's code and data from its running bytes (beebjit RAM dump at the options screen,
`ui/font/bbc/ram_menu.bin`), laid out by level7.org.uk's disassembly (`ui/ref/sup.txt`, used for the lines and names only: the
instructions are decoded from the bytes, as the text has slips such as `&254F 85 0A` shown as `STA &0AC5`):
- **The slice**: &1500-&1A1F (object, scoring, update-routine, tile and tertiary tables), &1D9F-&2680 (its copy of the game: sprite
  plotter, tile plotter, map generator, `update_objects`, object creation, tile palettes), &26C8-&29BE (scoring), &2A25-&2A64,
  &2BA1-&2DF0 (time, score, competition code, division), &2FFF-&31E0 (`plot_character` and the text position), &32FA-&331E, the three
  screens &3381-&3779, the title bar &3868-&38AC, the update routines &3A51-&3B51 and &3F52-&3FAC, the map data &41E0-&45DF, the sprite
  sheet and its tables &45E0-&57B7: **12,548 of the original's 17,600 bytes**.
- **Every line is labelled `o_xxxx`** (its original address) and every absolute operand into the original's memory becomes a label
  expression (with the disassembly's "name - &FC" kind of operand taken by its name); the immediates that are addresses (strings, the
  update routines' base) become `LO()`/`HI()`; the update routines' tables are recomputed as offsets from their new base; the map
  data and the sprite sheet stay at &xxE0 (their low bytes are in the code).  Branches never cross between main memory and AUX
  (checked).
- **Blocks that are written** (self-modified code: the sprite plotter's row loop, the sloping-cavern opcode; variables) run in main
  memory; constant tables and the pure code in AUX; twelve more pure blocks in main memory to balance the two (`MAIN_EXTRA`).
- **The Electron's changes**, all in `conv.py` (PATCHES, REDIRECT) and `sv.6502`:
  - `calculate_screen_address` and `next_group`: the BBC's frame is &5800 + row x 512, MODE 2's frame at (16, 56) is
    &41C0 + row x 640 (the address high byte H = 2 x row + h gives SCR + 256 H + 128 x row + low);
  - `reset_screen_and_text`, `set_all_objects_as_unplotted_and_wipe_screen`: no CRTC; MODE 2 once, then the screen wiped (the
    variables as the original sets them);
  - `decrypt_temporary_copy_of_game_state`: `ov_state` above;
  - OSWRCH: straight to `plot_character` (the original's handler passes these characters through unchanged);
  - `get_keypress`, `options_screen`, `options_screen_after_keypress`, the error and ESCAPE returns: OSRDCH; RETURN or SPACE;
    back to the options by running SUPER again.
- **The text** is the original's `plot_character` with its sprite font, through its own sprite plotter, not section 54's `sv_put`:
  these screens place text at sixteenths of a pixel (the right-aligned columns) and draw sprite characters beyond the font (the time
  headings, the bars, the title bar's pieces), and the glyphs are spread through the 3.6K sheet that the screens need anyway, so the
  original's path costs nothing more and is exact by construction.  `sv_put` is not resident while the overlay runs (below).

### 56.3 Where it lives, and its size

The Supervisor's main memory is &1D00-&2FFF (MODE 2's screen above), all but 261 bytes of it SUPER; the AUX bank has 2,553 bytes free
for good.  The screens need 12.5K.  So they are an **overlay, loaded on demand from the disc**:

| file | where it runs | bytes | holds |
|---|---|---|---|
| `SV` (`*RUN` at &1D00, 19 sectors) | main memory &1D00-&2C17, tail &2F80-&2FBF | 4,800 (873 free below the tail) | the glue; every block written to; twelve pure blocks |
| `SVA` (38 sectors) | AUX &8A67-&AFFF (loaded through the screen at &3000, its colours black) | 9,625 (326 free) | the constant tables, map data, sprite sheet and tables, pure code; its checksum in its last two bytes |
| (none) | main memory &0400-&077D | 894 | the position's copy (`TS`), the original's layout |

- **No byte of the game's**: AUX &8C00-&A8FF is `AUX_OS`, the OS's memory kept only while the game runs (`ld_run` writes it at each
  F0, `AUX_F9` reads it at each SHIFT+f9), so it is free while the Supervisor runs; &8A67-&8BFF and &A900-&AFFF were free.
  &0400-&077D is the language's workspace (SUPER puts its font back there).  The game bank, the sprite and playfield banks, `AUX_P`,
  `AUX_D`, `AUX_CTL`, `AUX_F9` and its copier are not touched; zero page &70-&74 (the banks, the Supervisor's entry) is kept.
- **SVA is loaded only when needed**: SV sums AUX &8A67-&AFFD (a seeded Fletcher sum) against SVA's last two bytes; after a game has
  run (`AUX_OS` overwritten) or at the first use it loads SVA again.  So the first F1, F2 or F6 after a game loads SV, SVA and SUPER;
  the others SV and SUPER.
- **SUPER**: F1, F2, F6 now `*RUN SV` with the option in &75 (`sv_ov`, 13 bytes, in place of the notice); SV ends with `*RUN SUPER`
  from its tail (SUPER goes straight to its options: &74 is set).  SUPER is kept at **4,601 bytes, 18 sectors** (zeros where the
  notice was), so TITLE and the files before the new ones keep their places on the disc; SV and SVA are added at the disc's end.
- **The title's 8 seconds**: 400 fields (8.00 s), as installed (`pan/tools/titletime.py`).  The 19-sector cause of section 54 was not
  needed: no route through SUPER alone fits 12.5K.

### 56.4 Pixel comparison with the original

`tests/svcmp.py` runs the product disc in elkx in real time; for each position it loads the file with F4 (SUPER's, unchanged), then F1,
F2, F2's T and F6, and compares each 128 x 160 frame with the BBC Micro original's at the same step (`tools/bbc.py`: beebjit,
disc/Exile.ssd with the same files added, its Supervisor's F4, then the same keys; RAM dumps), and checks that nothing is lit outside
the frame.  The positions: the start (the default position); the recording's saves at loops 3,000, 20,000 and 100,000 (section 55's
proof files, `pan/q3-*`; the BBC Micro gets their first &400 bytes, the port the whole &500); and a BBC Micro's own save (the standard
version played on beebjit, SHIFT+f9: its &2C00-&2FFF, the bytes its Supervisor's F5 writes; the BBC Supervisor's F4 accepts it).

| position (game_time) | F1 | F2 | F2, T | F6 |
|---|---|---|---|---|
| start (0) | 0 of 20,480 differ (3,007 lit) | 0 (4,872) | 0 (3,234) | 0 (1,927) |
| loop 3,000 (200 s, 1 death) | 0 (3,004) | 0 (3,175) | 0 (3,177) | 0 (2,045) |
| loop 20,000 (1,191 s, 2 deaths) | 0 (2,995) | 0 (4,678) | 0 (3,188) | 0 (2,058) |
| loop 100,000 (5,889 s, 11 deaths) | 0 (2,932) | 0 (3,767) | 0 (3,174) | 0 (2,181) |
| the BBC Micro's save (34 s) | 0 (3,014) | 0 (4,820) | 0 (3,182) | 0 (1,951) |

All 20 screens are the original's pixel for pixel, in the physical colours and the logical ones, with nothing lit outside the frame.
**What the screen mode forces**: only the frame's place.  The BBC shows its custom 128 x 160 MODE 2 window alone; the Electron's MODE 2
shows 160 x 256, so the frame sits at (16, 56) with black around it, as SUPER's options screen has it.  MODE 2 stores a pixel alike on
both, and the default palette matches the original's.

Screenshots (`sv/shots/`, ours beside the BBC's, drawn from screen memory with true colours, 2x nearest): `01-start-f1.png` ..
`20-BBCPOS-f6.png`, four for each position (F1, F2, F2 T, F6).

### 56.5 Gate

| check | result |
|---|---|
| the game unchanged | **GAME.rom, LOWIMG, LOW.bin, LOADER.bin, AUX.bin, AUXD.bin, AUXUI.bin, BOOT.bin, GAME.bin, SND, SND1, THUNKS, ZP, PF.bin, SP.bin byte for byte the installed ones** (`tree-s0`); SUPER.bin and the disc change.  The timing-neutral trace is therefore `clip/tn-c12`'s, `game_time` included |
| boot to the game (`ui/tests/firstloop.py`) | **EQUAL** |
| save/restore proof (`sv/proof.sh`: pan's, on `tree-s0`, saves at 3,000 and 20,000) | the file equals the game's state (posmatch, posfile); **restore against save-and-continue identical, `game_time` included**; against the run never saved identical but for &0F &10 &A4 &A5 and `game_time`, as section 55 |
| uiflow (`sv/tests/uiflow.py`: ui's, with F2 straight after SHIFT+f9 and F1, F2, F6 before the final F0, each back to the options with &70-&74 kept), ElkSD layout and Plus 3 + Plus 1 (`ELKFS=4 ELKRAM=0123`) | **PASS** (20 checks) on both |
| the title's wait (`pan/tools/titletime.py`) | **400 fields** (8.00 s) |
| svcmp | **PASS** (56.4) |

### 56.6 Installed

`sv/install.sh` (under `build/min/stage/INSTALL.lock`; it refuses unless the installed images and the sources it replaces are sv's base,
`sv/base/base.md5`; before-copies in `sv/install-before/`; the installed sources rebuilt afresh give the images byte for byte, `sv/inst-rebuild.txt`).
Sources: `min/super.6502` (`sv_ov`), `min/build.sh` (SV's assembly and `min/sv/fin.py`), `min/mkgame.py` (SV and SVA at the disc's end); new
`min/sv.6502`, `min/sv/gen_main.6502`, `gen_aux.6502`, `gen_eq.6502` (made by `sv/tools/conv.py`), `min/sv/fin.py`, `min/sv/README`.  Staged, not
installed: `sv/tools/` (`conv.py`, `sup.py`, `bbc.py`, `dfs.py`, `shots.py`, `mkshots.py`), `sv/tests/svcmp.py`, `sv/tests/uiflow.py`, `sv/proof.sh`.

| image | md5 |
|---|---|
| `build/min/e/SUPER.bin` | 45c99f8b5f2ca8488bdee8c097d365df |
| `build/min/e/SV.bin` | 4b99e5f7ef400e1c310ea95b35560991 |
| `build/min/e/SVA.bin` | 1573568708600fee94b99860bb9f857f |
| `build/min/e/exile-min.ssd` | 68d16480786a784b9621aeda69e8b718 |
| `build/min/e/GAME.rom` | ee85ae8b532a2e1994b9ee7b089bb03d |
| `build/min/e/LOWIMG` | 56e858ba47aa9e9a7c99b399abf62e4d |
| `build/min/e/LOADER.bin` | cb6216009a7851187c7fddc3ff203de9 |
| `build/min/e/AUX.bin` | 43ff1d1e4896a2d34a06883147e4248e |
| `build/min/e/AUXD.bin` | df7b0db50cc2da8d335d8d30406bfc3b |
| `build/min/e/PF.bin` | ff2b5eaf20ecc90eb71598ea1ff7708a |
| `build/min/e/SP.bin` | 8a829e4dbe7ce4a7f1d63522509d0e55 |

## 57. The rare wrong whole-window frames traced: the bed's driver; the checker installed (2026-12-06)

The user's instructions: trace the rare single frames in which the whole displayed window is wrong (classed BG, with light in the
margins, the window still: section 53's 8 in its bed runs, section 50's 2, the vert frame of section 44.4 "the displayed window did
not match the ring"), fix the cause, and reconcile `min/h/elkrun.mjs`'s picture check with the staged ones and install it.  Work
area `build/min/stage/wf/` (`emu/` the instrumented bed emulator, `bed/` the bed's tools as installed, `tools/h/elkrun.mjs` the
checker as installed, `tools/driver.6502`, `tools/redrv.py`, `tools/rd.py`, `shots/`, `logs/`, `d1/`).  Nothing committed; no
product image changed.

### 57.1 Reproduced

The bed is deterministic: section 53's image set (`clip-c9`), main seed 101, gives its BG frames at fields 16,580 and 17,116 again
(`w1/bed/runs/wf-c9-s101`).  On the installed images (`pan-p2`, section 55's but for LOADER) at 50,000 fields a main seed (section
55 ran 10,000): BG and lit frames at s101 field 40,650, s103 23,674, follow 11,192, load8 3,156; and one late frame (N1, 43 bytes, 152
lit) at s104 40,335 (runs `wf0-*`).

### 57.2 What the window shows

`emu/elkx-wf` (the bed's emulator with `BEDDUMP`: at a frame whose picture is not the ring, the ULA's fetch address and mode for each
half-microsecond slot of that field and the one before, and every &FExx access; `tools/rd.py` reads them).  Field 16,580 (window
1047,4198, `pa0` &5838; it had just stepped up 2 lines from 4200, across a row, so `pa0` moved back 576 bytes from &5A78):

- the window's cell 0 on line 0 should be fetched from &583E; it was fetched from &5A3E, and every line likewise &200 on: the old
  screen start's high bits (&FE03, address bits 9-14) with the new low bits (&FE02, bits 6-8);
- the ULA accesses: the frame's set-up wrote **&FE02 at line 311 h 952 and &FE03 at line 0 h 8** of the next field.  On time they
  are at 311/632 and 311/712.  The ULA loads its address counter from the register at h 1016 of the field's last line (line 311
  after a 312-line field): &FE02 was in time, &FE03 16 units late.  So the frame was read 512 bytes on (one row down, 8 cells left),
  the margins showing lit window cells (`shots/bg-f16580-screen.png`, `shots/bg-f16580-want-vs-shown.png`).

Every write is 320 units late because **display end's interrupt was entered 448 units (28 us) after display end** (`BEDLATE`: the
entry's position and the instructions before it).  The instructions: the bed's driver at &2BF9 (`SEI`) to &2C0C (`CLI`): its
`--mm` settle of a plot that drew nothing (`dm_n`, section 47), in main memory at 1 MHz, started just after display end.

### 57.3 Proof of the cause

- **Every late entry past 240 units comes from that `SEI` window** (16,600 fields of `clip-c9` s101: 223 entries past 200 units; all
  116 past 240 released by its `CLI` at &2C0C, up to 464 units; every other foreground instruction 208-224 at most).
- **Every late screen-start write with a new value is a BG frame, and every BG frame is one** (`SSLATE` in `emu/elkx-wf`, 50,000
  fields of s101, s103, s104 on `pan-p2`): s101 eight late &FE03 writes, seven with the same value (no effect) and one changed at
  field 40,650; s103 seven and one changed (23,674); s104 none changed but a jump's.  The staged bed tools (57.6) class the follow
  and load8 frames the same way (`sslate` 1).
- **With the window gone the class goes to 0** (57.6's table).

The margin: the frame code is fixed length from the interrupt, so &FE03 lands at h ≈ entry + 584 of line 311; past about 440 units
after display end it misses the load after a 312-line field (a 313-line field has a line more).  It matters only when the high bits
change that field (a vertical step across a row, a column step across a 64-byte boundary); the same lateness with no change is
harmless, which is why these frames were so rare and moved with every change of timing (sections 44, 50, 53, 55).

**A real Electron does the same**: the ULA loads the screen start at the field's start and a later write takes effect a field later.
Clock Signal's model here is a transcription of hoglet's reverse-engineered ULA (`h_count == h_reset_addr && is_v_end()`), and the
engine's design already relies on it (`elkgame/src/display.s`: "its three writes fall on line 311 ... the new screen start applies
from the next field's line 0").  Not an emulator artefact, and **not the product's**: nothing in the game's play holds the interrupt
off.  The whole recording in real time (`wf/full-irq`, elkx `irqpos`) entered every one of its 323,376 locked fields within 64-255
units of display end: 185 units in hand.

### 57.4 The fix (the bed's driver)

`world/bed/driver.6502`'s settle has no `SEI`: it stores `bd_r` and reads `bd_q` again.  The executor's report (`bd_done = bd_r`,
`bd_q = 0`, `sp/dx.6502`) runs in the interrupt, so it is atomic to the driver: a slot still queued after the store reports this
request; one no longer queued was drawn, before or after the store, and is reported by the driver (the same value if after).  One
byte longer (588).  `tools/redrv.py` puts it into an image set without rebuilding the images (checked: the old source gives `pan-p2`'s
`DRIVER.bin` and `LOWIMG-bed` byte for byte); `wf-p2` is `pan-p2` with the new driver.

### 57.5 Also found: the stub's tail can run past display end (a product margin, not fixed here)

The late frame of s104 field 40,335 (N1) is the product's.  `BEDMS` (the stub's milestones) in its field: the frame returned at
158/1016, `snd_tick` to 161/104, `PF_TAIL` 161/448 to 246/96 (10,838 cycles: it made its own vertical step), `sp_field` to 255/408
(1,190 cycles), `snd_w2` to 256/56; `sp_exec`'s `CLI` let display end in 1,280 units late, the lock missed, the palette line late.
In the whole recording (`wf/full-tail`, elkx `lspan` from `lw_de+9` to `lw_dr`, 322,416 tails) that span is at most **11,770
cycles** (ending about line 251; 23 tails over 11,000); the bed's heaviest reached 12,340, once in about 200,000 fields of the main
mix, and none with the new driver's timing.  There is no raster counter to budget `PF_TAIL` and `sp_field` by, and the parts' maxima
(`snd_tick` 1,950, `PF_TAIL` about 10,850, `sp_field` about 1,280) add to more than the 12,100 cycles there are: the game leaves
about 470 cycles in hand at its worst.  Remedies, not built: `snd_tick` after `sp_exec` (with interrupts on), or `PF_TAIL` making its
own vertical step only when the tail started with time for it.  Documented in `docs/engine-api.md` 1.3.

### 57.6 The bed's classes before and after

The bed's tools now count a frame whose screen start was written after the ULA took it as **N1** (`bed_block.cpp`: `sslate` in the
PICTURE record; `bedoracle.py`: `sslate_frames`), not BG: its set-up was late, not anything on the screen.  `world/bed/baseline.sh`'s
runs, 50,000 fields a main seed, frames wrong / N1 / BG / lit / S; completed a field:

| run | installed images, old driver (`wf0-*`) | new driver (`wf2-*`) |
|---|---|---|
| main s101 | 9,533 / 0 / **1** / **1** / 4,352; 0.712 | 9,527 / 0 / **0** / **0** / 4,359; 0.715 |
| main s102 | 8,946 / 0 / 0 / 0 / 3,708; 0.718 | 8,965 / 0 / 0 / 0 / 3,730; 0.723 |
| main s103 | 9,109 / 0 / **1** / **1** / 4,272; 0.677 | 9,110 / 0 / **0** / **0** / 4,240; 0.679 |
| main s104 | 9,090 / **1** / 0 / **1** / 4,394; 0.775 | 9,100 / **0** / 0 / **0** / 4,430; 0.776 |
| osc | 6,026 / 0 / 0 / 0 / 1,966; 0.762 | 5,997 / 0 / 0 / 0 / 1,945; 0.762 |
| hfast | 8,806 / 0 / 0 / 0 / 1,545; 0.458 | 8,820 / 0 / 0 / 0 / 1,539; 0.459 |
| vert | 9,616 / 0 / 0 / 0 / 6,299; 0.699 | 9,674 / 0 / 0 / 0 / 6,364; 0.699 |
| part | 4,170 / 0 / 0 / 0 / 1,783; 0.699 | 4,040 / 0 / 0 / 0 / 1,670; 0.699 |
| follow | 4,794 / 0 / **1** / **1** / 1,576; 0.748 | 4,787 / 0 / **0** / **0** / 1,569; 0.748 |
| load16 | 2,396 / 0 / 0 / 0 / 407; 1.396 | 2,411 / 0 / 0 / 0 / 399; 1.386 |
| load8 | 1,766 / 0 / **1** / **1** / 278; 1.236 | 1,794 / 0 / **0** / **0** / 298; 1.257 |
| still | 2,503 / 0 / 0 / 0 / 0; 0.729 | 2,490 / 0 / 0 / 0 / 0; 0.730 |

(Section 55's 10,000-field runs saw none of these: the first is at field 3,156.)  **BG 4 → 0, lit 4 → 0, N1 1 → 0**; S, SL and ST
move by about 1% either way with the timing.  The old driver's runs with the new tools (`wf4-s103`, `wf4-follow`, `wf4-load8`): N1 1
each (`sslate` 1), BG 0.

### 57.7 The checker reconciled and installed

`min/h/elkrun.mjs` had not followed sections 44-55: its wait for the drawing to be idle knew only the old design's `rg_ck`, so with
today's sprite bank (`D_c`) it never waited and checked pictures with ops still queued (3,000 loops of the installed build: 464
pictures, 6 wrong, 147 bytes, 137 under objects: `wf/chk-old`); and it lacked the water check, `RINGDIG`, the fx and shudder checks,
`BOOTDISC`/`SAVEAT`/`LOADPOS`/`TNRNG`/`POKES`.  The staged tools were a chain (sw → fx → ui → pan) with a branch (clip's `RECCHK`,
`RECPIC`, `DUMPREC`).  **Installed: pan's (`pan/tools/elkrun.mjs`) with clip's three merged** (clean patch), the water model imported
from the installed `harness/water.mjs` (sw's `harness-w/water.mjs`, byte for byte the same), and `ELKEND` (a file of elkx commands
answered at the end, e.g. `irqpos 0`).  The same 3,000 loops: 461 pictures (9 put off a loop, the drawing busy), **0 wrong**
(`wf/chk-new`).  Every gate script of this section ran it (`wf/tn.sh`, `fxt2.sh`, `proof.sh`, `fullirq.sh`: `ELKRUN`, default
`min/h/elkrun.mjs`).  (`min/grind/gate.sh` looks for "all identical", which neither the old nor this tool prints: its step 4 has
not worked since the trace comparison changed; the strict gate, `min/strict/gate.sh`, uses its own copy.)

### 57.8 Gate (tools only: no product image changed; the product is section 56's: section 55's game images, sv's SUPER.bin and disc, `wf/product56.md5`)

(The game images are section 55's and unchanged by section 56; these runs used `pan/tree-p3`, whose disc has section 55's SUPER.bin: the tools do not touch the Supervisor.)  Run with the checker as installed (`wf/tools/h/elkrun.mjs`, byte for byte `min/h/elkrun.mjs` after the install), on `pan/tree-p3`
(the installed images):

| check | result |
|---|---|
| timing-neutral whole recording (`wf/tn-p3`) against `clip/tn-c12/tn.trace` | **IDENTICAL at all 115,570 loops**; against the oracle variant `clip/otrace-p1b.bin` identical; `game_time` (GTOUT) byte for byte `pan/tn-c0/gt.bin` (section 55's); `free_cycles` 3,026,893,421 (section 55's) |
| real-time whole recording (`wf/full-irq`) | 16,325 pictures, **0 wrong**, 0 gap bytes; 816 displayed, 0 lit outside; 323,376 locked fields, **all pal 29/712 exit 158/8**; 324,962 fields (section 55's); display end entered 64-255 units after it in every field |
| forced flash, water, earthquake (`wf/fxt-p3{A,B,C}`) | A 1,096 pictures / 3,675 displayed / 798 sequences, B 286 / 691 / 110, C 395 / 1,370 / 219: **0 wrong**, as section 55 |
| save/restore proof (`wf/proof-3000`, save at 3,000, 300 loops) | the file's checks and six bytes equal; restore against save-and-continue **identical, `game_time` included**; against the run never saved identical but for &0F &10 &A4 &A5 and `game_time` (55.1) |
| the bed, 50,000 fields a main seed, all nine runs | 57.6: BG 0, lit 0, N1 0 |
| calibration, strict gate, playfield checks, edge test, `world/worldtb.mjs` | not rerun: they do not use the changed tools and no image changed (section 55's results stand) |

### 57.9 Installed

`wf/install.sh` (under `build/min/stage/INSTALL.lock`; it refuses if a file it replaces is not the one wf read, `wf/base.md5`, or the
product images are not section 55's; before-copies in `wf/install-before/`): `world/bed/driver.6502`, `world/bed/bed_block.cpp`,
`bedlib.py`, `bedoracle.py`, `bedrun.py`, `README.md`, the bed's emulator rebuilt (`world/bed/mkelkx-bed.sh` →
`w1/bed/elkx-bed`), `min/h/elkrun.mjs`, `docs/engine-api.md` (1.3: how late display end may be taken), this section.  elkgame not
changed.  The installed bed image sets keep their old drivers (re-make them with `mkbed.py`, or `wf/tools/redrv.py SRC NEW`, to
drop the window).

After the install (rebased onto section 56, which changed only `SUPER.bin` and the disc): the installed bed tools on the old
driver's images (`pan-p2`, s103, 24,000 fields: `wf5-s103`) give N1 1 (`sslate` 1), BG 0, and on the new driver's (`wf-p2`:
`wf5n-s103`) N1 0, BG 0; `min/h/elkrun.mjs` on the installed images, 1,000 loops: 178 pictures, 0 wrong.  Installed md5s in
`wf/installed.md5` (`min/h/elkrun.mjs` f0943e08..., `world/bed/driver.6502` bbf39c4b..., `w1/bed/elkx-bed` 6ebd3777...).

## 58. The sound tick out of the interrupts-off span: its write in the frame's slot pads, the tick with interrupts on (2026-12-06)

The user's instruction: "Fix.  Try to move the sound tick into a fixed slot, but you are forbidden to evict anything else."  The
fault is section 57.5's: the stub's work with interrupts off (`snd_tick`, `PF_TAIL`, `sp_field`, up to `sp_exec`'s `CLI`) can run
past display end, about once in 200,000 bed fields; the next interrupt is then late and the palette line with it (N1).  Work area
`build/min/stage/st/` (`tree-m` the working sources, `tree-c0` the installed build rebuilt byte for byte, `tree-t1` the build gated
and installed; `bld.sh`, `gtree.sh`, `tn.sh`, `tnspan.sh`, `full.sh`, `fullx.sh`, `fxt2.sh`, `proof.sh`, `gate.sh`, `bedb.sh`, `bedx.sh`,
`install.sh`; `tools/` the WAV capture and comparisons, the bed summary; `emu/` the bed's emulator with section 57's timing hooks).
Nothing committed.

### 58.1 Why the whole tick does not fit in a slot

The tick reads and writes the original's sound tables in the game bank, so it runs with the game bank paged: from main memory, at
1 MHz (the game bank has 42 bytes free; a copy in another bank cannot see the tables).  It costs about 300 cycles idle, 392 on
average, 1,950 at most; a fixed-length form costs its worst, about 2,000.

What is truly spare in each fixed slot today (2 MHz cycles; the pads of `sp/costs.6502`, measured by `pcal`, and the playfield's
leftovers), by the kind of field:

| slot (length) | what it holds | spare, window still | spare, window moved |
|---|---|---|---|
| long slot below the window (6,821 idle; 6,815-6,823 after a step) | idle: the strip build, then the sprite bank's burn (`KP_LQ` 50, 11 x the 500-cycle `KP_LI` loop, `KP_LP` 406); after a step: the step, the water (300), the leftover in units of 12 (at least 5 after a vertical step, 11 after a column step) and `KP_MV` 2 | about 6,000 (the burn) | **at least 62** |
| slot 6 (1,171) | `pf_haw` (96), two particle units (2 x 506), `KP_S6` 4 | 4 | 4 |
| slot 7 (1,273) | still: two units + `KP_S7S` 194, or (keyboard) a unit, the read and `KP_S7K` 64; moved: the strip build (399), a unit + `KP_S7` 312, or (keyboard) `KP_S7KE` 111, the read and `KP_S7K` 64 | 194, or 64 with the keyboard | 312, or **175** with the keyboard |
| slot 8 (1,235) | `pf_hcw` (164), two units, `KP_S8` 0 | 0 | 0 |
| a field in all | | ~6,200, or ~6,070 | **241** at least, in four pieces (the largest 175) |

A field whose window moves (18% of fields, and every field while the view scrolls steadily: a vertical scroll steps every field)
has at most 241 spare cycles in four pieces.  A tick of 300-2,000 cycles cannot be had there without taking a particle unit, the
strip build, the keyboard read or the water's time, which is forbidden.  Splitting the envelopes over fields would break the
once-a-field beat, and during a steady scroll there is no field with time to catch up in.  **So the slot route fails for the
tick's work.**  What does fit is the tick's one exact-time act, the hardware write: 90 cycles, fixed.

### 58.2 What was built

The tick is split three ways (`min/snd.6502`'s account):
- **`snd_w1`** (`min/sndl.6502`, page 4 at `SND_W1` &04DC): the field's divider written at a fixed time inside the frame, from the
  sprite bank's own slot code: **`ss_7`'s first instruction when the window moved this field** (out of `KP_S7` and `KP_S7KE`), **else
  the end of the slot below the window** (`ss_lq`/`ss_lf`, out of `KP_LP`).  The two kinds are exclusive (the slot below the window
  chooses slot 7's gate), so every frame, nested ones included, writes once.  Fixed length and branch-free: X = 2 x `snd_wx` +
  (`snd_susp` not 0); the store's opcode is patched to STA `&FE06` only for X = 2, else BIT `&FE06` (the same cycles; a read of
  `&FE06` has no effect on the ULA, here or in hoglet's model); `snd_s1` is stored at `snd_ls` + X, which is `snd_last` only for
  X = 2; `snd_sync` = X.  90 cycles with the `JSR` from the sprite bank (main memory, 1 MHz, the same phase every field).
- **`snd_tick`** runs **after the interrupts-off span, with interrupts on**: `sp_exec`'s prologue (after it has pushed the foreground's
  A, X, Y and bank) calls `snd_rx` (page 4 at `SND_RX` &04F8): `cur_bank` = the game bank, `CLI`, `snd_run`, then the sprite bank
  current and paged again.  The stub now goes to `sp_exec` in every field with a tail, drawing or not (with `LW_DQ` 0 the queue is
  empty and `xe_run` leaves for `lw_ep` at once).  The tick writes no hardware: it leaves `snd_s1`, `snd_wx` (the divider differs from
  `snd_last`, or a write is due after a suspension) and `snd_s2`.
- **A display end during the tick** is a frame only (`pf_hold` is raised from `lw_dr` to `lw_ep`, as for the drawing): its stub calls
  `snd_run` with I set, and `snd_run`'s `INC snd_q` (&FF when idle) finds the tick under way and only counts the field's tick as owed;
  the tick under way runs it when it is done (`snd_out`: `DEC snd_q`, again unless &FF).  A frame-only field that came during the
  drawing (no tick under way) runs its tick itself, with I set (no tail in such a field).  So there is one tick a field, always, and
  the game clock (`game_time`, at the tick's head) counts once a field unless paused, as before.
- **`snd_w2`** (the noise's second divider) is unchanged, at `lw_dr` with I set; it now writes the last tick's `snd_s2`.

**The suspend/resume contract is unchanged**: the only writers of `&FE06` are `snd_w1` and `snd_w2`, both with I set, both testing
`snd_susp` immediately before the write; `snd_w1` leaves `snd_sync` bit 0 set while suspended and the next tick asks for the write.

**The sound is the same**: the tick's inputs are what they were at line 158 (nothing of the foreground runs between the window's
exit and `sp_exec`), so the dividers are the same field by field; each is written by the next field's frame, at line 304 (window
still) or 13 (moved), a fixed point for each kind, 21 lines (1.3 ms) apart.  The old write wandered over lines 161-192 with the stub's
path (`st/snd-c0`, `snd-t1`: 3,000 loops in real time).

Bytes: `snd_w1` 28 and `snd_rx` 20 in page 4 after `f9_arm` (15 free after them); `snd_nr` (14) in the cold area's last free bytes
(`min/sndc.6502`); the tick's end (`snd_out`) and `snd_w2` in page 1 (to &0176 as before); `snd_run` and the tick in page 2 (to &02F4,
11 bytes free); the driver's constants and zero page in `min/sndz.6502` (included first by `min/layout.6502`); zero page `snd_s1` &F1,
`snd_wx` &F2, `snd_q` &F3, `snd_ls` &F5-&F8 (`snd_last` &F7; &E2 freed; &F1-&FB are written by nothing once the game runs, section
47.4's watch; &F4, the MOS's ROM copy, is left alone); the loader sets `snd_wx`, `snd_s1` 0 and `snd_q` &FF (+8 bytes).  The low2
stub: `JSR snd_tick` and the `LW_DQ` test out, `JSR snd_run` in `lw_nst` (5 bytes free more).  The sprite bank: `sp_exec`'s
`TH_CUR` store and `CLI` out, `JSR SND_RX` in (4 bytes back); two `JSR SND_W1` in the timed code (`sp/tcheck.py` knows `SND_W1` as
one way through, like `LW_KBD`); the hot set unchanged (39 images, 3,971 bytes).  The game bank, the playfield bank and AUX are
byte for byte as installed.

### 58.3 The slots' accounting, before and after (2 MHz cycles; every slot's length unchanged, `pcal`, `pslot_t`, the whole recording's espan)

| slot | before: holds / burnt | after: holds / burnt | taken |
|---|---|---|---|
| long, idle (6,821) | the build, the burn: `KP_LQ` 50 (`ss_lq`), 11 x `KP_LI` loop, `KP_LP` **406** | the same, then `snd_w1` 90, `KP_LP` **316** | 90 of the burn's end pad |
| long, after a step (6,815-6,823) | the step, the water, the leftover units, `KP_MV` 2 | unchanged | 0 |
| slot 6 (1,171) | `pf_haw`, two units, `KP_S6` 4 | unchanged | 0 |
| slot 7, still (1,273) | two units, `KP_S7S` 194; or a unit, the keyboard, `KP_S7K` 64 | unchanged | 0 |
| slot 7, moved (1,273) | the build, a unit, `KP_S7` **312**; or the build, `KP_S7KE` **111**, the keyboard, `KP_S7K` 64 | `snd_w1` 90 first, then a unit, `KP_S7` **222**; or `snd_w1`, `KP_S7KE` **21**, the keyboard, 64 | 90 of `KP_S7` / `KP_S7KE` |
| slot 8 (1,235) | `pf_hcw`, two units, `KP_S8` 0 | unchanged | 0 |

Every particle unit (506 each, `pcal` every way), the strip build, the keyboard read, the water and the flash pickup are where they
were.  The second particle unit of a still field's slot 7 and its 194 are untouched.

### 58.4 The margin

The interrupts-off span, from the window's exit (`lw_de+9`) to the first instruction with interrupts enabled (before: `lw_dr` + 159
to `sp_exec`'s `CLI`, or + 112 to `lw_iq`'s `RTI` with nothing to draw; after: `SND_RX` + 7, in every field with a tail; measured
`lw_dr` to that `CLI` 166).  Display end comes 12,416 cycles after the window's exit; the entry may be up to about 440 units
(27.5 us) late before a changed screen start misses the ULA's latch (section 57).

| | before | after |
|---|---|---|
| whole recording, real time (elkx lspan; before `wf/full-tail`, the installed images) | to `lw_dr`: median 446, 99.99% 10,896, **most 11,770** (23 over 11,000); to the `CLI` about **11,929** | to the `CLI`: median 254, 99.99% 10,338, **most 10,826** (0 over 11,000) |
| ... in hand before display end | about **487** | **1,590** |
| ... display end entered (elkx irqpos, units of 1/16 us after it) | 64-255 in every field | 64-255 in every field (328,702 locked fields) |
| whole recording, timing-neutral (`tnspan.sh`: interrupts-off time is real, the rest free) | to `lw_dr` most **12,568**; **one** display end entered 1,664 units late (after `lw_iq`'s `RTI`, &29CC) | to the `CLI` most 11,744; **none** late |
| the bed, 12 runs, 50,000 fields a main seed, st's emulator (`st/emu`: section 57's hooks on the installed `bed_block.cpp`) | to `lw_dr` most **12,292** (main s104 field 39,995; with + 112-159 to the end, at display end) | to the `CLI` most **11,794** (main s103) |
| ... display end's latest entry | 224-239 units; LATE (> 240) 0 | 224-239 units; LATE 0 |
| ... N1 | 0 in every run | **0 in every run** |
| **stress: section 57's overrun case** (the bed with the driver of before section 57, image sets `st-c0o` = `pan-p2` and `st-t1o`, main s103 and s104, 50,000 fields each) | the product's own late entry: s104 field 40,334, span 12,340 to `lw_dr`, display end entered **1,280 units late** (at &AD28, `sp_exec`'s prologue before the `CLI`); N1 1 there | span most 11,782; **no late entry of the product's**; every late entry (282 a run, at most 480 units) is that old driver's own `SEI` window (&2BF8-&2C0C, section 57) |

The bed, before (`st-c0`, the installed images with the installed driver) against after (`st-t1`), frames wrong / N1 / S / SL / ST;
requests completed a field (`w1/bed/runs/stc0-*`, `stt1-*`; logs `st/logs/`):

| run | before | after |
|---|---|---|
| main s101 | 9,527 / 0 / 4,359 / 1,176 / 4,218; 0.715 | 9,233 / **0** / 4,082 / 1,174 / 4,211; 0.705 |
| main s102 | 8,965 / 0 / 3,730 / 1,265 / 4,271; 0.723 | 8,853 / **0** / 3,651 / 1,231 / 4,260; 0.712 |
| main s103 | 9,110 / 0 / 4,240 / 963 / 4,127; 0.679 | 9,214 / **0** / 4,291 / 961 / 4,181; 0.668 |
| main s104 | 9,100 / 0 / 4,430 / 1,580 / 3,509; 0.776 | 8,967 / **0** / 4,320 / 1,576 / 3,498; 0.767 |
| osc | 5,997 / 0 / 1,945 / 1,791 / 2,514; 0.762 | 6,016 / 0 / 1,931 / 1,777 / 2,545; 0.755 |
| hfast | 8,820 / 0 / 1,539 / 1,481 / 6,170; 0.459 | 8,739 / 0 / 1,536 / 1,480 / 6,094; 0.454 |
| vert | 9,674 / 0 / 6,364 / 284 / 3,159; 0.699 | 9,567 / 0 / 6,234 / 276 / 3,185; 0.691 |
| part | 4,040 / 0 / 1,670 / 742 / 1,738; 0.699 | 4,047 / 0 / 1,695 / 724 / 1,740; 0.693 |
| follow | 4,787 / 0 / 1,569 / 155 / 3,094; 0.748 | 4,825 / 0 / 1,633 / 154 / 3,071; 0.746 |
| load16 | 2,411 / 0 / 399 / 384 / 1,715; 1.386 | 2,482 / 0 / 380 / 392 / 1,797; 1.382 |
| load8 | 1,794 / 0 / 298 / 327 / 1,219; 1.257 | 1,775 / 0 / 297 / 331 / 1,196; 1.237 |
| still | 2,490 / 0 / 0 / 2 / 2,488; 0.730 | 2,503 / 0 / 0 / 2 / 2,501; 0.719 |

BG and lit 0 in every run.  The before column is section 57's `wf2-*` exactly (the same image set and driver).  Throughput is
0.3-1.6% lower: a field with a tail and nothing to draw now goes through `sp_exec`'s prologue and `lw_ep` (about 50 cycles more than
`lw_iq`), taken from the bed's driver; the classes move by about 1% either way, as with any change of timing.

### 58.5 The sound: WAVs before and after (section 47's tools)

`st/tools/fxcap.py` (section 47's, given the tree by path and the AUX bank, which it predates): each of the 40 effects alone, the game
standing, elkx `sndlog` rendered by `render_ula.py` (`st/wav-c0`, `st/wav-t1`).
- **The write sequence is identical**: 942 sound writes in both, every register and value the same in the same order
  (`tools/sndcmp.py`).  Each tick's divider (`snd_w1`) is written 8.82-8.85 ms later (line 304 of the next frame against lines 162-167);
  a noise's second divider (`snd_w2`) one field later (line 159 of the next field against 162-167 of the same).
- Tones (37 effects): the same waveform shifted by the write's delay (best-fit lag median 9.2 ms; spectral distance between before
  and after median 0.39 dB).  Against the BBC (section 47's `compare.py`, `st/cmp-c0t1`): mean spectral distance 5.28 dB before, 5.34
  after; the per-effect differences are the 20 ms frames meeting the writes at another phase.
- Noise (effects 7, 18, 27): the same random values in the same order, but a field's two values now last about half a field each
  (lines 304 to 159 and 159 to 304) where before the first lasted only the few lines between line 158 and `lw_dr` in this capture;
  against the BBC: waterfall 9.9 -> 8.2 dB, explosion 10.8 -> 11.1, the bullet's hit 11.0 -> 10.5.

### 58.6 The timing-neutral run and `game_time`

- The trace: **identical to `clip/tn-c12/tn.trace` at all 115,570 loops**, and to the oracle variant `clip/otrace-p1b.bin` under section
  53's exemptions (`st/tn-t1`).
- `game_time` (GTOUT) against the installed build's (`pan/tn-p3/gt.bin`, which `st/tns-c0` reproduces byte for byte): **identical to loop
  92,086, then one less from loop 92,087 to the end** (333,519 against 333,520).  The timing-neutral emulator counts a field whenever
  the interrupt's time with I set runs past the next display end (section 51.7).  `st/tnspan.sh` shows the field: in the installed
  build's timing-neutral run one interrupts-off span reached 12,568 cycles to `lw_dr` and display end was entered 1,664 units late,
  after `lw_iq`'s `RTI` (&29CC): the stub's own overrun, the fault of section 57.5, in the timing-neutral timeline.  With the tick out
  of that span the longest is 11,744 and no display end is late, so that extra field is not counted.  The difference is the fix
  itself; the logic is identical.  `free_cycles` 3,026,893,421 -> 3,138,479,845: the tick's time now runs with I clear and the
  emulator counts all such time as free.
- So the clock still counts once a field (one tick a field, 58.2), and its timing-neutral comparison holds in everything but the one
  field that the old stub's overrun added.

### 58.7 `min/grind/gate.sh`

Its step 4 looked for "all identical", which `min/h/elkrun.mjs` has not printed since its report changed (it prints "against the
oracle's trace: identical throughout"), and it compared with `build/min/otrace.bin`, from which the port has differed at loop 0 since
section 53 in bytes elkrun does not except (tracecmp's EXTRA: &0F &10 &A4 &A5 &93 &94 &B0-&B3 &71 &72, &31 bit 7).  Now: the reference is
`GATETRACE`, by default `build/min/stage/clip/tn-c12/tn.trace` (the port's own timing-neutral trace, proven identical to the oracle's
variant), and PASS needs elkrun's own success line ("elkrun: N loops; against the oracle's trace: identical throughout") and its
picture line's "0 with something wrong".  Run end to end on the installed build before the install (the new script on the installed
port, `st/ggate0.out`): oracle binaries unchanged; oracle trace md5 right; 3,000 loops identical throughout; 56 pictures, 0 wrong;
**GATE PASS** (3.17 fields a loop; bank free 42 bytes).  After the install, `min/grind/gate.sh` as installed on the installed build
(`st/ggate1.out`): oracle binaries unchanged; oracle trace md5 right; 3,000 loops identical throughout; 56 pictures, 0 wrong; **GATE PASS**
(3.22 fields a loop).

### 58.8 Gate (`st/gate-t1.out`, `st/gate-t1/`, `st/tn-t1`, `st/tns-*`, `st/full-t1`, `st/fxt-t1{A,B,C}`, `st/proof-3000`, `st/ui-t1`, `st/wtb`, the bed above)

| check | result |
|---|---|
| timing-neutral whole recording against `clip/tn-c12/tn.trace` | **IDENTICAL at all 115,570 loops**; against `clip/otrace-p1b.bin` identical |
| ... `game_time` (GTOUT, GTA/GTB) against the installed build's | identical to loop 92,086; -1 from 92,087 (58.6: the installed stub's one timing-neutral overrun, removed) |
| real-time whole recording (`fullx.sh`: PIC 5, RINGDIG, espan, lspan, irqpos) | 16,324 pictures, **0 wrong**, 0 gap bytes; 816 displayed, 0 lit outside; 328,702 locked fields, **all `pal 29/712 exit 158/8`**, the lock read at h 168-360; slots exactly as installed: long 6,815-6,823 (6,821 idle), 1,171, **1,273 in all four of slot 7's ways**, 1,235, 316 / 444; 330,290 fields (a different real-time game from loop 4,456, as every timing change) |
| calibration | `pcal` every unit way 506, slots 1,171 / 1,273 / 1,235 / 6,821; `pslot_t` 1,040 slots, 0 not of their length (slot 7 of each kind and the keyboard's way, 60 slots, right); `pstep_t` 2,000, 0 wrong; `pmake_t` 0 wrong; `tcheck` 925 instructions, 0 wrong; `kbtest` 80 tests PASS; `kftest` 0 differences; `ebtest` 20,000, 0 wrong; `lwtest` 842, 0 wrong |
| forced flash, water, earthquake | A 1,088 pictures / 3,689 displayed / 806 sequences, B 663 / 691 / 109, C 484 / 1,256 / 219: **0 wrong**; every locked field 158/8 |
| strict gate | **PASS** |
| playfield (the bank is byte for byte as installed) | `sim` four ways, `simx` three (every ring byte by EOR &C0), `sqcheck` 65,536: 0 wrong; `memcheck` only the known accesses; `pftb` nine 20,000-field runs: 0 ring errors, 0 wrong pictures, every field 158/8 |
| edge test 305-307 | 0 border-lit, 0 display-mismatched fields, G and g 0 |
| the bed (all classes) | 58.4: N1 0, BG 0, lit 0 in every run |
| `world/worldtb.mjs` 20,000 fields | 3,981 pictures 0 wrong, 19,700 of 19,700 standard, exit 0 |
| save/restore proof (save at 3,000, 300 loops) | the file's checks and six bytes equal; restore against save-and-continue **identical, `game_time` included**; against the run never saved identical but for &0F &10 &A4 &A5 and `game_time` (as section 55) |
| uiflow (both machines), firstloop, the title | PASS, 12 checks each; firstloop EQUAL (the sound driver's pages included); the title's wait 400 fields |
| oracle images | as `min/grind/oracle.md5` |
| WAVs | 58.5: the same writes, shifted |

### 58.9 Installed

`st/install.sh t1` (under `build/min/stage/INSTALL.lock`; it refuses unless the installed images are those st was based on,
`st/base.md5`, and the sources it replaces are the base's; before-copies in `st/install-before/`, `sp/SP-before-st.bin`; the installed
sources rebuilt afresh give the images byte for byte, `st/inst-rebuild.txt`).  elkgame is not changed.

| file | md5 |
|---|---|
| `sp/SP.bin` | f205984667f089a5992d92484dba9d72 |
| `build/sp/SP.bin` | f205984667f089a5992d92484dba9d72 |
| `build/min/e/SP.bin` | f205984667f089a5992d92484dba9d72 |
| `pf/PF.bin` | 7352b9fdbb73c7409d76ae2cfca97f17 |
| `build/pf/PF.bin` | 7352b9fdbb73c7409d76ae2cfca97f17 |
| `build/min/e/PF.bin` | ff2b5eaf20ecc90eb71598ea1ff7708a |
| `build/min/e/GAME.rom` | ee85ae8b532a2e1994b9ee7b089bb03d |
| `build/min/e/LOWIMG` | 4c69e8dc920d92b3f8b77e430429700f |
| `build/min/e/LOADER.bin` | 812a4ea130def8ea439503b3a6236da6 |
| `build/min/e/AUX.bin` | 43ff1d1e4896a2d34a06883147e4248e |
| `build/min/e/SUPER.bin` | 45c99f8b5f2ca8488bdee8c097d365df |
| `build/min/e/AUXUI.bin` | 11d50043c3ba68b86460c6d17e2d978c |
| `build/min/e/exile-min.ssd` | 56c3096738a5608c064fc077dbd09c5a |
| `build/sp/SPLOW.bin` | 70ca31a7fa59f5b042abe6f7bb7964bc |
| `build/sp/SPLOW2.bin` | ef8c4e29ac96163eeae64dffd9d40f9b |
| `min/grind/gate.sh` | 7f941ab766cf81f4db9ac705efc7d048 |

Sources: `min/snd.6502`, `min/sndz.6502` (new), `min/sndl.6502` (new), `min/sndc.6502` (new), `min/low2.6502`, `min/layout.6502`,
`min/loader.6502`, `pf/ipc.6502` (`SND_W1`, `SND_RX`), `sp/dx.6502`, `sp/part.6502`, `sp/costs.6502` (`KP_S7` 222, `KP_S7KE` 21, `KP_LP`
316), `sp/tcheck.py`, `min/grind/gate.sh`; `docs/engine-api.md` (1.1, 1.2 (f), 1.3 and its latency note, 2.4, 2.10, 3.1, 3.2, 4.7).
Unchanged: `GAME.rom`, `PF.bin`, `AUX.bin`, `SUPER.bin`, `AUXUI.bin`.

## 59. The retained scene: the sprite and scroll API as a described scene; prototypes priced; the dirty set kept in age order (2026-12-06)

The user's decision: the engine owns a scene, the game describes it and never draws or erases; a per-slot sprite descriptor written
when the object changes and hidden explicitly; each field the engine makes the screen match, exclusive-or, the latest state only,
perhaps the player first; the scroll side as published state with written rules.  The game's logic outputs unchanged (the
timing-neutral trace identical to `clip/tn-c12/tn.trace`).  Bar: no slower than installed (timing-neutral over the whole recording,
the 8,000-loop profile, the bed's throughput).  Work area `build/min/stage/ret/` (`RESUME.md`; `tree-c0` the installed build rebuilt
byte for byte, `tree-mr` the installed sources, `tree-r1` the build gated and installed; `bld.sh`, `fit.sh`, `tn.sh`, `p8k.sh`,
`full.sh`, `fullx.sh`, `fxt2.sh`, `proof.sh`, `gate.sh`, `p2.sh`, `bedb.sh`, `bedx.sh`, `loadx.sh`, `install.sh`, `apipatch.py`; `tools/`
`execs.py`, `bedcmp.sh`, `rename.py`, `elkrun.mjs`).  The design memo with every prototype's prices: **`docs/retained-api.md`**.  The
API as installed: **`docs/engine-api.md` section 2.0**.  Nothing committed.

### 59.1 What the prototypes showed

Eight prototypes, each measured timing-neutrally over the whole recording, over 8,000 loops in real time, and on the bed
(`docs/retained-api.md` section 4):

| prototype | timing-neutral, a loop against installed | 8k fields (installed 24,657) | the bed |
|---|---|---|---|
| P-full (`f1`): descriptors kept as the game's fields, digested by the tail | **+114.9** | 24,768 | — |
| dirty bitmap, served by number, player first (`e3`; `e10` with a work flag) | +1.23; **-4.92** | 24,632 | load8 -2.4%, load16 -0.9% (six seeds; lower on five and six of them) |
| the bitmap with a round after a tail runs out of time (`e5`, `e6`) | +23.6, +19.6 (the round's bytes cost the hot set) | 24,640, 24,635 | load8 -2.6% (one seed) |
| **the installed ring kept as the dirty set's age order, `W_w` for `LW_DQ` (`q3`)** | **-13.93** | **24,627** | load8, load16 within 0.3% |
| `q3` + the player first outside the ring (`q4`; `q5` with the time rule's shortcut kept for it) | +25.21; **-19.71** | 24,690; 24,621 | (`q5`) load8 **-1.2%** (six seeds, lower on five), load16 equal |

- **Where the descriptor is digested** decides most: kept as the game's fields it is copied twice (written, read back by the tail)
  for nothing, since only 1.7% of writes are superseded before a tail takes them (110 of 6,505 in 8,000 loops).
- **Order** decides the bed's throughput under load: oldest first completes the most requests (a request superseded before it is
  drawn is not completed); by number starves the high slots.  The installed ring is that order, and the cheapest.
- **Bytes decide the timing-neutral cycles**: the sprite bank is full, every byte of code is a byte of hot set, and about 0.3 cycles
  a loop each (`e3` → `e5`: 0.38% of coverage, about 15 of +22 a loop).
- A compare of wanted against drawn never fires (`e2`): no op leaves its record unchanged.

### 59.2 What was built and installed (`r1`)

The retained model's rules, as `docs/engine-api.md` 2.0 states them, on the installed data structures:
- the descriptor: the slot's wanted record, written only by the game, by three acts at the end of the hosted plot logic (`dw_show`
  → `dp_new`, `dw_hide`, `dw_ensure`), marked dirty by `dw_mark`; the write guard `W_own` (was `fg_busy`);
- the dirty set: `D_c` and its age order, the ring `D_q`; each slot in it at most once, only its latest state drawn;
- **`W_w`** (sprite bank): set by the mark, cleared by the tail when the ring is empty, tested by the tail with the L job's `xl_f` (one
  test for work where installed made two); **`LW_DQ` gone** (its stores in the foreground, `sp_exec` and `xl_mk`, its name in
  `pf/ipc.6502`; nothing had read it since section 58; &2F00 free);
- the scroll side's published state (camera target, jump, water, flash, shudder, view count) with its rules written; the map's
  tiles immutable (nothing writes `map_data`, `background_lookup` or the hash; doors and switches are objects).
Sources: `sp/plot.6502`, `sp/dx.6502`, `sp/sp.6502`, `sp/mkvars.py`, `sp/mksp.py` (`HOTBYTES` 4,221), `pf/ipc.6502` (a comment for
`LW_DQ`), `min/low2.6502` and `min/sndl.6502` (comments).  The game bank, the playfield bank, AUX, the loader, SUPER: byte for byte
as installed.  Hot set 3,987 bytes (installed 3,971), coverage 93.31% (93.28%).  elkgame untouched.

### 59.3 Measured (`r1` = `q3` byte for byte)

| check | result |
|---|---|
| timing-neutral whole recording (`tn-r1`) against `clip/tn-c12/tn.trace` | **IDENTICAL at all 115,570 loops**; against the oracle variant `clip/otrace-p1b.bin` identical; `game_time` identical to section 58's (`st/tn-t1/gt.bin`) at every loop |
| ... `free_cycles` | **3,136,869,869 against 3,138,479,845: -13.93 a loop** (both 335,162 timing-neutral fields: the tick's time equal, compared like with like) |
| 8,000 loops in real time (`prof-q3`) | 24,627 fields (installed 24,657); fg + tail 29,496 + 6,738 = 36,233 a loop (36,274); the tail's work test `xr_q` 41.9 a loop (60.0) |
| real-time whole recording (`fullx.sh r1 snd_rx+7`) | 16,318 pictures, **0 wrong**, 0 gap bytes; 815 displayed, 0 lit outside; 328,353 locked fields, **all `pal 29/712 exit 158/8`**; slot lengths exactly the installed set (long 6,815-6,823, 1,171, 1,273 in all four of slot 7's ways, 1,235, 316 / 444); the interrupts-off span at most 10,754 (installed 10,826); display end entered as installed (6976:76,087 7040:248,912 7104:3,270 units) |
| calibration (`gate.sh r1 z1`) | `pcal` every unit way 506, slots 1,171 / 1,273 / 1,235 / 6,821; `pslot_t` 1,040 slots, 0 not of their length; `pstep_t` 2,000, 0 wrong; `pmake_t` 0 wrong; `tcheck` 925 instructions, 0 wrong; `kbtest` 80 tests PASS; `kftest` 0 differences; `ebtest` 20,000, 0 wrong; `lwtest` 842, 0 wrong |
| forced flash, water, earthquake (`fxt2.sh r1 "A B C"`) | A 1,099 pictures / 3,661 displayed / 799 sequences, B 375 / 1,056 / 101, C 589 / 1,271 / 219: **0 wrong**; every locked field 158/8 |
| strict gate | **PASS** |
| playfield (bank byte for byte as installed) | `sim` four ways, `simx` three, `sqcheck` 65,536: 0 wrong; `memcheck` only the known accesses; `pftb` nine 20,000-field runs: 0 ring errors, 0 wrong pictures, every field 158/8 |
| edge test 305-307 | 0 border-lit, 0 display-mismatched fields, G and g 0 |
| the bed (`rer1`, 50,000 fields a main seed) | **N1 0, BG 0, lit 0 in every run**; throughput main 0.713 (installed 0.713), osc 0.754 (0.755), hfast 0.455 (0.454), vert 0.696 (0.691), part 0.693 (0.693), follow 0.747 (0.746), load16 1.380 (1.382), load8 1.219 (1.237: one seed; six seeds, `q3`: 1.0855 against 1.0888), still 0.720 (0.719); S, SL, ST within about 2% |
| `world/worldtb.mjs` 20,000 fields | 19,700 of 19,700 standard, exit 0 |
| save/restore proof (save at 3,000, 300 loops; `proof-r1`) | the file's checks and the six bytes equal; restore against save-and-continue **identical, `game_time` included**; against the run never saved identical but for &0F &10 &A4 &A5 and `game_time` (as sections 55 and 58) |
| uiflow (ElkSD; Plus 3 + Plus 1: `ELKFS=4 ELKRAM=0123`), firstloop, the title | **PASS** both (20 checks each); firstloop EQUAL; the title's wait 400 fields |
| `min/grind/gate.sh` (`ROOT=tree-r1`) | oracle binaries unchanged; oracle trace md5 right; 3,000 loops identical throughout; 56 pictures, 0 wrong; **GATE PASS** (3.22 fields a loop) |
| oracle images | as `min/grind/oracle.md5` |

### 59.4 Installed

`ret/install.sh r1 mr` (under `build/min/stage/INSTALL.lock`; it refuses unless the installed images are section 58's (`ret/base.md5`) and the sources it
replaces are the base's; before-copies in `ret/install-before/`, `sp/SP-before-ret.bin`).  The install's own rebuild check first failed: the
source tree's `sp/mksp.py` was the base's (`fit.sh` sets `HOTBYTES` in the build tree); the build tree's (4,221) was installed and the
installed sources then rebuilt the images byte for byte (`ret/inst-rebuild.txt`).  After the install, 
oracle binaries unchanged, oracle trace md5 right, 3,000 loops identical throughout, 56 pictures 0 wrong: **GATE PASS**.

| file | md5 |
|---|---|
| `sp/SP.bin` | 5a3c0e58f0326b04714031b596b42b66 |
| `build/sp/SP.bin` | 5a3c0e58f0326b04714031b596b42b66 |
| `build/min/e/SP.bin` | 5a3c0e58f0326b04714031b596b42b66 |
| `pf/PF.bin` | 7352b9fdbb73c7409d76ae2cfca97f17 |
| `build/pf/PF.bin` | 7352b9fdbb73c7409d76ae2cfca97f17 |
| `build/min/e/PF.bin` | ff2b5eaf20ecc90eb71598ea1ff7708a |
| `build/min/e/GAME.rom` | ee85ae8b532a2e1994b9ee7b089bb03d |
| `build/min/e/LOWIMG` | 15e44528edcbe724799a42b681640e51 |
| `build/min/e/LOADER.bin` | 812a4ea130def8ea439503b3a6236da6 |
| `build/min/e/AUX.bin` | 43ff1d1e4896a2d34a06883147e4248e |
| `build/min/e/SUPER.bin` | 45c99f8b5f2ca8488bdee8c097d365df |
| `build/min/e/AUXUI.bin` | 11d50043c3ba68b86460c6d17e2d978c |
| `build/min/e/exile-min.ssd` | 40f0aced3f1d792ca0a98710fb823719 |
| `build/sp/SPLOW.bin` | 9774bb0da651da4671795d8df95e4186 |
| `build/sp/SPLOW2.bin` | df9634640a51f3e08b7d3c9df577bd60 |
| `min/grind/gate.sh` | 7f941ab766cf81f4db9ac705efc7d048 |

### 59.5 For the user

1. **The installed design already had the retained model's data structures**: the wanted and drawn record pair a slot, a dirty
   set with at most one entry a slot and only the latest state drawn.  What changed is the API's statement (section 2.0), its names,
   and the dead commit flag; the ring stays as the dirty set's age order, because the alternatives measured cost throughput (by
   number) or cycles (a fairness round; descriptors in the game's form).
2. **The player first** (`q5`, outside the ring) is cheaper still timing-neutrally (-19.71 a loop: most ops are the player's, and skip the
   ring) but costs 1.2% of the bed's load8 throughput (six-seed mean): under saturation the player's op is always served first and
   more of the others' requests are superseded.  That trips the throughput bar, so it is not installed; built and measured as
   `ret/tree-q5` (`tree-mr2` with the API's names, `r2`), a decision for the user.
3. **ST is not reduced by the retained model**: it comes from the tail's time model (a model, not a clock) letting display ends land
   in a drawing; reducing it needs an executor change (an op drawn column by column with the erase and the draw together, or ops
   confined to cells the window does not show this field), not an API change.
4. **Keeping the table across a jump** (a redraw without the game's next loop) needs `sp_init` to tell a jump from a start, since the
   sprite bank's memory outlives SHIFT+f9 and F0; not built (no gain in the recording).

## 60. The player first: the dirty set's order is the player's slot, then the others oldest first (2026-12-06)

The user accepted section 59.5 item 2's trade: the player first (`q5`), with its load8 throughput loss of about 1.2%, and confirmed that the ring stays as the dirty set's oldest-first order for every other slot.  Work area `build/min/stage/ret/`
(`RESUME.md`): `tree-mp`, the sources (r1's installed sources, `tree-mr`, plus q5's change); `tree-p1`, the build gated and installed; `install2.sh`, the install;
`apipatch60.py`, the patch to `docs/engine-api.md`.  Nothing committed.

### 60.1 The change (rebased on section 59's install)

`tree-mp` differs from the installed sources (`tree-mr`, which equal the port's) in three files only:
- `sp/plot.6502` (`dw_mark`): slot 0 is marked dirty by `D_c,0` alone and never appended to the ring (`TXA`, `BEQ dw_rel` after
  `D_c,X` = 1);
- `sp/dx.6502` (`xr_0`, `xr_g0`, the time rule's shortcut, `xr_7`): each tail takes the player's slot first if `D_c,0` is set, then the
  ring from `q_rd`; `q_rd` is advanced only for a ring slot; the time rule's shortcut for an op alone in its tail (`CPX #1`
  before the `q_rd + C` test) means "the ring empty" for the player's op; `W_w` is cleared, as before, when the ring is found empty,
  which now also means the player's slot is drawn or clean.  Comments describe the order;
- `sp/mksp.py`: `HOTBYTES` 4,221 → 4,200 (q5's fit; hot set 3,963 bytes).
`sp/SP.bin` is byte for byte q5's and r2's (`763216fa…`), so section 59's q5/r2 measurements apply to it unchanged.  `GAME.rom`, the
playfield bank, AUX, the loader and SUPER are byte for byte as installed.  `LOWIMG`, `SPLOW.bin` and `SPLOW2.bin` change with the sprite bank's
labels.  elkgame is untouched.

### 60.2 The gate (`p1`)

| check | result |
|---|---|
| timing-neutral whole recording (`tn-p1`) against `clip/tn-c12/tn.trace` | **IDENTICAL at all 115,570 loops**; against the oracle variant `clip/otrace-p1b.bin` identical; `game_time` identical at every loop to section 59's (`ret/tn-r1/gt.bin`) and to section 58's (`st/tn-t1/gt.bin`) |
| ... `free_cycles` | **3,136,202,157: -5.78 a loop against `r1`** (3,136,869,869), -19.71 against section 58's (q5's figure exactly) |
| real-time whole recording (`fullx.sh p1 snd_rx+7`) | 16,314 pictures, **0 wrong**, 0 gap bytes; 815 displayed, 0 lit outside; 328,291 locked fields, **all `pal 29/712 exit 158/8`**; slot lengths exactly the installed set (long 6,815-6,823, 1,171, 1,273, 1,235, 316 / 444); interrupts-off span at most 10,828 (`r1` 10,754, section 58 10,826); display end entered 6976:75,497 7040:249,503 7104:3,207; 2.85 fields a loop |
| calibration (`gate.sh p1 z1`) | `pcal` every unit way 506, slots 1,171 / 1,273 / 1,235 / 6,821; `pslot_t` 1,040 slots, 0 not of their length; `pstep_t` 2,000, 0 wrong; `pmake_t` 0 wrong; `tcheck` 925 instructions, 0 wrong; `kbtest` 80 tests PASS; `kftest` 0 differences; `ebtest` 20,000, 0 wrong; `lwtest` 842, 0 wrong |
| forced flash, water, earthquake (`fxt2.sh p1 "A B C"`) | A 1,102 pictures / 3,674 displayed / 804 sequences, B 241 / 910 / 104, C 610 / 1,266 / 219: **0 wrong**; every locked field 158/8 |
| strict gate | **PASS** |
| playfield (bank as installed) | `sim` four ways; `simx` three, 0 wrong; `sqcheck` 65,536, 0 wrong; `memcheck` only the known accesses; `pftb` nine 20,000-field runs: 0 ring errors, 0 wrong pictures, every field 158/8 |
| edge test 305-307 | 0 border-lit, 0 display-mismatched fields, G and g 0 |
| the bed (`rep1`, 50,000 fields a main seed) against `r1` (`rer1`) | **N1 0, BG 0, lit 0 in every run**.  Throughput: main 0.714 (0.713), osc 0.754 (0.754), hfast 0.455 (0.455), vert 0.696 (0.696), part 0.692 (0.693), follow 0.747 (0.747), load16 1.368 (1.380), load8 1.228 (1.219), still 0.720 (0.720).  Six seeds (`loadx`, on `r2`'s bed image, byte for byte `p1`'s): load8 1.0757 against `r1`'s 1.0855 (-0.9%; -1.2% against section 58's 1.0888), load16 1.3538 (1.3538).  S, SL, ST within about 2% but in load8 (one seed: SL +5.7%, ST +5.9%) |
| `world/worldtb.mjs` 20,000 fields | 19,700 of 19,700 standard, 3,981 pictures 0 wrong, exit 0 |
| save/restore proof (save at 3,000, 300 loops; `proof-p1`) | the file's checks and the six bytes equal; restore against save-and-continue **identical, `game_time` included**; against the run never saved identical but for &0F &10 &A4 &A5 and `game_time` (as sections 55, 58 and 59) |
| uiflow (ElkSD; Plus 3 + Plus 1: `ELKFS=4 ELKRAM=0123`), firstloop, the title | **PASS** both (20 checks each); firstloop EQUAL; the title's wait 400 fields |
| `min/grind/gate.sh` (`ROOT=tree-p1`) | **GATE PASS** (3,000 loops identical throughout, 56 pictures 0 wrong, 3.22 fields a loop).  The first run failed, because the tree's durable `sp/SP.bin` (which the gate's `min/build.sh` takes) was a stale copy, not the build's.  With `build/sp/SP.bin` copied there it passed (as section 59 did for `tree-r1`) |
| oracle images | as `min/grind/oracle.md5` |

**The bed's every figure is `r2`'s exactly** (the same bed image, `w1/bed/ret-p1/SP.bin` = `ret-r2/SP.bin`; the twelve runs reproduce
`rer2` row for row).  **One latency outlier, which the bed's own bookkeeping causes**: `follow`'s longest latency reads 200 (the report's cap;
p99 6): one request for slot 14 took 364 fields.  Traced (a copy of the bed's oracle with the tail's state at every stop, `xr_w`):
a jump (`sp_init`) came while slot 14 was queued.  `sp_init` empties `D_c` and the ring, but not the bed's `bd_q` flag (main
memory, bed only), and the object was then off the view (hide, nothing marked).  So the driver kept attaching the request to a queued
op that no longer existed, and reported it only at the slot's next mark.  In the game this would show nothing (no wrong picture).
The cause is the bed's, not the order's, and `r1` can do the same if a jump lands while a slot is queued; this seed's timing merely shows it on `p1`.
Not changed (the bed's driver and `sp_init` are outside this section's scope).

### 60.3 Installed

`ret/install2.sh p1 mp` (under `build/min/stage/INSTALL.lock`).  It refuses unless the installed images are section 59's (`ret/installed-r1.md5`) and the
sources it replaces are `tree-mr`'s.  Before-copies are in `ret/install-before-p1/` (`sp/plot.6502`, `sp/dx.6502`, `sp/mksp.py`, `sp/SP.bin`,
`build/sp`, `build/min/e`, the three docs).  The installed sources, rebuilt afresh, give the images byte for byte (`mksp: 39 hot images of 27 pairs
(3963 bytes)`; `ret/inst-rebuild-p1.txt`).  After the install, 
unchanged, oracle trace md5 right, 3,000 loops identical throughout, 56 pictures 0 wrong: **GATE PASS** (3.22 fields a loop).

| file | md5 |
|---|---|
| `sp/SP.bin`, `build/sp/SP.bin`, `build/min/e/SP.bin` | 763216fafe20649baa4751d833fed401 |
| `pf/PF.bin`, `build/pf/PF.bin` | 7352b9fdbb73c7409d76ae2cfca97f17 |
| `build/min/e/PF.bin` | ff2b5eaf20ecc90eb71598ea1ff7708a |
| `build/min/e/GAME.rom` | ee85ae8b532a2e1994b9ee7b089bb03d |
| `build/min/e/LOWIMG` | 892c33de04ef1a88b1cd8b4ef296e309 |
| `build/min/e/LOADER.bin` | 812a4ea130def8ea439503b3a6236da6 |
| `build/min/e/AUX.bin` | 43ff1d1e4896a2d34a06883147e4248e |
| `build/min/e/SUPER.bin` | 45c99f8b5f2ca8488bdee8c097d365df |
| `build/min/e/AUXUI.bin` | 11d50043c3ba68b86460c6d17e2d978c |
| `build/min/e/exile-min.ssd` | 75d54a52106d5da4035040e4797723c2 |
| `build/sp/SPLOW.bin` | 7e6fc046b0733437996f8bd4f5cb6c28 |
| `build/sp/SPLOW2.bin` | 71f254f0a513efab3ea37aa17b466d8f |
| `min/grind/gate.sh` | 7f941ab766cf81f4db9ac705efc7d048 (unchanged) |

Docs: `docs/engine-api.md` (a header paragraph for this section, and 2.0.1's dirty set, mark, reconciliation and rules, 2.4's
`xe_run` step 4, 2.6's order and `W_w` rows, 2.7's invariant: the player's slot first, then oldest first; `apipatch60.py`);
`docs/retained-api.md` (the recommendation, the table's columns, 1.1, 1.2, 3.2, section 6's stage C).

## 61. The tail's time: held steps counted, the sound tick charged, the cost model against a bound, big ops split (2026-12-06)

The user's go-ahead ("Yes") for four things: count the held scroll steps and the display ends that find the tail drawing, by cause;
charge the sound tick to the tail's budget; make the op cost model a bound; draw ops of 150 units or more in column pieces across tails.
Bar: no slower than installed (timing-neutral `free_cycles` compared like for like, the 8,000-loop profile, the bed's throughput).
Work area `build/min/stage/tb/` (`RESUME.md`; `tree-c0` the installed build, section 60's, rebuilt byte for byte by `mkbase.sh`;
`tree-m` the split's sources, `tree-a` the tick charge's; `mkv.sh`, `mka.sh` the variants; `evrun.sh`, `screen.sh`, `tab.sh`; the
gate's scripts copied from `ret/`).  Nothing committed.

### 61.1 Counting: an event log in elkx

`tb/emu/mkev.py` adds an event log to elkx and to the bed's emulator (`emu/elkx-ev`, `emu/elkx-bed-ev`): environment `EVLOG` (a file)
and `EVSPEC` (PCs, each with a slot and the bytes to record: main memory, a bank's, or the previous instruction's PC); a record is the
continuous time (1/16 us), the field, the registers and the bytes.  `tools/evspec.py TREE` makes the spec from a build's symbols:
`sp_exec`, `snd_rx` and `xe_run` (the tick's ends), `xl_run`/`xr_0` (the L job), `xr_g0` (an op's decision), `xe_slot` (its records),
`xr_7` (its end), `xr_w`/`xr_x`, `lw_ep`, the interrupt's entry with `pf_hold` and `snd_q`, `pf_slot` (`pf_hold`, `pf_job`, the window,
the target `TH_TG`), `lw_nst`, `st_go`, the drawing's paths.  `tools/evan.py` reads it:
- a **held step**: a frame whose `pf_slot` finds `pf_hold` raised and `pf_job` not 0 (the step kept for the next field);
- a **preemption**: an interrupt entry with `pf_hold` raised, its cause the phase the tail was in: the tick, the L job, an op (drawn at
  once at 150 units or more: `big`; taken uncosted by the shortcut (`xb` >= 150, alone): `uncosted`; costed and fitting: `fit`, or
  `fit-tick` if it would not have fitted with the tick's time charged), the dispatch between ops;
- the **lag**: per field the window and the target; at each frame-only field that lost a move, the window's path with the field and
  without it, both by the engine's stepping rule (a column and two lines a field; four lines when no column is wanted and the window
  is more than `PF_TV` = 8 lines behind, the second step the tail's; a frame-only field has no tail, so it loses its double step too)
  against the targets as recorded: the extra lag in step-fields per axis, the fields until both paths agree, whether a 4-line field
  did the catching up.  The rule alone reproduces the next field's window in 91.6% of the recording's fields (the rest: the grid's
  refusals and the target's one-field latency).

### 61.2 The baseline: held steps and preemptions, by cause (installed build, section 60)

| | whole recording, real time (`tb/ev-c0`) | the bed, 12 runs, 50,000 fields a main seed (`tb/logs/tbc0-*`) |
|---|---|---|
| frames | 333,040 | 375,864 |
| frame-only fields (display end found the tail under way) | 903 | 78,281 |
| **held steps** (`pf_hold` kept the slot's move) | **224 (0.067% of frames)** | **46,285 (12.3%)**: main 9.7-10.9%, hfast 33%, load8 28%, load16 22%, vert 13%, follow 14%, osc 9.3%, part 8.2%, still 0 |
| display ends in a tail | 893 | 78,038 |
| ... an op of 150 units or more (drawn at once, or by the shortcut uncosted) | 572 (87 + 485) | 65,811 (42,509 + 23,302, of which ~94% >= 150) |
| ... the L job (never charged: `XB_LD` defined, unused) | 39 | 8,190 |
| ... a costed op that fitted (the model under, or the tick) | 103 + 42 | 2,130 + 698 |
| ... (the second figure: ops that would not have fitted had the tick's time been charged) | | |
| ... uncosted small ops (shortcut, under 150) | 112 | ~1,400 |
| ... the dispatch between ops | 25 | 1,209 |
| preempted ops of 150 units or more, of all preempted ops | 580 of 827 (70%) | 34,640 of 38,033 (91%) |

**Lag** (61.1's counterfactual), whole recording: horizontal 84 moves lost, recovered in 1 field (median), 4 (90th percentile), 26 at
most, 177 step-fields in all (3 caught up with a 4-line field's help, which cannot apply to columns: the window then also stopped);
vertical 147 lost, recovered in 4 / 8 / 24 fields, 760 step-fields, 86 of them with a 4-line field.  The bed (12 runs): horizontal
27,509 lost, 237,249 step-fields; vertical 31,811 lost, 274,625 step-fields (12,274 caught up with 4-line fields); recovery's 90th
percentile 3-55 fields horizontally and 6-87 vertically by run (the load runs the longest: the window rarely rests).  A held
horizontal step is recovered only when horizontal motion pauses; a held vertical one only in fields with no column wanted and more
than 8 lines to go (a frame-only field also loses its tail's second vertical step).

### 61.3 The sound tick is not charged (confirmed) and the budget's constants

`xb` is set in `sp_field` (`xl_mk`: `XB_ID` 171, `XB_ST` 156, `XB_SQ` 134, `XB_TV` 42; `XB_NT` 179 at a tail's end for a field with no
`sp_field`), measured in s47 from `sp_exec`'s entry to display end, before section 58 put the tick at `sp_exec`'s start: nothing
subtracts it.  The tick (from `snd_rx` to its return, 8,000 loops, by the channels it ticks): none 440-476 cycles; one 588-1,156; two
810-1,526; three 1,146-1,992; four 1,582-2,292.  The time from `sp_exec`'s entry to display end, by class (least; 1 in 10,000), whole
recording / bed: `XB_TV` (42 = 2,688) 1,739 / 1,421; `XB_SQ` (134 = 8,576) 7,805 (7,923) / 8,363; `XB_ST` (156) 10,275 (10,331) /
10,643; `XB_ID` (171) 11,443 / 11,379; `XB_NT` (179) 12,307 / 12,319.  The tail's own work before its first op is at most 298 cycles
without an L job (116 with no `sp_field`), with one up to 1,986 (the scan of the drawn list and the bands); `lw_ep` to its `PF_HOLD`
store 17.  So `XB_SQ` and `XB_TV` are not bounds, `XB_ID` and `XB_NT` leave 1 and 10 units unused, and the tick (7-36 units) and the L
job (uncosted: up to 7,762 cycles in the recording; `XB_LD` = 20 is defined and never used) come out of the margin.

**The fix built** (`tree-a`, variants `a1`-`a4`): the field's budget kept in zero page `xb0` (&FB: `xl_mk` and `xr_xk` store it there
instead of `xb`, two bytes shorter; the loader zeroes it); `snd_rx` (page 4, interrupts still off, the sprite bank paged) sets
`xb = xb0 - snd_n` (at least 0) before its `CLI`, and `tb_ch` (low2's last 8 bytes) begins `snd_n` again at `SND_C0` = 8; the tick adds
`SND_CC` = 11 for each channel it ticks (`st_go`, page 2).  So each tail is charged by the last tick's channels (8, 19, 30, 41, 52
units for 0-4: a bound on the measurements), with interrupts off: no timing-neutral cost.  The sprite bank's hot set is the installed
one (4,200 bytes, 39 images).  (A charge in `sp_exec`'s prologue, `a1`/`a2`, cost the hot set an image.  Main memory has no other
room: the free bytes after `SPLOW` are `uilow`'s, `f9_save` and `sv_ctl`, up to `LOW2_ORG`; page 4 had 12, page 2 11, low2 9.)

### 61.4 The cost model against a bound

Every op uncut by a display end, from its decision (`xr_g0`) to its end (`xr_7`), against 64 x the model's units (`xr_ci`, both
records), 136,271 ops (the recording and the bed):
- actual - predicted: median -74 cycles, 90th percentile 600, 99th 1,588, 99.9th 2,598, most 3,898; ratio 99th percentile 1.58 (the
  recording's ops: 1.5-1.64);
- least squares on uncut images: hot 510 an image + 25.9 a byte + about 370 an op; sheet 490 an image + 51 a byte + 87 a column + 445
  an op: the per-byte terms are right; the model lacks the op's own ~400 cycles (costing, the drawn list, the queue), and the spread
  (99.9th percentile of the residual 1,100 hot, 2,200-2,600 sheet) comes from images cut by the bands (`xe_rn`, column runs: up to
  3,400 over) and the sheet's column alignment, which a record's cached cost cannot know (the bands change every field);
- the share of ops the model covers with a margin a record: none 41.8%; +4 units (12/14) 79.3%; +8/+10 93.8%; +12/+20 97.3%; +16/+30
  98.5%; +32 a record 99.88% (its mean over-charge 4,158 cycles an op).

A bound makes ops wait where they now overrun: the tail ends early with time unused, and the bed's throughput falls (61.5).  The
installed model was left as it is.

### 61.5 Splitting ops of 150 units or more (`tree-m`; built, measured, not installed)

**Design.**  In the time rule, an op of `XB_BIG` units or more that the time left does not hold goes to `xp_big` instead of being
drawn at once; the shortcut (`xb` >= 150, the op alone, uncosted) is taken only when both records are hot images (a sheet image may
be 150 or more).  `xp_big` draws in pieces of as many columns as the time left holds (`xp_fit`: `CI_SB` + columns x one column's
cost from `xr_ci`), each by `xe_img`'s own cut (`xp_cut`: `x_wc`, `x_sk`, `x_nc` set, then `xi_c`):
- first the drawn record is taken off from its last column back, its `R_n` shortened after each piece (so it describes exactly what
  is on the screen; the L job draws only those columns);
- when it is empty the wanted record becomes the drawn one (`D_b` flipped, the drawn list's entry with it), its `R_n` the columns
  drawn so far, from the first; the other entry, now the wanted one, holds the engine's mark: the full width in `R_n`, `R_cs` = &FF (no
  cost is: `xr_ci` stops at 254) and `R_f` 0 (so the shortcut never takes it);
- the slot stays dirty; a game write of the slot (`dp_new` clears `R_cs`, a hide clears `R_n`) ends the mark, and the next op is an
  ordinary one, taking off exactly the columns drawn; after the last piece with the mark still there, the mark is emptied and the slot
  is done (`xs_k`), the tail going on with the time left.
3,000 loops in real time: 0 wrong pictures.  Main memory has no room (61.3), so it is in the sprite bank: about 300 bytes with the hooks,
the hot set 4,200 -> 3,887 bytes (93.3% -> 92.4% coverage).  (A first form, a column at a time, `tree-m1`/`t1`: 1-column pieces cost
about 3,200 cycles each, `xi_c`'s set-up, and were preempted often.)

**Measured** (bed screening runs main s101, hfast, load8, still; `tb/tab.sh`):

| build | throughput main / hfast / load8 / still | S frames (still) | held steps main / hfast / load8 | display ends in a tail main |
|---|---|---|---|---|
| installed (`c0`) | 0.705 / 0.455 / 1.228 / 0.720 | 0 | 4,954 / 8,282 / 2,965 | 8,398 |
| split only (`t5`) | 0.680 / 0.409 / 1.287 / 0.693 | 19,473 | 3,460 / 4,621 / 1,210 | 5,517 |
| + tick charged (`t4`) | 0.678 / 0.413 / 1.285 / 0.691 | 20,155 | 2,425 / 3,770 / 696 | 3,881 |
| + budget bounds (`t3`) | 0.671 / 0.408 / 1.260 / 0.693 | 19,447 | 2,115 / 3,391 / 544 | 4,230 |
| + model margin 12/16 (`t2`) | 0.670 / 0.408 / 1.232 / 0.693 | 19,576 | 1,655 / 2,862 / 384 | 3,670 |
| split whatever does not fit (`t6`, `t7`) | as `t5`, `t2` | | | |

- held steps fall by 30-87%, but throughput by 3-10% (load8, saturated, rises 5%); the S class grows several times: a big op now
  shows half done for two or three frames (erase, then draw, at about 170 units a tail against 450 for the op) where it showed one
  torn frame; most display ends left are inside pieces (the piece's model under by up to 1,700-3,200 cycles: the margin is the
  budget's, which a piece fills).
- timing-neutral: `t1` +83.5 cycles a loop (3,145,854,061; the trace identical): the hot set's loss.
- whole recording (`t1`): held steps 224 -> 133.
So the split as specified fails the bar on all three counts and was not installed.  A better order (each piece's columns erased and
drawn together, a wipe rather than a gap) would show the object whole more often, but needs a record with a left cut (a column skip
the L job, `xe_img` and `xr_ci` honour) and a third record state: more bytes still.

### 61.6 The tick charged without the split (`a3`, `a4`; built, measured, not installed)

| | installed (`c0`) | `a3`: tick charged + budget bounds (172/156/118/16/189) | `a4`: tick charged + `XB_ID` 172, `XB_NT` 189 (the rest as installed) |
|---|---|---|---|
| timing-neutral `free_cycles` | 3,136,202,157 | 3,136,205,131 (+0.03 a loop: `st_go`'s adds); trace and `game_time` identical | (as `a3`: the same code) |
| whole recording: held steps | 224 | 182 | 210 |
| ... display ends in a tail | 893 | 843 | 891 |
| ... lag, horizontal / vertical step-fields | 177 / 760 | 136 / 558 | 226 / 701 |
| 8,000 loops: fields | 24,621 | 24,782 | — |
| bed: held steps (12 runs) | 46,285 (12.31%) | 43,919 (11.68%) | 45,393 (12.08%) |
| bed throughput main / osc / vert / load8 / still | 0.714 / 0.754 / 0.696 / 1.228 / 0.720 | 0.706 / 0.747 / 0.685 / 1.229 / 0.715 | 0.709 / 0.747 / 0.688 / 1.206 / 0.715 |
| bed ST frames a 100,000 (main) | 8,175 | 7,982 | 8,057 |

The tick charge works as intended (the ops it would have pushed past display end wait), but an op that waits leaves the tail's end
unused where it used to overrun into the next field's time: the bed loses 0.5-1.6% of its throughput (`still`, with no scrolling, 0.7%:
the charge alone), for a 5% cut in the bed's held steps (19% in the recording's).  That is the same order as the loss that kept `q5`
out in section 59, so neither is installed.

### 61.7 For the user

1. **Where the held steps come from**: in the recording, 224 held steps in 333,040 frames (0.067%); 70% of the display ends that find
   the tail drawing are ops of 150 units or more (big sheet images, 485 of them taken uncosted by the shortcut, which assumes every op
   under `XB_SAFE` and never checks); the bed (12.3% held) 91%.  The tick (fit-tick, 42 / 698), the L job (39 / 8,190, never charged) and
   the model's error (103 / 2,130) are the rest.  The lag: horizontally recovered in 1-4 fields (26 at most) in the recording, only when
   horizontal motion stops; vertically 4-8 (24), with 4-line fields doing most of it.
2. **The non-preemptive tail trades held steps for throughput**: the installed rule's under-estimates (the model, the tick, `XB_SQ`,
   `XB_TV`, the L job) let ops run into display end, which costs a held step but no drawing time; every change that stops them (a
   bound, the charge, a split) leaves time unused and the bed's throughput falls.  Only filling a tail's end with part of an op keeps
   both, and that shows half-drawn objects in more frames (the split's S class).
3. **What would make the split pay**: room for its ~300 bytes outside the sprite bank (main memory is full), and a draw order that
   keeps the object whole (erase and draw a piece's columns together), which needs a column cut in the records.
4. **Cheapest worthwhile change, if a 1% bed throughput loss is acceptable**: `a3` (main memory only; the hot set unchanged; no
   timing-neutral cost): the recording's held steps -19%, its lag -25%.  It is built and measured but not gated.

## 62. The water's surface cyan at every lead-in; the flash with the surface on screen at u < 2 (2026-12-07)

The user's question: "Can we fix the cyan issue?"  The surface line came out blue whenever the lead-in was shorter than 2 us (u < 2):
section 48 had no cyan at u = 1 (the FPGA's lead-in timing only) or on window line 0 at u < 2, section 50 (BG8) lost u = 0's cyan as
well, and section 51 left the flash out at u < 2 with the surface in the window.  Work area `build/min/stage/cy/` (`tree-c0` the
installed build rebuilt byte for byte, `tree-m` the sources, `tree-m3` the build gated and installed, `elk` elkgame's working copy,
`elk-before` its files as they were; `tools/elkrun.mjs` and `tools/water.mjs` the checker and water model, `tools/tagtime.mjs` the
demo's register-write timing comparison, `tools/cyshot.py`; scripts `bld.sh`, `wat.sh`, `leak.sh`, `espan.sh`, `shotrun.sh`, `tn.sh`,
`fullx.sh`, `fxt2.sh`, `gate.sh`, `bedb.sh`, `bedx.sh`, `install.sh`, `docpatch.py`; `shots/`).  Nothing committed.

### 62.1 Why u < 2 had no cyan

- **The lead-in and the blip.**  Every window line starts in a 40-column mode (mode value 7) and goes to MODE 2 at S + 23 + u us
  (the variant `VS2u`), so that its address falls t characters behind (t = (16 - wx) & 7; u = t on the FPGA ULA, t + 1 on the real
  one, 0 when t = 0).  At t = 0 a line would fetch 80 characters, 640 bytes, and a row's last line must end with the address between
  the row's start + 576 and + 639 (the start-of-row latch takes it, truncated to 64 bytes).  So the tail's store at S - 3 us (h ~ 600,
  after the window's last pixel, h 584) is MODE 5 when u < 2: the **blip**, which makes the line's last 2-3 us fetch at the 40-column
  rate (77-78 characters).  For u >= 2 the same store rewrites MW and changes nothing.
- **Where the palette can be written.**  A change for line n must land after line n - 1's window (h 584 = S - 4 us) and before line
  n's (h 128 = S + 31.5 us).  The stores in that span are the tail's (S - 3), the gadget's two ring stores (main memory), MODE 3 (S + 9,
  in the sync), the lead-in mode (S + 15) and the variant (S + 23 + u).  For u >= 2 the water redirects the tail's store to &FE08:
  tail A (line n) cyan, tail B (line n + 1) blue (section 50).
- **Why both tails kept their &FE07 store at u < 2.**  The blip was taken to be needed on every line, and a patched tail runs on 8 lines
  a field (every sixteenth), so neither tail could give it up.  They kept the &FE07 store and signalled through X instead: the tag M5+1
  (bit 0 of &FE07 is unused) on line n, which the u < 2 variant turned into one palette write in line n's lead-in (h ~ 40).
- **Where the time runs out.**  The u = 0 variant has 23 cycles (cycle 41 after S to its `jmp (VRET)`): `cpx #M5+1`, the branch,
  `lda #` and `sta &FE08` (the write at S + 25.5 us, h 40), then a dead `bit &FE09` for timing.  One store, with one fixed value: the
  tag has only two values that are still MODE 5 with the sound on (M5 and M5+1; the other bits are the caps LED, the cassette motor
  and the comms mode), so cyan on line n and blue on line n + 1, two different &FE08 values on consecutive lines, could not both come
  from it.  Section 50 chose blue.  The u = 1 variant writes MW at S + 24 and its tagged path had room for one store too.
- **u = 0, u = 1, window line 0.**  u = 0 (t = 0, wx = 0 mod 8, both ULAs): the tag gave blue on line n, no cyan.  u = 1 (t = 1, wx = 7
  mod 8, FPGA only): the same.  Window line 0 (the surface on the window's first line, class 1): the palette line gives line 0; line 1
  must turn blue through tail B, which at u < 2 had a plain M5 table, so line 0 itself was made blue (the whole window blue, no cyan).
- **The flash** (section 51) needs &FE09's red off on line n and &FE08 blue on line n + 1: two registers on consecutive lines, so at u < 2
  with the surface in the window there was none.
- **How common.**  Of the 16,314 still-window pictures of the whole recording (section 60's run), wx & 7 = 0 (u = 0 on both ULAs) in
  9.7 % and wx & 7 = 7 (u = 1, FPGA only) in 10.6 %: about one field in ten on the real ULA's schedule, one in five on the FPGA's, had a
  blue surface whenever the surface was in the window.  The surface on window line 0 is one surface position in 128 of those.  (The
  recording never has the water on the screen, nor a flash.)

### 62.2 What the blip really needs, and the fix

The latch takes the address **only at the end of a row's last line**; every other line starts again from the latch in its sync
(ULA-NOTES 4: the FPGA's `last_line`, hoglet's description, 0xC0DE's one-line-in-eight capture; elkx the same).  So:
- **u = 1 needs no blip at all**: t = 1 fetches 79 characters, 632 bytes, which the latch truncates to 576 by itself (gen.py's own
  `check_schedules` never modelled a blip for t = 1, and passes it at every phase).  elkgame's new option **`WCYAN=1`** (default 0)
  gives `VA_BY_X` MW for u = 1; the playfield bank's `pw_bbx` is made from `VA_BY_X`, so u = 1's tails are then u >= 2's: cyan, blue,
  the flash and window line 0 exactly as u >= 2.  No code changes, no cycles.
- **u = 0 needs the blip only on tails 7 and 15** (the line-7 tails, in the right margin of a row's last line).  Tails A and B are
  consecutive, so **at most one of them is a line-7 tail**.  The other stores &FE08 (or &FE09: the flash's tail A) as for u >= 2; the
  line-7 one keeps its &FE07 store with the tag M5+1 on its line only, and the u = 0 variant (WCYAN) now has **three tagged paths**,
  chosen by its branch's offset (`vw0br`, written by the playfield bank each field): colour 8 cyan (`vw0pc`, tail A the line-7 one: the
  surface on a row's line 0), &FE09 = &DF, red off (`vw0pf`, the same in a flash), colour 8 blue (`vw0pb`, tail B the line-7 one).
  Window line 0 at u = 0: the palette line cyan, tail B blue (redirected; or tagged if it is a line-7 tail, which cannot happen:
  `pf_y` is always even).
- **The variant's timing**: the untagged path is `beq` not taken and `PADN 3` for `bne` taken and `PADN 2`: its `bit &FE09` at the same
  cycle.  The tagged paths take `beq` (3 cycles, not 2), so the palette store's write cycle is one later, an even cycle, whose 1 MHz
  stretch is one cycle, not two: **the write ends in the same 1 MHz slot as before** (h 40), and `PADN CAL_WT0` (11) brings each to the
  old path's `jmp (VRET)`.  Measured (`tools/tagtime.mjs`, the demo, the installed build against this one at u = 0 for 14 surface
  lines, with and without the flash): every ULA write of lines 28-158 at the same line and h; the tag writes at h 40 as before; exit
  158/8 in every field.
- **The playfield bank** (`pf/water.6502`, `pf/mkpf.py`): the field's kind for u = 0 has the tails' place as well.  `pf_water` works out
  both class codes: `pw_c` (u >= 2: 2 x the class, as before) and `pw_c + 1` (u = 0: 2 x cp, from the new `pw_tcx` by 16 x the class +
  tail B's block: cp 0-3 the class, 4 the surface on line 0 with tail B a line-7 tail, 5 on lines 1-127 with tail A one, 6 with tail B
  one); `pf_haw` takes one (`LDY pw_bbx,X : LDA pw_c,Y` for `LDA pw_bbx,X : ORA pw_c`); the kind's tables (`pw_p8`/`pw_p9`, `pw_cc`,
  `pw_cb`, `pw_sva`/`pw_svb`, the new `pw_t0o`) are filled by cp and the flash, so they stay 32 bytes each (`pw_cb` too: indexed
  `ADC #0` for `ROL`); `pf_hcw` writes `vw0br`'s offset.  Tail B's tag table (M5, M5+1 at the step, M5) is placed by `mkpf.py` on
  residues of its own (the flat M5 table gone); every Y each tail sees, every window start, checked at build time as before.
- Leaks (ULA-NOTES 15.4): no ULA write is added in the display.  A redirected tail writes &FE08 where it wrote &FE07 (the right margin,
  h 600, showing RAM[&7E08] for RAM[&7E07], as u >= 2's since section 50), and the tag's write is made at most once a field (on line n
  or n + 1, h 40) where the installed build made one in every u < 2 field.  elkx's leak audit over 3,000 loops of forced water: writes
  in the fetches 2,816,785 -> 2,816,459 (326 fewer: the tags not needed), with a non-zero byte 1,209,555 -> 1,209,542; left-margin
  &FE08 leaks 18 -> 5.

### 62.3 Cost

| where | before | now |
|---|---|---|
| the window's lines | | **no cycle moved** (every write at its line and h; the tag write in its 1 MHz slot) |
| the u = 0 variant | 32 bytes | 67 bytes (the variants' page: 35 of its spare bytes; the segment still 269) |
| `pf_water` (the long slot) | 324 | 324: +8 cycles (u = 0's class code), -2 (`TXA` for `LDA pw_ti`): `PF_W_PAD` 6 -> 0 |
| `pf_haw` (slot 6) | 96 | 96 (the same instructions' lengths) |
| `pf_hcw` (slot 8) | 164 | 164: the put-backs and patches paired by X and Y (-12), the branch offset (+8): its pad 5 -> 9 |
| slot lengths, JSR to return | 1,171 / 1,273 / 1,235; long 6,815-6,823 | **the same** (espan, the whole recording) |
| bytes | playfield bank 863 free (`pf_end` &BBE0) | 831 (`pw_tcx` 64, `pw_t0o` 32, `pw_cb` -32; &BC00); the sprite bank, GAME, LOWIMG, LOADER, AUX unchanged |
| foreground, interrupt time | | 0 |

### 62.4 What remains

- **Nothing of the colours.**  Cyan at every u on both schedules, on window line 0 too, and the flash with the surface on screen at
  u < 2, each exact.
- **The leak byte** (sections 7, 50.7): the tails' and the tag's writes still take a video slot on a real ULA and show RAM[&7E07..09]
  there (the margins); keeping those bytes zero is the user's open decision of 50.7, unchanged by this.
- **u = 1 without the blip** rests on the FPGA's model and the analytic count (79 characters); u = 1 does not arise on the real ULA.

### 62.5 The tests

- **The forced water** (`WATERAT`, the staged and now installed `min/h/elkrun.mjs`): `DY` may be a list (taken in turn) or `sweep`
  (-2 + 29 k mod 134: every window line and either side); **`WSCHED=0`** runs the FPGA ULA's phase and schedule (elkx `realula 0`,
  `ENG_SCHED` 0, rewritten every loop: a jump's `pf_init` sets 8); the water pictures are counted by u, class and which tail is a line-7
  one (`water by u, class ...`); `WSHOTS` keeps the first two of each kind.  On the FPGA phase the window can stand half a character
  right in elkx (the installed build the same), so the box allows 8 samples more at the right.  The water model (`harness/water.mjs`):
  a bank with `pw_tcx` gives `bg8` 2: cyan for every u, on line 0 too.
- `tools/tagtime.mjs` (the demo, still): every ULA write of the window's lines at u = 0 against the installed build.

### 62.6 The gate (`tree-m3`)

| check | result |
|---|---|
| timing-neutral whole recording (`tn-m3`) against `clip/tn-c12/tn.trace` | **IDENTICAL at all 115,570 loops**; against the oracle variant `clip/otrace-p1b.bin` identical; `game_time` against the installed build's (`ret/tn-p1/gt.bin`) **identical at every loop** (the files byte for byte); `free_cycles` 3,136,202,157, the installed build's exactly |
| real-time whole recording (`fullx.sh m3 snd_rx+7`) | 16,314 pictures, **0 wrong**, 0 gap bytes; 815 displayed, 0 lit outside; every locked field **`pal 29/712 exit 158/8`**; **329,878 fields, the installed build's**; the espan histograms (long 6,815-6,823, 1,171, 1,273 in its four ways, 1,235, 316 / 444) count for count the installed build's; the window's ring digests (`RINGDIG`) byte for byte; 0 stores into low's or the cold area's code (the water is never on screen in the recording) |
| forced water, real ULA (`wat.sh`: `WATERAT="200 20 sweep"`, 8,000 loops; `"200 20 0,1,0,2"`; `"200 1 0"`, 5,000) | 1,366 + 1,303 + 560 water pictures, each line's background checked: **0 wrong** but one picture (loop 1,823 of the sweep: the game moved its level through the field; the installed build fails the same picture the same way); by kind: u = 0 class 2 with tail A a line-7 tail 8, tail B 5, neither 48, class 1 (window line 0) 1; every u from 0 to 8 with every kind; every locked field 158/8 |
| forced water, FPGA ULA (the same with `WSCHED=0`) | the same pictures, 0 wrong but the same one; u = 1: class 2 A7 24, B7 26, N 199, **class 1 (window line 0) 40 + 6 + 2**; u = 0 as above |
| the demo, register by register (`tools/tagtime.mjs`, u = 0, surface on window lines 0-128, plain and with the flash; FPGA phase too) | every displayed line's background as the model (cyan at the surface every time, white above in the flash); every ULA write of lines 28-158 at the installed build's line and h, the tag write at h 40; exit 158/8 |
| leaks (`leak.sh`, 3,000 loops of forced water) | ULA writes in the fetches 2,816,785 -> 2,816,459, with a non-zero byte 1,209,555 -> 1,209,542 (none added) |
| forced flash, water, earthquake (`fxt2.sh m3 "A B C"`) | A 1,102 pictures / 3,674 displayed / 804 sequences, B 241 / 910 / 104, C 610 / 1,266 / 219: **0 wrong**; **flashing pictures A 460 -> 532, C 161 -> 168; sequences where the water left nothing to flash A 345 -> 273, C 76 -> 70** (the flash now shown at u = 0 with the surface in the window; the rest are class 0/1, the window's top under water, as the original); every locked field 158/8 |
| calibration (`gate.sh m3 z1`) | `pcal` every unit way 506, slots 1,171 / 1,273 / 1,235 / 6,821; `pslot_t` 1,040 slots, 0 not of their length; `pstep_t` 2,000, 0 wrong; `pmake_t` 0 wrong; `tcheck` 925 instructions, 0 wrong; `kbtest` 80 tests PASS; `kftest` 0 differences; `ebtest` 20,000, 0 wrong; `lwtest` 842, 0 wrong |
| strict gate | **PASS** |
| playfield | `sim` four ways; `simx` three (every ring byte by EOR &C0), 0 wrong; `sqcheck` 65,536, 0 wrong; `memcheck` only the known accesses; `pftb` nine 20,000-field runs (the new water model: cyan at u = 0): 0 ring errors, 0 wrong pictures, every field 158/8 |
| edge test 305-307 | 0 border-lit, 0 display-mismatched fields, G and g 0 |
| the bed (`cym3`, 50,000 fields a main seed, against `rep1`) | **every report line identical** in all twelve runs (the bed's images differ in the playfield bank only); N1 0, BG 0, lit 0 |
| `world/worldtb.mjs` 20,000 fields | 19,909 fields checked, 0 wrong; 19,700 of 19,700 fields standard; exit 0; the world scroller's binaries rebuilt with the new elkgame are byte for byte as installed |
| save/restore proof (save at 3,000, 300 loops) | the file's checks and six bytes equal; restore against save-and-continue **identical, `game_time` included**; against the run never saved identical but for &0F &10 &A4 &A5 and `game_time` (as before) |
| uiflow (ElkSD; Plus 3 + Plus 1), firstloop, the title | **PASS** both (20 checks each); firstloop EQUAL; the title's wait 400 fields |
| `min/grind/gate.sh` | **GATE PASS** (3,000 loops identical throughout, 56 pictures 0 wrong, 3.22 fields a loop) |
| oracle images | as `min/grind/oracle.md5` |

### 62.7 Screenshots

`build/min/stage/cy/shots/` (`tools/cyshot.py`: the elkx dumps' h 0-639, lines 22-165, red and blue put right, lines doubled and the
whole 2x, nearest neighbour; beside them the BBC original on beebjit, `wa/shots3/bbc-original-water.png`); the same game moment in the
installed build and this one (the forced water's real-time runs are the same game in both: no timing differs):
- `surface-u0-real-before-after-bbc.png`: real ULA, u = 0, tail A a line-7 tail (the tag's cyan);
- `surface-u0-B7-real-before-after-bbc.png`: real ULA, u = 0, tail B a line-7 tail (the tag's blue on line n + 1);
- `surface-u1-fpga-before-after-bbc.png`: FPGA ULA, u = 1;
- `surface-u1-line0-fpga-before-after-bbc.png`: FPGA ULA, u = 1, the surface on window line 0.

### 62.8 Installed

`build/min/stage/cy/install.sh m3` (under `build/min/stage/INSTALL.lock`; it refuses unless the installed images are section 60's
(`cy/base.md5`), the port sources it replaces are those cy copied (`tree-c0`) and elkgame's four files are those cy copied
(`cy/elk-before/`); before-copies in `cy/install-before/` (elkgame's under `elkgame/`), `pf/PF-before-cy.bin`; the installed sources,
elkgame's included, rebuilt afresh give the images byte for byte: `cy/inst-rebuild.txt`).  Also installed: `harness/water.mjs` (and
`build/min/stage/sw/harness-w/water.mjs`, which the work areas' `gtree.sh` copy) and `min/h/elkrun.mjs` (62.5).

| file | md5 |
|---|---|
| `sp/SP.bin` | 763216fafe20649baa4751d833fed401 |
| `build/sp/SP.bin` | 763216fafe20649baa4751d833fed401 |
| `build/min/e/SP.bin` | 763216fafe20649baa4751d833fed401 |
| `pf/PF.bin` | 42b32513a48eb7aa9483c486d3c04f8e |
| `build/pf/PF.bin` | 42b32513a48eb7aa9483c486d3c04f8e |
| `build/min/e/PF.bin` | 0a86b11d52bf732613086f19d8f93ad8 |
| `build/min/e/GAME.rom` | ee85ae8b532a2e1994b9ee7b089bb03d |
| `build/min/e/LOWIMG` | 892c33de04ef1a88b1cd8b4ef296e309 |
| `build/min/e/LOADER.bin` | 812a4ea130def8ea439503b3a6236da6 |
| `build/min/e/AUX.bin` | 43ff1d1e4896a2d34a06883147e4248e |
| `build/min/e/SUPER.bin` | 45c99f8b5f2ca8488bdee8c097d365df |
| `build/min/e/AUXUI.bin` | 11d50043c3ba68b86460c6d17e2d978c |
| `build/min/e/exile-min.ssd` | d162d79402e961f2ed613f046f7c528d |
| `build/sp/SPLOW.bin` | 7e6fc046b0733437996f8bd4f5cb6c28 |
| `build/sp/SPLOW2.bin` | 71f254f0a513efab3ea37aa17b466d8f |
| `min/grind/gate.sh` | 7f941ab766cf81f4db9ac705efc7d048 |

## 63. The earthquake as the engine's shake: the game's flag, an offset made in idle long slots (2026-12-07)

The user's design (verbatim): "I'd just have 'we are doing an earthquake' requested by the game (no actual calculation, just a flag),
and have the engine apply a random +/- 1 h or v offset to the target; arrange this so that this never causes us to use the tail for
drawing, only the long-slot (so effectively only do a move due to an earthquake if we would otherwise be idle and waste the long
slot)".  Two rulings followed during the work: the game's RNG may diverge from the original (so the shudder's R2 calculation and its RNG
call are removed outright, and the oracle variant takes the same change as the new reference); and "never use the tail" means only
that an earthquake must never cause a diagonal (a column step with a tail vertical step) or a double-rate vertical move (a tail vertical
step with a slot vertical step): the ordinary tail work that comes with a long-slot step (the hidden-row copy, the L job's redraws) is
allowed, its cost to be reported.  Work area `build/min/stage/eq/` (`tree-m2` the working sources on section 62's install, `tree-c1`
that install rebuilt byte for byte, `tree-f1` the build gated and installed, `tree-f1n` the same with the shake switched off (the
measurements' control), `tree-oq` the oracle variant; `bld.sh`, `tn.sh`, `qrun.sh`/`qrun2.sh` (lspan runs), `spanstat.py`, `gate.sh`,
`p2b.sh`/`p2c.sh`/`p2d.sh`, `fxt2.sh`, `proof.sh`, `bedb.sh`/`bedx.sh`, `install.sh`, `apipatch63.py`, `sec214.md`; `tools/elkrun.mjs`;
`video/`).  Nothing committed.

### 63.1 The flag: what the game tells the engine

The original (O:6341-6363): while `earthquake_triggered` bit 7 is set, each game loop works out a phase; in the shudder phases (bit 3
of the counter clear) it calls `increment_timers` (the RNG) and writes CRTC R2 = &5A or &5B by its bit 0.  Now (`min/exile.6502`):

- **the shudder path**: `LDA #&80 : STA QK_EQ : STA lw_nq` in place of `JSR increment_timers : AND #1 : ORA #&5A : LDY #2` and the R2
  write.  A is &80 on to `L2619` (the original's A there was &5A/&5B, never read after: `play_sound2`'s inline data follows, and it
  stores A, X, Y in traced bytes, so A had to be the same in the port and the oracle: it is &80 in both);
- **every other loop** goes by `no_earthquake` (the non-endgame path's `LDY #&11 : BNE L2619` became `BPL no_earthquake`, which does
  the same there), which stores `QK_EQ` = A (&10 in the earthquake's quiet phases, 0 after it and before) and, if the last loop
  shuddered (`BIT QK_EQ`: &80, or &40 taken), raises `lw_nq` so that the tail runs once more and brings the window back.  A, X and Y are
  kept; the flags are the next `BIT`'s;
- `min_start` clears `QK_EQ` as before (`QK_R2`'s place, &2F12, renamed: `pf/ipc.6502`); the playfield's `pf_init` clears it too
  (63.2).

The game bank has 38 bytes free (42 before).  The foreground: about 21 cycles more a loop (the timing-neutral `free_cycles`
3,136,202,157 -> 3,138,689,325), the flag's stores and the routed path.

**The oracle variant and the new reference.**  `eq/tree-oq` is section 53's `clip/tree-op3` with the same change on the oracle's side
(the shudder path `LDA #&80` alone; the R2 write and the RNG call gone).  Its trace, `eq/otrace-eq.bin` (115,570 loops, md5
`3ae92d3e905f4fab618b78ae883813f5`, `clip/tools/oracle.mjs` with `OR=eq/tree-oq/build/min`), differs from `clip/otrace-p1b.bin` in
**one byte only, &9B**, at 11,143 loops (every eighth loop from 1,258): `play_sound2`'s caller's return address, which it keeps in
`zp_various_9b`; the oracle's code moved by the change, and tracecmp leaves &9B out (section 14).  So **the first divergence from the
old reference is none, in every byte compared, at all 115,570 loops**: the recording never triggers the earthquake (51.1), the RNG call
removed is never reached, and the game is the same at every loop; (Correction, 2026-12-07: an earlier version of this sentence said the game still completes at loop 114,348.  It does not: on the
oracle and the port the recording never completes the game; see `docs/recording-check.md`.)  The port's timing-neutral trace is identical to both (63.7).  The true oracle (`ORACLE=1 min/build.sh`) changes its binaries
by the same edit: `min/grind/gate.sh` passes with `BOTH=1`, its 300-loop trace md5 as before, and the install records the new binaries
in `min/grind/oracle.md5` (`BLESS=1`).

### 63.2 The engine's shake

All in the playfield bank (`pf/pf.6502`; `pf/eqw.6502`; `min/mkbanks.py`):

- **The tail's entry, `pt_qe`** (the stub's `PF_TAIL`: `pf_frame`'s JSR, which `min/mkbanks.py` reads; it now reads `pf_nf` through
  `pt_qe`'s `JMP pf_tail`): with `QK_EQ` and `eq_m` both 0, `JMP pf_tail`, the tail as before.  Section 55's shudder in `pt_re` (the
  column target one less while `QK_R2` was &5A) is gone (`SEC` again).
- **The aim is the game's target plus the offset `eq_m`** (a move: 0, 1 right, 2 left, 3 down, 4 up).  `eq_fresh` adds `eq_m` to a
  target the game has given and the tail is about to take (`pf_ng`, while `pf_nf` is set: the foreground cannot be writing it then);
  each shake move adds itself to the aim (`eq_add0`).  So whatever the tail's own logic does toward the aim is exactly what it would do
  without an earthquake: the window's distance from the aim is the unshaken window's distance from the game's target, field by field.
  This is why an earthquake can never cause a tail vertical step: the tail's diagonals and double-rate steps are the game's own
  (63.4).
- **The offset wanted, `eq_o`**: when the game says "shudder now" (`QK_EQ` &80; taken by the tail: `LSR` to &40, kept while &40): back
  to the target if the window is off it, else out a move chosen by the engine's own generator (`eq_rnd`: an 8-bit LFSR, `eq_r`, taps
  &B8, never 0) one time in two; none when the game does not shudder (&10, 0).  **The game's RNG is never read.**
- **The decision, `pq_d`/`pq_g`**, after the tail's own work: a shake move only if no move is wanted toward the aim (`pf_req` 0) and
  the tail made no vertical step itself (`pf_tv` 0), that is, only in a field whose long slot would otherwise idle; and only if the
  window is not at `eq_o` already.  The move (back: `eq_inv`, out: `eq_o`) is checked against the grid (`pf_try`) and made `pf_job`, the
  long slot's; the aim moves with it; `eq_m` = `eq_o`.  Game scrolling always has the slot: while the game scrolls, the offset rides on
  its moves (the aim includes it) and changes only in idle fields.
- **The grid**: `pf_want` takes the rectangle wanted from the unshaken window (`pf_try`'s position with the offset's reverse), so a
  shake move across a square's edge moves no rectangle and makes no square again (the first build, which took it from the window,
  remade a column of squares at every such move: about 1,450 more tails making squares in a 2,400-loop forced run).
- **`pf_init`** clears `eq_m` (its variables now reach `pfm_v`'s first byte) and `QK_EQ` (main memory may hold anything there before
  the game's `min_start`: the loaded image has &A9 at &2F12, which a harness or the bed that starts the banks without the game would
  otherwise read as "shudder").

**Rate.**  The game writes &80 once a shuddering loop (2-3 fields), so the window goes out in the first idle slot after one loop's
request (one time in two) and back after the next: 0.67 moves a loop while the game shudders, the window off the target a third of the
time.  The original's R2 was &5A half the time, changing at most once a loop.  The first build chose a random offset at every request
(1.2 moves a loop, two-move changes between directions): halved.

**Where the bytes are.**  The playfield bank had no room left after section 62 (which took the last 32 bytes before the tails' page and
the water tables' gap), so the shake is in the bank's scattered free bytes, none of them in timed code or moving any: `pt_qe` and
`eq_add`'s last piece in the tails' page (&BCCC-&BCFF: `pf_fl` moved to the water variables' gap, `pf/eqw.6502`, before `pw_16x`:
the water's variables move 12 bytes within their page, its timed code does not); `eq_rnd` and `eq_add0` at &BF00; `pq_g` in the engine
segment `PF_G3`; `pq_d` in the 21 bytes of `pfm_v` that this bank never read since the map lookup moved to the fourth bank (section
48); `eq_fresh` in `pf_want`'s own 15 spare bytes (`pf_want` is as long as before, to the byte); `eq_add`'s other pieces in two
alignment pads (before `eng_bs2` and `es_ca`), after `TH_MAPX` and in the six bytes `pt_re` gave up (the water's timed code, `pf_slw`
at &B4F9, is where it was: asserted); `eq_r` and `eq_inv` (whose entry 0 is `eq_o`) after `pf_palfix`.  `eq_add` is linear code, so it
can be cut into pieces joined by `JMP`s; it adds one axis (`pt_dxl OR pt_dyl`, `pt_dxh OR pt_dyh`) at `Y` = 0 (the aim) or 5 (`pf_ng`).
The timed code (the slots, the steps, the water) is byte for byte where it was; only the operands of the moved water variables change.

### 63.3 What a long-slot step brings into the tail, and its cost

- **The column step's hidden-row copy (`cz_`) is the slot's, not the tail's.**  `pf_jcol` (the long slot's column job) copies the
  entering column's rows the strip does not write (`cz_a`, `cz_b`, `cz_c`) and zeroes the leaving column's seven cells (`cz_z`) inside
  the slot, whose length is fixed (6,815-6,823 cycles after a step, as idle).  A shake column step costs the tail nothing for it.
- **The tail that schedules the move** (`pt_qe`, the tail's own work, `pq_d`, `pq_g`: `pf_try`, `eq_add`) and **the tail after it**
  (the stub runs one after every step: `pt_bnd` for the step, `sp_field`'s step and L-job planning).
- **The L job** (`sp_exec`, interrupts on): the sprite redraws in the entering column or the two entering lines.

Measured on a forced earthquake (`FXQUAKE="300"`: `earthquake_triggered` = &80 at loop 300, the game's own earthquake to its end
about loop 1,316; 2,400 loops), `tree-f1` against `tree-f1n` (the same build, the shake switched off):

| run | fields | interrupt-off span a field (window exit to `sp_exec`'s `CLI`), mean | tails with a vertical step of their own | shake moves (`pq_g` tails) |
|---|---|---|---|---|
| timing-neutral, `f1` | 8,475 | 954 | **98** (66 + 32 with a square made) | 1,289 |
| timing-neutral, `f1n` | 8,475 | 645 | **98** (66 + 32) | - |
| real time, `f1` | 8,795 (3.66 a loop) | 1,064 | 62 | 1,121 |
| real time, `f1n` | 8,485 (3.54 a loop) | 686 | 60 | - |
| real time, to `lw_ep` (the drawing included), `f1` / `f1n` | 8,795 / 8,485 | 3,210 / 2,872 | | |

So, per shake move: about **2,080 cycles of interrupt time with I set** (the scheduling tail about 1,740 against a field without a tail's
253, and the tail after it: timing-neutral 2.68 million cycles over 1,289 moves) and about **1,200 more for the L job's redraws** with
interrupts on (real time: 3.71 million cycles of tail and drawing over 1,121 moves, less the first); together about 3,300 cycles, from
the foreground's.  Over the earthquake (1,016 loops) the game runs about 8% slower (0.30 fields a loop more); over the 2,400-loop run,
3.4%.  The timing-neutral fields are the same (8,475) because there the foreground takes no time.  Outside an earthquake: `pt_qe`'s
test, 13 cycles a tail, less `pt_re`'s 6 (section 55's three instructions gone): +7 a tail.

### 63.4 Why the shake never makes a tail vertical step

By construction (63.2): a shake move is made only by the long slot, only when the tail has wanted no move and made none; the aim moves
with it, so the tail never sees a shake move as a move wanted, and every tail step is toward the game's target exactly as without the
shake.  Measured: in the timing-neutral forced runs, where the fields fall at the same marked fetches with and without the shake, the
tails that made a vertical step of their own are **98 with the shake and 98 without**, and the squares made agree as closely (345 and
369 fill tails: the shake's `pf_want` keeps some squares the unshaken window does not reach); and in every protocol sequence (63.6:
the game's target still, so any move is the shake's), **no tail vertical step at all** (`pf_tv` 0 in every field).

### 63.5 The engine API

`docs/engine-api.md`: a header paragraph; the new section 2.14 (the request `QK_EQ` and its values, the reference for later agents,
the engine's pieces, rate, look, cost); 1.1's memory map, 1.2's reads, 1.3's tail row, 2.0.2/2.0.3, 2.2's `PF_TAIL`, 2.12's shudder rows
and data contract, 3.1, 4.1 and 4.6 updated (`eq/apipatch63.py`).

### 63.6 The tests

`eq/tools/elkrun.mjs` (installed as `min/h/elkrun.mjs`: section 62's tool with these changes):
- **`FXQUAKE="FROM [DIRECT]"`**: at FROM the game's own earthquake (`earthquake_triggered` = &80); at DIRECT (and every `EQEVERY` loops
  after, while the game's own earthquake is not on) **the shake's protocol**: with the game's target still (both as `gfx_sync` worked it
  out, `lw_tg`, and as the playfield was last given it, `pf_ng`), the flag as a shuddering loop writes it (`QK_EQ` = &80, `lw_nq`) at
  fields 0, 3, 6 and 9, then as a quiet loop (0, `lw_nq` raised) at field 12, to field 19; each field: the window off the target by at
  most a unit move, no vertical step by the tail (`pf_tv` 0), every still field's displayed picture right (`fxcheck`), and from field 12
  the window back on the target within `EQBACK` (4) fields and staying.  Its fields leave the foreground away from `process_keys`, so
  no flash protocol runs in the same loop;
- the picture check's still test takes the window's aim (the game's target plus `eq_m`) in an earthquake;
- `fxcheck`'s q: 1 when the window stands a unit move off the game's target, 0 on it, -1 when the lead-in is not the window's own;
- `QSHOT="LOOP FIELDS DIR"`: every field's picture and the window's place, offset and flag, for the video.

### 63.7 The gate

On `tree-f1` (logs `eq/tn-f1`, `eq/gate-f1.out`, `eq/gate-f1/`, `eq/p2-f1/`, `eq/proof-f1/`, `eq/fxt-f1{A,B,C}/`, `eq/full-f1/`,
`eq/qt-f1*`, `eq/qf-f1*`, `eq/qe-f1*`, `w1/bed/runs/eqf1-*`):

| check | result |
|---|---|
| timing-neutral whole recording (`tn-f1`) against `clip/tn-c12/tn.trace` | **IDENTICAL at all 115,570 loops** |
| ... against the new oracle variant `eq/otrace-eq.bin` (section 53's exemptions) | **IDENTICAL at all 115,570 loops** |
| ... `game_time` (GTOUT) against the installed build's (`ret/tn-p1/gt.bin`, which section 62 kept) | **identical at all 115,570 loops** (the files byte for byte) |
| ... `free_cycles` | 3,136,202,157 -> 3,138,689,325 (+21.5 a loop: the game's flag) |
| real-time whole recording (`fullx.sh f1 snd_rx+7`) | 16,330 pictures, **0 wrong**, 0 gap bytes; 816 displayed, 0 lit outside; every locked field **`pal 29/712 exit 158/8`**; slot lengths the installed set (long 6,815-6,823, 1,171, 1,273, 1,235, 316 / 444); 0 stores into low's or the cold area's code; interrupts-off span at most 10,968 cycles (section 62: 10,828; 12,416 to display end); display end entered 6976:76,113 7040:249,088 7104:3,306 (as before); 330,178 fields (section 62's 329,878: +0.09%), 2.86 a loop |
| forced, the game's own earthquake, timing-neutral, against the shake switched off (`qt-f1`, `qt-f1n`: `FXQUAKE="300"`, 2,400 loops) | the same 8,475 fields; **tails with a vertical step of their own 98 and 98**; 1,289 shake moves; interrupt-off span 954 against 645 cycles a field (63.3) |
| ... real time (`qf-f1`, `qf-f1n`; `qe-f1*` to `lw_ep`) | 3.66 against 3.54 fields a loop; 129 and 354 pictures against the map, 0 wrong in both (the shaken window is at its aim less often for two loops running, which the check waits for) |
| forced flash with the water (`fxt2.sh f1 A`: `WATERAT="200 300 64" FXFLASH="210 7"`) | 1,100 pictures against the map, 0 wrong; 3,678 displayed under their own field's state, **0 wrong** (489 flashing); 803 sequences, 0 wrong; every locked field 158/8 |
| forced earthquake, protocol and game (`B`: `FXQUAKE="3000 250" EQEVERY=40 FXFLASH="2000 37"`) | 589 pictures, 0 wrong; 1,968 displayed, **0 wrong** (257 shaken, 103 flashing); **the shake's protocol: 66 sequences, 0 wrong, 63 shook, 223 window moves, no tail vertical step, back on the target in the field the flag cleared in all 66**; 97 flash sequences, 0 wrong; every locked field 158/8 |
| forced earthquake with the water (`C`: `WATERAT`, `FXQUAKE="3000 250" EQEVERY=40`, `FXFLASH="1000 23"`) | 760 pictures, 0 wrong; 2,483 displayed, **0 wrong** (268 shaken, 143 flashing); **protocol 67 sequences, 0 wrong, 63 shook, no tail vertical step, back in the field the flag cleared in all 67**; 218 flash sequences, 0 wrong; every locked field 158/8 |
| calibration (`gate.sh f1 z1`) | `pcal` slots 1,171 / 1,273 / 1,235 / 6,821; `pslot_t` 1,040 slots, 0 not of their length; `pstep_t` 2,000, 0 wrong; `pmake_t` 0 wrong; `tcheck` 925 instructions, 0 wrong; `kbtest` 80 tests PASS; `kftest` 0 differences; `ebtest` 20,000, 0 wrong; `lwtest` 842, 0 wrong |
| strict gate | **PASS** |
| playfield | `sim` four ways (tail 226-9,711 cycles); `simx` three against section 62's BG8=0 build (`cy/tree-z1`): 0 wrong, every ring byte by EOR &C0; `sqcheck` 65,536, 0 wrong; `memcheck` only the known accesses (`QK_EQ` read and written by the tail now on its list); `pftb` nine 20,000-field runs: 0 ring errors, 0 wrong pictures, every field 158/8 |
| edge test 305-307 | 0 border-lit, 0 display-mismatched fields, G and g 0 |
| the bed (`eqf1`, 50,000 fields a main seed) against section 62's (`cym3`) | **N1 0, BG 0, lit 0 in every run**; loops (throughput): main 30,864 (30,881), osc 3,603 (3,603), hfast 2,191 (2,194), vert 3,537 (3,536), part 4,038 (4,036), follow 3,556 (3,556), load16 1,518 (1,515), load8 2,707 (2,634), still 5,636 (5,636); wrong frames within 1% (S, SL, ST as before) |
| `world/worldtb.mjs` 20,000 fields | 3,981 pictures, 0 wrong; 19,700 of 19,700 fields standard, exit 0 |
| save/restore proof (save at 3,000, 300 loops; `proof-f1`) | restore against save-and-continue **identical, `game_time` included**; against the run never saved identical but for &0F &10 &A4 &A5 and `game_time` (as before) |
| uiflow (ElkSD; Plus 3 + Plus 1), firstloop, the title | **PASS** both (20 checks each); firstloop EQUAL; the title's wait 400 fields |
| `min/grind/gate.sh` (`BOTH=1`: the oracle's binaries changed by design) | **GATE PASS** (oracle trace 300 loops md5 right; 3,000 loops identical throughout, 56 pictures 0 wrong, 3.22 fields a loop) |
| oracle images (`ORACLE=1`) | changed by the shudder's edit (EXL `958c2544…`, EXH `73f94ad4…`; EXC, EXMC as before): recorded in `min/grind/oracle.md5` at the install |

### 63.8 The video

`build/min/stage/eq/video/quake-port-vs-bbc.mp4` (960 x 248, 25 frames a second, H.264 main, `+faststart`, 6 s, 125 KB): the
Electron port (elkx, every other field from loop 491, the game's earthquake set at loop 490, where the recording stands still in the
ship for 137 loops) beside the BBC Micro (beebjit) running the same game logic built for the Model B (the true oracle, `build/min/o`,
whose earthquake writes CRTC R2 as the original does: one frame a game loop, R2 as the shudder last wrote it, read at its `STY &FE00`).
Same scene, same scale (a microsecond 16 pixels before the scaling, a field line 2).  The enhanced original's own disc follows another
playthrough (the stimulus and the recording part at sample 250), so the oracle is the one that shows the same moment.  Tools:
`video/oraclevid.mjs` (beebjit captures), `video/compose.py` (frames), `video/bbcvid.mjs` (the same for the enhanced original's disc);
`video/port-fields.txt` (each field's window, target, offset and flag); `video/quake-frame4.png`.

### 63.9 Installed

`build/min/stage/eq/install.sh f1` (under `build/min/stage/INSTALL.lock`; it refuses unless the installed images are section 62's
(`eq/base63.md5`) and the port sources it replaces, `min/h/elkrun.mjs` included, are those eq copied (`tree-c1`); before-copies in
`eq/install-before/`; the installed sources rebuilt afresh give the images byte for byte, `eq/inst-rebuild.txt`; then

Sources: `min/exile.6502`, `min/gfx.6502`, `min/mkbanks.py`, `pf/ipc.6502`, `pf/pf.6502`, `pf/water.6502`, `pf/eqw.6502` (new),
`pf/memcheck.py`; the tool `min/h/elkrun.mjs` (63.6); `min/grind/oracle.md5`.  elkgame is not changed.

| file | md5 |
|---|---|
| `sp/SP.bin`, `build/sp/SP.bin`, `build/min/e/SP.bin` | 763216fafe20649baa4751d833fed401 (unchanged) |
| `pf/PF.bin`, `build/pf/PF.bin` | 18cd84d16fe188d9d90cce50775079d9 |
| `build/min/e/PF.bin` | db620157b496d9fbe8422b704352e8b5 |
| `build/min/e/GAME.rom` | 6fd38817b51ac97bb5382a7ce5d262d9 |
| `build/min/e/LOWIMG` | 751fc9cb5f8aa9574b35fa70eb047aa9 |
| `build/min/e/LOADER.bin` | 746bc96b871874acba9409417f256591 |
| `build/min/e/AUX.bin` | 43ff1d1e4896a2d34a06883147e4248e (unchanged) |
| `build/min/e/SUPER.bin` | 45c99f8b5f2ca8488bdee8c097d365df (unchanged) |
| `build/min/e/AUXUI.bin` | 68d77bbdc7cb20c1c724727cd8fc5667 |
| `build/min/e/exile-min.ssd` | 9e1368e96f01259c1abc2a38034adc5e |
| `build/sp/SPLOW.bin`, `build/sp/SPLOW2.bin` | 7e6fc046b0733437996f8bd4f5cb6c28, 71f254f0a513efab3ea37aa17b466d8f (unchanged) |
| `min/grind/oracle.md5` | EXL 958c2544ed7e48d90928e3691e2b2148, EXH 73f94ad41b3a7640fdb090561ebe237f, EXC b32ef024b8173b8a26182b278d3d77df, EXMC a54a2cba103997c9de13d1f31fdcb67a |
| `eq/otrace-eq.bin` (the new comparison reference) | 3ae92d3e905f4fab618b78ae883813f5 |

### 63.10 For the user

- **The flag**: the game writes `QK_EQ` once a loop: &80 "shudder now" in the shudder phases, &10/0 otherwise; nothing else.  The
  original's R2 calculation and its RNG call are gone, in the port and the oracle variant (the new reference `eq/otrace-eq.bin`); the
  recording is unaffected (no earthquake in it): identical in every compared byte, and it still completes.
- **The shake**: ±1 column or ±1 vertical step (2 lines), out one time in two at each shudder request, back at the next; by the engine's
  own generator; made only in long slots that would otherwise idle; never a tail step, a diagonal or a double-rate step for it (proved by
  the counts and the protocol); the window back on the game's target in the first idle field after the shudder stops (in every
  protocol sequence, in the field the flag cleared).
- **Its cost**: a shake move costs a long-slot step's ordinary work: about 2,100 cycles of tail and 1,200 of L-job redraws, 8% of the
  game's speed while the earthquake shudders, nothing outside it but 7 cycles a tail and 21 a loop.  The column step's hidden-row copy
  is in the slot (no tail time).
- **Gaps**: objects wholly inside the entering column or two lines and outside Exile's own view are not drawn there (as section 55's
  shudder, and as the BBC shows nothing there); a jump during an earthquake starts the window unshaken (`pf_init` clears the offset).

## 64. Clock Signal's Electron sound: the period fixed in the fork, the emulators rebuilt (2026-12-07)

Section 47.5 found that Clock Signal's Electron sound generator had the wrong period and left it unused, fixed only in a private build
(`sfx/elkx/SoundGeneratorFix.cpp`).  This section fixes it in Clock Signal and rebuilds the emulators.  Work area `build/min/stage/clksnd/`
(`bare.py`, `unit.cpp`, `raw.cpp`, `meas.py`, `fxcap2.py`, `cmpfx2.py`, `tn.sh`, `sndfix.patch`; `tn-old/`, `tn-new/`).  Nothing committed here.

**The bugs** (`Machines/Acorn/Electron/SoundGenerator.cpp`; the generator makes 250 kHz samples, 4 us each):
- the half-period was S x 4 + 1 samples, (16 S + 4) us: 125 kHz at S = 0, and every note sharp, by 8.1% at S = 9 down to 0.3% at
  S = 255.  The ULA toggles every (S + 1) x 16 us (`~/electron-audio` README).  The half-period is now (S + 1) x 4 samples.
- every sound on/off change (`&FE07`) reset the counter, and the counter stopped while sound was off.  On the ULA the counter is
  locked to the video and runs on; sound mode only holds the output low (the README's trip leaves the rest of a tick sounding).
  The counter now runs on through both.  A divider change also reduces the counter modulo the new period, so a shorter period
  cannot give one sample above the volume range.
- **The "2.2 times too many samples" was not a Clock Signal bug.**  The headless harness never flushes the audio queue until
  `wav` starts, so the first capture also held all the audio queued since the boot (up to 1,000 queue entries, about 8 s).
  If you drain the queue first (`wav x; wavend; wav real`), you get exactly 48,000 samples a second (to the 1,024-sample buffer).

**The fork**: branch `electron-sound-period` of ebenupton/CLK, commit 79f5b9fca, one commit on `main` (the fork has no `master`), pushed.
Merging it into `main` is a fast-forward.  The file is the same on `elk-headless`, which elkgame's submodule follows, so the commit
cherry-picks onto that branch cleanly.

**The local emulators**: everything links `~/elkgame/build-emu/libclkcore.a`, built from the submodule `~/elkgame/emu/clk`
(`elk-headless`, 911dcf9).  The patch is applied to the submodule's working tree (uncommitted; `git -C ~/elkgame/emu/clk diff`).
Then `cmake --build build-emu` rebuilt only `SoundGenerator.cpp` and relinked `elkh` and `elkview`.  Relinked: `elkemu/elkx`, `build/min/elkx`
(`min/h/mkelkx.sh`, its source byte for byte as before) and `sfx/elkx/elkx` (from its own `elkx.cpp`, now without `SoundGeneratorFix.cpp`;
`mkelkx-snd.sh` no longer runs, because its first patch no longer matches `elkemu/elkx.cpp` after section 52).  The before-copies are next to
each binary as `*.pre-sndfix`.  Not rebuilt: `autoplay/pin/elkx` (frozen), and the private TN, bed and edgetest emulators (they keep the old
library until they are next built).

**Checks**:

| check | result |
|---|---|
| unit (fork's `main` code: generator + PullLowpass, 48 kHz), S = 9, 19, 49, 124, 255 | 31,250 / (S + 1) Hz within 0.01% (before: +8.1% .. +0.3%); 239,616 samples in 5 s (48,000/s to the buffer) |
| generator's raw run lengths, S = 0, 1, 9, 255 | exactly (S + 1) x 16 us (before: 4, 20, 148, 4084 us); phase kept through a sound-off gap |
| whole machine (sfx elkx, BASIC writes `&FE06`, 250 fields) | same frequencies within 0.01%; 48,000 samples/s once the queue is drained |
| the 40 effects alone (tree-s8, `fxcap2.py`): CLK's speaker against section 47's ULA model (`render_ula.py`, same sndlog), 352 single-divider frames | pitch error median 4.1 cents (before 45.0), 95th percentile 38 (before 135); spectral correlation 100-4000 Hz median 0.999 (before 0.927).  Squeal: 0.0 cents, 1.000 (before 135 cents, -0.03); door lock: 1.4 cents, 0.998 (before 55 cents, 0.71).  The residual is the 50 Hz frame resolution on low notes |
| timing-neutral run of the installed build (eq/tree-f1), s43's TN emulator against the same rebuilt on the new library | traces and `gt.bin` byte-identical; `free_cycles` 3,138,689,325 in both, as `eq/tn-f1`; tracecmp against `clip/tn-c12`: IDENTICAL at every loop |
| `world/worldtb.mjs` 20,000 fields | 19,909 fields checked, 0 wrong; 3,981 pictures, 0 wrong; 19,700 of 19,700 fields standard; exit 0 |
| section 47's capture path (`fxcap.py`, sndlog + `render_ula.py`; `wav`) | sndlog and WAVs byte-identical before and after (effects 3, 14); `wav` gives the right pitch |

So Clock Signal's own speaker output (`wav`) can now be used for listening.  `render_ula.py` remains the reference model.

## 65. The player never shown half drawn: drawn first, the tail's budget charged, the player's op with a margin (2026-12-07)

The user's decision ("Draw it first and charge the budget correctly"): the player is never shown half drawn.  (1) The player's slot
drawn first (already so since section 60).  (2) The budget charged correctly: the sound tick, the L job (never charged: `XB_LD` defined,
unused), and the constants `XB_SQ`, `XB_TV` that section 61 found were not bounds.  (3) The player's op given a safe margin, so that it
starts only when it is sure to finish before the next display end, else it waits a field, whole; calibrated so that it never straddles
a display end in the whole recording or the bed.  (4) The rule "an op of 150 units or more is drawn at once" not to let the player's op
straddle; report how often it is that big and decide.  (5) The other slots' rule as installed, but for the corrected charges.  Judged on
the real-time measures (fields a loop on the 8,000-loop profile and the whole recording, sprite latency, held steps and their lag,
half-drawn frames), the bed's figures reported as such.  Work area `build/min/stage/pm/` (`tree-pmg` the sources, `tree-f5` the build
gated and installed, `tree-c2` section 63's install rebuilt byte for byte; `tools/evan.py` section 61's event log analysis with the
player's figures, latency and the L job; `tools/cal.py`, `joint.py`, `lj.py`, `summ.py`; `install.sh`; `docs/apipatch65.py`).
Nothing committed.

### 65.1 What was found on the way

- **The player's ops** (whole recording, installed build): 40,722; the model `xr_ci` (both records) median 82 units, 99th percentile
  150, at most 207; the op's time from its decision to its end at most 11,680 cycles.  Its error (actual - 64 x model) depends on how
  `xe_img` draws the images: **both drawn whole** (hot, every row held: the fast path; 80% of the player's ops) at most 1,418-1,624
  cycles; **either drawn column by column** (a sheet image, or rows the bands cut: `xi_g`, `xe_rn`) at most 3,734-4,050.
- **The budget's own error**: with the tick and the L job charged, the time to the next display end at the player's decision less 64 x
  `xb` is at least -205 cycles in the `XB_ID` class (171 was not quite a bound either), -5 in `XB_ST`'s; `XB_SQ` and `XB_TV` were far
  under (+617, +893 at the old values less the charges).  So `XB_ID` 171 -> 168, `XB_ST` 156 -> 154, `XB_SQ` 134 -> 124, `XB_TV` 42 -> 24,
  `XB_NT` 179 -> 189 (section 61 measured 12,307 cycles at least).
- **The L job** (9,807 jobs, the recording and two bed runs): its time depends on the records' columns more than on their bytes (a
  strip of a 7 x 9 hot image 5,947 cycles against a model of 36 units): drawn column by column through `xe_cut` at about 500-850 cycles
  a column.  `XB_LD` 8 + 8 a column + the record's `xr_ci` units, a record drawn, bounds every one (the worst 1.8 units over).
- **A display end during the tick or the L job** went unnoticed: the tail's `xr_pre` was taken after both, so the next op was costed
  against a budget already spent.  Now the frame-only field's stub zeroes `xb`.
- **A tail that ends with no work** (`xr_q`) left `xb` as it was: a following field with no `sp_field` took that (charged again by its
  tick, down to 0 in 104,335 tails of one run).  Now every tail's end leaves `XB_NT` for such a field, as `xr_w` and `xr_x` did.
- **The tick charged before it ran** (section 61's `a3`: the last tick's channels) is not a bound when a sound starts; charged after
  it, by the channels it ticked (owed ticks included), it is.
- **Waiting for a fitting tail can starve**: a player's op whose images are cut by the bands costs about 82 + 66 = 148 with its margin,
  and a field with a step prepared offers 154 - 8 (a silent tick) = 146: while the window scrolls with sound on, it never fits.  An
  unbounded wait gave latencies of 127 frames (`p3`); a hard limit of 4 tails (`p5`) made 557 straddles.  The rule installed relaxes the
  margin after 6 tails and draws at once after 25 (65.2).
- **Cost of the code**: every byte of the sprite bank is a byte of the hot set (sections 59, 61).  The first form (tick charge in main
  memory, the margin's classification on every op) cost 0.8% of the 8k profile's fields; the charge moved into the sprite bank (main
  memory is 1 MHz) and the classification done only when the larger margin does not fit brought it to 0.4%.

### 65.2 What was built (`tree-pmg`; the build `f5`)

**The charges** (every slot):
- `xb` moves to zero page &FB (the sprite bank's `xb`; free: plan 47.4's watch of &F1-&FB).
- **The tick**: `st_go` (page 2) adds `SND_CC` 11 (or 12, the carry) to `snd_n` (&E2) for each channel the tick ticks; `sp_exec`, after
  `JSR SND_RX`, with I set for 25 cycles: `xb` = `xb` - `snd_n` (at least 0), `snd_n` = `SND_C0` 8.  (Section 61's measurements: no
  channel at most 476 cycles, each channel at most 680 more.)
- **The L job**: after `xl_run`, for each record it drew: `XB_LD` 8 + 8 x its columns + its `xr_ci`, `xb` at least 0.
- **A frame-only field** (display end finding the tail drawing): `lw_nst` calls `pm_nst` (page 1, 8 bytes, in place of its `INC LW_PRE`):
  `LW_PRE` counted and `xb` zeroed; an op under way then sets it at its end as before (`XB_NT` less its cost).
- **The constants**: `XB_ID` 168, `XB_ST` 154, `XB_SQ` 124, `XB_TV` 24, `XB_NT` 189; every tail's end leaves `XB_NT`.

**The player's op** (slot 0, taken first by every tail):
- always costed (the `XB_SAFE` shortcut is the ring's only); its cost = the model + `XB_PM` 28 if both images are drawn whole, + `XB_PMC`
  66 if either is drawn column by column (`pm_ct` makes `xe_img`'s own test against the bands: hot, its first line from the origin under
  256, its rows within `x_as`..`x_ae`); the classification is skipped when the model + 66 fits (`pm_mg`);
- **drawn if the cost is under `xb`**, `xb` less that cost; else it waits for the next tail (the slot dirty, `W_w` kept: `xr_x` does not
  clear it while `D_c,0` is set) and **this tail goes on with the ring**, under the ring's own rule;
- **an op that fits no tail** (cost with the margin `XB_PMX` 182 or more: more than `XB_NT` less the least tick) is drawn at the head of a
  tail with `xb` >= `XB_PMW` 181 (no step prepared, a silent tick, no L job: the most any tail has); it is the only way to draw it whole
  if it can be at all (its time is often well under its cost: the margin is a maximum);
- **the waits are bounded** (`pm_n` counts them; `pm_dc`): after `XB_PWN` 6 tails the margin is `XB_PMR` 10 less (the recording's 99.9th
  percentile of the margin needed is 16 and 53 against 28 and 66), after `XB_PWX` 25 tails the op is drawn at the head of the tail
  whatever its time.
- The margins are calibrated so: the margin each op needed, its own error and its own budget error together ((actual - time to display
  end) / 64 + `xb` - model): at most 20.1 (whole) and 59.8 (cut) in the whole recording (`f5`), 23.5 and 50.4 in the bed's 12 runs; the error alone at most 25.4 and 63.3 (the recording), 22.2 and 41.3 (the bed,
  section 60's build).

**The other slots**: as installed (an op over `xb` waits with those after it; one of 150 units or more is drawn at once; one alone in its
tail with `xb` >= 150 is not costed), with the corrected `xb`.

Bytes: the sprite bank's code about 230 bytes more (`HOTBYTES` 4,200 -> 3,968: 37 hot images of 3,740 bytes, the installed 39 of 3,963;
the recording's plotted bytes the hot set covers 93.3% -> 92.5%); main memory 8 bytes in
page 1 (`pm_nst`; page 1's foot now ends &017E, under section 58's ASSERT), `lw_nst`'s `INC` replaced by the `JSR`, the loader 6
bytes.  `GAME.rom`, the playfield bank, AUX and SUPER byte for byte as installed.

### 65.3 Measured: real time (the judgement)

Whole recording in real time (115,570 loops, section 61's event log; `ev-c2` the installed build, section 63's, `ev-f5` this one) and the
8,000-loop profile:

| measure | installed (`c2`) | `f5` |
|---|---|---|
| fields a loop, 8k profile | 3.079 (24,635 fields) | 3.092 (24,739: **+0.42%**) |
| ... foreground + tail drawing a loop (8k) | 29,506 + 6,724 | 29,506 + 7,031 (`prof-f5`: the player's costing and classification ~210, the tick's charge 90, the hot set's loss) |
| fields a loop, whole recording | 2.8839 (333,296 frames) | 2.8939 (334,448: **+0.35%**) |
| **half-drawn frames involving the player** (display ends inside a player's op) | **320** | **55** (44 ops that fit no field, 11 drawn after 25 waits; 0 of the 37,170 that fitted, 0 of the 230 drawn with the relaxed margin) |
| half-drawn frames, the other slots | 522 | 668 (their rule as installed: 498 by the uncosted shortcut, 154 drawn at once at 150 units or more) |
| display ends in a tail, all causes | 893 | 767 (big 218, uncosted 498, L 29, dispatch 15, fit-tick 6, fit 1) |
| held steps | 220 (0.066% of frames) | **70** (0.021%) |
| lag of the held steps, horizontal: moves lost / step-fields / recovery p90 | 84 / 228 / 4 fields | 25 / 125 / 16 fields |
| ... vertical | 143 / 767 / 7 fields | 60 / 456 / 11 fields |
| player latency, frames from dirty to first shown: mean / p99 / p99.9 / most | 2.059 / 3 / 10 / 57 | 2.355 / 8 / 26 / 30 |
| other slots' latency | 2.075 / 3 / 4 / 12 | 2.179 / 4 / 7 / 17 |
| ops that waited a tail | 2,319 | 14,638 |
| timing-neutral `free_cycles` (the tail counted as foreground) | 3,138,689,325 | 3,139,033,587 (+2.98 a loop) |

The waits hand time back to the game, as the user said; the slower fields a loop come from the code itself (about 300 cycles a loop of
tail drawing: the player's op always costed and, when the larger margin does not fit, classified; the tick's charge; 223 bytes less hot
set, 39 -> 37 hot images).

### 65.4 The bed (50,000 fields a main seed, 12 runs; section 61's event log)

The bed's figures (its frame oracle and throughput; 50,000 fields a main seed, 12 runs, the installed build `pmc2` against `pmf5`):

| run | throughput c2 -> f5 | latency (request to frame) p99 / most | ST a 100,000 frames | S a 100,000 |
|---|---|---|---|---|
| main (4 seeds) | 0.713 -> 0.706 (-1.0%) | 7 / 88 -> 9 / 200 (cap) | 8,190 -> 7,077 | 8,277 -> 9,182 |
| osc | 0.753 -> 0.739 (-1.9%) | 7 / 48 -> 9 / 55 | 10,175 -> 9,063 | 7,768 -> 8,524 |
| hfast | 0.455 -> 0.451 (-0.9%) | 8 / 16 -> 12 / 71 | 24,580 -> 24,155 | 6,294 -> 6,679 |
| vert | 0.696 -> 0.676 (-2.9%) | 7 / 36 -> 11 / 66 | 12,722 -> 11,608 | 25,018 -> 26,825 |
| part | 0.693 -> 0.682 (-1.6%) | 6 / 30 -> 9 / 45 | 7,135 -> 6,540 | 6,884 -> 7,608 |
| follow | 0.751 -> 0.766 (+2.0%) | 6 / 200 -> 9 / 200 (both the cap: section 60's bookkeeping case) | 12,616 -> 9,319 | 6,594 -> 7,643 |
| load16 | 1.358 -> 1.413 (+4.1%) | 9 / 31 -> 9 / 31 | 18,084 -> 14,259 | 4,124 -> 5,403 |
| load8 | 1.248 -> 1.271 (+1.8%) | 8 / 54 -> 8 / 42 | 13,058 -> 8,805 | 3,033 -> 3,845 |
| still | 0.720 -> 0.716 (-0.6%) | 4 / 7 -> 5 / 7 | 9,929 -> 10,077 | 0 -> 0 |

**N1, BG and lit 0 in every run, both builds.**  From the event log (12 runs): held steps 12.32% -> 8.63% of frames; lag step-fields
horizontal 233,504 -> 174,493, vertical 264,799 -> 169,044; display ends in a player's op 16,706 -> 8,613, in the others' 51,743 ->
49,603.  The bed's player (slot 0) often holds the largest sheet images (8 x 32 bytes): 5,256 of its 14,859 ops (35%) cost 182 or more
with the margin, and 4,349 of the 4,361 player straddles are those (4,067 drawn at the head of a tail with the most time and still too
long; 282 after 25 waits); 12 after 25 waits; none of the 9,490 that fitted or the 64 drawn with the relaxed margin.  The player's
latency (event log, frames from dirty to first shown) mean 3.25 -> 5.89, most 98 -> 78; the others' mean 3.26 -> 3.86, most 208 -> 217
(main seed 102's request of 200 fields or more, the report's cap, is a ring slot: slot 9, not reached in 157 tails while the ring
ahead of it waited, under its rule as installed with the honest charges; not the player).

### 65.5 The player's op of 150 units or more, and what is left

- **How often the player's op is that big.**  By the model alone (150 units or more, the old exception): 288 of 37,994 player ops in the
  whole recording (0.76%; installed build 511 of 40,702), 4,969 of 14,859 in the bed.  With the margin, cost 182 or more (more than any
  tail can hold): 561 in the recording (1.5%), 5,256 in the bed (35%: its player is often an 8 x 32 sheet image).  Their real time is
  often far under their cost (the margin is a maximum, the sheet model a large over-estimate): in the recording 512 of 549 drawn at the
  head of a full tail finished before display end.
- **The choice**: such an op can be drawn whole only if a tail can hold it, and the most a tail holds is a field with no step, a silent
  tick and no L job (`xb` 181).  So it waits for that tail (not "drawn at once" in whatever tail it meets, as the old exception did), and
  after 25 tails it is drawn at the head of the next anyway: never drawing the player is not an option, and splitting it needs the column
  pieces of section 61.5, which cost the hot set and throughput and show it half drawn for longer.
- **What is left**: the whole recording, 55 player half-drawn frames (installed: 320): 37 + 7 truly over a field's time, 11 drawn after
  25 waits (`XB_PWX`; a longer limit trades latency for these: with no limit, `p3`, the player's latency reached 127 frames); the bed,
  4,361 (installed: 7,777), all ops over a field or forced.  No player's op that the rule judged to fit straddled, in the recording or
  the bed.

### 65.6 The gate (`f5`)

| check | result |
|---|---|
| timing-neutral whole recording (`tn-f5`) against `clip/tn-c12/tn.trace` | **IDENTICAL at all 115,570 loops**; against the oracle variants `clip/otrace-p1b.bin` and section 63's `eq/otrace-eq.bin` identical; `game_time` identical at every loop to `ret/tn-p1/gt.bin` (the reference section 63 kept) |
| ... `free_cycles` | 3,139,033,587 against section 63's 3,138,689,325: +2.98 a loop (the timing-neutral emulator counts the tail as foreground) |
| real-time whole recording (`fullx.sh f5 snd_rx+7`, the installed checker `min/h/elkrun.mjs`) | 16,293 pictures, **0 wrong**, 0 gap bytes; 814 displayed, 0 lit outside; every locked field **`pal 29/712 exit 158/8`** (329,698); slot lengths exactly the installed set (long 6,815-6,823, 1,171, 1,273, 1,235, 316 / 444); interrupts-off span at most 10,906 (section 63: 10,968); display end entered 6976:76,212 7040:250,134 7104:3,268; 331,285 fields, 2.87 a loop |
| calibration (`gate.sh f5 z1`) | `pcal` every unit way 506, slots 1,171 / 1,273 / 1,235; `pslot_t` 1,040 slots, 0 not of their length; `pstep_t` 2,000, 0 wrong; `pmake_t` 0 wrong; `tcheck` 925 instructions, 0 wrong; `kbtest` 80 tests PASS; `kftest` 0 differences; `ebtest` 20,000, 0 wrong; `lwtest` 842, 0 wrong |
| forced flash, water, earthquake (`fxt2.sh f5 "A B C"`, the installed checker) | A 1,095 pictures / 3,673 displayed / 802 sequences, B 555 / 790 / 107, C 579 / 1,406 / 217: **0 wrong**; shudders checked 165 / 102 / 174; every locked field 158/8.  (A first run with section 62's copy of the checker reported one wrong shudder sequence in B and C: that copy predates section 63's shake) |
| strict gate | **PASS** |
| playfield (the bank as installed) | `sim` four ways; `simx` three, 0 wrong; `sqcheck` 65,536, 0 wrong; `memcheck` only the known accesses; `pftb` nine 20,000-field runs: 0 ring errors, 0 wrong pictures, every field 158/8 |
| edge test 305-307 | 0 border-lit, 0 display-mismatched fields, G and g 0 |
| the bed (`pmf5`, 12 runs) | **N1 0, BG 0, lit 0 in every run** (65.4) |
| `world/worldtb.mjs` 20,000 fields | 19,700 of 19,700 standard, 3,981 pictures 0 wrong, exit 0 |
| save/restore proof (save at 3,000, 300 loops; `proof-f5`) | the file's checks and the six bytes equal; restore against save-and-continue **identical, `game_time` included**; against the run never saved identical but for &0F &10 &A4 &A5 and `game_time` (as before) |
| uiflow (ElkSD; Plus 3 + Plus 1), firstloop, the title | **PASS** both; firstloop EQUAL; the title's wait 400 fields |
| `min/grind/gate.sh` (`ROOT=tree-f5`) | **GATE PASS** (oracle binaries unchanged, oracle trace md5 right, 3,000 loops identical throughout, 56 pictures 0 wrong, 3.24 fields a loop) |
| oracle images | as `min/grind/oracle.md5` |

### 65.7 Installed

`pm/install.sh f5` (under `build/min/stage/INSTALL.lock`).  It refuses unless the installed images are section 63's (`pm/base2.md5`;
section 64, Clock Signal's sound, changed no image) and the sources it replaces are `tree-c2`'s.  Before-copies are in `pm/install-before/`
(the seven sources, `sp/SP.bin`, `build/sp`, `build/min/e`, both docs) and `sp/SP-before-pm.bin`.  The installed sources, rebuilt afresh,
give the images byte for byte (`mksp: 37 hot images of 26 pairs (3740 bytes)`; `pm/inst-rebuild.txt`).  Files changed: `sp/dx.6502`,
`sp/sp.6502`, `sp/mksp.py` (`HOTBYTES` 3,968), `min/low2.6502`, `min/snd.6502`, `min/sndz.6502`, `min/loader.6502`.  After the install,

throughout, 56 pictures 0 wrong: **GATE PASS** (3.24 fields a loop).

| file | md5 |
|---|---|
| `sp/SP.bin` | 455c096b2a7bacc11eb8694a73eb783d |
| `build/sp/SP.bin` | 455c096b2a7bacc11eb8694a73eb783d |
| `build/min/e/SP.bin` | 455c096b2a7bacc11eb8694a73eb783d |
| `pf/PF.bin` | 18cd84d16fe188d9d90cce50775079d9 |
| `build/pf/PF.bin` | 18cd84d16fe188d9d90cce50775079d9 |
| `build/min/e/PF.bin` | db620157b496d9fbe8422b704352e8b5 |
| `build/min/e/GAME.rom` | 6fd38817b51ac97bb5382a7ce5d262d9 |
| `build/min/e/LOWIMG` | 71730083d5e2b250f3ee218ec3c5d2bf |
| `build/min/e/LOADER.bin` | 5c24c70fa5cd95961063b26556ca907c |
| `build/min/e/AUX.bin` | 43ff1d1e4896a2d34a06883147e4248e |
| `build/min/e/SUPER.bin` | 45c99f8b5f2ca8488bdee8c097d365df |
| `build/min/e/AUXUI.bin` | 68d77bbdc7cb20c1c724727cd8fc5667 |
| `build/min/e/exile-min.ssd` | 58be1f1043946eae1fb97a7c505ba07b |
| `build/sp/SPLOW.bin` | dbf7a7772b58c109c3773842041148df |
| `build/sp/SPLOW2.bin` | 2042a54a7d0dbfb54c90fba021aeee7d |
| `min/grind/gate.sh` | 7f941ab766cf81f4db9ac705efc7d048 |

Docs: `docs/engine-api.md` (a header paragraph; 1.1's zero page &FB and &E2 and page 1; 2.0.1's reconciliation; 2.4's prologue and
the time rule, with the charges, the constants and the player's margin; 2.4.1; `pm/docs/apipatch65.py`).

### 65.8 For the user

1. **The player is shown half drawn in 55 frames of the whole recording, against 320** (and 4,361 against 7,777 in the bed).  No op that
   the rule judged to fit straddled a display end, in the recording (37,170) or the bed (9,490): the margins (28 / 66 units) are the
   most the model and the budget were ever out together.  What is left is ops no field holds (44 in the recording: 1.5% of the player's
   ops cost more than a tail has with the margin; 35% in the bed, whose player is often an 8 x 32 sheet image) and 11 drawn after 25
   waits.  Making those whole needs the column pieces of section 61.5 (rejected then for their hot-set and throughput cost), or a
   cheaper model for sheet images (the model over-estimates large ones about twice).
2. **The charges are honest now**: the tick (by its channels, after it ran), the L job (a bound), a display end in the tail (`xb` 0), and
   class constants that are bounds.  Held steps fell 220 -> 70 in the recording (12.3% -> 8.6% of frames in the bed), the lag with them.
3. **The cost**: 0.42% more fields a loop on the 8k profile, 0.35% over the whole recording (the code, not the waits: the time a wait
   hands back runs the game); the player's latency mean 2.06 -> 2.36 frames, at most 57 -> 30 (the bound on waits); the bed's throughput
   -0.6 to -2.9% in its scrolling runs, +1.8 to +4.1% in its load runs.
4. **The knobs**, if the trade is to move: `XB_PWX` (25: more removes the 11 forced straddles and lengthens the worst latency; with no
   limit it reached 127 frames), `XB_PWN`/`XB_PMR` (6 / 10: when the margin relaxes), `XB_PM`/`XB_PMC` (the margins themselves).

## 66. Particle fidelity: the random numbers, the jetpack's flags, a pass a loop, and a check against the original (2026-12-07)

The user's report, from the web version against a video of the BBC game: the jetpack's thrust particles live very briefly, and
the wind's particles appear in the wrong place.  The oracle has no particles (PISO), so the timing-neutral comparison had never
looked at them.  Work area `build/min/stage/pt/` (its `RESUME.md`).

### 66.1 How the original makes and moves particles (enhanced build, `ref/exile-enhanced-disassembly.txt` &205B-&22B8)

- **The table**: 32 particles of 8 bytes at &2905 (velocity x, y; fraction x, y; square x, y; time to live; colour and flags),
  the count at &1E8B.  Full: a random one (`rnd_state+1 AND &F8`) is unplotted and replaced.
- **Making** (`add_particles` &21C1, A = how many, Y = the kind, 11 bytes of `particle_types_*` at &0206): flags (&020C+Y) bit 5,
  the place from the object (else the caller's &87-&8D); culled unless within a square of the screen; bit 7, the angle the reverse
  of the object's acceleration (bit 6) or velocity, else the caller's `angle`; a speed `rnd AND speed_rand + speed` along it; the
  place moved by the object's height and width (bits 4/3, 2/1: the flipped edge, or the centre); then for each particle: colour
  `rnd_state+1 AND colour_rand EOR colour`; life `rnd AND ttl_rand ADC ttl`; for x then y a velocity `vector +- (rnd>>1 AND
  v_rand)` (saturated) and a place `rnd_state+1 AND place_rand` added; **then one move and its pixel plotted at once** (`update_particle`
  &2119, entered after the gravity and the life's count); then, if flags bit 0, the object's velocity added (saturated).
- **Each loop** (`update_particles` &20B1, every particle, every game loop): unplot (off the screen: removed); flags bit 4: gravity
  +1, or below the waterline -3 and colour 6 or 7 at random; bit 3: the colour cycles; the life counted down (0: removed); the move;
  plot (off the screen: removed); a pixel on foreground (screen byte AND &C0) removes it unless type bit 5.  Type bit 6: two pixels
  high.  The screen is 8 x 8 squares (16 pixels across, 32 lines down a square).
- **Callers**: the jetpack (&1F70: the game rewrites the jetpack kind's flags, &ED with the sprite upright or jumping, &EB lying or
  45 degrees down: the horizontal centre); the surface wind and the wind and water tiles (`add_wind_particle_using_velocities` &3F73:
  for each object in the wind, with chance `magnitude / 128`, one particle of kind &6E at the object's place less a quarter square,
  spread over a whole square (place randomness &FF both ways), moving with the wind, speed `rnd AND &0F + &28`, life 10-17);
  explosions (ten of kind &16), water splashes (&63), the flask, fireballs, plasma, the icer, engine fire, gun aim, stars.
- **Measured** (beebjit, the stimulus; `pt/bjpart.mjs` with a private beebjit carrying an `xt` command, its timer): a loop is 2
  fields at the start; thrust particles are seen for 6.8 loops on average (first life 10.2), the wind's for 9.8, each stepped
  0.94-0.98 times a loop.

### 66.2 What was wrong, with the evidence

1. **No randomness at all.**  The sprite bank's own random numbers, `cr_rng` (`sp/mkvars.py`: "start as 0 ... what must not be 0
   is set by sp_init"), were 00000000 in `SP.bin` and nothing set them: `KRND`'s sum of zeros (`CLC`, four `ADC`s) is zero for
   ever.  The previous version had them as "EXIL" (`src/kq.6502:54`); they were lost when the variables moved to `mkvars.py`
   (section 10).  `pmake_t`/`kftest` seed them, so the tests never saw it.  Every particle had its kind's least life (thrust 3:
   two loops seen), its base speed, and no spread of place: the wind's all came from one point, a quarter square above and left of
   the object's corner.  Traced (`pt/elkpart.mjs`, the sprite bank's `kp_s` at each `process_keys`): thrust particles at loop
   200-211 all at x 40181, life 2 or 1; the start scene's 135 thrust particles seen 2.04 loops, first life 1.97 (sd 0.17); the west
   wind's 53 with spawn spread 0.5 pixels across and 0 lines down.
2. **The jetpack's flags.**  The sprite bank's copy of the kinds' table (`kp_tab`) has the jetpack's &ED; the game's rewrite to &EB
   never reached it, so thrust lying down came from the flipped edge, not the centre: lying unflipped, spawn 2.8 pixels left of the
   player's corner against the BBC's 3.8 right (4.1 after).
3. **The object's velocity by the wrong flag.**  `kp_open1` masked it by flags bit 7; the original adds it by bit 0 (the plasma
   ball's took it wrongly; gun aim and water splashes lacked it).
4. **Too few units, once lives were right.**  Five or six units a field (sections 10, 33: "62% of units find nothing due" was the
   short lives).  With the right lives the east wind scene stepped each particle 0.19 times a loop (29 alive): particles crawled.
5. **The first pixel one step late and one step on.**  `kp_make` moved the particle once and its first step moved it again before
   its pixel went on: the original shows the pixel of the first move, at once.

### 66.3 The fixes (`pt/tree-a8`)

- `sp/sp.6502`: `kp_c` is assembled with "EXIL" in `cr_rng`'s gap (4 bytes of the image; no code).  The generator's period from it:
  102,004,494 sums (`KRND` from (1,&FF,&FF,&FF) gives 0, a fixed point: not on that cycle).
- `min/part.6502` `pq_push`: the kind's flags as the game's table has them now into the request's sixteenth byte, `PQ_Q+15` (one
  `STA`, game bank 35 bytes free); `sp/part.6502` `kp_open1` takes `cr_fl` from there; `sp/tcheck.py` knows the byte.
- `kp_open1` no longer masks the object's velocity; `kp_make` adds it by `kp_tab+6` bit 0.
- `sp/kftest.py` part B compared the units' results with section 22's build; the making now differs on purpose, so for a build
  with `sl_n` it checks the new build alone: the keys, and every field the screen is the starting screen EOR every kept pixel EOR
  every pixel `kp_forget` forgot.
- `kp_make` makes no move: life one more (`SEC` for `CLC`), the vertical velocity one gravity less (type bit 4: `AND #&10 : EOR
  #&10 : CMP #1` and `SBC #0` on the object's velocity), so its first step does the original's move at the making and shows its first
  pixel.  That pixel is moved by the object's velocity as well (the original adds it after the move): by then the object has moved
  by it too, so it is in the same place against the object as the original's.
- `ss_lq`/`ss_lf`, the idle long slot below the window: its burn (`KD KP_LI` x 11) is eleven particle units, counted in `sl_n` (a new
  variable: `kp_unit` spoils X and Y).  Seventeen units in a still field (81% of fields over the recording), five in one whose
  window stepped.
- Pads (`min/h/pcal.mjs`, `UNIT=506`): `KP_O1` 4 -> 26, `KP_MAKE` 2 -> 28, `KP_LI` 500 -> 0, `KP_LP` 316 -> 102; every way 506, the
  slots 1,171 / 1,273 / 1,235, the long slot 6,821.  `min/h/plib.mjs`'s `ROOT` is the tree the file is in (a candidate's `pcal
  WRITE=1` wrote the installed `sp/costs.6502` before); `pcases`/`pmake_t` know the sixteenth byte and the new making.
- Tried and **not kept**: units in the leftover of a stepped long slot (`ss_mv`: X units of 12, 141 on average, so about three
  units).  The slot's lengths spread to 6,815-6,837 and the lock's marker to h 424: a unit there starts at a raster position that
  varies with the step, and its 1 MHz accesses fall differently.  It would need the entry brought to one phase first.

### 66.4 Measured after (the same scenes; BBC from `min/h/pfid-ref.json`)

| | BBC | before | after |
|---|---|---|---|
| thrust: loops seen, mean | 6.81 | 2.04 | 6.66 |
| thrust: life when first seen, mean (sd) | 10.24 (4.66) | 1.97 (0.17) | 8.51 (5.69) |
| thrust: steps a loop | 0.94 | 0.90 | 1.00 |
| wind: life when first seen (sd) | 12.88 (3.20) | 9.09 (0.29) | 13.31 (3.73) |
| wind: spawn spread, IQR across / down | 8.9 px / 15.0 lines | 0.5 / 0.0 | 8.4 / 13.4 |
| wind: speed across, median (sd) | 47 (4.6) | 40 (0.0) | 48 (4.5) |
| wind: steps a loop | 0.98 | 0.95 | 0.87 |

The heaviest scene measured (east of the ships, the window scrolling every field, 23 alive, two requests a loop) steps 0.66 a loop
(0.19 with the five units alone).

### 66.5 The fidelity check

`min/h/pfid.mjs` (step 5 of `min/grind/gate.sh`; `PFID=0` leaves it out): the port in real time, the recording's keys, the sprite
bank's particles and the player at each `process_keys` of loops 0-400 (the thrust at the start) and 4800-5100 (the surface wind
west of the ships); particles followed from loop to loop (`min/h/pfidlib.mjs`: life down by the steps, place by the velocity);
sixteen statistics against the BBC original's (`min/h/pfid-ref.json`, from `min/h/pfid-bbc.mjs`: the enhanced build on beebjit,
the stimulus's thrust at 0-400 and its surface wind east of the ships at 430-730), each within a stated tolerance (lifetime x0.75-1.33,
life's spread x0.5-2, steps a loop >= 0.9 and 0.85, spawn spreads x0.5-2 and x0.6-1.6, the wind's speed x0.8-1.25 ...), and no
request dropped.  The two recordings are different games, so it compares distributions.  On the installed build: **FAIL 9**; on
`a8`: **PASS**.

### 66.6 The gate (`a8`)

| check | result |
|---|---|
| timing-neutral whole recording (`tn-a8`) against `clip/tn-c12/tn.trace` | **IDENTICAL at all 115,570 loops**; against `clip/otrace-p1b.bin` and `eq/otrace-eq.bin` identical; `game_time` identical at every loop to `pm/tn-f5/gt.bin` (the installed build's) |
| real-time whole recording (`fullx.sh a8 snd_rx+7`) | 16,308 pictures, **0 wrong**, 0 gap bytes; every locked field **`pal 29/712 exit 158/8`**; slot lengths exactly the installed set (long 6,815-6,823, 1,171, 1,273, 1,235, 316 / 444); `lockr` 168 360; interrupts-off span at most 10,954 (installed 10,906; section 63 10,968: `kp_forget` in `sp_field` has more particles to look at); 331,645 fields, 2.87 a loop (installed 331,285); one displayed picture flagged (loop 27,553: window line 108, which has 8 background pixels, the least the check judges, and a moving object's image over four of them since the field shown: rerun with the frame kept, `pt/dbg27553/`; not a particle) |
| ... particles over the whole recording | steps 545,823 (installed 243,555); requests dropped at a full ring 13 (46); loops with no pass of their own 2.0% (3.7%); alive at the picture checks 62,786 (28,739) |
| calibration (`gate.sh a8 z1`) | `pcal` every unit way 506, slots 1,171 / 1,273 / 1,235, long 6,821; `pslot_t` 1,040 slots, 0 not of their length; `pstep_t` 2,000, 0 wrong; `pmake_t` 0 wrong (the new making's model); `tcheck` 904 instructions, 0 wrong; `kbtest` 80 PASS; `kftest` 0 differences (B now checks the new build alone: 66.3); `ebtest` 20,000, 0 wrong; `lwtest` 842, 0 wrong |
| forced flash, water, earthquake (`fxt2.sh a8 "A B C"`) | A 1,107 pictures / 3,669 displayed / 808 sequences, B 327 / 852 / 108, C 412 / 1,525 / 216: **0 wrong**; every locked field 158/8 |
| strict gate | **PASS** |
| playfield | `sim` four ways; `simx` three, 0 wrong; `sqcheck` 65,536, 0 wrong; `memcheck` only the known accesses; `pftb` nine 20,000-field runs: 0 ring errors, 0 wrong pictures, every field 158/8 |
| edge test 305-307 | 0 border-lit, 0 display-mismatched fields, G and g 0 |
| the bed (`pta8`, 12 runs, the particle run among them) | **N1 0, BG 0, lit 0 in every run** |
| `world/worldtb.mjs` 20,000 fields | exit 0 |
| save/restore proof (`proof-a8`) | the file's checks equal; restore against save-and-continue identical, `game_time` included; against the run never saved as section 65's |
| uiflow (both machines), firstloop, the title | **PASS** both; firstloop EQUAL; the title's wait 400 fields |
| `min/grind/gate.sh` (`ROOT=tree-a8`, with step 5) | **GATE PASS** (3,000 loops identical, 56 pictures 0 wrong, 3.24 fields a loop; **pfid: PASS**) |
| oracle images | as `min/grind/oracle.md5` |

### 66.7 Not done

- **Double-height particles** (type bit 6: half the wind's, the flask's, splashes', stars', some explosion and engine particles)
  are drawn one pixel high.  A second pixel needs about 50 cycles in the step (the longest way, pad 8): every unit to about 556, so
  slots 6 and 8 one unit each, the long slot ten: 14 units a still field, 3 a stepped one; and a fourth kept byte (`kp_c`'s bytes 3-7
  are the bank's variables) and `kp_forget` taught the second cell.
- The units in a stepped field's leftover (66.3).
- The clip is the Electron's window (7 x 4 squares, the standard game's height): the enhanced game keeps particles over 8 x 8.

### 66.8 Installed

`pt/install.sh a8` (under `build/min/stage/INSTALL.lock`): it refuses unless the installed images are section 65's (`pt/base.md5`) and
the sources it replaces are `tree-c0`'s; before-copies in `pt/install-before/` (the sources, `sp/SP.bin`, `build/sp`, `build/min/e`,
both docs) and `sp/SP-before-pt.bin`.  Its rebuild check first failed: `sp/place.py` had written the timed code's start (`KP_TB =
&B6FF`) into the candidate tree's `sp/sp.6502` and the working tree had not been given it; with that line installed the installed
sources rebuild every image byte for byte (`pt/rebuild.sh`).  Files: `sp/sp.6502`, `sp/part.6502`, `sp/mkvars.py`, `sp/costs.6502`,
`sp/tcheck.py`, `sp/kftest.py`, `min/part.6502`, `min/h/plib.mjs`, `min/h/pcases.mjs`, `min/h/pmake_t.mjs`, `min/grind/gate.sh`,
`pf/ipc.6502` (a comment), and new `min/h/pfid.mjs`, `min/h/pfidlib.mjs`, `min/h/pfid-bbc.mjs`, `min/h/pfid-ref.json`.  Images:
`SP.bin` 47ad2b43d524367bf73e1ac8f42566b8, `GAME.rom` 56b551ffe2113f7a36a824c777f98f1b, `LOWIMG` 5f653a7d0734480b12451bb6786fdb7b,
`SPLOW.bin` cc207dc45ec183042a46db276fa765e6, `exile-min.ssd` 9af147afc137567a6dfc5975fe4b9d46 (`pt/installed.md5`); the playfield
bank, `AUX`, `SUPER`, `AUXUI`, `LOADER` and `SPLOW2` unchanged.  Videos: `pt/media/thrust-before.mp4`, `thrust-after.mp4`,
`wind-before.mp4`, `wind-after.mp4` (the BBC original left, the port right).

## 67. The published window as the logic's visibility view (2026-12-07)

The user's plan: publish the window from the engine every field; at the start of each game loop capture it, apply a margin, and
use that as the position the game's logic uses.  The refinements agreed: **A** (equivalence: with the window on its target, the
published position plus margin is exactly Exile's own view, so the timing-neutral run stays identical to the reference), **B**
(visibility only: the scroll state and the refocus stay the game's), **C** (a restore, a start or a jump forces the window onto its
target), **D** (the margin from measured lag, loop length plus drawing latency, per axis; the window read whole through a sequence
counter).  Work area `build/min/stage/win/` (`tree-w2` the working sources on section 66's install (rebased from `tree-w`, on section 65's, by `win.patch`), `tree-c1` that
install rebuilt byte for byte; `tree-m5` the measuring build (`VWM=1`: V is E, everything else built), `tree-d4` the candidate (margins 5
columns, 20 lines); `RESUME.md`; scripts copied from `pm/` with their paths).  Nothing committed, nothing installed.

### 67.1 Inventory: every place the logic reads its view or a visibility

| # | where | what it decides | uses | why |
|---|---|---|---|---|
| V1 | `sp_po` -> `plot_sprite` (sprite bank), `e_view`'s views `P_V*` | the logic outputs of a plot: skip flags (new and old image off), `this_sprite_width`, `plotter_x`, the teleport shrink; and the act (show, hide, ensure) | **V** (and V's old view: V less the scroll's velocity, the original's sums) | it is the visibility test itself: is the image on the picture |
| V2 | `plot_object`'s off-screen reject `p_rj_*` (game bank) and `sp_eb` | the same outputs without the plotter, for objects certainly off | **V** | a shortcut of V1: must agree with it |
| V3 | the skip of unchanged objects (`p_es_*`, keyed on `E_GEN`) | replays a plot's outputs | `E_GEN` now also counts V's changes | a cache of V1 |
| V4 | the on-screen flag, `object_stack_flags` bit 0 (set from the skip flags after each plot) | read by the next plot (the old image's presence) and by `reserve_objects`, which takes the slot of an **off-screen** object when none is free (with `L355B`'s distance) | **V**, through V1 | "is it on the picture" decides whether an object may vanish to make room: the window's question |
| V5 | `pq_push`'s cull (`min/part.6502`): the particles' requests within a square of the view | which requests are made | **V** | visibility; no game state changes (`pq_push` keeps everything), so free |
| G1 | the scroll decision (`do_someting_in_one_direction_scrolls`, `L158E`), `refocus_on_player`, the pan (`scroll_offset_*`), `can_we_scroll_screen` | where the camera goes | **E** | B: the camera's own state; following the lagging window would feed back into the requests it is lagging |
| G2 | `gfx_sync`'s target | what the engine chases | **E** | B |
| G3 | `redraw_screen`'s entering squares and their handlers (`determine_background`, `call_object_handlers_when_redrawing_screen`): doors, switches, nests, turrets, transporters pulled in from the background and tertiary stores ("spawned off-screen") | what exists | **E** | B: driven by the camera's motion, not a visibility test.  E's leading edge is ahead of the window (the window chases E), so what enters E is off the displayed window a fortiori |
| G4 | `is_object_offscreen` (through `screen_offset_*`, set at `elk_soff_done`): promotion from the secondary stack (radius 4), demotion of primary objects (radius 1, 4 or 12 squares by gravity flags), and the background object's "off-screen" mark in `background_objects_data` | which objects are simulated | **E** | simulation membership, not the picture; its radii (one square and more) exceed the window's usual lag; using the window would make the simulated set depend on display timing |
| G5 | `get_object_distance_from_screen_centre` (`L355B`): sound distance in `play_sound`, the maggot's noise, `reserve_objects`' choice among off-screen objects | loudness, channel choice; which off-screen object goes | **E** | audibility and distance, in whole squares on a scale of 16: the camera's |
| G6 | `elk_soff_done`'s water level for `redraw_screen` (Y) | the redraw's water | **E** | part of G3 |
| N1 | `object_onscreen` (&17) in `move_npc`, the player's crawling, `teleport_object_near_player` | (the disassembly's name is wrong) a wall-bounce flag: `LSR` at the start of `do_object_wall_collisions`, &FF when a wall reverses the velocity | none | not a view |
| N2 | `force_object_offscreen` (the hover ball's timer, the imp into the flowerpot) and its teleport noise | a forced demotion | none | an action, not a test |
| N3 | `handle_background_invisible_switch`'s "is it offscreen" (`background_objects_type` bit 7) | whether the switch's object is in the stack | none | membership flag |
| N4 | the original's particle plotting and evolution, `set_screen_start_address`, the plotter's screen place (`IF MIN=0`) | -- | -- | not in the Electron build |

AI: no handler tests the view; the AI's "on-screen" tests are N1 (a misnamed flag) and G4/G5.

### 67.2 The design as built (`tree-w2`)

**Publication (the engine side).**  `pf_fl` (the playfield bank, from the stub after every window, I set) also returns Z clear when the
window moved for the field just shown: `pf_last` (its slot's move) OR `pf_tv` (the last tail's own vertical step: the tail runs after
`pf_fl`, so it is still the last one's).  The stub then calls `lw_pp` (`min/wpub.6502`, main memory, the cold area): `pf_x`, `pf_y` (the
playfield paged) to `WP_X`, `WP_Y` (&2F30-&2F33) and `INC WP_SEQ` (&2F34).  `pf_start` publishes the first window after `pf_link`
(`lw_plk`).  The writer is the interrupt and the reader the foreground, so a write is whole between two of the reader's instructions;
the count lets the reader see that it was interrupted between its own reads (it reads the count, the four bytes, the count again, and
again if it moved).  The playfield bank's room for `pf_fl`'s six bytes: four of the water's variables (`pw_fx`, `pw_ra`, `pw_ti`,
`pw_tq`; absolute, unindexed) moved into the bank's first gap; no timed instruction moved.

**The visibility view V** (zero page &57-&5A, `VW_XL`, `VW_X`, `VW_YL`, `VW_Y`, as `screen_start_square_*`: the plotter's old scratch,
unused since section 17 and left out of every trace comparison).  `vw_make` (`min/gfx.6502`), called by `elk_soff_done` at every refocus
(after its `E_GEN` count): the published window W, read whole, in the game's units (x = column / 8, x low = column x 32; y = line / 32,
y low = line x 8); per axis d = E - W; **V = E exactly when |d| <= m (the margin), else V = W + m toward E**; V is 7 x 4 squares always.
A changed V counts `E_GEN` (the plotter's views and the skip of unchanged objects are worked out again).  Nothing is done when the window
has not been published since the last time, the game's view has not moved (`vm_ec`, counted with `E_GEN` in `elk_soff_done`) and V is
not forced.

**Forced (C).**  `VW_F` (game bank) bit 7: V is E, until both axes are within the margin.  Set by `gs_jump` (a jump, the start, every
restore: `min_start`'s first `gfx_sync` jumps), `gs_far` (the loop of a far target, before the jump) and `narrow_clear_screen` (the view
re-centred, `L158E`).  So the restored game's logic sees exactly E until the window, started at the target's square, has sought to
within the margin -- as the never-saved game's does when its window is within the margin.

**Consumers.**  The reject (`p_rj_*`) reads `VW_Y`, `VW_X` (zero page, as before); `pq_push` reads them; `e_view` reads V.  Nothing else.

**Room.**  Game bank: `vw_make` (about 200 bytes) by moving nine rarely-run groups to the cold area (`min/cold.txt`: the birds and the
mushroom ball, `find_target*`, `get_object_centre*`, `get_sprite_from_velocity`, `process_collision_velocities`, `give_minimum_energy`,
`compare_this_object_x_y_tx_ty`, `zero_velocities`: none entered in the 8k profile but `zero_velocities` .. `get_object_centre`, 0.01-0.11
times a loop), which room comes from the original's particle plotting and evolution (`plot_pixel` .. `add_particle_to_stack`,
`particles_update`'s body: never called in the Electron build) put under `IF MIN=0`.  Sprite bank: `e_view` reads V (no bytes).
Drivers: the bed's and the edge test's call `vw_make` after `gfx_sync`; `sp/ebtest.py` sets V.

**Build options** (`min/build.sh`): `VWMX`, `VWMY` (the margins, columns and lines), `VWM=1` (measure only: V is E), `VWDBG=1` (d and the
status at &2F36-&2F3A, for `VWLOG`).

**A latent fault found and fixed.**  `po_init` (`sp_init`: a jump, a start, a restore) marked the plotter's views stale by `ev_g =
E_GEN EOR 1`, so a count moved by exactly one before the next plot left them as they were.  `vw_make`'s count after a jump made that
happen in the bed (its `still` run: every frame wrong); in the game the stale views were the right ones (they were made after the view's
last change, in the far target's loop), so nothing showed.  Now `EOR #&80`.

**The margin (D), measured** (`tools/vwtravel.py` on the real-time log of `tree-m1`, the whole recording): the fields from a loop's
capture (its refocus) to the drawing of what it plots -- the rest of the loop and the drawing's latency (the event log's median, 2
fields: section 65) -- p10 3, p50 **5**, p90 6, p99 8.  In those fields the window travels toward E, when E is a column or more away,
p50 2, p90 4, p99 6 columns (it stops at E); when E is two lines or more away, p50 16, p90 **20**, p99 34 lines (beyond 8 lines behind
the tail adds its own step: four lines a field).  So the margin is the window's reach in the median 5 fields: **5 columns, 20 lines**
(`VWMX=5`, `VWMY=20`).

### 67.3 Equivalence (A): the timing-neutral run

**The premise does not hold.**  A assumed that in the timing-neutral run the window always reaches its target.  It does not: that run
gives the playfield one field at `gfx_sync`'s stall and a random few more (2.90-3.02 fields a loop, as real time's 2.87-2.90), and the
window moves a column or two lines (four, beyond 8 lines) a field, so while the game scrolls fast it falls behind just as in real time --
further, in fact.  Measured with the build that computes V but uses E (`tree-m1`, `VWLOG`, d = E - W at every refocus, the whole
recording; on section 65's base, before the rebase: the game is the same):

| | across, columns: p90 / p99 / p99.9 / most | down, lines: p90 / p99 / p99.9 / most | loops beyond 5 columns or 20 lines |
|---|---|---|---|
| timing-neutral | 2 / 10 / 21 / 33 | 8 / 78 / 204 / 262 | 8,712 |
| real time | 2 / 5 / 12 / 20 | 0 / 22 / 38 / 66 | 2,661 |

So any margin that ever lets V differ from E in real time also lets it differ in the timing-neutral run, in more loops.  A margin that
kept the timing-neutral run identical (33 columns, 262 lines) would never act in real time: a build that changes nothing.

**What A does hold.**  With V forced to E (`VWM=1`, `tree-m5`: the window published, read, converted and compared every loop, the
reject, the cull and the plotter reading V, the code moved to the cold area, the drivers changed), the timing-neutral trace is
**identical to `clip/tn-c12/tn.trace` at all 115,570 loops**, `game_time` identical at every loop (to `pm/tn-f5/gt.bin`), and identical
to the oracle variant `eq/otrace-eq.bin`; and its real-time trace is identical to the timing-neutral one.  So the machinery changes
nothing but V; and V is E, by construction, in every loop in which |d| is within the margin on both axes (`vw_make`'s branch: the copy).

**With the margin (5 columns, 20 lines, `tree-d4`)**: the timing-neutral trace differs from the reference in 83,052 of 115,570 loops.
- V differs from E in 10,365 loops (from loop 120); the first output that differs is at **loop 1,236** (an object's on-screen flag,
  `object_stack_flags` + 13), then skip flags (&6E) and widths (&4B) here and there; the player's own on-screen flag from loop 4,083.
- The game itself (the random numbers &D9-&DC) parts at **loop 33,374**; positions at 33,543; the camera (`screen_start_square_x`)
  at 33,572 -- only after the game had parted: the scroll decision is unchanged until then (B holds).  `game_time` from 33,378.
- After that it is another game; it never comes back.

### 67.4 Real time against timing-neutral, and the regression consequence

Since section 53 the real-time trace has been the timing-neutral one.  **With V it is not**: real time (`fullx`, `tree-d4`) differs from
the timing-neutral run of the same build in 83,023 loops from loop 1,236, and from the reference in 68,861 loops from loop 2,396 (flags;
the random numbers from 45,566).  V differs from E in 2,687 loops of real time.  The window's lag, so V, so the logic, depend on display
timing again: on how long each loop takes.

For gating this means:
- the timing-neutral trace can no longer be compared with the reference or the oracle variant; it becomes **this build's own**
  reference (`win/tn-d4/tn.trace`), against which later changes are compared, timing-neutral to timing-neutral -- valid only while those
  changes do not move the window's timing in that emulator (a change to the playfield's seek, the stall points, or anything that
  changes when fields fall would move it);
- the equivalence with the original is shown only by the `VWM=1` build (67.3): a gate would build it alongside and compare it with
  `clip/tn-c12/tn.trace` and the oracle variant, as today;
- real time no longer equals timing-neutral, so a real-time run is checked only by its pictures, its slots and spans, not its trace;
- the save/restore proof against the run never saved (67.7) can part wherever the restarted window lags differently.

### 67.5 Performance

| [M] | installed (section 66, `tree-c1`) | `VWM=1` (`tree-m5`: same game) | **`tree-d4` (5 / 20)** |
|---|---|---|---|
| 8k profile: fields (a loop) | 24,801 (3.100) | 25,088 (3.136, **+1.16%**) | 25,070 (3.134) |
| ... foreground + tail drawing a loop | 29,517 + 6,880 | 29,818 + 6,930 | 29,794 + 6,927 |
| whole recording, real time: fields (a loop) | 331,645 (2.87; section 66) | 335,256 (2.90, **+1.09%**) | 348,667 (3.02: another game from loop 45,566) |
| timing-neutral `free_cycles` | 3,139,766,163 | 3,162,211,397 (+194 a loop) | (another game) |
| interrupts-off span, most (whole recording) | 10,954 | 11,168 | 11,318 (12,416 to display end) |

By label (8k, `tree-d4`): `vw_make` about 200 cycles a loop (its full path runs in most loops: the window moves in most of them; five
main-memory reads), `pf_fl` +26, the stub's test and `lw_pp` (main memory, 1 MHz), and the nine groups now in the cold area.  The views
cache (`e_view`) is recomputed when `E_GEN` moves: V's changes add to the game's own counts in 2,687 loops of real time (V not E) plus
the loops V returns to E; `e_view` is about 50 cycles a time.  Tail drawing +47-50 cycles a loop (the slower foreground: more fields).

### 67.6 What the player sees: the bed (50,000 fields a main seed, 12 runs; installed `pta8` against `wind4`)

| run | wrong pta8 -> wind4 | S | SL | ST | throughput | N1/BG/lit |
|---|---|---|---|---|---|---|
| main | 18267 -> 18274 | 9215 -> 9333 | 2510 -> 2480 | 7164 -> 7097 | 0.707 -> 0.698 | 0/0/0 |
| osc | 23706 -> 23436 | 8496 -> 8017 | 7353 -> 7281 | 9024 -> 9213 | 0.738 -> 0.730 | 0/0/0 |
| hfast | 35529 -> 34609 | 6764 -> 6121 | 5956 -> 5988 | 24412 -> 24114 | 0.450 -> 0.447 | 0/0/0 |
| vert | 39036 -> 31224 | 26684 -> 19734 | 1119 -> 1123 | 11768 -> 10662 | 0.677 -> 0.685 | 0/0/0 |
| part | 15819 -> 15556 | 7167 -> 6904 | 2799 -> 2726 | 6382 -> 6451 | 0.685 -> 0.682 | 0/0/0 |
| follow | 17547 -> 17722 | 7619 -> 7843 | 709 -> 659 | 9357 -> 9353 | 0.764 -> 0.758 | 0/0/0 |
| load16 | 23466 -> 23404 | 5403 -> 5815 | 4650 -> 4475 | 14496 -> 14012 | 1.422 -> 1.405 | 0/0/0 |
| load8 | 16620 -> 14786 | 3835 -> 3293 | 4616 -> 4095 | 8774 -> 7982 | 1.268 -> 1.256 | 0/0/0 |
| still | 10125 -> 10133 | 0 -> 0 | 8 -> 8 | 10117 -> 10125 | 0.715 -> 0.714 | 0/0/0 |

- **vert, the case the plan is for, improves most**: S 26,684 -> 19,734 a hundred thousand frames (-26%), wrong frames 39,036 ->
  31,224 (-20%), and its throughput rises (0.677 -> 0.685): an object the lagging window still shows is drawn, where E had hidden it.
- osc, hfast, part, load8: S down 3-14%.  **main, follow, load16: S up 1%, 3%, 8%**: there V, the window moved the margin toward E,
  leaves out objects at E's far edge that the window reaches before their next plot (the window travels more than the median 5 fields'
  reach in a slow loop), and objects at the window's trailing edge while it moves (V is 7 x 4 squares, the window's place at the end of
  the period, not its whole sweep).
- Throughput -0.1 to -1.2% in every run but vert (the code), N1, BG and lit 0 everywhere; still unchanged.

### 67.7 Save and restore (C)

`proof.sh d4 L 0` (section 55's proof, timing-neutral, to the end of the recording; the run never saved is `win/tn-d4`):

| save at loop | the file | restore against save-and-continue | restore against the run never saved (&0F &10 &A4 &A5 and `game_time` left out) |
|---|---|---|---|
| 3,000 | the original's checks, the port's signature; block, zero page, the six bytes equal | **identical at all 112,569 loops, `game_time` included** | parts **935 loops** after the save (flags), then the game itself: 82,329 loops differ |
| 20,000 | as above | **identical at all 95,569 loops, `game_time` included** | parts **305 loops** after (flags), then the game: 82,253 loops differ |
| 60,000 | as above | **identical at all 55,569 loops, `game_time` included** | **151 loops** differ, from loop 1 (the player's and objects' on-screen flags, skip flags, a width); the game itself does not part |
| 100,000 | as above | **identical at all 15,569 loops, `game_time` included** | **1 loop** differs (13,076 after: a skip flag) |

So C does what it can: the forced view makes the restored game's first loops see E, as the never-saved game's do when its window is within
the margin, and save-and-continue is still the restore exactly.  But **the restored game is no longer the game never saved**: after a
restore the engines start afresh, the window is placed at the target's square and seeks, and from then on its lag -- so V, wherever the
window is beyond the margin -- is the restarted window's, not the saved one's (section 55's "no file can carry the engines' state").
Section 55's result (identical but the scratch and the clock, to the end, at all four points) does not survive this change.

### 67.8 The gate (`tree-d4`, section 66's installed sources + this)

| check | result |
|---|---|
| timing-neutral against `clip/tn-c12/tn.trace` | **differs** (67.3): 83,052 loops from 1,236.  The `VWM=1` build (`tree-m5`): **IDENTICAL at all 115,570 loops**, `game_time` identical, the oracle variant identical |
| real time, the whole recording (`fullx.sh d4 snd_rx+7`) | 15,822 pictures, **0 wrong**, 0 gap bytes; 791 displayed, 0 lit; every locked field **158/8**; slot lengths as installed; 0 stores into low's or the cold area's code; interrupts-off span at most 11,318 (section 66: 10,954); display end entered as before (6976 / 7040 / 7104 units, the same 896/960 entries as section 66's run) |
| `VWM=1` in real time (`fullx.sh m5`) | 16,299 pictures 0 wrong; its trace identical to the reference; span at most 11,168 |
| calibration (`gate.sh d4 z1`) | `pcal` every unit way 506; `pslot_t` 1,040 slots 0 not of their length (one first run timed out under load; rerun clean); `pstep_t` 2,000 0 wrong; `pmake_t` 0 wrong; `tcheck` 904, 0 wrong; `kbtest` PASS; `kftest` 0 differences; `ebtest` 20,000 0 wrong (V set to E); `lwtest` 842 0 wrong |
| strict gate | **PASS** |
| playfield (`pf/PF.bin` changed: `pf_fl`'s test; four variables moved) | `sim` four ways; `simx` three 0 wrong; `sqcheck` 65,536 0 wrong; `memcheck` only the known accesses; `pftb` nine 20,000-field runs: 0 ring errors, 0 wrong pictures, every field 158/8 |
| edge test 305-307 | 0 border-lit, 0 display-mismatched fields, G and g 0 |
| forced flash, water, earthquake (`fxt2.sh d4 "A B C"`) | A 1,102 pictures / 3,653 displayed / 806 sequences, B 420 / 873 / 108, C 381 / 1,399 / 217: **0 wrong** |
| `world/worldtb.mjs` 20,000 fields | 19,700 standard, exit 0 |
| uiflow (both machines), firstloop, the title | PASS, PASS; EQUAL; 400 fields |
| particle fidelity (`min/h/pfid.mjs`) | PASS (thrust 166 followed, wind 57) |
| **`min/grind/gate.sh`** (as changed, 67.10; `ROOT=tree-d6`, the installed sources' build) | **GATE PASS**: oracle binaries unchanged, the oracle trace's md5 right; step 4, the `VWM=1` build: 3,000 loops identical throughout, 56 pictures 0 wrong; step 4b, the build itself: 56 pictures 0 wrong (its state parts from the reference at loop 2,396, as the whole recording's); `pfid` PASS.  (Unchanged, its step 3 fails on this build by design: the real-time game parts from the reference.  A first run of the changed gate on a tree whose `sp/SP.bin`, `pf/PF.bin` were still section 66's -- `min/build.sh` takes those, not `build/sp`, `build/pf` -- failed `pfid` (no wind particles: the old playfield never publishes the window) and parted at loop 1,306: an artefact of that tree; the installed port's images are the new ones) |
| oracle images | as `min/grind/oracle.md5` |
| the bed | 67.6: N1, BG, lit 0 in every run |

### 67.9 For the user

1. **A cannot hold as stated.**  The timing-neutral run's window does not always reach its target: it lags as much as real time's, and
   more (down to 262 lines).  With any margin that ever acts in real time, the timing-neutral trace differs from the reference
   (83,052 loops, from loop 1,236; the game itself from loop 33,374).  What holds: V is E, exactly, whenever the window is within the
   margin; and the build with V forced to E (`VWM=1`) is identical to the reference, clock and oracle variant included, so the
   machinery changes nothing else.
2. **Real time is no longer the timing-neutral game** (it was since section 53), nor is a restored game the game never saved (it was
   since section 55): the logic depends on display timing again, by design.  The gating consequences are in 67.4: the timing-neutral
   reference becomes the build's own, the oracle equivalence is checked on the `VWM=1` build, `min/grind/gate.sh`'s step 3 fails as it
   stands and would have to run on that build.
3. **What it buys**: in the bed, vert's sprite errors down 26% (wrong frames -20%), osc, hfast, part, load8 down 3-14%; main, follow,
   load16 up 1-8%.  In the recording V differs from E in 2.3% of real-time loops.
4. **What it costs**: 1.1-1.2% more fields a loop (8k profile and whole recording, the same game), about 200 cycles a loop in
   `vw_make`; interrupts-off span +214..+364 cycles (still 1,098 in hand); 200 bytes of game bank, room made by moving nine rarely-run
   groups to the cold area and removing the original's dead particle code from it.
5. **Found on the way, worth having either way**: `po_init`'s `EOR #1` (67.2): harmless in today's game, a trap for any change that counts
   `E_GEN` once more after a jump; one byte, no cycle.

**The decision** (the user, 2026-12-07): install it as built (`tree-d4`, 5 columns / 20 lines) with the gating changes it needs,
accepting about 1.1% of speed, the real-time game no longer the timing-neutral one, and a restored game no longer the game never saved.

### 67.10 The gating changes (installed with it)

1. **The timing-neutral reference is the installed build's own trace**: `build/min/stage/win/ref/tn.trace` (md5
   `e8e67879d6fe3601f82c6ae8f46b41bf`), its clock `ref/gt.bin` (`3a5d396c998d0df2e7f6ba3beed00b31`), its symbols `ref/symbols.txt`
   (`win/tn.sh` on `tree-d4`, TN "1 30", 115,570 loops).  A later change's timing-neutral run is compared with it (`min/h/tracecmp.mjs`,
   `GTA`/`GTB` for the clock).  It holds only for changes that leave the window's timing in that emulator alone; a change that moves when
   fields fall, or how the playfield seeks, moves the window and so, wherever it lags beyond the margin, the game: such a change is
   judged on its `VWM=1` build (2) and its pictures, and the reference made again.
2. **The equivalence with the original** is checked on the `VWM=1` build (`VWM=1 sh min/build.sh`: the visibility view forced to E,
   everything else as built): its timing-neutral trace must be identical to `clip/tn-c12/tn.trace` (and so to the oracle variants
   `clip/otrace-p1b.bin`, `eq/otrace-eq.bin`, section 63's options) at every loop, `game_time` identical to `pm/tn-f5/gt.bin`.
3. **`min/grind/gate.sh`**: step 1 builds the `VWM=1` build too (`build/min/ev` in its private tree); step 4 (3,000 loops against
   `GATETRACE`, default `clip/tn-c12/tn.trace`: state every loop, pictures) runs on it; a new step 4b runs the build itself 3,000 loops
   in real time and requires its pictures right (0 wrong; its state is reported against the same trace, not judged); step 5 (`pfid`)
   on the build itself, as before.
4. **The save/restore proof** (`pan/proof.sh`, `win/proof.sh`): the test is now **restore = save-and-continue** (trace and `game_time`,
   to the end of the recording).  Against the run never saved, differences are expected wherever the restarted window lags differently
   beyond the margin: on the recording, saves at 3,000 / 20,000 / 60,000 / 100,000 part 935 / 305 loops later (then the game) / 151
   loops of flags / 1 loop (67.7).
5. **Real time** is checked by its pictures, slots, spans and display ends; its trace is no longer the timing-neutral one's (it parts
   at loop 1,236 on the recording).
6. Notes for later agents: `docs/engine-api.md` (the header, 2.14's "Later agents", 4.0, 5.7) and this section.

### 67.11 Installed

`win/install.sh d6` (under `build/min/stage/INSTALL.lock`; it refuses unless the installed images are section 66's, `win/base66.md5`,
and the sources it replaces are `tree-c1`'s; before-copies in `win/install-before/`).  `tree-d6` is `tree-w2` (section 66's sources +
this section, the `po_init` fix included, `min/build.sh`'s defaults `VWMX` 5, `VWMY` 20) built with no options: byte for byte
`tree-d4`'s images, on which everything above was measured.  The installed sources rebuilt afresh give the images byte for byte.  Files
changed: `min/grind/gate.sh`, `min/build.sh`, `min/cold.txt`, `min/exile.6502`, `min/gfx.6502`, `min/layout.6502`, `min/low.6502`,
`min/low2.6502`, `min/mkbanks.py`, `min/part.6502`, `min/edgetest/driver.6502`, `min/edgetest/mkdrv.py`, `pf/eqw.6502`, `pf/ipc.6502`,
`pf/pf.6502`, `pf/water.6502`, `sp/ebtest.py`, `sp/po.6502`, `sp/sp.6502`, `world/bed/driver.6502`, `world/bed/mkbed.py`; new
`min/wpub.6502`.  elkgame unchanged.  After the install, 
unchanged, the oracle trace's md5 right, step 4 (the `VWM=1` build) 3,000 loops identical throughout, step 4b 56 pictures 0 wrong,
`pfid` PASS: **GATE PASS** (3.27 fields a loop).

**The web page** (`port/web/build.sh SKIP_WASM=1`: `site/build` from the installed images, the sample log's checkpoints made again by
playing it on the page's emulator; `site/main.js`, `index.html`, `style.css` untouched): the sample (the Electron stimulus, segments
s01-s06, 2,579 loops) still **replays exactly** on this build -- every segment's end state as recorded (`tests/probe-stim.mjs`), the page's
trace byte for byte `elkrun.mjs`'s at every one of 2,574 loops, and that trace identical in the game's state to section 66's build's (the
window never lags beyond the margin in a way that changes an output there) -- so its description stands.  `tests/web.mjs`: **15 passed,
0 failed** (boot, keys, speed 50.04 fields a second, the sample's 25 checkpoints, loop 2,500 against `elkrun.mjs` (its reference made
again on this build: README's recipe), takeover, save).

| file | md5 |
|---|---|
| `sp/SP.bin` | 50ad8cb6268cdca762628bad98382356 |
| `build/sp/SP.bin` | 50ad8cb6268cdca762628bad98382356 |
| `build/min/e/SP.bin` | 50ad8cb6268cdca762628bad98382356 |
| `pf/PF.bin` | 2dc4bc0fc72f2f9bad1e5b09b6128dc6 |
| `build/pf/PF.bin` | 2dc4bc0fc72f2f9bad1e5b09b6128dc6 |
| `build/min/e/PF.bin` | ae22bfd3cb9590127658e134c3de8104 |
| `build/min/e/GAME.rom` | c47d1ada6e0d2ac1057880d309141a68 |
| `build/min/e/LOWIMG` | 234262f01959099243518aee0b198817 |
| `build/min/e/LOADER.bin` | ec41304ecffdacb4bcbed2c3a244c2e6 |
| `build/min/e/AUX.bin` | 43ff1d1e4896a2d34a06883147e4248e |
| `build/min/e/SUPER.bin` | 45c99f8b5f2ca8488bdee8c097d365df |
| `build/min/e/AUXUI.bin` | 64556cd72f44e62bc75e330e9dff4c0b |
| `build/min/e/exile-min.ssd` | 328839993d51d736de7e7754caaed1ea |
| `build/sp/SPLOW.bin` | bca70a768c10cc8408ae547a95352d4b |
| `build/sp/SPLOW2.bin` | 2042a54a7d0dbfb54c90fba021aeee7d |

## 68. The loader's beeps removed at their source (2026-12-07)

The user's report: the disc's boot makes horrible beeps.  The user's instruction: remove them at their source in the port's own code, and
leave the player alone (nothing muted).  Work area `build/min/stage/beep/` (`tree-c0` the section 67 install rebuilt byte for byte,
`tree-b1` the candidate, `audio/` the evidence, `elkx/` a private elkx: sfx's `sndlog` and `wav` on today's filing-system elkx, plus a
store trace: every `STA`/`STX`/`STY` to `&FE06`/`&FE07` logged with its PC, slot and registers, and every OSWRCH or OSASCI of 7 with
its caller; `tools/cap.py` boots the disc (SHIFT+BREAK, loader, title, options, F0, to `process_keys`) with the log on).

### 68.1 What sounded (a real boot, ElkSD layout; fields from power-on; the log rendered by `sfx/tools/render_ula.py`)

| fields | sound | the writer | whose |
|---|---|---|---|
| 103, 114-139 | 527 Hz (`&FE06` = 58), 0.6 s | the MOS's boot beep (`&E946`/`&E94D`).  ACP's 1770 DFS (slot 7) cuts it 3 lines in at `&8C1C` and turns it on again at the end of its next command | the machine's: left |
| 270-420 | **527 Hz, 3.0 s** | the DFS at `&8C1C`.  Each disc command keeps the OS's copy of `&FE07` (`&0282`, by OSBYTE &F2) at its start, and writes it back to `&FE07` at its end.  `EXILE`'s first `*LOAD` (PF) began at field 127, while the boot beep still sounded, so the copy it kept had sound on.  The MOS ended the note at 139, but its tick only writes `&FE07` when `&0282` changes, so the stale write at 270 was never undone until SP's load ended at 420 | ours: `min/boot.6502` |
| 2044-2063 | **527 Hz, 0.4 s** at the game's start | the playfield bank's first `&FE07` write (`&22`, the sound bit: `SNDBIT=1`, section 47), with `&FE06` still 58 from the MOS's beep, until the driver's first divider write | ours: `min/loader.6502` |
| 2063 | 15.6 kHz for about 140 lines | the driver's `snd_w2` writing 1: `snd_s2` (&E7) and `snd_last` (&F7) were never set, so they held the OS's bytes | ours: `min/loader.6502` |
| 2139- | the game's first effect | the driver | the game's: unchanged |

No BEL is sent by any of our stages.  The one OSWRCH of 7 (field 868, from `&22A4`, `sv_vdu`) is a parameter of the title's VDU 19,3,7.
The title and the Supervisor make no sound, and neither do the BBC original's.  The original's boot on beebjit (`sfx/bj/beebjit-wav`,
`../disc/Exile.ssd`, 15 s from SHIFT+BREAK) sounds only its BREAK beep (0.3 s, about 500 Hz): `audio/bbc-original-boot.wav`.

### 68.2 The fix

- **`min/boot.6502`**, before the first `*LOAD`: wait while the MOS's sound bits (`&0820` AND 6) say a note plays (OSBYTE 19 a poll,
  at most 150 fields).  Then clear the sound bits in `&0282` and `&FE07`, as the MOS leaves them when its note ends.  The boot beep is
  left whole.  The DFS's kept copy now has sound off, so no load turns it on.  On this boot the wait is 12 fields (127 to 139).
- **`min/loader.6502` `ld_go`**: `snd_s2`, `snd_last` and `&FE06` set to 0 (31.25 kHz, inaudible) before anything turns the sound bit
  on, so the driver's view of the divider matches the hardware's from the start.  7 bytes (LOADER.bin 681 to 688 bytes).
  This code runs before the game, and its time is not counted in any slot.

GAME.rom, LOWIMG, PF, SP, AUX, SUPER and AUXUI are unchanged.  Only LOADER.bin, BOOT.bin and the disc changed.

### 68.3 After (`audio/boot-before.wav`, `boot-after.wav`, `sndlog-*.txt`, `segments.txt`)

The MOS's boot beep is as before (2.06 s, then 2.24-2.84 s).  The 3.1 s tone and the 0.46 s tone at the game's start are gone, and so
is the 15.6 kHz blip.  What is left at the game's start is the ULA's step from off to a 31.25 kHz wave: a click (rms 851, like the one at
power-on).  The game's first effect is byte for byte the same in the log (fields 2139-2143: 221, 189, 157, 189, 0).

### 68.4 Checks (`tree-b1`)

| check | result |
|---|---|
| timing-neutral whole recording (`beep/tn.sh b1`) against section 67's reference (`win/ref/tn.trace`, `gt.bin`) | **IDENTICAL at all 115,570 loops**, `game_time` included; the trace and clock have the reference's md5s (e8e67879..., 3a5d396c...) |
| `min/grind/gate.sh` (`ROOT=tree-b1`) | **GATE PASS** (3,000 loops; 3.27 fields a loop; bank free 62 bytes) |
| uiflow (`sv/tests/uiflow.py`, ElkSD; Plus 3 + Plus 1: `ELKFS=4 ELKRAM=0123`) | **PASS** both, 20 checks each |
| firstloop | EQUAL |
| the title's wait (`pan/tools/titletime.py`) | 400 fields (8.00 s) |

### 68.5 Installed

`beep/install.sh b1` (took `build/min/stage/INSTALL.lock`; refused unless the installed images were section 67's; before-copies in
`beep/install-before/`; the installed sources rebuilt afresh give the images byte for byte).  Sources: `min/boot.6502`,
`min/loader.6502`.  `LOADER.bin` `178d33d6e4b01f58e657b2333338eac6`, `BOOT.bin` `a750b9375424c1c6d871c3e513a0ec2c`,
`exile-min.ssd` `f1ea697fb884366710f36cf5fec0fd63`; every other image as section 67's (`beep/installed.md5`).  The web page's data has
been rebuilt from these images (`web/build.sh SKIP_WASM=1 SKIP_LOGS=1`).


## 69. The real ULA only: the FPGA ULA's lead-in schedule removed (2026-12-07)

The user: "scrub out all the 'fpga schedule' stuff from elkgame, exile, clocksource etc; fpga divergences will get fixed in due course."
Until now the engine carried two lead-in schedules (`ENG_SCHED` 8, the real ULA's: u = t + 1, 0 when t = 0; 0, the FPGA ULA's: u = t),
the emulators a switch between the real ULA's 40-column phase and the FPGA's (Clock Signal's `real_m5_phase`, elkx/elkh `realula`), and
the harnesses runs of the FPGA pair (pftb/sptb `FPGA=1`, elkrun `WSCHED=0`; plan sections 61-62's u = 1 path).  All of it is gone; the
earlier sections are left as written.  Work area `build/min/stage/nofpga/`.

**What was removed.**
- **Clock Signal** (fork `elk-headless`, commit 32e9aa9f9, pushed): `real_m5_phase`; the code is the switch's "on" branch (the step at
  the start of each microsecond, the 40-column byte latched, mode value 7 wrapping to &3000).
- **elkgame** (`pf-lock1`, commit e95dd78, pushed): the lead-in tables (`VSP_BY_X`, `VSPH_BY_X`, `VS2_BY_X`, `VA_BY_X`, `VC_BY_X`) have 8
  entries by `wx & 7`, not 16 by `(wx & 7) | sched`; no variant 1 (`VS21`, `VSP1`, `vw1b8`, `CAL_W1`, `CAL_WN1`); `sched`, `SCHED`, the
  comma/full-stop keys and gen.py's FPGA phase model (`check_schedules`) gone; `setup_frame`'s `ora sched` is `bit tv` (3 bytes, 4
  cycles); `cfg/pf.cfg` puts `HBUF` at &8C00 (where it was), so `PF_ORG` stays at &8CAD; elkh/elkview lose `realula`/`--realula`; the
  soak runs the real ULA only.
- **The port**: `pf/water.6502`'s two `ORA ENG_SCHED` are `BIT ENG_WX` (same bytes and cycles) and `pw_bbx` is 8 entries; `pf_init`'s
  `LDA #8 : STA ENG_SCHED` is `LDA #8 : BIT ENG_WX` (start-up's length kept: with it 6 cycles shorter the whole recording's state was
  the same but the lock read's first position after a start or jump moved in 25 fields); `pf/mkpf.py` (no `sched`, `vw1b8`); elkx
  (`elkemu/elkx.cpp`) no `realula`; `web/src/elkweb.cpp` no longer sets the switch; `harness/water.mjs` (no `sched`, `fpga1`),
  `pftb.mjs`, `sptb.mjs` (no `FPGA`), `min/h/elkrun.mjs` (no `WSCHED`); docs (`engine-api.md`, `playfield.md`, `later-interrupt.md`).
- **Layout**: the engine's tables 40 bytes and `sched` 1 shorter, so the gap below `HBUF` (`PF_G1`, the playfield bank's variables
  and a little code) starts at &8AE4, not &8B0D, and is 41 bytes longer; the water tables after `pw_bbx` 8 bytes lower in their page.
  No timed code crosses a page it did not (G1's code stays in page &8B; every indexed table in its page).

**The emulators rebuilt** (before-copies `*.pre-nofpga` beside each, and `nofpga/before/bin/`): `~/elkgame/build-emu/libclkcore.a`
(the `clkcore` target only: the user's checkout's own `elkh.cpp` still names the switch), `elkemu/elkx`, `build/min/elkx`,
`build/min/grind/elkx-kb`, `build/min/edgetest/elkx-et`; elkgame's `build-emu` (`make emu CLK_ROOT=~/elkgame/emu/clk`).  Not rebuilt:
the private TN, bed and sfx emulators, `autoplay/pin`, `pin2` (frozen; their `elkx.cpp` names the switch, so they would not compile
against the new core as they stand), and the web page's wasm (its source compiles against the new core: `em++ -fsyntax-only`).

**Checks** (the base: section 68's installed images; `nofpga/tree-base` rebuilds them byte for byte):

| check | result |
|---|---|
| whole recording in real time (`full.sh`: PIC=5, ESPAN, LSPAN, RINGDIG, irqpos), section 68's images on the old elkx against the installed images on the new | **trace, ring digests and log identical** (115,570 loops; 15,822 pictures 0 wrong; 348,667 fields; every locked field 158/8; every slot span and the interrupts-off spans as before).  With `pf_init` 6 cycles shorter (the first candidate): trace and ring identical, the lock read's position different in 25 fields and 7 more mode writes over the recording, all at starts and jumps |
| the new core alone on the old images (first 93.9 MB of the trace) | identical |
| timing-neutral (s43's TN emulator), against `win/ref/tn.trace` and `gt.bin` | **IDENTICAL at all 115,570 loops**, `game_time` identical |
| `VWM=1` build, timing-neutral, against `clip/tn-c12/tn.trace`, `pm/tn-f5/gt.bin`, `eq/otrace-eq.bin` | **IDENTICAL** at every loop, all three |
| the TN emulator rebuilt on today's core | the same trace with the core before and after this change; both differ from s43's (Dec 4 core) in 17 loops (visibility flags; the first at 13,489): older Clock Signal changes, not this one |
| pftb, ten 20,000-field runs (walk, KFIX 2 1 8 4 10 9 6 5, the corner), old images on the old elkx against the new | outputs identical (timing histograms included); 0 ring errors, 0 wrong pictures, every field 158/8 |
| forced flash, water, earthquake (`fxt.sh`, as `fxt2.sh`) | A 1,102 / 3,653 / 806, B 420 / 873 / 108, C 381 / 1,399 / 217: 0 wrong (section 67's figures) |
| calibration (as `win/gate.sh`) | `pslot_t` 1,040 slots 0 not of their length; `pstep_t`, `pmake_t`, `tcheck`, `kbtest`, `kftest`, `ebtest`, `lwtest` 0 wrong; edge test 305-307 0 border-lit, 0 display-mismatched; `sim` four ways; `sqcheck`, `memcheck` as before; oracle images as `oracle.md5` |
| strict gate | PASS (3,000 loops identical to the oracle).  Run inside `win/gate.sh`'s tool set it failed to build: that script exports `PFSYM` (the tree's playfield symbols), which `min/strict/build.sh` also reads, against its frozen `pf-r1` image; `pf_x` used to be at &8B0D in both, now not.  Run alone (`PFSYM` unset) it passes |
| `world/worldtb.mjs` 20,000 fields, the world rebuilt on the new engine | 19,700 standard, 0 wrong; output identical to the old engine's on the old elkx |
| uiflow (both machines), firstloop, the title | PASS, PASS; EQUAL; 400 fields |
| `min/grind/gate.sh` (tree, then installed) | **GATE PASS** both: oracle binaries unchanged, the oracle trace's md5 right; step 4 (`VWM=1`) 3,000 loops identical throughout, 56 pictures 0 wrong; step 4b 56 pictures 0 wrong (parting at loop 2,396 as before); `pfid` PASS; 3.27 fields a loop |
| `pf/simx.py` against `win/tree-z1`'s BG8=0 bank, three ways | 0 wrong |
| elkgame | fingerprints (five trajectories each window mode): picture writes and fixed work identical in every field; `pagecheck` the same crossings; soak 24 x 20,000 clean |

**Installed** by `nofpga/install.sh` (under `build/min/stage/INSTALL.lock`; it refused unless the installed images were section 68's,
`beep/installed.md5`; before-copies in `nofpga/install-before/`): the port's sources built with elkgame e95dd78; the playfield bank is
the one the whole recording above ran on (`tree-nfp`), and every image but the playfield bank, `LOWIMG` (24 operand bytes: the bank's
variables' new addresses) and the disc as section 68's.  The web page's data made again (`web/build.sh SKIP_WASM=1 SKIP_LOGS=1`).

| file | md5 |
|---|---|
| `pf/PF.bin`, `build/pf/PF.bin` | 481b8f8c20be7386e404085fc64370d9 |
| `build/min/e/PF.bin` | 4eab6fa2c0c6674a6e86b024d1b88fbb |
| `build/min/e/LOWIMG` | c481d4b222d0b206d6530ffa737cade7 |
| `build/min/e/exile-min.ssd` | 68ee45e59c60920863400f0ca9c259e4 |
| `GAME.rom`, `SP.bin`, `LOADER.bin`, `BOOT.bin`, AUX, `SUPER.bin`, `AUXUI.bin`, `SPLOW*.bin` | as section 68's |

Not changed: `min/strict/pf-r1` (the strict gate's frozen image keeps its `ENG_SCHED` label: it is section 31's bank), the stage
directories' copies of the harnesses, `docs/elkgame-*.diff` (history).


## 70. The real machine: the ElkSD128 pages only on a plain write to &FE05 (2026-12-08)

The user's report: on the real Electron (an ElkSD128: SD card, 128K of sideways RAM in slots 0-6, MMFS in slot 7), the disc boots, the
loader shows "RAM banks: 4 5 6 0 1 2 3", the title and the Supervisor run, and **F0 gives a black screen and a hang**.  Work area
`build/min/stage/rhw/`.

### 70.1 The cause

MAME's driver for the card (`src/devices/bus/electron/elksd128.cpp`) has the card's own latch of the paged slot:

    if ((offset == 0xfe05) && !(data & 0xf0)) m_romsel = data & 0x0f;

**A write to &FE05 with any of bits 4-7 set does not page the card's banks.**  The ULA honours such a write (it clears the interrupts
named in bits 4-6 and takes the low nibble), and so does Clock Signal, which keeps one paged slot for both: so every emulator run paged.
The port's display-end stub paged the playfield bank with exactly such a write: `lw_de`, `LDA lw_b30 : STA ROMSEL`, `lw_b30` the
playfield's number OR &30 (display end and RTC cleared in the same write, section 16's design).  On the card the foreground's bank stays
paged and `JSR PF_FIRQ` runs whatever that bank holds at the engine's frame address: the first display end after `gfx_sync` enables the
interrupt kills the machine, with `pf_init`'s black palette on the screen.

MMFS itself is not the cause.  Its footprint (`~/elkgame/roms/mmfs_swram.rom`, the Electron SWRAM build: a 6522 at &FCB0 for the SD card,
its interrupts written off (IER &1C), its workspace in its own bank, PAGE &0E00) and the loader's use of it are as the DFS's: nothing of
ours touches &FCxx, and nothing asks the filing system for anything after `ld_go`.  The card also write-protects slot 7 (and slot 6 below
&B600 if `&FC82` bit 6 is set); the loader's write test found slot 6 writable, as the banks shown say.

### 70.2 Reproduced

A private elkx (`rhw/elkx-sd`: today's core, Clock Signal 32e9aa9f9, with `Machines/Acorn/Electron/Electron.cpp` copied to `rhw/clkov/` and
given the card's latch: with `ELKSD128=1` the slots 0-7 and 12-15 are paged by a second latch that only plain writes set; with
`ELKSDLOG=1` every write the card would ignore that names another bank is logged with its PC):

| run | result |
|---|---|
| the installed disc, `uiflow` on `elkx-sd` with `ELKSD128=1` | **FAIL**: F0 never reaches the game |
| the diagnostic disc (70.3), the same | stops at **stage H**: the first interrupt entered, no frame finished |
| `ELKSDLOG`, boot to 30 s of play, the installed disc | the only such write of ours: **&29F1** (`lw_de`), 1,248 times.  The rest are the MOS's own interrupt clears (&DBC5: &10, &20 alone), which the card rightly ignores |
| the same, the fixed disc | none of ours |

### 70.3 The diagnostic disc

`rhw/exile-diag.ssd` (title EXILEDIAG; `rhw/tree-diag`, `DIAG=1 min/build.sh`): the product with markers that survive a hang.  F0 shows
a screen of facts (photograph it, then any key): the four banks; each bank's 16-bit sum against the disc's (PF, SP, GAME whole, AUX to
&8A67); a tag written to and read back from each bank; IRQ1V, IRQ2V, EVNTV, &F4, the OS's &FE07 copy and interrupt mask, PAGE, HIMEM;
page 2 &0200-&023F.  Then the stage screen: "Stage A B C D E F G H I J", each letter repeated beneath as it is reached, and a panel of
counters (interrupts, interrupts with no display end pending, &FE00 at the last, frames finished, loops).  From stage E the panel is drawn
(code in the AUX bank, `min/diagaux.6502`) and MODE 6's display forced (screen &6000, white on black) at each new stage, at every
interrupt until the first frame is done, and at any interrupt without display end: a hang shows how far the game got.  A GO loaded and
the banks checked; B LOW loaded; C the position in the game bank; D the OS's memory kept in AUX; E the game entered; F the main loop; G
the banks started and the interrupt enabled; H the first interrupt; I the first frame done (lock and window); J the second loop.
`REPORT` (on the disc) prints the same record after a BREAK, but on a machine that has run the game the filing system does not come
back after BREAK (in elkx too), so the screen is the report.  On the card's emulation it stops at H, as the cause says it must.

### 70.4 The fix

`min/low2.6502` `lw_de` pages the playfield by a plain write, `LDA lw_pf : STA ROMSEL` (the same bytes and cycles as before: the timed
path to the engine's frame is unchanged).  Display end and RTC are cleared after the window by `lw_clr` (new `min/lowsd.6502`, 9 bytes in
the free main memory after `f9_save`, &293B): `LDA lw_b30 : STA ROMSEL : JMP PF_FL`, which the stub calls where it called `PF_FL`.  On
any machine that write is the playfield's number again, already paged; the card ignores it, the ULA clears the flags.  Interrupts are
still off there and nothing enables them before it.  11 cycles (22 in 2 MHz units: main memory) after the window, in the time before the
tail.  The other writes of the kind are harmless on the card: `pf_init`'s and the engine's `boot_sync`'s (the bank already paged),
`pf_start`'s (a plain write follows), SHIFT+f9's `af_aux` (AUX already paged).  Only `LOWIMG` and the disc change.

### 70.5 Checks (`rhw/tree-fix`)

| check | result |
|---|---|
| `uiflow` on the card's emulation (`elkx-sd`, `ELKSD128=1`) | **PASS** (20 checks: F0, SHIFT+f9, F5, F7, F4, F3, F1, F2, F6, F0 again); the installed build FAILs it |
| `min/grind/gate.sh` | **GATE PASS**: oracle binaries unchanged, oracle trace md5 right; step 4 (`VWM=1`) 3,000 loops identical throughout, 56 pictures 0 wrong; step 4b 0 wrong (parting at 2,396 as installed); `pfid` PASS; 3.27 fields a loop |
| timing-neutral whole recording (s43's TN emulator) against `win/ref/tn.trace`, `gt.bin` | **IDENTICAL at all 115,570 loops**, `game_time` included |
| uiflow (ElkSD layout; Plus 3 + Plus 1, `ELKFS=4 ELKRAM=0123`), firstloop, the title | PASS, PASS (20 checks each); EQUAL; 400 fields |
| save/restore proof (`win/proof.sh`'s, at 3,000 for 3,000 loops and 20,000 for 1,000) | **PROOF PASS** both: restore = save-and-continue (trace and `game_time`); against the run never saved, parting at 935 and 305 loops, as section 67.10 records |
| whole recording in real time (`full.sh`: PIC=5, ESPAN, LSPAN, RINGDIG, irqpos) | 16,297 pictures **0 wrong**; every locked field pal 29/712 exit 158/8; the lock read's marker h 168-360 as installed.  Its trace parts from the installed build's real-time run (made again here: 348,667 fields, as section 69's) at loop 4,835 (a by-product flag), the visibility flags at 14,150, and the real-time game then takes another course (335,682 fields, 2.90 a loop): section 67's design, the logic's view following the window, makes the real-time game depend on a few cycles |
| `VWM=1` build, timing-neutral, s43's emulator | identical to the installed build's `VWM=1` run at every loop, `game_time` included (both differ from `clip/tn-c12` only in `s+0`, 95 loops from 92,156, as installed; `game_time` identical to `pm/tn-f5/gt.bin`) |

### 70.6 Installed

`rhw/install.sh` (under `build/min/stage/INSTALL.lock`; it refused unless the installed images were section 69's, rebuilt as `rhw/tree-base`;
before-copies in `rhw/install-before/`; the installed sources rebuilt afresh give the images byte for byte).  Sources: `min/low2.6502`,
`min/layout.6502`, new `min/lowsd.6502`.  `build/min/e/LOWIMG` `4a89f14219398b15c3f1ee68602afea9`, `build/min/e/exile-min.ssd`
`10d68dd58d597c3f4e4a71af58c5e2dd`; every other image as section 69's.  The diagnostic build's sources (`min/diag*.6502`, the `DIAG`
switches) stay in `rhw/tree-diag`, not installed.

## 71. Fields a loop: where the time goes, the idle time, and the sound tick at 2 MHz (2026-12-08)

The user: "Look at places in the playthrough that have unusually high (say >5) fields-per-loop count and understand why; aggressively
prioritise frame rate over other metrics, trying to eliminate idle cycles"; then (via the coordinator) "any idle time in the
tail/foreground section between the bottom of the window and vsync is a sign you're doing something very badly wrong".  Work area
`build/min/stage/fpl/` (`RESUME.md`; tools in `fpl/tools/`).  Phase 1 was measured on the frozen pin `autoplay/pin2` (section 67's
build); batch 1 was built on section 69's install.

### 71.1 Where the time goes, and why some stretches run above 5 fields a loop (phase 1, on `autoplay/pin2`)

**Method.**  The playthrough's key log (`autoplay/runs-pin2/p4/run.keys.bin`, 12,861 loops, copied as `fpl/p4.keys.bin`) replayed in
real time on the frozen pin (`fpl/tools/rp.mjs`, `prp.mjs`: elkx `pmark` contexts read and reset every loop, folded into the categories
below; `pcprof` dumps at stretch boundaries, attributed with the pin's symbols and the engine's `elk.lbl`: `fpl/tools/pcd.py`).  The
replay is the pin's own game: 50,102 fields, **3.896 fields a loop**.

**The frame is the limit.**  The display-end interrupt holds the processor from line 256 to the window's exit at line 158: the long slot,
the lock, slots 6-8 and the 128 lines of the window, about 27,400 cycles of every 39,936.  The foreground and the tail (which runs nested
over the foreground, interrupts on, from the window's exit) share the other ~12,500: measured 12,350 a field.  **The foreground never waits
in play**: `gfx_sync` gives the target and returns (no wait for the window or the ring, since section 8/27), `p_kb_read`'s spin is only
the pause's, and no thunk spins.  So fields a loop = (foreground + tail work a loop) / ~12,350.  The idle time is all in the interrupt:

| cycles a loop | whole run (12,861 loops) | loops at 5 fields or fewer | loops above 5 (2,010; 27.6% of fields) | 4802-5371 (570) | 10468-10577 (110) | 8843-9213 (371) |
|---|---|---|---|---|---|---|
| **foreground: game logic** (game bank + cold + the plotter's set-up it calls) | 33,469 | 28,646 | **54,840** | 55,641 | 60,704 | 60,330 |
| **tail: sprite ops** (sp_exec; 75% line loops, ~1.9 ops a loop at 3,500-7,000 cycles an op) | 6,796 | 5,303 | **14,209** | 14,092 | 16,408 | 14,125 |
| **tail: sound tick** (1 MHz code, interrupts on) | 2,879 | 2,172 | 6,003 | 3,678 | 9,138 | 5,257 |
| foreground: `sp_po` thunk (plot logic) | 2,262 | 1,724 | 4,759 | 4,445 | 7,192 | 5,312 |
| tail: `pf_tail` (target, squares, own vertical step) | 918 | 856 | 1,237 | 883 | 0 | 417 |
| tail: `sp_field` | 662 | 594 | 1,009 | 829 | 0 | 468 |
| foreground: `pf_init` (teleports' jumps) | 597 | 0 | 414 | 0 | 0 | 2,358 |
| foreground: `pq_push`, `vw_make`, `gfx_sync`, `pf_target` | 678 | 621 | 887 | 836 | 331 | 702 |
| tail: L job, `lw_pp`, frame-only tick | 131 | 76 | 419 | 226 | 352 | 149 |
| *interrupt, fixed: window and frame* | 69,723 | 58,052 | 123,266 | 117,444 | 136,392 | 126,018 |
| *interrupt, working: particle units* | 6,715 | 5,851 | 10,610 | 8,902 | 17,632 | 12,716 |
| *interrupt, working: playfield step / idle job, keyboard* | 5,080 | 4,516 | 7,760 | 6,721 | 3,738 | 5,279 |
| ***interrupt, idle: empty particle units*** (`kt_none`'s 454-cycle box) | **21,803** | 17,463 | **41,691** | 41,646 | 46,209 | 43,859 |
| ***interrupt, idle: slot pads, long-slot burns*** | **4,235** | 3,632 | **6,988** | 6,688 | 7,275 | 7,034 |
| fields a loop | **3.896** | 3.229 | **6.878** | 6.546 | 7.627 | 7.094 |

(The 8 "loops" of 105-256 fields are teleports: the game runs many main-loop passes without `process_keys` while the player
teleports, plus `pf_init`'s ~20 fields; 2.5% of all fields.)

**What makes a stretch slow.**  Not waiting: the high stretches do more work.  Against the loops at 5 or fewer, a loop above 5 has
+26,000 cycles of game logic (more objects simulated: the label profile is flat, `process_object`, collisions, `L1D61`, handlers), +8,900
of sprite drawing (more and bigger ops), +3,800 of sound (several channels: 10468-10577 is the player firing in a corridor, sound 9,100 a
loop), +3,000 of plot logic.  On screen: 4802-5371 (6.55) the player climbing past the brick pillars and a bush (`fpl/shots/l5000.png`),
few objects visible but many simulated nearby; 10468-10577 (7.63) standing in the blue corridor firing (`l10500.png`: bullets, a
pillar); 8843-9213 (7.09) near the purple wedge with a teleport in it (`l9000.png`); 4100-4204 (5.79) climbing the diagonal shaft
(`l4160.png`).

**Idle.**  ~6,500-7,000 cycles a field are burnt in the interrupt (empty particle units, pads, the long slot's burn after a step): more
than half of what the foreground gets.  The frame's timed code can use it only for work of fixed length (no timer; the lock absorbs ~25
cycles), and the hard limits fix the frame (pal 29, exit 158, the slots' lengths).

### 71.2 pin2 (section 67) against the old pin (section 36 era): like with like

The same keys on both pins play the same game until the window's lag parts them (positions equal at every loop):
- the playthrough's p4 keys, loops 0-2,269: old pin **3.025**, pin2 **3.219** fields a loop (+6.4%);
- the old route's keys (`autoplay/runs/p6`), 6,567 loops until they part: old pin **3.678**, pin2 **3.979** (+8.2%).
By context (loops 0-2,269, `fpl/tools/prm.mjs`): game logic identical (28,299 / 28,319 cycles a loop); the sprite path 6,980 (old: drawn
in the foreground) against 7,915 now (plot logic 1,875 + tail ops 5,305 + `sp_field` 693 + L job 42); the **sound tick, new since
section 47, 1,746**; the playfield tail ~250 more.  So the like-for-like gap is the features added since the old pin (sound effects,
interrupt-time drawing with its dispatch and budget, the visibility view's ~1%), not the window-view change alone.
The rest of "3.1 against 3.9" is the route: the old route itself on the old pin runs **4.26** over its first 12,861 loops and **3.79** over
all 21,010 (its first 3,000: 2.96); the p4 route on the old pin runs 2.90 only while the two games are the same (to loop 2,270), then
another game.  The pin2 route's first 12,861 loops (3.90) are lighter than the old route's.

**Idle between the window's bottom and display end: none, measured.**  `fpl/tools/spins.py` lists every tight backward loop (a branch
or `JMP` to within 12 bytes before it) by time over the whole run's profile: the only burn loops are the timed slots' (`kt_none`'s
pad, 21,563 cycles a loop; `sm_1`, `sl_1`, `kt_new`, the slot pads); every foreground tight loop is work (`consider_next_support`'s
search, 3,200 cycles a loop, the largest).  Per field the foreground and the tail take 12,350 of the 12,544 cycles from the window's
exit (line 158) to display end; the other ~190 are the interrupt's entry and exit (the MOS's, `lw_de`, `lw_ep`'s `RTI`).  No wait for
the ring, the window, the next field or a fresh keyboard read happens in play.  The tail's time rule never leaves the processor idle:
an op that does not fit waits for the next tail and the foreground runs at once.  So the defect is not idle in that stretch but the
6,500-7,000 cycles a field burnt inside the timed slots, and the work the tail does in the foreground's time.

### 71.3 What could use the idle time, priced (phase 2's options)

The hard limits fix the frame (palette line 29, exit 158, the slots' lengths), so the ~6,500-7,000 idle cycles a field are inside
exactly timed code: only work of a known, fixed length can go there.  Priced on the whole run (fields a loop 3.896; foreground + tail
~48,000 cycles a loop):

| option | cycles a loop out of the foreground's time | fields | cost, risk |
|---|---|---|---|
| **sound tick at 2 MHz** (its scan and `process_sound` in the game bank; batch 1, built) | ~500-750 | **-1.2% to -3%** | 185 bank bytes, made by moving start-up / jump code and a dead save area to page 2; no timing-exact code |
| the tick in the idle long slot (constant-time, in place of three empty units; the tail's tick only in stepped fields) | ~1,200 more | ~-2.5% | a constant-time tick (~300 more bank bytes, none free); particle capacity in idle fields 11 -> 8 units |
| sprite line loops as fixed-length jobs in the empty particle units (`kt_none`'s 454-cycle box: a cell column a box) | up to ~4,400 (of 5,534) | ~-9% (hot stretches ~-10%) | constant-time XOR loops for hot and sheet images, a job queue, the tail draining it first, no jobs across a step or a frame-only field, the picture checks taught "jobs pending"; ~300-400 sprite-bank bytes (hot set -300 bytes: section 61.5's +83 cycles a loop) |
| more hot images (sheet images drawn from copies in AUX: 51 -> 26 cycles a byte) | ~1,100 | ~-2.3% | line loops duplicated in AUX at &8400, a main-memory thunk, `lw_iq`'s rewind and `cur_bank` taught AUX |
| tail's own vertical step less often (`PF_TV`) | <~600 | <~-1.3% | more vertical lag; playfield checks |
| the frame started by the RTC interrupt, the window moved down (`docs/later-interrupt.md`: 2.4x on the staging build) | ~8,000 a field | ~-30% | **excluded by the hard limits** (it moves the window and every slot) |

### 71.4 Batch 1: the sound tick at 2 MHz (built, gated, installed)

Since section 58 the tick runs at the head of every tail, interrupts on: its time is the foreground's.  It was main-memory code (page 2
and the stack page's foot), so every instruction fetch was at 1 MHz; the tables it walks are the game bank's.  Now:
- `min/sndg.6502` (new, in the game bank after `min/part.6502`): `snd_tick_g` (the clock, the channel scan, the level and the choice)
  and `snd_proc` (`process_sound`, verbatim), as they were;
- `min/snd.6502`: page 2's `snd_run`/`snd_tick` is a trampoline (`INC snd_q`/owed test as before; `LDA lw_gm : STA ROMSEL : JMP
  snd_tick_g`); the scan ends `JMP st_div`: the divider, the noise's dividers (`snd_nr`, cold area as before) and `snd_out` stay in
  page 1 (1 MHz; ~520 cycles a loop of the tick's ~2,900);
- room in the bank (185 bytes; 62 were free): `min_start` (71) and `gs_jump` (59: a start, a restore, a jump only) moved from
  `min/gfx.6502` to page 2 (`gs_far`'s `BEQ gs_jump` became `BNE`/`JMP`), and the dead particle wrappers' save area `p_pt_a` ..
  `p_pt_zp` (55, written only by `p_pt_enter`, never called since section 67) to page 2; `min/build.sh`'s streams pass also reads
  `min/snd.6502` (for those names).  Bank 43 bytes free (was 62); page 2 &0236-&02EF; page 1 &0100-&017C.
- Nothing timed changes (the tick runs with interrupts on in the tail; the frame-only field's tick from the stub, I set, as before);
  every image but `GAME.rom`, `LOWIMG`, `LOADER.bin` and the disc is byte for byte section 69's.

**Measured** (fields a loop; before -> after):

| measure | before | after | |
|---|---|---|---|
| the playthrough (p4 keys, 12,861 loops; before = `pin2`) | 3.896 | **3.822** | -1.9%; the replay stays the same game at every loop (positions equal) |
| ... loops above 5 fields (2,010, by pin2's count) | 6.878 | 6.593 | |
| ... stretch 4802-5371 / 10468-10577 / 8843-9213 | 6.546 / 7.627 / 7.094 | 6.463 / 7.382 / 6.970 | -1.3% / -3.2% / -1.7% (10468: the firing stretch, sound-heavy) |
| 8k profile (the recording, loops 0-7,999) | 3.134 | **3.097** | -1.2% |
| whole recording, real time, the same game (`VWM=1` builds: their real-time traces identical to each other) | 335,878 fields (2.906) | **331,632** (2.870) | -1.26% |
| the tick in the tail (playthrough loops 0-2,999) | 1,861 cycles a loop | 1,354 | -27% |
| `min/grind/gate.sh` 3,000 loops | 3.27 | 3.22 | |

(The whole recording's own real-time runs play another game whenever the timing changes, section 67: 348,667 fields for section 69,
330,821 for this batch on it, 364,002 for this batch on the ElkSD fix, 335,682 for the fix alone: not comparable.)

**Gate** (section 69's base, and again rebased on the ElkSD fix, `tree-s3`):
- timing-neutral: the build's trace **identical** to `win/ref/tn.trace` at all 115,570 loops, `game_time` identical to `ref/gt.bin`;
  the `VWM=1` build identical to `clip/tn-c12/tn.trace`, `game_time` to `pm/tn-f5/gt.bin`, and to `eq/otrace-eq.bin` (both bases);
- whole recording in real time: 16,285 (15,623 on the fix) pictures, **0 wrong**, 0 gap bytes, 0 stores into low's or the cold area's
  code; every locked field 158/8; slot spans 6,815-6,823 / 1,171 / 1,273 / 1,235 / 316-444 as installed; interrupts-off span at most
  11,192 (11,300 on the fix; section 69: 11,318); display end entered as before;
- calibration: `pslot_t` 1,040 slots, 0 not of their length; `pcal` every unit way 506, the long slot 6,821; `pstep_t`, `pmake_t`,
  `kbtest`, `kftest`, `ebtest`, `lwtest`, `tcheck` 0 wrong; strict gate PASS (run alone, as section 69 notes); edge test 305-307 0
  border-lit, 0 display-mismatched, G and g 0; `sim` four ways, `sqcheck`, `memcheck` as before; `pftb` eight 20,000-field runs 0 ring
  errors, 0 wrong, all 158/8 (the playfield bank is byte for byte section 69's); oracle images as `oracle.md5`;
- forced water / flash / earthquake (`fxt`): A 1,100 / 3,679, B 500 / 885, C 419 / 1,584: 0 wrong;
- save and restore (`proof.sh`, timing-neutral, to the end): restore = save-and-continue, trace and `game_time`, **identical** at 3,000 /
  20,000 / 60,000 / 100,000; against the run never saved as section 67 (935 / 305 loops, then another game; 151 loops of flags; 1 loop);
- uiflow both machines PASS; firstloop EQUAL; the title 400 fields; `world/worldtb.mjs` 19,700/19,700 standard, 0 wrong;
  `min/grind/gate.sh` GATE PASS (pfid PASS); ElkSD128 (`rhw/elkx-sd`, `ELKSD128=1`) uiflow PASS on the rebased build;
- the bed (12 runs; section 69's install against this batch):
| run (base -> s2) | wrong frames | S | SL | ST | throughput | N1/BG/lit |
|---|---|---|---|---|---|---|
| main | 35,271 -> 35,635 | 17,571 -> 18,019 | 4,908 -> 4,938 | 14,062 -> 13,963 | 0.699 -> 0.705 | 0/0/0 |
| osc | 5,837 -> 5,936 | 2,001 -> 2,134 | 1,810 -> 1,821 | 2,293 -> 2,258 | 0.730 -> 0.738 | 0/0/0 |
| hfast | 8,559 -> 8,651 | 1,485 -> 1,510 | 1,488 -> 1,497 | 5,981 -> 6,018 | 0.445 -> 0.449 | 0/0/0 |
| vert | 9,330 -> 9,381 | 6,450 -> 6,510 | 281 -> 277 | 2,734 -> 2,724 | 0.679 -> 0.680 | 0/0/0 |
| part | 3,854 -> 3,968 | 1,706 -> 1,815 | 671 -> 683 | 1,608 -> 1,604 | 0.680 -> 0.686 | 0/0/0 |
| follow | 4,192 -> 4,259 | 1,836 -> 1,948 | 159 -> 167 | 2,231 -> 2,180 | 0.758 -> 0.759 | 0/0/0 |
| load16 | 2,232 -> 2,211 | 517 -> 506 | 434 -> 440 | 1,374 -> 1,352 | 1.406 -> 1.417 | 0/0/0 |
| load8 | 1,489 -> 1,517 | 359 -> 358 | 432 -> 448 | 759 -> 763 | 1.250 -> 1.245 | 0/0/0 |
| still | 2,534 -> 2,485 | 0 -> 0 | 2 -> 2 | 2,532 -> 2,483 | 0.714 -> 0.722 | 0/0/0 |
(frames, as bedreport counts them: wrong frames total; S, SL, ST frames.  50,000 fields a main seed, 12 runs, J=4; base = section 69's
install, s2 = batch 1; reports w1/bed/runs/fplb-report-*, fpls2-report-*.)
  Throughput up in 8 of 9 runs (+0.1% to +1.1%; load8 -0.4%), N1, BG, lit 0 everywhere; S frames +1% to +6% in most runs (the tails
  come sooner and finish more requests in their frames).

**Replaying the playthrough.**  Since section 67 a faster build plays the game differently wherever the window lags beyond the
visibility margin.  On the p4 keys this batch happens not to part: every one of the 12,861 loops has the player where `pin2` had him,
so the route scripts' recorded logs replay as they are on this build.  (A later, bigger change will part them; the routes are
closed-loop and are re-derived.)

### 71.5 Installed

`fpl/install.sh s3` (under `build/min/stage/INSTALL.lock`; it refused unless the installed images were section 70's and the sources it
replaces were as fpl copied them; before-copies in `fpl/install-before/`): batch 1 rebased on section 70's ElkSD fix (`tree-s3`; the
fix's `min/low2.6502`, `min/lowsd.6502` untouched).  The installed sources rebuilt afresh give the images byte for byte.  Files changed:
`min/build.sh`, `min/gfx.6502`, `min/layout.6502`, `min/snd.6502`; new `min/sndg.6502`.  Images: `GAME.rom` `60c738cc597e0deb6c670436a69db9f7`,
`LOWIMG` `0a0b92f1a800b3f444b5013489058fee`, `LOADER.bin` `4330a33a6d8ddbbe4a1dd2700a864b34`, `exile-min.ssd`
`75132047822767f3d47c69f53f42e7e1`; the sprite and playfield banks, AUX, `SUPER.bin`, `AUXUI.bin`, `SPLOW*.bin` byte for byte as section 70's.

### 71.6 Next (for a later batch)

The large lever is 71.3's third row: the tail's line loops as fixed-length jobs in the empty particle units, the idle time the frame
already burns (design in `build/min/stage/fpl/RESUME.md`).  Hard rule from section 70 kept throughout: &FE05 is written with a plain
bank number, never with interrupt-clear bits.

## 72. The line-loop jobs: the tail's hot cell rows drawn in the idle particle units (2026-12-08)

The user, away overnight: "very autonomous and creative frame-rate work", frame rate first over sprite latency, tidiness, scroll lag and
bytes.  Section 71.3 priced the biggest lever that keeps the frame as it is: the tail's sprite line loops run as fixed-length jobs in the
particle units the interrupt burns empty (about 22,000 cycles a loop in `kt_none`'s 454-cycle box), "-9%".  This section builds it.
Work area `build/min/stage/fpl/` (`RESUME.md`; `src-j` the sources, `tree-j` the build, `tree-jv` its `VWM=1` build; tools in
`fpl/tools/`: `jcal.mjs`, `prp.mjs`, `cmpf.py`, `pcd.py`, `pcat.py`, `plq.mjs`, `plo.mjs`; scripts `fitj.sh`, `pj.sh`, `tncmp.sh`,
`bedbj.sh`, `ufsd.py`).

### 72.1 What the two earlier attempts taught, and what this design does about it

| lesson (`docs/irq-sprites-design.md` 14, S2, and 20, D2) | here |
|---|---|
| **Bytes**: their code and tables pushed images out of the hot set (S2 +1,740 bytes, D2 +2,100: half the ops lost the slot because an image was cold) | about 735 bytes: the unit's job, its test and the particles' trims 204 (timed area, `KP_TB` &B6FF -> &B633), the producer, the wait rule, the particles' reserve and the room's settings about 420, the queue 112 (and six single variables in `kp_c`'s gaps); the hot rectangles' page packing costs about 20 more.  The hot set falls 3,968 -> 3,266 bytes (37 -> 33 images; the recording's plotted bytes 92.5% -> 89.7% covered).  AUX has no room in play (`AUX_OS`, the position, the default position fill it; `SVA` overlays the rest while the Supervisor runs), and the job must read the sprite bank's images, so the code is in the sprite bank. |
| **Per-op overhead** three times the estimate: a fixed-time look at a whole op carries every test | the unit's job is one byte column of one cell row, already worked out by the tail: the queue entry is the line loop's own operands (screen, image, lines, the image's rows, columns left); the unit loads them, runs the rows, pads the missing rows from a table, steps to the next column.  Nothing is decided in the unit but "is a job queued". |
| **Exactness**: S2 left two-cycle errors at screen-page crossings and the 1 MHz phase | both ways of a row store at the same cycle with the same accesses (the result, or the byte as it was: `EOR` with the image again), so the 1 MHz accesses are the same on every way; the screen operand stays inside a cell; `sp/mksp.py` now places every hot rectangle inside one page, so no image column crosses one; every way checked on elkx against the model (`jcal.mjs`): 506 cycles, and the screen bytes as the model says. |
| **Ordering** with the tail and the retained executor | an image never has bits 6 and 7 (`spdata.colours` masks them), so the background test is the screen byte's own bit 7 and exclusive-or commutes: a record drawn half by units and half by the tail, in any interleaving, leaves the same bytes; each byte's read-modify-write is whole (a unit runs inside the interrupt; the tail's loops are rewound by `lw_iq` as before).  Jobs are queued only for the next long slot when it does not step, or for slots 6 and 8, and every unit takes a job first: the tail never queues more than the next frame's units do, so every job is drawn before the next window and before any step the tail did not prepare (the screen's bytes are where they were: the records are world-fixed and the jobs are clipped as the tail's drawing is).  `pf_hold` frames (a display end during the tail) run their units as any: what they take was queued whole. |

### 72.2 What was built

- **The queue** (`sp/sp.6502`): 16 entries (`JQN`), seven arrays (`jq_sl`, `jq_sh` the screen operand, the cell + its first line;
  `jq_il`, `jq_ih` the image operand; `jq_m` the lines less one; `jq_h` the image's rows; `jq_c` the byte columns left); `jq_n` the count,
  `jq_rd` (the units'), `jq_wr` (the tail's), `jq_g` what this tail may still queue, all four after `D_lp`, so that `sp_init`'s
  `si_d` loop clears them (no byte more in main memory).
- **The producer** (`sp/dx.6502` `qg_u`): the three places a hot cell row starts its line loop upright (`sp/loops.6502` `qu_cell`,
  `sp/plot.6502` `qu_nx`) jump to `qg_u`, which queues the row (the loop's own operands copied, `jq_n` counted last) when it has at least
  `JQ_M` + 1 (4) lines and its columns fit `jq_g`; else draws it.  Either way it goes on with the image's next cell row (`qh_nc`).
  Up-down rows (rare) are queued too (`qg_d`); sheet images and band-cut spans (`x_span`) are drawn as before.
- **`jq_g`**: `sp_field` sets 16 (`JQ_G`: the long slot's 11 units, slot 6's 2, slot 7's at least 1, slot 8's 2) when the next long
  slot does not step, else 4 (`JQ_GS`: slots 6 and 8); every tail's end sets 16 (a tail with no `sp_field` follows a slot that does not
  step).
- **The wait rule** (`xr_jc`, `jd_op`): an op whose hot cell rows (`jd_rec`: columns x cell rows of 4 lines or more, a bound) would not
  all find room waits for a later tail, whose room is fresh: in a tail before a step (room 4) any op; otherwise one after something is
  queued, never the player's.  At most `JW_MAX` (3) tails running (`jw_n`), then taken whatever the room.  The player's op is drawn first
  as before; it waits for the room only before a step, where its pm margin rule already lets it wait.
- **The particles' reserve** (`xe_run`'s start): a unit takes a job before the particles' work, and with jobs every frame the wind scene
  of `min/h/pfid.mjs` fell to 0.67 steps a particle a loop (the gate wants 0.85; the BBC 0.98).  So `jq_g` is less what the next frame's
  units may find first: when `JQ_P` (8) particles or more are alive, the pass's steps left and a new pass (`kp_left` + `kp_n` + 1); always
  the particles still to make (`cr_n`) and two a request waiting.  (Tried: the reserve always, -0.72%; a new pass only when one is due,
  wind 0.849; only when the pass is behind, 0.84; slots 6-8 particles first and room 11 / 0, 0.77; `JQ_P` 12, -1.39% and 0.849.)
- **The unit** (`sp/part.6502`): every unit is entered at `kj_first` (`LDA jq_n : BNE`), six cycles, then the particles' unit as before.
  The particles' unit is six cycles shorter for it (500: `ko_5`'s subtraction made six cycles shorter, the pads by `pcal.mjs UNIT=500`),
  so every slot is as long as before.  The job's way (`kj_go`): the entry's operands into the row loop, the rows (`kj_r`: 32 cycles a
  row), the missing rows padded (`kj_pd`, 32 a row), the next column (8 bytes on, round the ring's end; the image's rows on), the entry
  off the queue after its last; padded to 506 (`KJ_P`).
- **Bytes**: the timed code from `KP_TB` &B633 (was &B6FF); the hot set `HOTBYTES` 3,266 (`fitj.sh`: the most
  that builds once `sp/place.py` has placed the timed code).  `sp/mksp.py`'s `DATA_AT` is `sp_data`'s address (the page packing depends on
  it; the image step asserts it).  `sp/costs-bg0.6502` (BG8=0) is not recalibrated for the 500-cycle unit.

### 72.3 Exactness

| check | result |
|---|---|
| `fpl/tools/jcal.mjs` (random queues before a field's interrupt: cells anywhere in the ring, any first line, 1-4 columns, upright and up-down, images anywhere, up to 16 columns, all line counts) | every unit 506 cycles by every way (job, entry not done, no job: each particle way); every slot its length (espan 6,821 / 1,171 / 1,273 / 1,235); every screen byte as the model; the queue emptied |
| `pcal.mjs` | every way through the particles' unit 500 cycles; slots 1,171 / 1,273 / 1,235, the long slot 6,821 |
| `pslot_t` | 1,040 slots, 0 not of their length |
| `pmake_t`, `pstep_t` (the particles' models; `ko_5` changed) | 0 wrong |
| `tcheck` | 994 instructions, 0 wrong (the queue's bases and the operands' first values registered) |

### 72.4 Measured

`tree-u` is the build installed; `tree-j` is the same without the particles' reserve (not installed: `pfid` fails), for the record.

| measure | installed (section 71) | without the reserve (`tree-j`) | **installed now (`tree-u`)** |
|---|---|---|---|
| the playthrough (p4 keys, 12,861 loops) | 3.829 | 3.744 (-2.21%) | **3.784 (-1.17%)**; the player where the installed build has him at every loop: the recorded logs replay as they are |
| ... loops above 5 fields (1,827) | 7.505 | 7.320 | 7.444 (-0.8%) |
| ... 4802-5371 / 8843-9213 / 4100-4204 | 6.476 / 6.995 / 5.721 | 6.399 / 6.916 / 5.644 | 6.497 / 7.076 / 5.702 (+0.3% / +1.2% / -0.3%) |
| ... 10468-10577 (firing in the blue corridor) | 7.431 | 7.587 | 7.761 (+4.4%: the hot set lost sprite &17 palette &10, and the firing's particles hold the jobs off) |
| 8k profile (the recording, loops 0-7,999, real time) | 3.103 | 3.011 | **3.028** (-2.4%) |
| whole recording, real time, the same game (`VWM=1`) | 331,632 fields (2.870) | 326,457 (-1.56%) | **328,639** (2.844, -0.90%) |
| timing-neutral `free_cycles` (`VWM=0` / `VWM=1`) | 3,371,691,119 / 3,163,201,807 | 3,322,712,431 / 3,110,000,687 | 3,347,655,439 / 3,135,994,351 (-0.71% / -0.86%) |
| tail sprite ops (p4, cycles a loop) | 6,778 | 5,740 | 6,202 |
| interrupt time idle (p4, cycles a loop: empty units, pads, burns) | 25,478 | 21,107 + 4,158 in job units | 22,321 + 3,148 in job units (6.3 a loop) |
| `pfid` wind steps a loop (gate >= 0.85; BBC 0.98) | 0.91 | 0.67 (FAIL) | 0.86 |

Where the cell rows went (p4, `tree-u`): 3.73 a loop offered to `qg_u`, 2.89 with 4 lines or more, **1.75 queued**.  The rest: rows the
room could not take (the player's op is 18-24 columns against 16; before a step, 4; less the particles' reserve), and the short top and
bottom rows.  `JQ_M` 1 / 3 / 5 / 7 (on `tree-j`): -1.95% / -2.21% / -2.32% / -1.98%; 3 kept.

### 72.5 Why not the -9% that section 71.3 priced
- The particles: a unit is either a job or the particles', and the particles need their pass a loop; in busy scenes (the jetpack, the wind,
  firing) the reserve gives them the units back, and those are where the slow stretches are.

- The price took all the line loops (5,534 cycles a loop); a third of them are the sheet's (1,777), which a unit's 506 cycles cannot hold
  (colour table, pair shifts, the two-read head: about 540 for eight rows before the overheads).
- The room is per frame and the drawing comes in bursts: one op a loop, mostly the player's (10,024 of 16,034 ops), 18-24 cell columns,
  against 16 a frame (4 before a step).  The interrupt still burns 17,000 cycles a loop in empty units; the jobs use 4,158.
- A unit does one column (rows 32 cycles each with both 1 MHz accesses, ~180 of fixed work): a long-slot "burner" with exact accounting
  (sketched, `fpl/RESUME.md`) would take about 13-14 columns where 11 units take 11.
- Every byte of code is a byte of hot set (about 0.2% a hundred bytes, measured: the wait rule's 150 bytes cost about what it gains).

### 72.6 The gate (`tree-u`; logs `fpl/gate-u/`, `full-u/`, `full-uv/`, `tn-u/`, `tn-uv/`, `p2-u/`)

| check | result |
|---|---|
| timing-neutral whole recording (s43's TN emulator) | the build's trace **identical** to `win/ref/tn.trace` at all 115,570 loops, `game_time` identical to `win/ref/gt.bin`; the `VWM=1` build identical to `clip/tn-c12/tn.trace`, `game_time` to `pm/tn-f5/gt.bin`, and to `eq/otrace-eq.bin` |
| whole recording in real time (`full.sh`: PIC=5, ESPAN, LSPAN, RINGDIG, irqpos) | 14,440 pictures (`VWM=1`: 15,158) **0 wrong** (6,437 checks put off a loop: jobs queued or a slot dirty), 0 gap bytes; every locked field `pal 29/712 exit 158/8`; slot spans as installed (idle 6,821; steps 6,815-6,823; 1,171 / 1,273 / 1,235; 316 / 444); interrupts-off span at most 11,100 (`VWM=1` 11,210; installed 11,300); 0 stores into low's or the cold area's code |
| calibration | `jcal.mjs` every way 506, every slot its length, 0 screen bytes off the model; `pcal` every particle way 500, the long slot 6,821; `pslot_t` 1,040 slots 0 not of their length; `pstep_t`, `pmake_t`, `kftest`, `ebtest`, `lwtest`, `kbtest`, `tcheck` 0 wrong |
| edge test (305-307) | 0 border-lit, 0 display-mismatched, G and g 0 |
| `pftb` (eight 20,000-field runs) | 0 ring errors, 0 wrong, every field 158/8 (the playfield bank is section 71's byte for byte) |
| `sim` four ways, `sqcheck`, `memcheck`; oracle images | as before; as `min/grind/oracle.md5` |
| strict gate (run alone) | PASS |
| forced water / flash / earthquake (`fxt`, the tree's own harness) | A 1,023 / 3,662, B 575 / 824, C 339 / 1,526 pictures (map / displayed): 0 wrong |
| uiflow (both machines), the ElkSD128 model (`rhw/elkx-sd`, `ELKSD128=1`), firstloop, the title | PASS, PASS, PASS; EQUAL; 400 fields |
| `world/worldtb.mjs` | 19,700 / 19,700 standard, 0 wrong |
| `min/grind/gate.sh` (with `SPSYM` the candidate's: the port's `build/sp/symbols.txt` is the old bank's until the install) | **GATE PASS**, 3.17 fields a loop; `pfid` PASS (wind 0.86, thrust 1.00) |
| save and restore (`proof.sh`, timing-neutral, to the end) | restore = save-and-continue, trace and `game_time`, **identical** at 3,000 / 20,000 / 60,000 / 100,000; against the run never saved as section 67 (935 / 305 loops, then another game; 151 loops of flags; 1 loop) |

### 72.7 The bed (12 runs, 50,000 fields a main seed, J=3; section 71's install (`fpls3`) against this batch (`fplu`; `fplj` without the reserve))

| run (installed -> jobs) | wrong frames | throughput | N1 / BG / lit |
|---|---|---|---|
| main (4 seeds) | 35,492 -> 35,600 | 0.704 -> 0.690 | 0 / 0 / 0 |
| osc | 5,865 -> 5,845 | 0.738 -> 0.719 | 0 / 0 / 0 |
| hfast | 8,620 -> 8,603 | 0.448 -> 0.445 | 0 / 0 / 0 |
| vert | 9,315 -> 9,303 | 0.679 -> 0.666 | 0 / 0 / 0 |
| part | 3,863 -> 4,066 | 0.684 -> 0.657 | 0 / 0 / 0 |
| follow | 4,209 -> 4,346 | 0.764 -> 0.736 | 0 / 0 / 0 |
| load16 | 2,274 -> 2,326 | 1.417 -> 1.358 | 0 / 0 / 0 |
| load8 | 1,527 -> 1,645 | 1.248 -> 1.204 | 0 / 0 / 0 |
| still | 2,468 -> 2,582 | 0.721 -> 0.710 | 0 / 0 / 0 |

N1, BG and lit stay 0 everywhere.  Throughput (requests a field) is 0.7-4% lower: an op that cannot find room waits a tail, and the time
rule still charges a queued row as if the tail drew it, so a tail takes no more ops than before.  Wrong frames are within +-1% except part,
follow, load8 and still (+3-8%: S frames, ops shown a tail later).  (`fplj`, without the reserve: much the same, load16 1.363.)

### 72.8 Trade-offs

- Sprite latency: an op that cannot find room waits a tail (at most `JW_MAX` running); the queued part of an op is drawn by the next
  frame's units, before that window (no later than the tail's own drawing would have shown it).
- The firing stretch is slower (+4.4%): the hot set lost 702 bytes (three images, among them sprite &17 palette &10 both ways), and its
  particles hold the jobs off.
- Particles: a unit with a job queued does the job first; with fewer than 8 particles alive the reserve is only the making and the requests,
  so a pass may finish a field or two later in a loop than before (the whole recording's loops with no pass of their own: 2.3% -> 2.9%; `VWM=1` 1.9% -> 2.3%);
  `pfid` wind 0.91 -> 0.86 (gate 0.85), thrust 1.00; `kftest`, `pstep_t`, `pmake_t` pass.
- The picture checks treat "jobs queued" as busy (`min/h/elkrun.mjs`): 3,353 of the whole recording's picture checks put off a loop.

### 72.9 Installed

`fpl/install-j.sh` (under `build/min/stage/INSTALL.lock`; it refused unless the installed images were section 71's and the sources it replaces
were as fpl copied them; before-copies in `fpl/install-before-j/`, the old bank as `sp/SP-before-fj.bin`): `tree-u`.  The installed sources
rebuilt afresh give the images byte for byte.  Files: `sp/part.6502`, `sp/sp.6502`, `sp/costs.6502`, `sp/costs-bg0.6502`, `sp/dx.6502`,
`sp/loops.6502`, `sp/plot.6502`, `sp/mkvars.py`, `sp/mksp.py`, `sp/tcheck.py`, `sp/SP.bin`, `min/h/elkrun.mjs`; new `min/h/jcal.mjs`.
Images: `SP.bin` `9833323fb554bdcf5cda6b3507e1de0f`, `LOWIMG` `8156cecf5924d5aa17a73542d4219079` (`SPLOW`'s `sp_init`), `exile-min.ssd`
`87d160cbad04f6fd5214edcbef3a9e98`, `SPLOW.bin` `57a79f7d91874bea21e856b22073fdeb`, `SPLOW2.bin` `0c7433d0bfd26d56c4f06a6cdc7cabd7`; `GAME.rom`,
`LOADER.bin`, the playfield bank, AUX, `SUPER.bin`, `AUXUI.bin` as section 71's.  

### 72.10 Next

- **Credit the time rule for queued rows** (`xr_ci`/`xb`): a queued cell row costs the tail ~170 cycles, not ~650; charging it in full
  is what keeps the bed's throughput down and makes some ops wait a tail for time they would not use.
- **Win the hot set back** (702 bytes lost; ~0.2% a hundred bytes): up-down jobs out (~60 bytes: measured with `JQ_M` 5 and a refit,
  -2.24% against -2.21% on `tree-j`, the hot set's choice noise as big), the wait rule in fewer bytes, a hot set chosen by the slow
  stretches' use rather than the recording's whole.
- **The particles**: the reserve is where the slow stretches lose most of the gain (-2.21% -> -1.17%); a cheaper particle step, or two
  steps in a unit, would let jobs and particles share the units.
- **The sound tick in the idle long slot** (constant time, ~1,200 cycles a loop, section 71.3): needs ~150 bytes in the game bank (43 free).
- Priced and dropped tonight: a long-slot burner with exact accounting (about 13-14 columns where 11 units take 11: not worth its
  bytes); one entry an image with the cell-row step in the unit (~+200 bytes for ~0.5%); one pass for an op's old and new image (the same
  place only 124 times in ~4,000 player ops); the sheet in AUX (no room in AUX in play: `AUX_OS`, the position, `SVA`).

## 73. The sound tick's last 1 MHz code into the game bank; particles' units in a stepped long slot's burn (2026-12-08)

The user, away overnight: "be very autonomous and creative in your frame rate investigations; remember, any idle time in the
tail/foreground section between the bottom of the window and vsync is a sign you're doing something very badly wrong".  Frame rate
(fields a loop on the playthrough's keys) first.  Work area `build/min/stage/fpl/` (`RESUME.md`; `tree-t` the build installed, `tree-tv` its
`VWM=1` build; `tree-s` the sound change alone; `tree-x` the credit experiment, dropped).

### 73.1 Where the tail's time still goes, and what the idle units could take

The p4 profile of section 72's install (`prof-U`, 12,861 loops, 3.784 fields a loop), cycles a loop:

| | cycles a loop |
|---|---|
| foreground: game logic | 33,464 |
| tail: sprite ops | 6,202 |
| foreground: `sp_po` | 2,262 |
| **tail: the sound tick** | **1,988** |
| tail: `pf_tail`, `sp_field` | 956, 667 |
| interrupt idle: empty units (long slot / slots 6-8) | 10,148 / 7,495 |
| interrupt: the long slot's step / its burn after a step | 4,732 / 710 |

The sound tick, by code (`fpl/tools` address sums over the profile): the scan in the game bank 673 and `snd_proc` 371 (2 MHz), but
`st_div` and `snd_out` in page 1 **623** and the way in and out (`snd_rx` in page 4, `snd_run` in page 2) about 310: almost half of the
tick was 1 MHz main-memory code, run every field.

What could use the idle units, priced again:
- **The tick itself in the idle long slot** (constant time, ~1,650 cycles; about 7 empty units in an idle long slot on average).  The
  ordering problem (the divider written once a field, by `snd_w1`, whether the tick ran in the slot or the tail) has a clean answer: the
  tick's result is published at the start of the next frame's long slot (before its units, interrupt time), whichever ran it, and the
  tail runs it (variable time, as now) only when the frame's units did not; then exactly one tick lies between two publications, and
  the units take only units that would otherwise be empty (the test "nothing due" is `ku_idle`'s, balanced), so particles and jobs lose
  nothing.  Worth about 1,100 cycles a loop (~2.4%: the stepped long slots, about a quarter of the fields, leave it to the tail).  **Not
  built: it needs about 300 bytes where the game bank's sound tables can be read** (the game bank had 38 free, the cold area 66, main
  memory none); see 73.6.
- The queued rows' credit (72.10's first item): built and measured, 73.3.
- More of the line loops, the sheet's in particular: the sheet's 8-row column (~540 cycles) does not fit a 506-cycle unit; the room is
  per frame and the player's op (18-24 columns) is bigger than any frame's room.  Not built.

### 73.2 What was built (installed)

- `min/sndg.6502`: `st_div` (the divider: the pseudo-random byte, the pitch's divider or the noise's two) and `snd_out` (the tick's
  end: `snd_s1`, `snd_wx`, the owed ticks) moved from page 1 (main memory, 1 MHz) into the game bank after the scan (2 MHz); the scan's
  last `DEX : BPL st_lp` falls into it (no `JMP`).  `snd_nr` stays in the cold area; `pm_nst` and `snd_w2` stay in page 1.
- The room (98 bytes; 38 were free): two of the bank's coolest groups on the p4 profile into the cold area (`min/cold.txt`):
  `handle_switch` (with `switch_not_pressed`, 40 bytes) and `compare_wall_collision_angle_with_3962` (21), about 15 cycles a loop at 1 MHz.
  Bank 1 byte free, the cold area 5.  (`min/pickcold.py` is stale: its `gr_v` is gone; `gf_w` ends the hot stream now.)
- `min/sndl.6502` `snd_rx`: `snd_run`'s work in line: the game bank paged with I set (with `cur_bank`), `INC snd_q`, `CLI`, `JSR
  snd_tick_g` directly; `snd_run` itself is now only the stub's (a field that is only its frame).  Four 1 MHz instructions and a
  `JSR`/`RTS` fewer a field.
- **Particles' units in a stepped long slot's burn** (`sp/part.6502` `ss_mv`/`sm_u`).  The sound change alone (`tree-s`) failed the
  grind gate's particle check: `min/h/pfid.mjs`'s wind scene stepped its particles 0.84 times a loop (gate 0.85; section 72's install
  0.86): a faster loop has fewer fields, and a stepped field gave the particles only slots 6-8's five units.  (`JQ_P` 6, more of the
  reserve, did not help: 0.83.)  Now, after a step, while X (the step's units of 12 cycles left) is above `KMV_N` (45), the burn runs a
  particles' unit (`kp_unit`, 500 cycles; no job: the jobs' room is the tail's count) for each 45 of them (540 cycles), and burns the
  rest as before.  The way with no unit is as long as it was: the compare and its untaken branch (4 cycles) are the old `INX` and
  `KP_MV`'s pad, and the burn counts X + 1 turns by `DEX : BMI` (X is under 46 there).  A unit's way: `TXA : SBC #45 : STA sl_n :
  BIT TH_HOME : JSR kp_unit : LDX sl_n`, a pad (`KMV_P` 9), the compare again.  The `BIT` of main memory comes first because the
  1 MHz clock's phase after a step is not the slots': without it the unit took 509-510 cycles by the phase it met (its first
  main-memory access, which differs by the unit's way, absorbed it).  After the `BIT` each unit is entered at the slots' phase
  (`kp_unit`'s fetch at h AND 15 = 8, as in slots 6-8 and the idle long slot), so it is the slots' 500 cycles whatever its way; and
  because the slot's own end is a 1 MHz access (`ipc_back`'s `STA &FE05`), the slot's end is the old one exactly when the `BIT`'s
  read falls at the parity the old end had and the rest is a whole number of 2 MHz cycles: the first unit's way is entered by its
  own path (`sm_u0`: `DEX`, so it takes 46 units, and `KMV_F` 8 cycles of pad), the others repeat `sm_u`.
- **The calibration tool** (`build/min/stage/fpl/scal/`): a private elkx (`mk.sh`: `min/h/mkelkx.sh`'s source and three commands)
  forces X at `ss_mv` inside the long slot (kept every third time, else random in 0..X) in a real-time run of the recording, and logs
  each stepped slot's length (elkx espan, from the engine's JSR to its return) with its entry offset, X and the playfield's job, and
  `kp_unit`'s 1 MHz phase in and out of the burn (`scal.sh`); `an.py` checks that, at each entry offset and job, the length less 12 X
  is one value whatever X, and the installed build's (`tree-u`, the same run).  Section 72's design shows: the entry offset at `ss_mv`
  has one parity always; the playfield leaves 40-226 units after a column step, 110-119 after most vertical ones (0-5 units of 45).
  Results: before the fix, candidate less installed = 6 + 2 k cycles for k units; after: 0 for every one of 1,939 stepped slots with
  0-5 units (4,000 loops, seed 7), and 811 more (1,500 loops).
- The wind's particles: **0.96 steps a loop** (BBC 0.98; gate 0.85); the thrust's 1.00.  The timed code from `KP_TB` &B609; the hot
  set 3,186 bytes (was 3,266; `fpl/fitj.sh`).
- The playfield bank, AUX are byte for byte section 72's.

### 73.3 Measured

| measure | section 72 | queued-row credit (`tree-x`, dropped) | the sound change alone (`tree-s`, fails pfid) | **installed now (`tree-t`)** |
|---|---|---|---|---|
| the playthrough (p4 keys, 12,861 loops) | 3.784 | 3.795 (+0.3%) | 3.761 (-0.61%) | **3.762 (-0.60%)**; the same game at every loop |
| ... `st_div`/`snd_out` at 2 MHz alone | | | 3.765 (-0.50%) | |
| ... 4802-5371 / 8843-9213 / 4100-4204 / 10468-10577 | 6.497 / 7.076 / 5.702 / 7.761 | 6.506 / 7.081 / 5.731 / 7.771 | 6.464 / 7.030 / 5.654 / 7.688 | 6.459 / 7.038 / 5.663 / 7.697 |
| `min/h/pfid.mjs`: the wind's particles, steps a loop (gate 0.85) | 0.86 | | 0.84 (FAIL) | 0.96 |
| 8k profile (real time) | 3.028 | | 3.016 | 3.014 |
| whole recording, real time (`VWM=1`, the same game) | 328,639 | | 326,974 | 327,050 (-0.48%) |
| timing-neutral `free_cycles` (`VWM=0` / `VWM=1`) | 3,347,655,439 / 3,135,994,351 | | 3,343,323,805 / 3,131,824,253 | 3,344,621,629 / 3,132,665,341 |

The burn's units cost a little of the sound change's gain: the hot set is 80 bytes smaller (3,186) for the burn code and its placing.

The credit (`qg_c`: `xb` given back the queued row's columns x lines / 2 less one) lets a tail take more ops, which queue little more
(the room is the limit) and draw the rest themselves; with 28 bytes less hot set it is slower.  Dropped.

### 73.4 The gate (`tree-t`; logs `fpl/gate-t/`, `full-t/`, `full-tv/`, `tn-t/`, `tn-tv/`, `p2-t/`, `scal/`, bed `fplt`)

- The stepped slot (`scal/an.py t4.x u2.x`): 1,939 stepped long slots with X forced, 0-5 units: every one exactly as long as section
  72's at the same entry and X.  The whole recording (`full-t`): span 0's lengths are section 72's set exactly (6,821 idle; 6,815/6,821
  after a column step, 6,817-6,823 after a vertical one), slots 6-8 1,171/1,273/1,235, the stub's 316/444; every locked field 158/8;
  14,496 pictures 0 wrong, 0 gap bytes, 0 stores into low's or the cold area's code; interrupts-off span at most 11,152 (`full-tv` 11,176).
- Timing-neutral (`tncmp.sh t`): `tn-t` identical to `win/ref` (trace and game_time, 115,570 loops); `tn-tv` identical to `clip/tn-c12`,
  game_time to `pm/tn-f5`, and the oracle-equivalence trace.  The logic is unchanged.
- `gate.sh t`: `pslot_t` 1,040 slots 0 wrong; `pcal` every way 500, slots 1,171/1,273/1,235/6,821; `pstep_t`, `pmake_t`, `kbtest`,
  `kftest`, `ebtest`, `lwtest`, `tcheck` 0 wrong; the edge test (seeds 305-307) 0 border-lit, 0 display mismatched, G/g 0; `pf/sim.py` x4;
  `sqcheck`, `memcheck`; `pftb` 8 runs 0 ring errors, 0 wrong, all 158/8; the oracle's images as `min/grind/oracle.md5`; strict PASS
  (run alone).  `jcal` 0 wrong.
- `p2b.sh t`: `min/grind/gate.sh` GATE PASS 3.16 with pfid PASS (thrust 1.00, wind 0.96); fxt A/B/C 0 wrong; uiflow PASS on both
  machines, and on the ElkSD128 latch emulator (`ufsd.py`); firstloop EQUAL; the title's wait 400; worldtb 19,700 of 19,700 standard,
  0 wrong.  Save/restore proofs at 3,000, 20,000, 60,000, 100,000 to the recording's end: PROOF PASS at all four (the restore is save-and-continue, trace and game_time).
- The bed (`fplt` against section 72's `fplu`, 12 runs, 50,000 fields a main seed; `fpl/docs/bed-t.md`): no late frames, no
  background errors, no lit borders in any run; throughput up in 8 of 9 (load16 1.358 -> 1.381, load8 1.204 -> 1.222), wrong
  frames within 2% either way (vert +1.9%, osc +1.6%: the drawing-under-way class S).

### 73.5 Installed

Installed 2026-12-08 by `build/min/stage/fpl/install-s.sh` (`TREE=tree-t`: `INSTALL.lock`, section 72's images checked against
`installed-j.md5`, before-copies in `fpl/install-before-s/` and `sp/SP-before-f73.bin`, the installed sources rebuilt afresh to the same
images byte for byte).  Sources: `min/sndg.6502`, `min/snd.6502`, `min/sndl.6502`, `min/cold.txt`, `sp/part.6502`, `sp/sp.6502`,
`sp/mksp.py`, `sp/SP.bin`.  Images: `SP.bin` `56d6ed2d9f7c15d5532995c18eca1ef1`, `GAME.rom` `0599f1f526b1f7c4ca913c3857d1cccf`, `LOWIMG` `45a20a85055370252ced44584ebe2b74`, `LOADER.bin` `0e6fcc3cfa537f79340139794d3db69a`, `exile-min.ssd` `225125e698fd2f9154cdf6723987a306`; the
playfield bank, AUX, `SUPER.bin`, `AUXUI.bin`, `SPLOW*.bin` as section 72's.  `docs/engine-api.md` updated (`fpl/docpatch73.py`).

### 73.6 Next

- **The particles' reserve** (section 72's `xe_run`, `JQ_P`) is no longer needed with the burn's units: without it the playthrough
  is 3.725 (-0.98% on this section) with the wind's particles at 0.90 (gate 0.85): section 74.
- **The stepped long slot's burn is big**: after a step the playfield leaves 117 units of 12 cycles on average (1,410 cycles; 40-226
  after a column step, mostly 110-119 after a vertical one); the burn's particle units take about two of the 540-cycle slices, and
  about 300 cycles are still burnt.  The jobs never run there because the tail counts its room before it knows the step's size; a
  floor (a column step leaves at least 40 units: no whole unit) gives nothing, so it would need the step's size made known earlier
  (the playfield's `pf_tail` prepares the step: its blank cells could be counted there).
- **The tick in the idle long slot's empty units** (73.1: ~2.4%), with publication at the frame's start.  Bytes are the obstacle: a
  constant-time tick (scan, `process_sound` twice a channel, the divider) is about 300 bytes and must run where the game bank's
  sound tables are paged.  The game bank has 6 bytes free and the cold area 5; a sprite-bank tick would need the sound state (about
  52 bytes) in main memory and the table copied into the sprite bank (the hot set pays about 0.2% a hundred bytes).
- `snd_w2` (page 1, from the stub after the tail: 150 cycles a loop of the foreground's time) as a fixed-length write in a slot's pad is
  possible only if the noise's second divider may come earlier in the field.
- From 72.10 still: the hot set (3,186 bytes now; section 72 gave 702 to the jobs), a cheaper particle step.

## 74. The particles' reserve dropped from the jobs' room (2026-12-08)

Section 72 gave the tail's line-loop jobs a room (`jq_g`, byte columns the next frame's units may draw) and then took a reserve out of it
(`sp/dx.6502` `xe_run`): when `JQ_P` (8) particles or more were alive, their pass's steps left and a new pass (`kp_left` + `kp_n` + 1);
always the particles still to make (`cr_n`) and two a request waiting.  It was there for `min/h/pfid.mjs`: with the jobs first, the
wind scene's particles got 0.67 steps a loop (gate 0.85); the reserve brought them to 0.86 and cost about half of the jobs' gain
(72.7).  Section 73 gave the particles a stepped long slot's burn (about two units a stepped field), which the jobs never use; with it
the reserve is not needed.

### 74.1 What was built (installed)

- `sp/dx.6502` `xe_run`: `jq_g0` = `jq_g` as `sp_field` set it; the reserve's code gone; `JQ_P` gone from `sp/sp.6502`.
- The hot set refitted (`fpl/fitj.sh`): 3,226 bytes (section 73: 3,186; 3,272 fits too but plays 3.724, no better).
- Nothing else: the timed code, the playfield bank, the game bank, AUX are section 73's (the timed code at the same place).

### 74.2 Measured

| measure | section 72 | section 73 | `JQ_P` 16 (`tree-q`) | `JQ_P` 33: no reserve for the alive (`tree-q`) | **installed now: no reserve (`tree-r`)** |
|---|---|---|---|---|---|
| the playthrough (p4 keys, 12,861 loops) | 3.784 | 3.762 | 3.752 | 3.746 | **3.725 (-1.56% on section 72, -0.98% on 73)**; the same game |
| ... 4802-5371 / 8843-9213 / 4100-4204 / 10468-10577 | 6.497 / 7.076 / 5.702 / 7.761 | 6.459 / 7.038 / 5.663 / 7.697 | 6.415 / 6.984 / 5.644 / 7.688 | 6.402 / 6.922 / 5.644 / 7.642 | 6.362 / 6.881 / 5.606 / 7.596 |
| `pfid`: the wind's particles, steps a loop (gate 0.85) / the thrust's (0.9) | 0.86 / 1.00 | 0.96 / 1.00 | 0.95 / 0.99 | 0.95 / 0.98 | 0.90 / 0.99 |
| 8k profile (real time) | 3.028 | 3.014 | | | 2.993 |
| whole recording, real time (`VWM=1`) | 328,639 | 327,050 | | | 324,955 (-1.12% on section 72; -0.64% on 73) |
| timing-neutral `free_cycles` (`VWM=0` / `VWM=1`) | 3,347,655,439 / 3,135,994,351 | 3,344,621,629 / 3,132,665,341 | | | 3,320,198,717 / 3,107,576,061 |

### 74.3 The gate (`tree-r`; logs `fpl/gate-r/`, `full-r/`, `full-rv/`, `tn-r/`, `tn-rv/`, `p2-r/`, bed `fplr`)

- Timing-neutral (`tncmp.sh r`): `tn-r` identical to `win/ref` (trace and game_time); `tn-rv` identical to `clip/tn-c12`, game_time to
  `pm/tn-f5`, and the oracle-equivalence trace.
- The whole recording (`full-r`): 15,211 pictures 0 wrong, 0 gap bytes, 0 stores into low's or the cold area's code; span lengths section
  72's set exactly; every locked field 158/8; interrupts-off span at most 11,134 (`full-rv`: 15,615 pictures 0 wrong, 11,164).
- `gate.sh r`: all 0 wrong as in 73.4 (`pslot_t` 1,040, `pcal`, `pstep_t`, `pmake_t`, `kbtest`, `kftest`, `ebtest`, `lwtest`, `tcheck`,
  edge test 305-307 0 border-lit, `sim` x4, `sqcheck`, `memcheck`, `pftb` 8 runs 0 wrong all 158/8, the oracle's images); strict PASS.
- `p2b.sh r`: `min/grind/gate.sh` GATE PASS 3.14, pfid PASS (thrust 0.99, wind 0.90); fxt A/B/C 0 wrong; uiflow PASS on both machines
  and the ElkSD128 latch emulator; firstloop EQUAL; the title's wait 400; worldtb 19,700 standard, 0 wrong; save/restore proofs at
  3,000, 20,000, 60,000, 100,000 to the recording's end: PROOF PASS at all four.
- The bed (`fplr` against section 72's `fplu`; `fpl/docs/bed-r.md`): no late frames, background errors or lit borders; throughput up in
  all 9 (load16 1.358 -> 1.386, part 0.657 -> 0.685); wrong frames -4% (part) to +2.6% (vert).

### 74.4 Installed

Installed 2026-12-08 by `build/min/stage/fpl/install-r.sh` (`INSTALL.lock`; section 73's images checked against `installed-s.md5`;
before-copies in `fpl/install-before-r/` and `sp/SP-before-f74.bin`; the installed sources rebuilt afresh to the same images byte for
byte).  Sources: `sp/dx.6502`, `sp/sp.6502`, `sp/mksp.py`, `sp/SP.bin`.  Images: `SP.bin` `da4538b8a8b24b72ebb7296c430b5fe3`, `LOWIMG` `5256e4fd089757245df0cafaf8eb69fb` (`SPLOW.bin`, `SPLOW2.bin`:
the sprite bank's variables placed anew), `exile-min.ssd` `4dd7bc3e1eec877d2fbf1abbe1a73a33`; `GAME.rom`, the playfield bank, AUX as section 73's.  `docs/engine-api.md`
updated (`fpl/docpatch74.py`).

### 74.5 Next: more sprite work into the units (the user's follow-on)

The idle units still burn about 17,000 cycles a loop (`prof-R0`: 9,789 in the idle long slot, 7,298 in slots 6-8), and the jobs take
about 8 byte columns a loop of the 60 or so units.  Priced on this build (the playthrough, fields a loop; `fpl/qtry.sh`):
- **The room is not the limit.**  Jobs in the stepped burn's units (`JSR kj_first` there: `scal` exact with `KMV_F` 8, `KMV_P` 3) with
  the before-a-step room raised to 6 (unsafe: an upper bound) gives 3.721 against 3.725; the 16-column cap is likewise never reached in
  most fields.  Item 2 and item 3 of the follow-on are worth 0.1% at most until there is more work to queue.
- **Short rows** as one-entry jobs: `JQ_M` 2 3.728, `JQ_M` 1 3.734 (worse): an entry costs the tail about what a short loop costs.
- **What is left in the tail** (5,763 cycles a loop, `pcd` by label): the hot loops of rows not queued about 740; the sheet's (cold
  images') loop `q_cd` .. `q_bp` about 1,000 and its column and cell steps (`qs_*`) about 450; the rest is per-op set-up, clipping and
  the executor (`xi_*`, `xr_*`, `q_*` set-up, `sp_exec`), which is not column work.
- So the next build is **sheet jobs**: a byte column of a cell row of a sheet image as a unit's job.  Its row is longer than a hot
  row's (the stored byte read, the pair's shift, the colour table: about 42 cycles; the two-read head's about 55), so a unit takes a
  one-read column of up to 8 rows, and a two-read column (one in four) as two half-columns; the no-colour test can go if the colour
  table's entry for no pixels is 0 (the exclusive-or then leaves the byte).  Expected about 1% net of the queuing.

## 75. Sheet jobs: the cold images' one-read columns drawn in the units (2026-12-08)

The user approved moving more sprite work into the fixed-length 506-cycle units (74.5).  Of the follow-on's three items, item 1 was
left: the tail spent about 1,450 of its 5,763 cycles a loop on the sheet (cold-image) loop and its column steps, about 4.1 byte
columns a loop, 1.2 of them the slower two-read kind.  This section builds sheet column jobs as 74.5 designed, one-read columns first.
Work area `build/min/stage/fpl/` (`RESUME.md`; `tree-c` the build installed, `tree-cv` its `VWM=1` build).

### 75.1 What was built (installed)

- **The producer** (`sp/plot.6502` `qs_ph`, `qs_q`): at the sheet loop's head for a byte column whose pair is inside one stored byte
  (pair 1-3), the column is queued instead of drawn when the room `jq_g` has a column, the image is upright (`x_ud` 0), the cell row has
  at least `JS_M` + 1 (4) lines, and the stored column's rows are in one page (so the unit's indexed read never takes the page-crossing
  cycle).  One entry a column: `jq_m` the lines less one + &40 (bit 6: a sheet entry), `jq_il`/`jq_ih` the stored column at the cell's
  first line (`x_cw`), `jq_sl`/`jq_sh` the screen operand (`q_eor`'s), `jq_h` the colour table (`q_ct`'s operand), `jq_c` the pair's
  shift (`q_hf`'s opcode: `LSR A`, `NOP`, `ASL A`).  The tail goes on with the next column (`sp/loops.6502` `q_nx`, the loop's own column
  step).  No new arrays: the hot entries' seven are reused.
- **The unit** (`sp/part.6502` `ks_go`): `kj_go` tests `jq_m` bit 6 first (the hot way 9 cycles longer: `KJ_P` 33 -> 22, its end
  `kj_dq` shared).  Each row: `LDA img,Y` / the shift / `AND #&66` / `ORA #ct` / `TAX` / `LDA sp_ct,X` / `EOR scr,Y` / `BMI` / the
  balanced store (the result, or the byte as it was by `EOR sp_ct,X` again), 42 cycles with both 1 MHz accesses.  Y indexes both the
  image and the screen, as the sheet loop's upright X and Y do.  **No no-colour test**: the colour table's entry for no pixels is 0
  (`ct_get` never writes `q_pal`'s colour 0), so the exclusive-or leaves the byte.  The missing rows are padded (`KS_N` 6 turns of
  `NOP`/`DEY`/`BNE`, 7 cycles); `jq_c` zeroed; `KS_P` 21.  An image has no bits 6 or 7 and the colour tables' values none either,
  so the background test is the screen byte's own and the jobs commute with the tail's drawing as the hot ones do (72.1).
- **The colour tables** (`ct_get`, `cq_1`): the foreground's `ct_get` does not remake a table that a live sheet entry names (`jq_c`
  not 0, bit 6, `jq_h` the table).  Without it a queued erase could be drawn with a remade table: the game may rewrite the erased
  record's entry (the record that kept the table "used" for `ct_used`) before the next frame's units run.
- **Hot rows from 6 lines** (`JQ_M` 3 -> 5): the room is shared now, and a sheet column saves the tail about twice what a hot
  column does.
- The hot set refitted (`fpl/fitj.sh`): 3,020 bytes (section 74: 3,226).  Timed code from `KP_TB` &B58D.  `sp/tcheck.py` knows
  `ks_pt` and `sp_ct` (a page).  The playfield bank, the game bank and AUX are section 74's byte for byte.
- `min/h/jcal.mjs`: sheet entries (`SHEET`: 1 mixed, 2 only, 0 none) with random colour tables and shifts, and cells in the window's 16
  cell rows (`WIN=0` the old way: anywhere in the ring, where the field's own strip may rewrite a cell: a few bytes off the model a run,
  on section 74's build as well).

### 75.2 What was tried and dropped

| build (p4 fields a loop; section 74 3.725) | result |
|---|---|
| one-read sheet jobs, `JS_M` 0, `JQ_M` 3 (C1) | 3.706 |
| + **two-read columns** as two half-column jobs (`kx_go`: four rows each, the column before `jq_c` back; 60-cycle rows; jcal exact) | 3.706, `pfid` wind 0.86: **no gain**.  The room (16 columns a frame) is now the limit: the halves take room the hot rows had |
| ... two-read only while 8 columns of room are left | 3.708 |
| one-read, `JS_M` 3 | 3.705 |
| **one-read, `JS_M` 3, `JQ_M` 5 (installed)** | **3.701** |
| one-read, `JS_M` 3, `JQ_M` 7 | 3.714 |
| one-read, `JS_M` 5, `JQ_M` 5 | 3.705 |
| the hot set's price: C1 with `HOTBYTES` 2,810 instead of 3,010 | 3.710 (+0.1% for 200 bytes: bytes are cheap at this size) |

Where the sheet's columns went (p4, the installed build, a loop): 3.09 one-read, of which 1.71 queued and 1.38 drawn (room 0.36, up-down
0.39, short or page-crossing the rest); 1.17 two-read, drawn.

### 75.3 Measured

| measure | section 74 | **installed now (`tree-c`)** |
|---|---|---|
| the playthrough (p4 keys, 12,861 loops) | 3.725 | **3.701 (-0.64%)**; the same game at every loop |
| ... loops above 5 fields (1,723) | 7.571 | 7.345 (-3.0%) |
| ... 4802-5371 / 8843-9213 / 4100-4204 / 10468-10577 | 6.362 / 6.881 / 5.606 / 7.596 | 6.241 / 6.819 / 5.548 / 7.514 |
| tail sprite ops (p4, cycles a loop) | 5,763 | 5,477 |
| `pfid`: the wind's particles / the thrust's (gate 0.85 / 0.9) | 0.90 / 0.99 | 0.90 / 0.99 |
| 8k profile (real time) | 2.993 | 2.990 |
| whole recording, real time (`VWM=1`, the same game) | 324,955 | 324,925 (flat) |
| timing-neutral `free_cycles` (`VWM=0` / `VWM=1`) | 3,320,198,717 / 3,107,576,061 | 3,320,078,653 / 3,108,115,549 |

The gain is in the busy stretches (several sheet images on the screen); the whole recording, mostly one moving player (hot), is flat.

### 75.4 The gate (`tree-c`; logs `fpl/gate-c/`, `full-c/`, `full-cv/`, `tn-c/`, `tn-cv/`, `p2-c/`, `scal/c1.x`, bed `fplc`)

- `jcal.mjs` (400 mixed, 200 sheet only, 200 hot only): every unit 506 by every way, every slot its length, 0 screen bytes off the model,
  the queue emptied and every sheet entry's `jq_c` 0.
- `scal` (`scal.sh tree-c c1 4000 7`, `an.py c1.x u2.x`): 1,923 stepped long slots with X forced, 0-5 units: every one as long as
  section 72's at the same entry and X.
- Timing-neutral (`tncmp.sh c`): `tn-c` identical to `win/ref` (trace and game_time, 115,570 loops); `tn-cv` identical to
  `clip/tn-c12`, game_time to `pm/tn-f5`, and the oracle-equivalence trace.
- The whole recording (`full-c`): 15,196 pictures 0 wrong, 0 gap bytes, 0 stores into low's or the cold area's code; span lengths
  section 74's set exactly; every locked field 158/8; interrupts-off span at most 11,152 (`full-cv`: 15,824 pictures 0 wrong, 11,252).
- `gate.sh c`: `pslot_t` 1,040 slots 0 not of their length; `pcal` every particle way 500, slots 1,171 / 1,273 / 1,235, the long slot
  6,821; `pstep_t`, `pmake_t`, `kbtest`, `kftest`, `ebtest`, `lwtest`, `tcheck` 0 wrong; edge test 305-307 0 border-lit, 0 display
  mismatched, G/g 0; `pf/sim.py` x4; `sqcheck`, `memcheck`; `pftb` 8 runs 0 ring errors, 0 wrong, all 158/8; the oracle's images as
  `min/grind/oracle.md5`; strict PASS (run alone).
- ElkSD128 latch emulator uiflow PASS (`ufsd.py`).
- `p2b.sh c`: `min/grind/gate.sh` GATE PASS 3.13, pfid PASS (thrust 0.99, wind 0.90); fxt A/B/C (forced water, flash, earthquake) 0 wrong;
  uiflow PASS on both machines; firstloop EQUAL; the title's wait 400; worldtb 19,700 of 19,700 standard, 0 wrong; save/restore proofs at
  3,000, 20,000, 60,000, 100,000 to the recording's end: PROOF PASS at all four.
- The bed (`fplc` against section 74's `fplr`, 12 runs, 50,000 fields a main seed, J=3; `fpl/docs/bed-c.md`): no late frames, background
  errors or lit borders in any run; throughput within 1.5% either way (up in 6 of 9; load8 -1.5%); wrong frames -3.5% (still) to +1.3% (load8).

### 75.5 Installed

Installed 2026-12-08 by `build/min/stage/fpl/install-c.sh` (`INSTALL.lock`; section 74's images checked against `installed-r.md5`;
before-copies in `fpl/install-before-c/` and `sp/SP-before-f75.bin`; the installed sources rebuilt afresh to the same images byte for
byte).  Sources: `sp/part.6502`, `sp/plot.6502`, `sp/loops.6502`, `sp/sp.6502`, `sp/mksp.py`, `sp/costs.6502`, `sp/costs-bg0.6502`,
`sp/tcheck.py`, `min/h/jcal.mjs`, `sp/SP.bin`.  Images: `SP.bin` `467342eec86f5a5d98f24e74908c9aa4`, `LOWIMG` `83da36bc88ee32bcdca8a973a1d5fd34`, `exile-min.ssd`
`a9966d0891d22f7a927956a5a9392061`; `GAME.rom`, the playfield bank, AUX as section 74's.  `docs/engine-api.md` updated (`fpl/docpatch75.py`).

### 75.6 Next

- **The room is the limit now** (16 byte columns a frame: the long slot's 11 units and slots 6-8's 5).  More kinds of work (two-read
  columns, up-down sheet columns: built or sketched here) only move the room around.  The next gains need more room: the stepped
  burn's units (74.5's item 2, whose floor is the obstacle: the step's size is known only after the tail) or units that do more than
  one column (a hot cell row of up to 4 lines fits two columns in a unit).
- Two-read halves (`fpl/part-c2.6502`, `fpl/plot-c2.6502`) are kept for when the room grows.

## 76. The camera publishes the target; the true screen drives everything (2026-12-08)

The user's ruling: "Game publishes target (does all lookahead and pan math). True screen drives everything."  The game keeps its
camera maths (`refocus_on_player`, the pan `scroll_offset_*`, the lookahead and the scroll decision `do_someting_in_one_direction_scrolls`,
`L158E`, `can_we_scroll_screen`); the result is published only as the window's target T (`gfx_sync`).  The game has no view of its own:
every use of Exile's view E (table 67.1's V1-V5, G3-G6, the plotter's old view) reads the screen the engine shows, as published
(`WP_X`, `WP_Y`, `WP_SEQ`, section 67).  Work area `build/min/stage/cam/` (`RESUME.md`; `tree-c` the installed sources, `tree-b75`
section 75 rebuilt, `pop/` the pop check, `tt/` the tail's checkpoint emulator).

### 76.1 The design

- **The target.**  `screen_start_square_*` is renamed `target_square_*` in `min/exile.6502`; the old name is defined only for the BBC
  oracle (`IF MIN=0`), so no Electron code can read the target by its old name.  Readers: the scroll maths, `gfx_sync`, `gs_jump`
  (`min/snd.6502`: `pf_start` at the target's square) and `vw_make`.  The sprite bank no longer imports it, nor the scroll's velocities
  (`sp/build.sh`).
- **Two views of the screen** (`vw_make`, `min/gfx.6502`, at every refocus).  Per axis, with W the published window and d = T - W: a
  view is W + d with d limited to a lead, so T itself while the window is within the lead (the window only ever moves toward T: the view
  is where the screen will be when what the game does now is drawn, as far as the lead reaches).  Both 7 x 4 squares.
  - **S_v, visibility** (`VW_XL` .. `VW_Y`, zero page), lead 5 columns / 20 lines (section 67's): the plotter's views and its old view
    (from S_v's motion `VW_DV`, &2F7C: `e_view`), the off-screen reject, `sp_eb`, the particles' cull, and through the plots the
    on-screen flag and `reserve_objects`' choice.
  - **S_s, spawning** (`screen_offset_*`, the original's own copy of its view), lead one square, 8 columns / 32 lines (76.3): the
    squares that enter (`redraw_screen`'s handlers: doors, switches, nests, turrets, transporters), simulation membership
    (`is_object_offscreen`: promotion, demotion, the background object's mark), sound distance and eviction (`L355B`), the redraw's water.
- **The redraw from the screen's motion** (`rd_b`, page 2; `rd_go`, `rd_gen`, `min/redraw.6502`, the cold area).  When S_s moved as T
  did (`vm_fz`: S_s was T at the last refocus and is now, or the screen is forced onto T) the original's rule, instruction for
  instruction: the leading strip of the axis that moved, its handlers if that axis's low byte was 0 before; no motion, the original's
  pass.  Otherwise (the window beyond the lead: S_s moves a column and 2-4 lines a field, several squares a loop) every square of S_s
  that was not in S_s less its motion, each with its handlers.  So while the window keeps within the leads the game is the original's.
- **Jumps, starts, restores, a far target, the view re-centred** (`VW_F`: `gs_jump`, `gs_far`, `narrow_clear_screen`): both views are
  T, their motion the target's, until the window is within S_v's lead: the window is put onto the target first, then the screen
  drives.  `p_es_forget` sets `VW_DV` from the zero-page velocities at every jump, so that a restored game and one that went on from its
  save see the same old view before their first refocus.
- **Equivalence.**  `VWM=1` (measuring) forces both views to T always: that build is the original's game (76.6).
- **Room.**  Game bank: the dead particle wrappers (`p_rnd`, `p_pt_enter`, `p_pt_leave`) and their page-2 save area removed (`IF
  MIN=0`); the original's `particle_stack` (256 bytes of cold, never used in MIN) `IF MIN=0`; the strip cache's stores and refocus's
  handler flag (read by nothing in MIN) `IF MIN=0`; `gfx_sync`'s early-out by the velocities (and `VW_F`, `vm_ec`) instead of a copy of
  the view; `pull_objects_in_from_tertiary_stack` to the cold area (27 cycles a loop at 2 MHz); `vw_make`'s rare variables, its leads and
  `rd_b` in page 2.  Bank 15 bytes free, cold 9, page 2 0.

### 76.2 The playfield tail's worst case (a latent fault, fixed at the source)

Section 75's edge test seed 305 on this build showed one late field (2,648: the window's exit at line 159, 38 border pixels lit, 5,427
displayed pixels wrong).  The interrupts-off span (the window's exit `lw_de+9` to `sp_exec`'s CLI, `snd_rx+12`) was 12,630 cycles.  A
checkpoint emulator (`cam/tt/elkx-et-tt`: every fetch of the tail's checkpoints logged with its time in the field) took it apart:

| piece (2 MHz cycles) | measured worst | bound |
|---|---|---|
| window exit to `pf_tail` (the stub, `lw_clr`, `lw_pp`, `pt_qe`) | 232 | fixed |
| `pt_bnd` (`pf_want`, `pf_trim`) | 495 | |
| `pf_fill` twice: up to two map squares (`pf_sq` 247-1,387 over all 65,536 squares, `sqcheck`) | 2,220 | 2 x (1,387 + 100) |
| `pt_re` + the vertical try (`pf_try`) | 133 + 282 | |
| **the tail's own vertical step `vj_do`** (a half tile row drawn by kernels: constant) | **6,296** | 6,296 |
| `pt_bnd` after it, `pt_re`, the column try | 496 + 133 + 282 | |
| to `sp_field`, then `sp_field` to the CLI | 111 + 2,146 | |

`pf_tail` makes its own vertical step (two lines more, four a field) when a column step is wanted too, or when the window is more than
`PF_TV` lines behind.  Before this section nothing stopped it doing that in a tail that had already made two map squares: 232 + 495 +
2,974 + 415 + 6,296 + 911 + 2,257 = about 13,600 cycles, past the next display end (about 12,500 cycles after the window's exit: a span
of 12,486 was on time, 12,532 late).  **The installed build has the fault**: on 60 edge seeds (301-360) section 75's images give 3 late
fields (seeds 325, 328, 353; spans to 12,748), and 17 seeds over 12,000.

The fix (`pf/pf.6502`, `pt_tvb` in the bank's free gap, the tail's test `LDA pf_tv` made `JSR pt_tvb`: three bytes changed, no timed code
moved): the tail makes its own step only if it has made neither a step nor a map square (`pf_busy`).  Otherwise the slot makes the step
in the next field (two lines that field).  Worst case now the larger of 232 + 495 + 2,974 + 415 + 282 + 2,257 (squares, no step) and
232 + 495 + 415 + 6,296 + 911 + 2,257 (step, no squares) = **about 10,600 cycles**; measured: 60 seeds on this build 0 late, the span at
most **10,590** (section 75's sources + the fix alone: 0 late, at most 10,434), the whole recording in real time at most 9,820 (section 75: 11,204).
Margin to display end about 1,900 cycles (15%).  The fix costs nothing measurable (p4 3.701 with it on section 75's sources).

### 76.3 Spawning: the latency, the lead, and the pops

The pop check (`cam/pop/`: an emulator logging every field's displayed window and each slot's drawn and pending records, every loop's
object stack, every handler call): a spawn is an object that appears in a slot the loop after one of `redraw_screen`'s handler calls
for its square.  A **logic pop**: its rectangle shown before the logic had plotted it; an **engine pop**: plotted in time, drawn by the
tail after it was shown.  Latency: from the handler call to the object's plot p50 8-10 fields (the object is created during the player's
turn and plotted at its own); from capture to drawing (67.2) p50 5.

The lead on the spawning edge, whole recording in real time (scrolling pops; one lead for both views unless stated):

| lead (columns / lines) | spawned after its square showed | outside the visibility view at its plot |
|---|---|---|
| 0 / 0 (40,000 loops) | 25 | 22 |
| 2 / 8 | 18 | 55 |
| 5 / 20 | 5 | 7 |
| **8 / 32** | **0** | **3** |
| 16 / 64 | 1 | 5 |
| installed (section 74: spawning at the target's edge) | 2 | 13 |

So the spawning lead is one square (8 / 32), the visibility lead stays 5 / 20.  Final binary against section 75's, whole recording:

| | section 75 | this section |
|---|---|---|
| spawned after shown | 9 (5 pistol bullets, 2 doors, a switch, a bird) | 5 (3 pistol bullets; 2 doors at a teleport's seek, below) |
| outside the visibility view at its plot | 19 | 12 |
| engine pops while scrolling (the tail's backlog in fast vertical scrolls, up to 25 fields) | 10 | 9 |
| at jumps (the window cuts to the new place before the loop's plots are drawn) | 17 + 13 | 22 + 24 |

Remaining, and the engine's: (1) a jump shows the new place before any object of that loop is drawn, and the window, started at the
target's square, seeks the rest of the way showing squares above or left of the target, which the forced views do not hold; (2) the
tail's backlog in fast vertical scrolls; (3) a 7 x 4 visibility view shifted toward T loses the window's trailing edge and, in a long
loop, its leading one (the span from the window to the target would close both: not built, the user's decision).

### 76.4 Measured

- **The playthrough (p4 keys, 12,861 loops)**: section 75 3.701, this section **3.725 (+0.65%)**, the player's path identical at every loop.
  By label (`prof-c` against `prof-b75`): the view code +242 cycles a loop (`vw_make` and its clamps, `rd_gen`, `rd_b`, `gfx_sync`'s new test,
  less section 67's `p_eg`, `gs_sv`, the strip cache's stores), the game itself +141 (it plays slightly differently), the interrupt's per-field
  work +880 (more fields).  The first measurement on section 74 (+0.16%) had the same view code cost; that game happened to do about 200
  cycles a loop less.  Claws: the second clamp skipped while S_v is within its lead, `vw_make` skipped when both views are T and the target
  is still, `vm_cl`'s calling convention: 3.733 -> 3.725.
- **Removal radius (not installed; 12 kept)**, priced like for like by forking the p4 replay at 31 points, 150 loops each: 8 -3.4%, 6 -3.9%,
  4 -5.8% fields a loop; the player's path kept in 30, 31, 29 of the 31 windows.  On the whole p4 run the player leaves the playthrough for
  good at loop 588 (radius 8) or 624 (6, 4); to there -4.8 / -6.0 / -6.9%.
- Timing-neutral `free_cycles`: this build 3,193,097,533, `VWM=1` 3,197,024,317.

### 76.5 The gate (`tree-c`; logs `cam/gate-c`, `full-c`, `tn-c`, `tn-cv`, `p2-c`, `uf-c-sd`, bed `camc`)

| check | result |
|---|---|
| `VWM=1` (both views forced to T) timing-neutral, whole recording | **identical** to `clip/tn-c12/tn.trace` at all 115,570 loops; game_time identical to `pm/tn-f5`; the oracle variant `eq/otrace-eq.bin` identical |
| this build timing-neutral | the new reference (76.6); parts from `win/ref` at loop 1,305 |
| the whole recording in real time (`full-c`) | 16,817 pictures, **0 wrong**, 0 gap bytes, 0 stores into low's or the cold area's code; every locked field 158/8; span lengths section 75's set (6815-6823); interrupts-off span at most **9,820** (section 75: 11,204) |
| `gate.sh c` | `pslot_t` 1,040 slots 0 off; `pcal` units 500, every slot its length; `pstep_t`, `pmake_t`, `kbtest`, `kftest`, `ebtest` 20,000, `lwtest`, `tcheck` 0 wrong; `sim` x4; `sqcheck` 65,536 0 wrong; `memcheck` as before; `pftb` 8 runs 0 ring errors, 0 wrong, all 158/8; the oracle's images as `min/grind/oracle.md5`; strict gate (run alone) PASS |
| edge test | seeds 305-307: 0 border-lit, 0 mismatched; **60 seeds (301-360): 0 late fields, span at most 10,590** (section 75's images: 3 late, at most 12,748) |
| forced water, flash, earthquake (`fxt A B C`) | 0 wrong |
| save and restore at 3,000, 20,000, 60,000, 100,000, to the recording's end | **PROOF PASS** at all four (restore = save-and-continue, trace and game_time) |
| uiflow (both machines, and the ElkSD128 latch model), firstloop, the title's wait | PASS, PASS, PASS; EQUAL; 400 fields |
| `world/worldtb.mjs` 20,000 fields | 19,909 checked, 0 wrong |
| `min/grind/gate.sh` (SPSYM the build's) | GATE PASS 3.15, `pfid` PASS |
| the bed (`camc` against section 75's `fplc`) | no late frames, background errors or lit borders in any run; throughput up in 8 of 9 (load8 1.208 -> 1.456); wrong frames within -2% .. +11% (vert +7%, load8 +11%; main, follow, osc lower) |
| the playthrough (p4) | 3.701 -> 3.725 fields a loop (+0.65%), the player's path identical at every loop |

### 76.6 References (for later agents)

- **The timing-neutral reference is this build's own**: `build/min/stage/cam/ref/tn.trace` (md5 `f580185385a40ad221e37f36ae1292ec`), `ref/gt.bin` (`3c6d7c468f5863c50076597d35a226e5`),
  `ref/symbols.txt`.  It parts from section 67's `win/ref` at loop 1,305 (the window, and so the screen's views, beyond their leads).  A
  later change that moves the window's timing in the timing-neutral emulator moves the game wherever the window lags beyond a lead: judge it
  on its `VWM=1` build and its pictures, and make the reference again.
- **The equivalence with the original** is the `VWM=1` build's: identical to `clip/tn-c12/tn.trace`, game_time to `pm/tn-f5/gt.bin`, and
  the oracle variant `eq/otrace-eq.bin`.
- `min/grind/gate.sh` unchanged (step 4 on the `VWM=1` build).  `min/edgetest` and `world/bed`'s drivers set the target and say so by
  `vm_ec` (`gfx_sync` would otherwise skip them); `world/bed/mkbed.py` reads its own tree's `exile.6502` and driver.
- Trees copied from trees keep the edge test's `ROOT` (`min/edgetest/*.py`): set it to the tree itself before an edge run (76.7).

### 76.7 Incidents in the work (no installed file affected)

- My first gate run of `p2b.sh` still had fpl's `R=$S/fpl`: for about five minutes it ran on `fpl/tree-c` (section 75's installed sources)
  and wrote into `fpl/p2-c`, `fpl/fxt-c*` and `fpl/proof-c-*` before I killed it by PID.  fpl's `proof.txt` results (all PASS) were not
  touched; `fpl/p2-c` and `fpl/fxt-c*` were made again by fpl's own commands on the same tree (the same results); `fpl/p2-c/proof-*.out`
  (console logs) are partial.
- Copied trees kept another tree's edge-test `ROOT`, so some early edge runs loaded another tree's images; every edge figure above was
  made again with each tree's own.
- The 180-run edge sweep's episode logs (about 14 MB a run) filled the disk for some minutes; they were deleted, and the sweep's script
  now deletes each run's after it.

### 76.8 Installed

Installed 2026-12-08 by `build/min/stage/cam/install.sh` (`INSTALL.lock`; section 75's images checked against `fpl/installed-c.md5`;
before-copies in `cam/install-before/`; the installed sources rebuilt afresh to the same images byte for byte).  Sources: `pf/pf.6502`,
`pf/ipc.6502`, `pf/PF.bin`, `min/build.sh`, `min/cold.txt`, `min/exile.6502`, `min/gfx.6502`, `min/layout.6502`, `min/snd.6502`,
`min/redraw.6502` (new), `min/edgetest/driver.6502`, `min/edgetest/mkdrv.py`, `sp/build.sh`, `sp/ebtest.py`, `sp/po.6502`, `sp/SP.bin`,
`world/bed/driver.6502`, `world/bed/mkbed.py`.  
updated (`cam/docpatch76.py`: the header, 2.0.2, 2.0.4, 2.1, `gfx_sync`, 5.1, 5.7, 5.8).

| file | md5 |
|---|---|
| `sp/SP.bin` | 043b4bfa2605473067a267f515f2b110 |
| `build/sp/SP.bin` | 043b4bfa2605473067a267f515f2b110 |
| `build/min/e/SP.bin` | 043b4bfa2605473067a267f515f2b110 |
| `pf/PF.bin` | 2812bec4c95ed95ee208cca0d59cbe8e |
| `build/pf/PF.bin` | 2812bec4c95ed95ee208cca0d59cbe8e |
| `build/min/e/PF.bin` | 3961c7583c15a7511f67b7a3656704fb |
| `build/min/e/GAME.rom` | 0f9a37d011e1c585f80970b90c5485d6 |
| `build/min/e/LOWIMG` | 1c64065fb5b77a26ff4c09d4f89a0421 |
| `build/min/e/LOADER.bin` | 595d42f3134dbc8145f5b11d72cd10c6 |
| `build/min/e/AUX.bin` | 43ff1d1e4896a2d34a06883147e4248e |
| `build/min/e/SUPER.bin` | 45c99f8b5f2ca8488bdee8c097d365df |
| `build/min/e/AUXUI.bin` | 1108e99615ee15a605f33100e8d07029 |
| `build/min/e/exile-min.ssd` | 3a4345c5f39ee3218bf8012ff84302f6 |
| `build/sp/SPLOW.bin` | 684ebd488d64a5ada675e8fa8c78b453 |
| `build/sp/SPLOW2.bin` | 2856ede17f6eecce41c575c856b64e03 |

## 77. The removal test in whole squares, as the 1988 Electron original (2026-12-08)

The user's ruling: "don't trim the radius; take the sub-square term".  Exile keeps an off-screen object simulated while it is within a
radius of the view (`is_object_offscreen`: 1, 12 or 4 squares by the object's gravity flags, `funny_table_19a7`; 4 for promotion from
the secondary stack).  The BBC Micro's test also adds a carry c from the view's sub-square position (its far edge reaching into the
next square), so the kept region is 2R + 8 + c squares (BBC tape `&111D`, sizes `E0 EA C0 07 EA 03` at `&1117`).  The 1988 Electron
original (`&11D6` in its RAM, sizes `07 EA 05` at `&11D3`) drops c entirely and adds R + 1 in y where the BBC adds R + 2 (its view is
two rows taller): whole-square comparisons only.  This section does the same in the port, the radii unchanged.  Work area
`build/min/stage/place/` (`RESUME.md`; `tree-w2` the build, with section 78's placement; the research scratch on the original:
`ram.bin`, `align2.py`, `dis.sh`, not kept).

### 77.1 What was built

- **`is_object_offscreen`** (`min/exile.6502`), per axis: test 1 (`screen_offset - object - radius - 1 >= 0`: off before the view) as
  before; test 2 (`size + c + screen_offset - object + radius < 0`: off past it) without the low byte's read and compare: the same byte
  is made as `R + const + d` (`TYA` / `CLC` / `ADC #VH+1` / `ADC d` in y, where the radius there is R + 2; `ADC #VW-1` in x).  Same N
  flag, same A, as the original's with c = 0; 8 cycles and 6 bytes less an axis.  The scratch `zp_various_9b`, `9d` as before.
- **The kept region** (view 7 x 4 squares, `VW` 7, `VH` = `NVH` 4): across off - R .. off + R + 6, **2R + 7 squares** (31 at R = 12;
  before: 2R + 7 + c, so 31 or 32); down off - R - 2 .. off + R + 5, **2R + 8** (32; before 32 or 33).  The Electron original's view is
  8 squares across, so its region is 32 x 32; ours is a square narrower because the view is (making it 32 would need the comparison
  constant `VW` instead of `VW - 1`: a one-byte change, not made: the ruling is to drop the term, and the region as the original's
  formula gives it for our view).
- **`SUBSQ`** (`min/build.sh`, `-D SUBSQ`): 1 keeps the sub-square term, the original's code byte for byte: **the measuring build**.
  Its default is `VWM`'s value, so every `VWM=1` build (the equivalence with the original, plan 67.10) keeps the term; the oracle
  (`ORACLE=1`) defines it 1.  `SUBSQ=1` with `VWM=0` is section 76's game: its timing-neutral trace must be section 76's reference.
- **`min/grind/gate.sh`** step 5 (`pfid`) runs on a `SUBSQ=1` build (`build/min/es`, made in step 1): the build itself plays another
  game from loop 128 of the recording and its player is elsewhere at loop 4,800 (153, 60) instead of in the wind west of the ships
  (132, 50), so the wind scene has no particles to follow; the particles' code is the same in both builds.

### 77.2 The divergence

The timing-neutral run (the whole recording, 115,570 loops) parts from section 76's game at **loop 128**: an object of type &50 at
square (&98, &4D) is moved to the secondary stack (slot 26) where section 76 keeps it in primary slot 9.  The spawning view is at
y &3B.80 (4 squares down: its last, partial square &3F); for R = 12 the limit down is off + R + 5 + c = &4C + c, and the view's low byte
&80 >= &40 gives c = 1 in section 76: the object at &4D is just inside; whole squares put it just outside.  From the next loop the
number of objects processed differs, the random numbers (&D9-&DC) part at loop 129, `game_time` at 137, and it is another game: the
player's square first differs at loop 1,637 (and in 106,722 loops of 115,570), and at loop 4,800 the player is at (153, 60), not (132, 50).

### 77.3 Measured

| measure | section 76 (term kept) | whole squares |
|---|---|---|
| p4 like for like: 63 windows of 150 loops forked every 200 loops from the term-kept build, the term's reads patched out in the fork (`place/tools/ssq.mjs`) | 3.728 | **3.682 (-1.24%)** |
| ... the 60 windows in which the player keeps the recorded path for all 150 loops | 3.654 | 3.625 (-0.78%) |
| ... the 16 slow windows (above 4.5 fields a loop) | | -1.96% |
| p4 whole replay of the build (`rp.mjs`): the same path to loop 623 | 2.878 | 2.827 (-1.78%) over loops 0-623; the player leaves the recorded path at loop 624 |
| the routine itself (p4, cycles a loop: test 2 run 1.75 times a loop in y, 1.45 in x, 8 cycles less each) | | about -26 |
| timing-neutral, whole recording (another game from loop 128): `free_cycles` | 3,174,866,301 | 3,171,701,117 (-0.10%) |

(The patched fork runs `CLC` x 5 in place of the read and compare, 4 cycles slower an axis than the real code, which is 8 faster: the
real build is about 40 cycles a loop, 0.1%, better than the like-for-like column.)  The gain is in the busy scenes: fewer moving
objects kept at the edge of the 12-square radius.  The whole recording, mostly one player on the surface, is nearly flat.

### 77.4 The references

- **The timing-neutral reference** is now this build's own (sections 77 and 78 together): `build/min/stage/place/ref/tn.trace` (md5
  `c58a59a52846ca32acf0a58a573fc69e`), `ref/gt.bin` (`91041a7d44052dd33570736aac283e0c`), `ref/symbols.txt`.
- **Section 76's game** is the `SUBSQ=1` build's: its timing-neutral trace (`place/tn-w2k`) is identical to section 76's reference
  (`cam/ref/tn.trace`, `gt.bin`) at all 115,570 loops, trace and `game_time`.
- **The original's** is the `VWM=1` build's (the term kept by `VWM`): identical to `clip/tn-c12/tn.trace`, `game_time` to
  `pm/tn-f5/gt.bin`, and the oracle variant `eq/otrace-eq.bin` (`place/tn-w2v`).

## 78. Code placement for the playthrough: the bank and the cold area picked again, hot leaves in line (2026-12-08)

The user's ruling: "optimise code placement based on current stimulus".  `min/cold.txt` (what lives in main memory at 1 MHz rather than
in the game bank) was picked from the 8k regression recording, which never goes underground; in the playthrough's slow scenes cold
code pays about 50% (`build/min/stage/logic/REPORT.md`, ranked fix 2).  This section profiles the playthrough (the p4 keys, fpl's
frozen 12,861 loops) on section 76's build, picks the bank against the cold area again to minimise cycles over the whole playthrough
(every loop counted as it falls, the slow stretches included), and takes the other placement items the profile shows.  Logic
identical: the build with section 77's term kept (`SUBSQ=1`) is section 76's game, trace for trace.  Work area
`build/min/stage/place/`.

### 78.1 The profile and the price of a place

- p4 on section 76's build: 3.725 fields a loop; game logic 33,582 cycles a loop.  The cold area's movable code costs 670 cycles a loop
  of 1 MHz penalty (1.4%); the rest of main memory's time is the interrupt's stub and low (fixed there).
- The price of an instruction's place, from the profile itself: in the cold area every cycle is a 1 MHz cycle (2 x base: `LDA zp` 6.01,
  `CLC` 4.01); in the bank only data in main memory is (`LDA zp` 4.39, `STA zp` 4.11, `LDA abs` of bank data 4.0).  The delta an
  execution, by opcode, where both places have more than 2,000 executions (`STA zp` 1.90, `LDA zp` 1.62, implied 2.00, `LDA abx` 3.84,
  `JSR` 1.91, `RTS` 1.48, ...), else the instruction's program-stream bus cycles; a branch half its cold time.
- **Groups** as `min/pickcold.py` makes them (blocks joined by a branch, a fall-through, or a conditional spanning them).  Movable: code
  only, all blocks hot or cold, no key function, nothing in `min/hot.txt`.  141 groups, 12,886 bytes (6,471 in the bank).
- **The source's own `lowhot` tags** (102 blocks, from the BBC staging build's room): `min/cold.txt` cannot bring them into the bank.
  New: **`min/banked.txt`** (read by `min/streams.py` as `BANKED`, beside `OVERFLOW`): blocks the source tags `lowhot` that go to the
  bank.  (Found the hard way: `switch_effects` and `get_object_velocities` are in both the tags and `min/cold.txt`; taking them off the
  list did nothing, and the first pick's sums were 65 bytes out.)

### 78.2 What moved (the knapsack: `min/grind/repick.py`)

`min/grind/repick.py TREE PROFS [OUT]` (new; `op6502.py` beside it): the groups' costs in each place from one or more pcprof dumps
(weighted), a 0/1 knapsack over exact byte sums with the bank's room as the upper bound and the cold area's as the lower; `SRCLOW=1`
lets source-tagged blocks move; writes the new `cold.txt` and `banked.txt`.  The bank's room was the limit (15 bytes free, the cold area
9): the gain is in the exchange.  Chosen on p4 (cycles a loop of 1 MHz penalty saved; in brackets the 8k profile's):

| into the bank | bytes | p4 (8k) |  | into the cold area | bytes | p4 (8k) |
|---|---|---|---|---|---|---|
| `switch_effects` (source-tagged) | 54 | 43.9 (0) | | `handle_turret` (+ robots, 5 blocks) | 64 | 16.8 (14.6) |
| `get_sprite_from_velocity` | 30 | 37.0 (3.0) | | `something_motion_related` | 56 | 16.8 (8.1) |
| `get_angle_between_objects` (source-tagged) | 44 | 18.2 (3.2) | | `speed_up` (11 blocks) | 57 | 15.5 (14.3) |
| `get_object_centre` | 29 | 17.9 (3.5) | | `find_a_target_and_fire_at_it` | 34 | 9.4 (6.3) |
| `process_collision_velocities` | 47 | 13.5 (3.3) | | `process_screen_background_flash` | 35 | 7.0 (7.0) |
| `move_towards_target` (+ `_with_probability_x`, source-tagged) | 30 | 10.4 (0) | | `handle_cannon` | 19 | 3.4 (4.6) |
| `give_minimum_energy` | 18 | 10.1 (1.5) | | `store_object_x_y_in_stack` | 11 | 3.1 (4.1) |
| `compare_this_object_x_y_tx_ty` | 11 | 6.9 (0) | | | | |
| `add_particle_to_stack` | 5 | 4.8 (6.0) | | | | |
| **total** | 268 | **163 (20)** | | **total** | 276 | **72 (59)** |

Net estimate -91 cycles a loop on p4, +39 on the 8k profile (the turrets and `speed_up` are surface code).  A weighting of the 8k profile
(0.25 to 1.0) changes the choice by a few cycles either way; p4 alone was kept.  The rest of the warm cold code (`handlers_start` 133 bytes
42 cycles, `set_targetting_flags` 301 / 59, `handle_plasma_ball` 307 / 54, `handle_imp` 293 / 36, `npc_fast_absorb` 170 / 35,
`handle_nest_dweller` 199 / 29, `handle_teleport_beam` 167 / 26: about 0.12-0.3 cycles a byte) would need room the bank does not have:
its coolest movable code is already at 0.18-0.3 a byte.

### 78.3 Hot leaves in line (REPORT.md fix 4)

The JSR sites by executions a loop and the callee's size (`place/tools/sites.py`: straight-line callees to one RTS, no stack tricks; a
JSR/RTS pair is 19.2 cycles in the bank, the stack being main memory).  In line, the original kept for the oracle (`IF MIN`):

| site | callee | a loop | cycles a loop | bytes |
|---|---|---|---|---|
| `calculate_angle_from_velocities` (its only caller) | `get_opposite_velocities` (removed from the MIN build) | 3.44 | -66 | -4 |
| `p_plot_player` | `plot_background_strip_from_cache` (MIN body: `LDX #&FF` / `STX strip_length`) | 1.02 | -20 | +1 |
| `p_plot_player` | `scroll_screen` (MIN body: the guard and `DEC can_we_scroll_screen`) | 1.02 | -20 | +5 |
| `dws_ret` | `make_positive` | 1.02 | -20 | +4 |
| `L3915` | `make_positive` | 0.80 | -15 | +4 |
| `mn_j` | `move_object_in_one_direction_with_given_velocity` | 1.42 | -27 | +12 |

About -168 cycles a loop for +22 bytes.  Considered and left: `pq_tick` (`elkrun.mjs` counts ticks at its address and the drivers call
it), `make_positive` at `L355B` (twice, 10 cycles each: the 8 bytes went to the measuring build's room, below), `calculate_object_maxes`
at `mn_j` (27 cycles for 37 bytes), `handle_background_object` (`TSX`: its handlers unwind to the saved stack pointer), `process_objects`
(already tail-chained).

### 78.4 Page crossings and zero page

- **Taken branches that cross a page** (game bank, p4; estimated as a branch's executions less its next instruction's): 172 cycles a loop
  on section 76's layout, 102 of them the support search's loop (`consider_next_support` .. `L2A8C`, `&ACFA`-`&AD1x`: its backward
  branches straddled &AD00).  On this layout the loop sits in one page: **80 cycles a loop** left (the sound tick's `st_nx`, `st_lp`;
  `p_acy_xi`, `hco_typed_jsr`, each under 11).  The layout decides this: any later change that moves the support loop should be checked
  (`place/tools/cross.py TREE PCPROF`).
- **Indexed reads that cross**: 181 cycles a loop, 150 of them the same loop's object-stack reads: it counts Y from &F0 to &FF (so that
  `INY` / `BEQ` ends it), and table - &F0 + Y crosses a page for any table not at &xxF0.  Counting Y from 0 costs a `CPY` a turn (2
  cycles, more than the 1 it saves on the first read; the found path's `TYA` / `ADC #$10` and the exit's Y would change too): left.
- **Zero page**: in the bank a zero-page access costs 4.1-4.4 cycles, an absolute access to the bank's own data 4.0 (a read-modify-write
  8.0 against 6.0), but moving a game variable out of zero page changes the traced state and costs a byte an instruction: not done.

### 78.5 Room

Bank: section 76 15 bytes free (to `TH_SPDRAW`), section 77 frees 12, the inlines take 22, the exchange 8: **13 free**; the measuring
build (`SUBSQ=1`, the original's 12 bytes) **1 free**.  Cold area 9 -> **1 free**.  (The first pick, before the measuring build was made,
filled the bank; the `L355B` inlines were given up for its room.)

### 78.6 Measured (the `SUBSQ=1` build: section 76's game; the build itself adds section 77)

| measure | section 76 | **section 78 (`SUBSQ=1`)** |
|---|---|---|
| the playthrough (p4, 12,861 loops) | 3.725 | **3.694 (-0.83%)**; the same game at every loop |
| ... loops above 5 fields (1,675) | 7.567 | 7.356 (-2.8%) |
| ... 4802-5371 / 10468-10577 / 8843-9213 / 4100-4204 | 6.260 / 7.514 / 6.846 / 5.577 | 6.186 / 7.450 / 6.757 / 5.529 |
| game logic (p4, cycles a loop) | 33,582 | 33,224 (-358) |
| 8k profile (real time) | 3.021 | 3.009 (-0.4%) |
| timing-neutral `free_cycles` (whole recording, `VWM=0` / `VWM=1`; the same game) | 3,193,097,533 / 3,197,024,317 | 3,174,866,301 / 3,178,502,813 (-0.57% / -0.58%) |

With section 77 (the build as installed), p4 like for like (77.3's 63 windows): section 76 3.728, section 78 alone 3.697 (-0.85%),
**both 3.651 (-2.08%)**.  The bed (`plcw2` against section 76's `camc`, 12 runs, 50,000 fields a main seed): no late frames, background
errors or lit borders in any run; wrong frames, S, SL, ST and throughput as section 76's within 1% (the bed drives the game bank's
`gfx_sync` and `plot_object` only).

### 78.7 The gate (sections 77 and 78 together: `place/tree-w2`; logs `place/gate-w2/`, `full-w2/`, `p2-w2/`, `proof-w2-*/`,
`etlogs/`, `uf-w2-sd/`, `tn-w2k/`, `tn-w2v/`, `ref/`; bed `plcw2`)

- Timing-neutral: the build's own (section 77's divergence, 77.2) is the new reference, `place/ref/`; the `SUBSQ=1` build (`tn-w2k`)
  **identical to section 76's reference** `cam/ref/tn.trace` and `gt.bin` at all 115,570 loops; the `VWM=1` build (`tn-w2v`) identical to
  `clip/tn-c12`, `game_time` to `pm/tn-f5`, and `eq/otrace-eq.bin`.
- The whole recording in real time (`full-w2`, another game from loop 128): 16,417 pictures **0 wrong**, 0 gap bytes, 0 stores into low's
  or the cold area's code; span lengths section 76's set exactly (6,815-6,823; 1,171; 1,273; 1,235; 316/444); every locked field 158/8
  but the same four start and jump fields as section 76's run; interrupts-off span at most 9,820 (section 76: 9,820).
- `gate.sh w2`: `pslot_t` 1,040 slots 0 not of their length; `pcal` every particle way 500; `pstep_t`, `pmake_t`, `kbtest`, `kftest`,
  `ebtest`, `lwtest`, `tcheck` 0 wrong; `pf/sim.py` x4; `sqcheck` 0 wrong, `memcheck`; `pftb` 8 runs 0 ring errors, 0 wrong, every field
  158/8; the oracle's images as `min/grind/oracle.md5`; strict PASS (run alone: the gate's own step fails on `PFSYM` as before).
- The edge test, seeds 301-360 (section 76's tail fix in), each 6,000 fields with particles: **0 border-lit fields, 0 display-mismatched fields, G and g 0 in all 60** (`place/etsweep.sh`, logs `etlogs/`; each run loaded this tree's own images: its `ROOT` checked).
- `p2b.sh w2`: `min/grind/gate.sh` (the tree's, 77.1) **GATE PASS** 3.27, step 4 (`VWM=1`) 3,000 loops identical, step 4b 55 pictures 0
  wrong, `pfid` PASS on the `SUBSQ=1` build (thrust 166 followed, wind 56; wind steps 0.92); forced water, flash, earthquake (`fxt` A,
  B, C) 0 wrong; uiflow PASS on both machines; ElkSD128 latch emulator uiflow PASS (`ufsd.py`); firstloop EQUAL; the title's wait 400;
  worldtb 19,700 of 19,700 standard, 0 wrong.
- Save and restore at 3,000, 20,000, 60,000 and 100,000 to the recording's end: **PROOF PASS** at all four (restore = save-and-continue,
  trace and `game_time`).  Against the run never saved: 100,000 identical but the map lookup's scratch; 3,000, 20,000, 60,000 part
  (window lag after the restart, plan 67.7).

### 78.8 Installed

Installed 2026-12-08 by `build/min/stage/place/install.sh` (`INSTALL.lock`; section 76's images checked against `cam/installed.md5`;
the sources replaced checked against section 76's; before-copies in `place/install-before/`; the installed sources rebuilt afresh to the
same images byte for byte).  Sources: `min/exile.6502`, `min/streams.py`, `min/build.sh`, `min/cold.txt`, `min/grind/gate.sh`; new
`min/banked.txt`, `min/grind/repick.py`, `min/grind/op6502.py`.  Images: `GAME.rom` `976ec87b8a40bf315a7990c5dd933c3e`, `LOWIMG`
`ad0354a4b3b014c6c54d9f09a6be1420`, `LOADER.bin` `fdeabeae285a5e1c9af0c3e0617375a3`, `AUXUI.bin` `2e145c8f22818c7c23231d14197be62a`,
`exile-min.ssd` `73d0ba2b1c6e263be239815469517b7a`; the sprite and playfield banks, AUX and SUPER as section 76's.  `min/grind/gate.sh` on
the installed port (`place/ggate-inst.out`): oracle binaries unchanged, the oracle trace right, step 4 identical, step 4b 0 wrong pictures, `pfid` PASS: **GATE PASS** (3.27 fields a loop).  `docs/engine-api.md` updated (`place/docpatch77.py`).

### 78.9 Next

- The support search's loop: its object-stack reads cross a page by construction (Y from &F0), about 150 cycles a loop on p4; a rewrite
  with Y from 0 and the found path's `TYA` / `ADC #$10` changed would need the exit's Y kept (a grind item, not placement).
- More of the warm cold code (`handlers_start`, `set_targetting_flags`, `handle_plasma_ball`, `handle_imp`: 0.12-0.3 cycles a byte) needs
  bank room: grind bytes first.  The measuring build's 12 bytes (`SUBSQ=1`) are the bank's only slack.
- After any change that moves code in the bank, run `place/tools/cross.py` on a p4 profile: the support loop straddling a page again
  costs about 100 cycles a loop.

## 80. No op waits for the jobs' room (2026-12-14)

The user's go-ahead for "V5" of `build/min/stage/worst/REPORT.md`: keep the line-loop and sheet jobs (sections 72, 75) but drop the
room wait (`xr_jc`), so no op ever waits for the jobs' room.  The worst-loop study measured it with the bytes poked into the bank (-2.5%
at the worst 1%, -2.3% at the worst 0.1%, +0.2% at the mean, fewer positions never shown).  It supersedes plag's tree-a (section 79's
draft, not installed), which exempted only the player's op.  Work area `build/min/stage/v5/` (`src` the sources, `tree-v5` the build,
`tree-v5v` its `VWM=1` build, `tree-base`/`tree-basev` the installed sources rebuilt; tools in `v5/tools/`).

### 80.1 What was built (installed)

- `sp/dx.6502`: the call `JSR xr_jc` and its branch at `xr_g0` gone (the op goes straight on to the time rule, `xr_jk`'s code);
  `xr_jc`, `jd_op`, `jd_rec` gone; the tail's end sets `jq_g` and goes to `LW_EP` (the `jw_f`/`jw_n` count gone); `xe_run` no
  longer copies `jq_g` to `jq_g0`.
- `sp/sp.6502`: `JW_MAX` gone.  `sp/mkvars.py`: `jq_g0`, `jd_t`, `jw_n`, `jw_f` gone.
- The jobs, the room (`jq_g`: 16, 4 before a step), the producers (`qg_u`, `qg_d`, `qs_q`) and the units are as before: a row that does
  not fit the room is drawn by the tail, as it always was.
- **Bytes**: 217 bytes of the sprite bank's code (`&8000-&B583` -> `&B4AA`: free below the timed code 10 -> 227), 4 bytes of the
  gaps' variables (6 -> 10 left).  The hot set, the data (`&86D0-&9C63`), the timed code (`&B58D-&BF10`) and every gap variable's
  address are as installed; `SPLOW` moves two code addresses (`LOWIMG` 4 bytes).  The 227 free bytes are not yet used (a refit of the
  hot set, `fitj.sh`, would take them; the bed's own refit gives 3,060 against the installed bed's 2,980).
- `GAME.rom`, `LOADER.bin`, the playfield bank, AUX, `SUPER.bin`, `AUXUI.bin` byte for byte as section 78's.

### 80.2 Measured on the playthrough (`autoplay/runs-pin3/p20/run.keys.bin`, 87,520 loops, a copy in `v5/keys/`)

Two ways, both in real time on pin3's emulator with worst's loggers (`v5/tools/run5.mjs`, `win5.mjs`, `an5.py`, `winan5.py`):

- **Like-for-like windows** (`winan5.py`; worst's method): pin3 replayed to each window's start and forked; in the fork the sprite bank
  gets worst's V5 bytes (`xr_jc` = `CLC`/`RTS`, `worst/patches/V5.txt`).  108 windows, 16,430 loops: the 68 windows round all 874 of
  the playthrough's worst-1% loops (9 fields or more) and 40 random windows of 150 loops.  The man is where the installed build has
  him in every loop of every window.
- **The source build itself, whole runs** (`an5.py`): the installed build and `tree-v5` from loop 0 on the same keys.  The real-time
  game parts at loop 13,643 (another window timing; the man where pin3 has him to there), so they are compared on loops 1-13,642
  (13,633 used, the jumps out).  The poked build (`whole-v5p`) and the source build play the same game to loop 48,466, and match on
  the shared stretch (+0.40% / +0.16% at the mean; -2.35% / -2.80% at the base's worst 1%): the poke stands for the source build in
  the windows.  (A transplant of the source build's bank into a fork was tried and dropped: the bank keeps code addresses in its state.)

| measure | installed | V5 (windows) | | installed | V5 source (whole, loops 1-13,642) | |
|---|---|---|---|---|---|---|
| fields a loop, mean | 3.590 (random windows) | 3.592 | +0.07% | 3.540 | 3.545 | +0.16% |
| the worst 1% loops (the installed build's), mean | 10.714 (874) | 10.447 | **-2.49%** | 9.713 (136) | 9.441 | -2.80% |
| the worst 0.1% loops, mean | 14.345 (87) | 14.034 | **-2.16%** | 11.429 (14) | 11.071 | -3.12% |
| each build's own worst 1% / 0.1% | 10.714 / 14.345 | 10.654 / 14.241 | -0.56% / -0.72% | 9.713 / 11.429 | 9.684 / 11.286 | -0.30% / -1.25% |
| positions never shown, all ops | 9.67% | 8.96% | | 7.19% | 2.76% | |
| the man's positions never shown | 28.88% | 26.47% | | 12.77% | 4.79% | |
| ops half drawn (a display end during the op), all | 5.41% | 5.31% | | 2.66% | 2.49% | |
| the man's ops half drawn | 4.68% | 4.30% | | 0.00% | 0.00% | |
| the man's latency (his publish to its op's end), mean | 1.87 fields | 1.68 | | 1.35 | 1.12 | |
| ... 3 fields or more / p99 / most | 18.0% / 10 / 29 | 12.9% / 10 / 27 | | 8.9% / 5 / 17 | 2.6% / 5 / 17 | |

The windows over-represent the damaged-player endgame and the fights (their loops average 5.1 fields).  The worst loops gain about
2.5% (the held op's rows were drawn a tail later, on top of that tail's own); the mean is flat; fewer positions are dropped and the
man's op waits less.  Each build's own worst loops move less (-0.6%): the slowest loops are mostly logic (REPORT.md section 1).

### 80.3 The gate (`tree-v5`; logs `v5/gate-v5.out`, `full-v5/`, `full-v5v/`, `full-basev/`, `tn-v5/`, `tn-v5v/`, `p2-v5/`, `etlogs/`, `uf-v5-sd/`, bed `v5bed`)

- **Timing-neutral** (`tncmp.sh v5`): `tn-v5` identical to section 78's reference `place/ref` (trace and `game_time`, 115,570 loops);
  `tn-v5v` identical to `clip/tn-c12`, `game_time` to `pm/tn-f5`, and the oracle variant `eq/otrace-eq.bin`.  `free_cycles` (`VWM=1`)
  3,178,502,813 -> 3,187,020,733 (+0.27%).
- **The whole recording in real time** (`full.sh`, `LSPAN_OFS=12`): `full-v5` 15,914 pictures 0 wrong, 0 gap bytes, 0 stores into
  low's or the cold area's code; span lengths section 78's set exactly (6,815-6,823; 1,171; 1,273; 1,235; 316/444); every locked field
  158/8 but the same four start fields; interrupts-off span at most 10,008 (section 78: 9,820; the budget, window exit to display end,
  12,522).  The `VWM=1` pair (the same game): installed 332,900 fields, 15,783 pictures 0 wrong, span at most 9,772; V5 333,222
  (+0.10%), 15,772 pictures 0 wrong, at most 10,142.
- **Edge test** seeds 301-360 (6,000 fields each, particles 0.5): 0 late fields, 0 border-lit, 0 display-mismatched, G and g 0 in all 60.
- `gate.sh v5`: `pslot_t` 1,040 slots 0 off; `pcal`; `pstep_t`, `pmake_t`, `kbtest`, `kftest`, `ebtest`, `lwtest`, `tcheck` 0 wrong;
  `pf/sim.py` x4; `sqcheck` 0 wrong, `memcheck`; `pftb` 8 runs 0 ring errors, 0 wrong, every field 158/8; the oracle's images as
  `min/grind/oracle.md5`; strict PASS (run alone; in the gate the same `pf_x` assertion as section 78's own gate); `simx` the same
  BG8 assertion as section 78's (the harness).
- `p2b.sh v5`: `min/grind/gate.sh` GATE PASS 3.28, step 4 (`VWM=1`) identical, `pfid` PASS; uiflow PASS on both machines and on the
  ElkSD128 latch emulator; firstloop EQUAL; the title's wait 400; worldtb 19,700 of 19,700 standard; forced water, flash, earthquake as below; save and restore at 3,000, 20,000, 60,000 and
  100,000 to the recording's end: **PROOF PASS** at all four (restore = save-and-continue, trace and `game_time`).
- **Forced effects** (`fxt`): A and C 0 wrong; B 1 of 981 displayed pictures flagged (loop 2,222, a field under water): the picture is
  the ring exactly at the window's place two lines up (`tools/fxoff.mjs` on the dumped field: 0 lines wrong at dy -2, 60 at dy 0): the
  field was shown before a vertical step that had completed, both views agreeing, by the time the check read them, so the harness's
  "moving" test let it through.  A whole, consistent picture; the installed build's run (another timing) has no such field.
- **The bed** (`v5bed` against section 78's `plcw2`, 12 runs, 50,000 fields a main seed, J=3; each with its own bed refit of the hot set):
  no late frames, background errors or lit borders in any run; throughput up in all 9 (main 0.716 -> 0.722, load16 1.406 -> 1.442,
  load8 1.445 -> 1.477, follow 0.760 -> 0.781); wrong frames down or equal in 8 of 9 (load8 -8%, main -0.9%; osc +0.6%).

### 80.4 Installed

Installed 2026-12-14 by `build/min/stage/v5/install.sh` (`INSTALL.lock`; section 78's images checked against `place/installed.md5`;
the sources replaced checked against section 78's; before-copies in `v5/install-before/` and `sp/SP-before-f80.bin`; the installed
sources rebuilt afresh to the same images byte for byte).  Sources: `sp/dx.6502`, `sp/sp.6502`, `sp/mkvars.py`, `sp/SP.bin`.  Images:
`SP.bin` `88b95a714891ef671ce15160076d5e44`, `LOWIMG` `359531d09a3e9bf96032b7506fa02f45`, `exile-min.ssd` `84b6dada168ed9a060a52901f4a477a9`,
`SPLOW.bin` `53208a006a2ee899c63fcd996aae0a2a`; `GAME.rom`, the playfield bank, AUX, `LOADER.bin`, `SUPER.bin`, `AUXUI.bin`, `SPLOW2.bin` as
section 78's.  
`docs/engine-api.md` updated (`v5/docpatch80.py`: the header, 2.4's jobs paragraph, 3.1).  autoplay's pin3 is unchanged (the
playthrough keeps its own build).

### 80.5 Next

- The 227 free bytes: a hot-set refit (`fitj.sh`; about 0.2% a hundred bytes, plan 72.5) or other bank work.
- The worst loops are mostly logic (REPORT.md section 1: 62%); the idle units are the variance lever (REPORT.md 6.6).

## 81. Every object handler in the game bank? Tables to main memory, AUX, and a pick for the worst loops (2026-12-14)

The user's ruling (2026-12-14): "assume that all object handlers are hot unless you can absolutely prove otherwise"; place2
(`build/min/stage/place2/REPORT.md`) found 77 of the 82 handlers in the cold area and no handler that can be proved dead, so
pinning all of them in the bank needs about 5,214 bytes more bank room.  The user: "try them all; the 'swap rarely used tables
to main ram' trade feels good and quick to quantify".  Three levers, in that order; then a build of the combination.  Work area
`build/min/stage/hot/` (private trees `tree-*`, tools in `hot/tools/`); nothing installed, nothing in `min/` or `build/min/e`
written.  Base: the live `min/` of 2026-12-14 18:50 (`hot/base-sources.md5`; `GAME.rom` 976ec87b, `LOWIMG` 359531d0, i.e.
section 80 as installed), unchanged when this was written.

Units: cycles a loop of movable code (the knapsack's objective: the code and data that can change place, priced in each
place), on three profiles: **bb** = place2's BBC-derived whole playthrough (`seg/bbfull.bin`, 119,417 loops, 68-100%
underground), **rand** and **worst** = new Electron profiles of the installed build on the playthrough itself
(`hot/prof-rand.bin`: pin3's 40 random 150-loop windows of the p20 keys, 5,880 loops; `hot/prof-worst.bin`: the 68 windows
round all 874 of the playthrough's worst-1% loops, 10,245 loops; section 81.5 says how they were made).  Today's movable
code costs about 34,700 (bb), 19,700 (rand) and 32,300 (worst) cycles a loop.

### 81.1 Lever 1: tables to main memory (the first number the user asked for)

What the bank holds that is not code: about 4.9K.  Every data block was priced by its accesses a loop on each profile
(`hot/tools/tables.py`: every instruction whose operand falls in it, by address, so `table+N` reads are charged to the table
they land in; the (map_address),Y and sound pointer reads added by hand) times what main memory costs bank code (calibrated
on the Electron profile: a read +2.0 cycles, `STA abs` +2, `STA abs,X` +3, `INC abs` +3.5).  Then the hazards, one by one:

| kept in the bank | bytes | why |
|---|---|---|
| the state block `background_strip_cache_sprite` .. `sprite_and` | 899 | the save format, the loader's restore, the trace's comparison by offset |
| the six PX bytes (`scroll_offset_x` ..`retrieve_object_marker`) | 6 | the loader writes them after LOW; the save reads them |
| `sprite_width_lookup`, `sprite_height_lookup`, `sprite_offset_a_lookup`, `sprite_offset_b_lookup` | 381 | the harness reads the first two from the bank; `sprite_height_lookup` is read past its end into the other two (plan 14) |
| `background_objects_handler_lookup` and `background_strip_cache_orientation` | 264 | read past their end into the state block (`+179,Y`, `+214,Y`, Y to &FF) |
| `object_times_17`, `background_objects_range`, `object_type_ranges` | 35 | reached from the block before them (`L19A6,X`, `..._minus_one,Y`, `object_collision_with_other_object_sides+1,Y`) |
| every block under 8 bytes, the sound channels' tables | about 200 | interleaved and indexed across: moving `screen_offset_x_old` etc. made `vw_make`'s `STA screen_offset_x,X` (X = 2) write `sound_max_channels` and the sound tick hung the game in its first loop (found by bisection, 81.4) |
| `function_table`, `function_table_h` | 78 | `min/h/kbtest.mjs` patches `pk_down` to store into `function_table` |
| `wall_base_y_lookup` | 168 | page-aligned, 80 reads a loop through its pointers |

What can move (`hot/data5.txt`), each priced on bb / rand / worst:

| table(s) | bytes | cycles a loop in main memory (bb / rand / worst) |
|---|---|---|
| `map_data` (read only through (map_address),Y: 6.7 a loop on the BBC, 0.5 on the Electron, the square memo) | 1,024 | 13.3 / 0.9 / 1.0 |
| the original's object tables, moved as one run (`particle_tables` .. `object_handler_table_h`: `object_sprite_lookup+101,Y` reads on to 255 bytes past) | 677 | 48.0 / 19.4 / 40.2 |
| the original's background tables, one run (`background_sprite_lookup` .. `background_objects_x_lookup_low`: `background_wall_y_start_lookup,Y` reads 64 into a 40-byte table) | 579 | 112.6 / 38.3 / 70.0 |
| `sound_data_big_lookup_table` (the tick reads it every field) | 208 | 4.4 / 21.5 / 43.9 |
| `switch_effects_table`, `energy_by_range` | 79 | 5.4 / 7.5 / 8.1 |
| dead in this build: `keys_to_check`, `palette_value_to_pixel_lookup`, `pixel_table` | 71 | 0 |
| **all** | **2,638** | **184 / 88 / 163** |

Of the 2,638 bytes, 853 are dead in the Electron build (no instruction of the bank, low or the cold area refers to them:
`object_handler_table` 121, `background_palette_lookup` 64, `background_objects_x_lookup_low` 255, the three 9-byte offset tables,
`keys_to_check`, the two pixel tables); they move with their runs, not on their own, because the runs are read across.
**Lever 1: 2,638 bytes of bank room for 184 / 88 / 163 cycles a loop** (an estimate a byte of 0.07 / 0.03 / 0.06), against
the cold handler code's 5,231 bytes, which is worth 796 (bb) a loop in all.  The bank's coolest code costs 0.37 cycles a
byte and more to evict (place2 3), so data goes first.

Mechanics: a data block goes to the cold area by naming it in `min/cold.txt`, like code.  Two build changes make that legal:
`min/streams.py` `FLAT=1` (set by `min/build.sh` for the Electron build only: the BBC staging build's rule that low and common
code may not refer to the cold area does not apply where both are always addressable; data only, code references still checked)
and `min/layout.6502`'s assertion kept for the state block only (the original's &0206-&07FF tables before it may leave).  No
change to `min/exile.6502`.  `map_data` leaving the bank moves `map_address`'s page (zero page &A5): `min/h/tracecmp.mjs`
follows it by the symbols already; `min/h/elkrun.mjs`'s check against a port's trace needs the trace's own symbols
(`TRACESYM`, 81.6).

### 81.2 Lever 2: the AUX bank

What is free in AUX at game time and survives a trip to the Supervisor (`AUXD.bin` scanned, `min/ui.6502`'s map): &B0F7-&B1FF
(265), &B25A-&B3FF (422), &B8E0-&B9FF (288), &BEE0-&BF1F (64), &BF35-&BFFF (203): about 1,240 bytes in five pieces;
&AEB9-&AFFF (327) too if SVA is held to &AEB8.  &8A67-&8BFF and &A900-&AEB8 (1,830) are free while the game runs but SVA is
loaded over them for F1/F2/F6, so code there would need `ld_run` to put it back each time.

What could live there: code that touches nothing of the game bank (AUX and the game bank are never paged together).
- Rare code in the bank is scattered: 1,231 bytes run less than once in 100 loops on every profile, but in pieces of 12-70
  bytes (the key functions, `process_keys`' per-key tails, `wl_pubx`'s rare arm): taking one out costs a JMP each way.
- The sound tick (`min/sndg.6502`, 286 bytes) increments `game_time` (in the state block): it cannot leave.
- **`vw_make` and its helpers** (`min/gfx.6502` &BBC2-&BDBF, 510 bytes with its variables): once a loop, reads zero page and main
  memory (WP_*, E_GEN) and the `screen_offset_*` bytes; its own `vm_*` variables could live in AUX with it (`vm_ds`, read by
  `redraw_screen`, and the page-2 ones are main memory already).  A thunk (cur_bank set to AUX, a plain write of AUX's number
  to &FE05, JSR, the game bank back, the same bytes in both banks) costs about 40 cycles a call.  It fits &B25A-&B3FF only
  without its variables (about 470 bytes), or in &A900- with `ld_run` reinstalling it.
- Priced through the knapsack (81.3): **+470 bank bytes are worth 60 / 30 / 120 cycles a loop to the unpinned pick, and
  3,500 / 1,200 / 2,100 to the all-handlers pick.**  Not built (81.7).

### 81.3 Lever 3: the knapsack with every handler pinned, weighted to the worst loops

`hot/tools/repick3.py` = place2's `repick2.py` (min/grind/repick.py + `PIN`, `EXTRA`) + `DATA` (lever 1's tables as movable items,
priced a profile each; a run of tables `a+b+c` moves whole) + per-profile weights; groups with an empty block in the MIN build
(`plot_background_strip_from_cache`: `plot_background_square` is an empty label falling into the next block; `add_particle_to_stack`)
and `is_object_offscreen` (the measuring build's 12 bytes) are kept where they are.  The objective weights bb 0.5 and worst 0.5
("mw"); rand reported.  Today's room exactly (FREEB 13: the `SUBSQ=1` and `VWM=1` builds must still fit).

| pick | into the bank | out to the cold area | bb | rand | worst |
|---|---|---|---|---|---|
| today's placement re-picked, no data (place2's bb0) | | | -223 | | |
| **BEST** (`knap/BESTmw`): unpinned, data movable | 35 groups, 2,637 B (21 of them hold handler code) | all 2,638 B of 81.1's data; no code | **-845** | **-408** | **-1,053** |
| **ALL** (`knap/ALLmw`): every handler group pinned, data movable | 64 groups, 5,232 B (every cold handler group) | the 2,638 B of data and 23 groups, 2,595 B, of warm code (`is_object_close_enough_80` 234 B, `process_events` 480 B, `bob_up_and_down` 348 B, `main_loop`'s group, `dbg_post`, ...) | **+7,019** | **+2,766** | **+4,381** |

The same picks with more bank room (the knapsack's `EXTRA`; the grind's round 1 is +117):

| extra bank bytes | ALL bb / rand / worst | BEST bb / rand / worst |
|---|---|---|
| 117 (the grind's round 1) | +4,972 / +2,363 / +3,531 | -864 / -449 / -1,092 |
| 470 (`vw_make` in AUX) | +2,644 / +1,422 / +1,968 | -910 / -480 / -1,172 |
| 587 (both) | +2,225 / +1,237 / +1,273 | -927 / -489 / -1,191 |
| 1,000 | +934 / +674 / +366 | -1,008 / -515 / -1,239 |
| 2,000 | -235 / -43 / -544 | -1,128 / -597 / -1,386 |

(These EXTRA rows are from the run before `is_object_offscreen` was kept; with it kept ALL is about 500-800 worse, BEST the same.)

Why ALL costs so much: the handler code that BEST leaves cold (45 groups, 3,371 bytes) is worth 0.003-0.18 cycles a byte on
every profile (`handle_plasma_ball` 307 B: 37 / 27 / 44; `handle_nest_dweller` 199 B: 21 / 12 / 52; ... `handle_mysterious_weapon`
114 B: 0); to make room for it the knapsack must evict code worth 1-4 cycles a byte (`is_object_close_enough_80` 3.5,
`process_events` 1.1).  All handlers in the bank breaks even only with about 1,900 more bank bytes than lever 1 gives.

### 81.4 What broke on the way (the hazards the tools missed)

- Moving the 1-byte variables after `sprite_and` (`screen_offset_*_old`, `plot_sprite_*`): the game hung in its first loop.  The
  sound tick ran 14 times a field with X up to &29: `vw_make`'s `STA screen_offset_x,X` with X = 2 is `screen_offset_y` only while
  the bytes between them are there; without them it wrote `sound_max_channels`.  Found by bisecting the data (`hot/knap/dbg/`).
- `sprite_offset_a_lookup` / `_b` (dead by every operand): read through `sprite_height_lookup`'s end (plan 14's note says so).
- `plot_background_strip_from_cache`'s group: its last label, `plot_background_square`, is empty in MIN and is the next block's
  address; moving the group would move the label away from the code it stands for.  `repick3.py` now keeps such groups.
- The static check (`hot/tools/tables.py` with the analysis' index ranges) flags every table that an indexed read with a known
  range runs past; 372 indexed instructions have no known range, so the runs and exclusions above are what the gates proved.

### 81.5 How the playthrough was run on the Electron (positions)

The regression recording never goes underground (place2 0); the p20 keys played from loop 0 on the Electron are another game
from loop 13,643 in real time and from the first hundred loops in the timing-neutral run (whose man stays on the surface, y 43-78,
all 87,520 loops: `hot/tn-base`).  So: **positions**.  `hot/tools/harvest.mjs` replays pin3 (autoplay, read only: its game bank is
the installed one, 976ec87b) on the p20 keys and, at 152 chosen loops (the 108 V5 windows' starts and every 2,000th), forks and
takes the loop's keys to the next `main_loop` (the save's place), dumping the state block, zero page and the six PX bytes
(`hot/pos/L.pos`).  `hot/tools/mkpos.py` writes a build's `GAME.rom` and `LOWIMG` as the loader's restore leaves them; elkrun
(a private copy, `hot/base/h/elkrun.mjs`: a restored start runs its loader before the screen watch; `FIELDSOUT`, `PCPROF0`,
`TRACESYM`) then plays the p20 keys from pin3's loop L+1.  Underground every time (position 4031: the man at y 119-126); the
runs are deterministic.  70 of the 82 handlers run in the windows (35 in the whole regression recording).

### 81.6 The gate (both builds: `hot/fin-bestmw`, `hot/fin-allmw`)

Both builds (`hot/fin-bestmw`: `GAME.rom` ed53cdfe, `LOWIMG` dab316a8, `LOADER.bin` 4ac5e715; `hot/fin-allmw`: 93fe138d, 2519716b,
82d47e98; the playfield, sprite, AUX images and SUPER as installed) build in all three forms (`SUBSQ=1` 7 bytes free, `VWM=1`).

- **Timing-neutral from the playthrough's positions** (`hot/poscmp.sh`): 112 positions (the 68 worst windows' starts, up to 600
  loops each, and every 2,000th loop, 300 each), 34,382 loops underground in the main: each build against the installed build
  (`runs/base-tn`), state and `game_time`: **identical at every loop, all 112 positions, both builds.**
- **Timing-neutral, the whole regression recording** (`tn-lk-*` against section 78's reference `place/ref`, which V5 matched):
  **identical at all 115,570 loops**, trace and `game_time`, both builds.  `free_cycles` 3,183,504,797 (V5) -> BEST
  3,182,880,541 (-0.02%), ALL 3,184,631,805 (+0.04%): the surface recording hardly runs the handlers.
- `min/grind/gate.sh 3000` on each tree: oracle binaries unchanged, the oracle's trace right, then step 4 stops on zero page &A5
  only, at every loop (`map_address`'s page: `map_data` is in the cold area now; elkrun takes the page move from the oracle's
  symbols, but step 4's reference is a port's trace).  Step 4 run again by hand with the trace's own symbols (`TRACESYM`), over the
  whole recording, then step 4b and `pfid` as the gate runs them: **step 4 identical throughout, all 115,570 loops**, 2,017 / 2,018 pictures 0 wrong
  (BEST / ALL); step 4b 3,000 loops, 56 / 55 pictures 0 wrong; `pfid` PASS for both.  Logs `hot/gate-*/`.
- Real time from the 108 window positions (81.7): the man in the same place as the installed build's at 16,104 of the
  16,125 compared loops for both builds (the rest are loops over 60 fields, left out); no hang, no crash.
- Not run (the state block, the save format and the loader are untouched): save and restore proofs, the bed, the edge test.

### 81.7 Measured (real time, like for like)

Like V5's windows, but started from the positions (pin3's state at each window's start, through the loader's restore) rather than
forked, because a placement change moves code addresses that the state holds: each build runs the window in real time on
`build/min/elkx` with the p20 keys; compared: loops from the fourth on (the start's redraw left out), the man in the same place
in both, under 60 fields (teleports and jumps left out).  108 windows: V5's 68 round all 874 of the playthrough's worst-1% loops
and its 40 random 150-loop windows.  (`hot/tools/winan.py`; the installed build's random-window mean, 3.590, is V5's 3.590.)

| fields a loop | installed | BEST | | ALL | |
|---|---|---|---|---|---|
| mean, random windows (5,873 loops) | 3.590 | 3.555 | **-0.99%** | 3.806 | **+6.02%** |
| mean, the worst windows (10,231 loops) | 5.784 | 5.698 | -1.49% | 6.130 | +5.97% |
| the installed build's worst 1% (161 loops, 12 fields or more) | 13.342 | 12.988 | **-2.65%** | 14.422 | **+8.10%** |
| the installed build's worst 0.1% (16 loops, 16 or more) | 17.125 | 16.812 | **-1.82%** | 18.500 | **+8.03%** |
| each build's own worst 1% / 0.1% | 13.342 / 17.125 | 13.286 / 17.188 | -0.42% / +0.36% | 14.776 / 18.938 | +10.75% / +10.58% |

**All handlers in the bank, at today's room, is 6-8% slower everywhere, worst loops included.**  The unpinned pick with the
tables moved is about 1% faster at the mean and 2-3% faster on the installed build's worst loops (16 loops make the 0.1% row:
coarse).

### 81.8 What to merge, and next

- **Recommended: BEST** (`hot/diff-bestmw.patch` against the live `min/`: `min/cold.txt`, `min/banked.txt` new lists;
  `min/streams.py` `FLAT`; `min/build.sh` passes `FLAT=1`; `min/layout.6502` the assertion; no `min/exile.6502` change).  It merges
  with the byte grind only by re-picking: the lists name blocks whose sizes the grind changes.  After the grind's round is in:
  re-run `hot/tools/repick3.py` (`FREEB=13 FREEC=0 SRCLOW=1 DATA=hot/data5.txt EXCL=plot_background_strip_from_cache,add_particle_to_stack`,
  profiles bb 0.5 / worst 0.5) on the new tree and gate again.  Harness: `min/h/elkrun.mjs`'s `TRACESYM` and `gate.sh` passing
  `TRACESYM=build/min/stage/clip/tree-c12/build/min/e/symbols.txt` with `GATETRACE`, else step 4 fails on &A5 whenever
  `map_data` leaves the bank (`hot/base/h/elkrun.mjs` has the change, with the position start, `FIELDSOUT` and `PCPROF0`).
- **ALL is not recommended at today's room.**  It needs about 1,900 more bank bytes than lever 1 gives to break even; candidates:
  `vw_make` in AUX (470), the grind (117 so far), the state block's cold tables (`background_objects_type` 129, the secondary
  stack's four 32-byte tables, about 0.8-40 cycles a loop, but the save format, the loader and the trace comparison all follow the
  block), `process_keys` rolled up again (about 700 bytes, some hundreds of cycles).  The handler groups BEST leaves cold, by
  value a byte: `handle_plasma_ball`, `handle_nest_dweller`, `handle_maggot`, `suck_or_blow_all_objects`, `handle_bird_red` lead
  (0.10-0.18 cycles a byte); 12 of the 45 are under 0.02 (`handle_mysterious_weapon`, `toggle_door_locked_state`,
  `accelerate_object`, `unused_object_handler`, ...).
- Lever 2 (`vw_make` into AUX) is worth building only for ALL; for BEST, 60-120 cycles a loop.
- 12 handlers never ran in the windows (the destinator, the triax, the maggot machine, coronium crystal, crew member, ...): the
  positions do not reach the endgame; the whole p20 run stops before it.

(Section 81 was hot's draft; its recommendation, BEST, was picked again on the byte grind's code and installed by section 82.)

## 82. The byte grind's round 1 and section 81's BEST, installed together (2026-12-14)

The user's go-ahead, "BEST now, grow": install section 81's recommended placement (the rarely read tables to main memory, the
knapsack free to pick) together with the byte grind's first round, the placement picked again on the grind's code.  Work area
`build/min/stage/g82/` (`src-base` the live sources at the start, `src-g` with the grind's round, `src-gb` with BEST's lists too;
`tree-g`, `tree-gb` their builds, `tree-gbv` / `tree-gbk` the `VWM=1` / `SUBSQ=1` builds; `knap/` the pick; `runs/` the
playthrough's windows; `bis/` the bisection below; tools in `g82/tools/`).

### 82.1 The byte grind, round 1

`min/grind/BRIEF-bytes.md` (the reviewer's brief), `min/grind/bwindows.py` (576 windows of 64 bytes at a 32-byte stride over the bank
and cold code, each with the static analysis, the profile and the references), one Sonnet reviewer a window, `min/grind/bapply.py`
(chunks of 25 gated in parallel, then the union): 166 proposals, 106 accepted in the chunks, **105 applied** (1 refused: its original
occurs twice and neither at its stated line).  99 are wins (bytes and cycles, or bytes at no cost), 7 trade cycles for bytes under the
brief's cap (0.1 cycles a loop a byte).  **119 bytes of bank code, 65 of cold**: `min/exile.6502` (98 edits, every one on its `MIN`
side: the oracle's images byte for byte), `min/gfx.6502` 2, `min/part.6502` 3, `min/redraw.6502` 2, `min/sndg.6502` 1.  Bank free 18
-> 134, cold area 1 -> 65.  The reviewers claimed 27.4 cycles a loop.

**A defect the 3,000-loop gate could not see.**  Two applied proposals (74 and 75 in `applied.json`'s order) were the same edit (two reviewers, overlapping windows):
`make_positive` in line, `CLC` / `BPL` / `EOR #$FF` / `ADC #$01` -> `BPL` / `EOR #$FF` / `ADC #$00`, sound where C is known set (after
`L3915`'s `CMP #$02` / `BNE`, 13067).  `apply.py` applied the first there and, finding the same four lines once more, the second at
the other in-line `make_positive` (the player's wall friction after `SBC #$40`, 6816), where C is not known: there a negative value
came out one short (~A, not -A).  The whole recording's gate (`fullgate-r1`) never ran: it was started with a relative `TREE`, and
`min/grind/oracle.mjs` starts beebjit in `build/bjd`, where the relative disc path does not exist; beebjit exits, node waits on its pipe
for ever (the oracle step, still hung when this was written).  The timing-neutral run found it: the state left section 78's reference
at loop 51,080 (`VWM=1`: the player took 1 damage, not 2: `energy_per_shot+5`, `object_stack_energy`; the grind alone, `tree-gv`, the same).  An eight-way
split of the 105 (each eighth alone, `VWM=1` against `clip/tn-c12` to loop 51,100: `g82/bis/mk.sh`) put it in edits 66-78; a check that
every changed line lies inside some proposal's stated lines found exactly one hunk outside, the second site.  Fixed by putting that site
back (`g82/grind-fixed.diff`; 1 bank byte).  For the next round: `apply.py` must refuse a proposal whose original, after the edits
already made, occurs only away from its stated lines (and bapply should drop exact duplicates); and the gate must be run over the
whole recording with absolute paths.

The grind alone (fixed), real time from the 108 window positions like for like with the installed build (82.4's method): mean
-0.18% (random windows), -0.19% (worst windows); the installed build's worst 1% -2.14%, each build's own worst 1% -0.05%, worst 0.1%
-1.82% / -1.46%.  Its worth is the room: the pick below uses it.

### 82.2 BEST picked again on the grind's code

Section 81.8's recipe (`hot/tools/repick3.py`, `FREEB=13 FREEC=0 SRCLOW=1 DATA=hot/data5.txt
EXCL=plot_background_strip_from_cache,add_particle_to_stack`, weights bb 0.5 / worst 0.5) on `tree-g`.  The profiles are the grind
build's own: **worst** and **rand** from `tree-g` run in real time from the 108 window positions with `PCPROF` (`runs/g-rt`, summed
`prof - prof0` as hot's were); **bb** (place2's BBC-derived playthrough, 119,417 loops) carried onto the grind's addresses by
`g82/tools/remap.py` (labels both builds have as anchors, the instruction streams aligned by opcode between them; an unchanged span
copied by offset, an unmatched instruction given the count of the one before it and its opcode's mean time).  Checked: the identity
remap is exact in the bank and the cold area; the installed build's worst profile carried onto `tree-g` keeps 98% of the exile code's
executions and its cycles within 1.5% of `tree-g`'s measured profile (the misses are in `gfx` and the UI's cold code, neither movable).

| | into the bank | out to the cold area | bb | rand | worst |
|---|---|---|---|---|---|
| hot's BEST (section 81, on the installed code) | 35 groups, 2,637 B | 2,638 B of data | -845 | -408 | -1,053 |
| **this pick** (`knap/G1`, on the grind's code) | **39 groups, 2,743 B** | **2,628 B of data** (all of 81.1's but `energy_by_range`) | **-817** | **-463** | **-1,098** |

Against hot's: in also `handle_teleport_beam`, `suck_or_blow_all_objects`, `process_screen_background_flash`, `handle_cannon`,
`set_object_x_y_tx_ty_to_square_x_y`, `handle_explosion_type_80`; not `handle_big_fish` (its group is 437 bytes now: a grind edit turned
a `JMP` into a branch that joins it to its neighbours' group) nor `pull_objects_in_from_tertiary_stack`.  Room: **bank 19 bytes free**
(the `SUBSQ=1` build 7, `VWM=1` 69), **cold area 180 free**.  The 20 source-`lowhot` blocks picked go to `min/banked.txt`.

### 82.3 The handlers: which stay cold, and the bytes still needed

Counting a handler as in the bank when its entry label is (the 82 distinct routines of `object_handler_lo`, place2's
`handler_entries.txt`): installed 3, hot's BEST 27, **this install 25**; 57 stay cold, in 26 of the knapsack's groups, 2,708 bytes,
worth 206 cycles a loop together (weighted bb/worst).  The pick leaves a group cold when its value a byte is below what the bank's
coolest kept code earns: the coolest kept groups are worth 0.13-0.17 cycles a byte (`handle_cannon` 0.13, `suck_or_blow_all_objects`
0.17, `handle_background_stone_door` 0.18).  By value a byte (bb / rand / worst cycles a loop), `g82/handlers-cold-table.txt`:

| group (first block) | bytes | cycles a loop (weighted) | a byte | bb / rand / worst | handler entries |
|---|---|---|---|---|---|
| `handle_maggot` | 134 | 20.5 | 0.153 | 28.7 / 9.3 / 12.4 | `handle_maggot` |
| `handle_nest_dweller` | 197 | 30.1 | 0.153 | 8.4 / 12.3 / 51.9 | `handle_nest_dweller`, `handle_explosion` |
| `handle_plasma_ball` | 307 | 38.0 | 0.124 | 32.3 / 27.0 / 43.8 | `handle_plasma_ball`, `handle_fireball`, `handle_moving_fireball`, `handle_placeholder`, `handle_collectable`, `handle_bush` |
| `handle_big_fish` | 437 | 53.6 | 0.123 | 69.7 / 12.2 / 37.4 | `handle_big_fish`, `handle_sucker`, `handle_engine_fire`, `handle_red_drop`, `handle_hovering_robot`, `handle_clawed_robot`, `handle_chatter_inactive`, `handle_chatter_active` |
| `handle_switch` | 40 | 4.5 | 0.113 | 5.1 / 2.5 / 4.0 | `handle_switch` |
| `handle_explosion_type_00` | 38 | 4.3 | 0.112 | 5.9 / 2.1 / 2.6 | `handle_explosion_type_00` |
| `handle_bird_red` | 149 | 15.3 | 0.103 | 9.2 / 9.3 / 21.5 | `handle_bird_red`, `handle_bird_invisible`, `handle_bird`, `handle_mushroom_ball` |
| `handle_remote_control` | 88 | 7.0 | 0.080 | 10.7 / 3.4 / 3.4 | `handle_remote_control`, `handle_energy_capsule`, `handle_destinator`, `handle_giant_wall` |
| `handle_frogman_red` | 140 | 10.0 | 0.071 | 14.8 / 2.4 / 5.1 | `handle_frogman_red`, `handle_frogman_cyan`, `handle_frogman_green` |
| `handle_flask` | 64 | 4.5 | 0.071 | 4.2 / 7.0 / 4.9 | `handle_flask`, `handle_flask_full` |
| `handle_worm` | 12 | 0.6 | 0.047 | 0.3 / 0.6 / 0.8 | `handle_worm` |
| `handle_hover_ball` | 52 | 2.0 | 0.038 | 1.0 / 0.2 / 2.9 | `handle_hover_ball`, `handle_hover_ball_invisible` |
| `handle_maggot_machine` | 107 | 3.6 | 0.033 | 3.6 / 5.5 / 3.6 | `handle_maggot_machine`, `handle_coronium_crystal`, `handle_coronium_boulder` |
| `handle_fluffy` | 194 | 5.2 | 0.027 | 4.6 / 4.6 / 5.8 | `handle_fluffy`, `handle_active_grenade`, `handle_cannonball`, `handle_death_ball_blue` |
| `handle_engine_thruster` | 110 | 2.3 | 0.021 | 2.7 / 0.9 / 2.0 | `handle_engine_thruster` |
| `handle_nest` | 100 | 1.9 | 0.019 | 1.7 / 1.0 / 2.0 | `handle_nest` |
| `handle_explosion_type_40` | 44 | 0.7 | 0.016 | 0.4 / 0.2 / 1.0 | `handle_explosion_type_40`, `handle_explosion_type_c0` |
| `handle_red_bullet` | 7 | 0.1 | 0.012 | 0.0 / 0.0 / 0.1 | `handle_red_bullet` |
| `handle_gargoyle` | 27 | 0.3 | 0.011 | 0.4 / 0.0 / 0.2 | `handle_gargoyle` |
| `handle_background_object_from_data` | 14 | 0.2 | 0.011 | 0.1 / 0.1 / 0.3 | `handle_background_object_from_data` |
| `handle_tracer_bullet` | 13 | 0.1 | 0.008 | 0.0 / 0.0 / 0.2 | `handle_tracer_bullet` |
| `handle_triax` | 91 | 0.5 | 0.005 | 0.9 / 0.0 / 0.0 | `handle_triax` |
| `handle_crew_member` | 85 | 0.4 | 0.004 | 0.7 / 0.0 / 0.0 | `handle_crew_member` |
| `handle_red_slime` | 57 | 0.2 | 0.003 | 0.0 / 0.3 / 0.3 | `handle_red_slime` |
| `unused_object_handler` | 87 | 0.2 | 0.002 | 0.3 / 0.0 / 0.0 | `unused_object_handler` |
| `handle_mysterious_weapon` | 114 | 0.0 | 0.000 | 0.0 / 0.0 / 0.0 | `handle_mysterious_weapon`, `handle_green_slime`, `handle_yellow_ball` |
| **26 groups** | **2,708** | **205.9** | | | **57 entries** |

**Bytes still needed for all of them** (the ALL pin of 81.3 on the grind's code: every handler-only group pinned, 75 groups, 6,865
bytes of which 5,193 cold; `EXTRA` the bank bytes beyond today's): at `EXTRA` 0 the objective is +4,239 a loop (slower than today);
it breaks even with the grind tree's own placement at **about 1,500 bytes** (1,500: -13; 1,800: -307), and matches this install's pick
(-958) only at **about 2,750** (2,500: -839; 3,000: -1,064).  Section 81's estimate was 1,900 on the installed code; the grind's 117 bytes
and its smaller groups bring the break-even down.  Candidates as 81.8 lists them (`vw_make` in AUX 470, the state block's cold tables,
`process_keys` rolled up again, further grind rounds).

### 82.4 Measured (real time, like for like)

Section 81.7's method (`hot/tools/winan.py`, here `g82/tools/winan.py`): each build started from pin3's state at each of the 108
windows of the playthrough (V5's 68 round all 874 of its worst-1% loops, its 40 random 150-loop windows) through the loader's restore,
run in real time on `build/min/elkx` with the p20 keys; compared: loops from the fourth on, the man in the same place in both builds,
under 60 fields.  (16,104 of 16,125 loops compared.)

| fields a loop | installed (section 80) | grind alone | **installed here (82)** | | hot's BEST alone (81.7) |
|---|---|---|---|---|---|
| mean, random windows (5,873 loops) | 3.590 | 3.584 (-0.18%) | **3.547** | **-1.20%** | 3.555 (-0.99%) |
| mean, the worst windows (10,231 loops) | 5.784 | 5.773 (-0.19%) | **5.686** | **-1.69%** | 5.698 (-1.49%) |
| the installed build's worst 1% (161 loops, 12 fields or more) | 13.342 | 13.056 (-2.14%) | **13.012** | **-2.47%** | 12.988 (-2.65%) |
| the installed build's worst 0.1% (16 loops, 16 or more) | 17.125 | 16.812 (-1.82%) | **16.938** | **-1.09%** | 16.812 (-1.82%) |
| each build's own worst 1% / 0.1% | 13.342 / 17.125 | 13.335 / 16.875 | **13.242 / 17.125** | **-0.74% / 0.00%** | 13.286 / 17.188 |

The mean and the worst windows' mean gain most (-1.2%, -1.7%); the worst-1% rows are within the noise of 161 and 16 loops (the
installed build's worst loops are partly its own bad luck: every variant gains on them, the grind alone too).  Timing-neutral, the
whole regression recording (the surface: the handlers hardly run): `free_cycles` 3,183,504,797 -> **3,178,630,717 (-0.15%)**; `VWM=1`
3,187,020,733 -> 3,181,737,277 (-0.17%).

### 82.5 Page crossings (`place/tools/cross.py`, the worst windows' profile of each build)

The support search's loop (`consider_next_support` .. `L2A8C`) does not straddle a page: its taken crossing branches cost 7.2 cycles a
loop (`csr_a6`), the installed build's 16.1 (`consider_next_support`, `csr_done`, `sup_j0`); the grind alone, before the pick, had moved
it onto a page boundary (19.7: `L2A8C+39`, `csr_99`, `L2A8C+55`, `sup_j2`).  All taken crossing branches 107.9 a loop (installed
107.1; the sound tick's `st_nx`, `st_lp` as before); indexed reads of bank data paying a crossing 262.4 (installed 277.2: the same loop's
object-stack reads, Y from &F0, 78.4).

### 82.6 The gate (`tree-gb`; logs `g82/gate-gb.out`, `ggate-whole/`, `ggate-kb/`, `tn-gb/`, `tn-gbv/`, `runs/gb-tn/`, `full-gb/`,
`p2-gb/`, `proof-gb-*/`, `etlogs/`, `uf-gb-sd/`, bed `g82bed`; the defective first build's in `*-old`)

- **Timing-neutral, the whole regression recording** (`tncmp.sh gb`): `tn-gb` identical to section 78's reference `place/ref` at all
  115,570 loops, trace and `game_time` (`map_data`'s page followed by the symbols); `tn-gbv` (`VWM=1`) identical to `clip/tn-c12`,
  `game_time` to `pm/tn-f5`, and the oracle variant `eq/otrace-eq.bin`.
- **Underground, from the playthrough's positions** (section 81.6's gate, `g82/poscmp.sh`): 112 positions (hot's `gate-list.txt`: the 68
  worst windows' starts, up to 600 loops, and every 2,000th loop), 34,382 loops, timing-neutral against the installed build
  (`hot/runs/base-tn`): **state and `game_time` identical at every loop, all 112.**
- **`min/grind/gate.sh` over the whole recording** (with `TRACESYM`, the tree's own gate): oracle binaries unchanged, the oracle's trace
  right; step 4 (`VWM=1`) **identical throughout, 115,570 loops**, 2,014 pictures 0 wrong; step 4b 115,570 loops, 2,019 pictures 0 wrong;
  `pfid` PASS: **GATE PASS**.  With `KB=1` (the grind touched `pk_down` and `process_keys`' tails), 3,000 loops: `kbtest` 80 tests 0
  wrong, **GATE PASS** 3.25 fields a loop.
- **The whole recording in real time** (`full.sh`, `LSPAN_OFS=12`): `full-gb` 16,014 pictures 0 wrong, 0 gap bytes, 0 stores into low's
  or the cold area's code; span lengths section 80's set exactly (6,815-6,823; 1,171; 1,273; 1,235; 316/444); every locked field 158/8
  but the start's; interrupts-off span at most 9,720 (section 80: 10,008).  (It plays another game from loop 128, as section 77 says;
  2.67 fields a loop against section 80's 2.70.)
- **Edge test** seeds 301-360 (6,000 fields each, particles 0.5): 0 border-lit, 0 display-mismatched, G and g 0 in all 60.
- `gate.sh gb`: `pslot_t` 1,040 slots 0 off; `pcal`; `pstep_t`, `pmake_t`, `kbtest`, `kftest`, `ebtest`, `lwtest`, `tcheck` 0 wrong;
  `pf/sim.py` x4; `sqcheck` 0 wrong, `memcheck`; `pftb` 8 runs 0 ring errors, 0 wrong, every field 158/8; the oracle's images as
  `min/grind/oracle.md5`; strict PASS (run alone; in the battery the same `pf_x` assertion as sections 78 and 80); `simx` the same BG8
  assertion as before (the harness).
- `p2b.sh gb`: `min/grind/gate.sh` (3,000) GATE PASS 3.25, `pfid` PASS; forced water, flash, earthquake (`fxt` A, B, C) 0 wrong;
  uiflow PASS on both machines and on the ElkSD128 latch emulator (`ufsd.py`); firstloop EQUAL; the title's wait 400; worldtb 19,700 of
  19,700 standard, 0 wrong.
- **Save and restore** at 3,000, 20,000, 60,000 and 100,000 to the recording's end: **PROOF PASS** at all four (restore = save-and-continue, trace and
  `game_time`).  Against the run never saved: 100,000 identical but the map lookup's scratch; 3,000, 20,000, 60,000 part (window lag
  after the restart, plan 67.7), as sections 78 and 80.
- **The bed** (`g82bed` against section 80's `v5bed`, 12 runs, 50,000 fields a main seed, J=3, its own refit: HOTBYTES 3,060): no late
  frames, background errors or lit borders in any run; throughput within 1% everywhere (follow 0.781 -> 0.787, main 0.722 both, load8
  1.477 -> 1.467); wrong frames within 3% (load8 -2.8%, follow +2.3%, main -0.2%).  The bed drives `gfx_sync` and `plot_object` only.
- Page crossings: 82.5.

### 82.7 Installed

Installed 2026-12-14 by `build/min/stage/g82/install.sh` (`INSTALL.lock`; section 80's images checked against `v5/installed.md5`; the
sources replaced checked against `g82/src-base`; before-copies in `g82/install-before/`; the installed sources rebuilt afresh to the same
images byte for byte).  Sources: `min/exile.6502`, `min/gfx.6502`, `min/part.6502`, `min/sndg.6502`, `min/redraw.6502`, `min/cold.txt`,
`min/banked.txt`, `min/streams.py`, `min/build.sh`, `min/layout.6502`, `min/h/elkrun.mjs` (`TRACESYM`, a restored start, `FIELDSOUT`,
`PCPROF0`: hot's), `min/grind/gate.sh` (`TRACESYM`, default `clip/tree-c12`'s symbols); new `min/grind/repick3.py` (hot's),
`min/grind/remap.py`; the grind's tools (`min/grind/BRIEF-bytes.md`, `bwindows.py`, `bapply.py`, and `apply.py`, `mkbuild.sh`,
`df/model.py`, `README.md` as the grind changed them).  Images: `GAME.rom` `55509fb756ea0b4a6168008bd1848f74`, `LOWIMG`
`f5e66d255cd603a2ae595df0317e0f59`, `LOADER.bin` `f44a218b8bf28df79dfc3b3264fb8c0e`, `AUXUI.bin` `01963433630a79db825b79da616761bf`,
`exile-min.ssd` `f48001d4903f092de45ba1aae0503ce8`; the sprite and playfield banks, AUX, `SUPER.bin`, `SPLOW*.bin` as section 80's.

step 4b 0 wrong pictures, `pfid` PASS: **GATE PASS** (3.25 fields a loop; section 80: 3.28).  **Room after it: the game bank 19 bytes
free, the cold area 180.**  `docs/engine-api.md` updated (`g82/docpatch82.py`: the header, the memory map's bank and cold area, the
build's `FLAT`, the table of changes).  autoplay's pin3 is unchanged (the playthrough keeps its own build).

### 82.8 Next

- The grind's round 2 from the new sources (`analyse.py`, `bwindows.py` again), with `apply.py` refusing a proposal that lands away from
  its stated lines and the whole recording gated (timing-neutral) before the union is offered for install.
- All handlers in the bank needs about 1,500 more bank bytes to break even (82.3): AUX for `vw_make` (470) and grind rounds are the
  candidates; the handler groups worth most a byte left cold are `handle_maggot`, `handle_nest_dweller` (0.15), `handle_plasma_ball`,
  `handle_big_fish` (0.12).

## 83. The byte grind's round 2, and the placement picked again on it (2026-12-15)

Section 82.8's next step.  Work area `build/min/stage/g83/` (`src-base` the live sources at the start; `src-g2` / `tree-g2` round 2's
code on section 80's placement, the tree the pick is made on, as 82.2's `tree-g`; `src-f` / `tree-f` round 2 with the new lists, the
build installed; `knap/` the picks; `runs/` the windows; scripts as g82's, paths changed; tools in `g83/tools/`, `g83/add/`).

### 83.1 Round 2 (`build/min/grind/bytes2/`, log `r2.log`)

`analyse.py` and `bwindows.py` again on section 82's sources (571 windows), one reviewer a window, `bapply.py` with round 1's lessons
(`apply.py` refuses a proposal whose original lies away from its stated lines; exact duplicates dropped): 36 proposals, **29 applied**
(4 dropped as overlaps, 3 as duplicates).  26 are wins, 3 trade cycles for bytes under the brief's cap.  **47 bytes of bank code, 4 of
cold**: `min/exile.6502` 27 (every one on its `MIN` side: the oracle's images byte for byte; six in `process_keys`' held-key tests,
`AND #n` / `CMP #1` -> `LSR A`), `min/part.6502` 1, `min/redraw.6502` 1.  The reviewers claimed 16.3 cycles a loop.  `bfinal.sh`
(min/grind/bfinal.py, new: the whole recording timing-neutral and the 112 underground positions, bisecting on failure) PASS: identical
at all 115,570 loops; 112 positions, 34,382 loops, identical.  On section 82's placement: bank free 19 -> 66, cold area 180 -> 184.

### 83.2 The pick, again (section 81.8's recipe)

`min/grind/repick3.py` with `FREEB=13 FREEC=0 SRCLOW=1 DATA=hot/data5.txt EXCL=plot_background_strip_from_cache,add_particle_to_stack`,
weights bb 0.5 / worst 0.5 (rand 0, shown), on `tree-g2` (`g83/pick.sh`).  Profiles: **worst** and **rand** from `tree-g2` itself, the
108 windows in real time with `PCPROF` (`runs/g2-rt`, summed `prof - prof0` by `min/grind/psum.py`); **bb** place2's
`seg/bbfull.bin` carried from section 80's build (`hot/base/e`) by `min/grind/remap.py` (99.5% of its executions kept).  Three things
found on the way:

- **g82's `bbfull-g.bin` and `prof-worst-g.bin` no longer belong to `g82/tree-g`**: `tree-g` was rebuilt after 82.1's one-byte fix
  (22:06), the profiles are of the build before it (21:29); everything after the fix site is a byte off (`min/grind/align.py`, new:
  the share of a profile's executions on instruction starts of a build: 44-53% there, 98.5-99.9% for a profile of its own build).
  Section 82's pick (21:30) was made before the rebuild and is not affected; a remap from those files would have been silently
  wrong (68.7% kept).  Remap from the profile's own build, and check with `align.py` first.
- `remap.py` took labels of the AUX bank's share (`min/uiaux.6502`) and the loader, assembled at the bank's addresses after the game,
  as anchors; now excluded (`NOANCH_ROOT`).
- **Round 2 put `choose_route_to_target`'s entry under `ELSE`** (dead on `MIN`): its block has no address, and `repick3.py` called
  the whole group unmovable (`area`), pinning `set_targetting_flags`' group (298 bytes, 134.5 cycles a loop: section 82's second best
  move) in the cold area of the pick tree.  `repick3.py` now treats a block the `MIN` build does not assemble as empty.
- One round-2 edit (`handle_lightning`: `JMP` -> `BNE add_wind_like_particles`) reaches only when the two are near, as in section
  82's layout; on section 80's lists it does not assemble.  `tree-g2` keeps the `JMP` (one byte, the profile tree only); the pick keeps
  both in the bank, and `tree-f` has the `BNE`.

The knapsack's own pick (`knap/R2`) left `handle_cannon` (19 bytes, 2.5 cycles a loop) and `handle_explosion_type_80` (3 bytes) cold;
pinned in (`knap/R3`, the user's standing preference for handlers wherever they pay) the objective is 1 cycle a loop worse (-969
against -970, within rounding): **R3 installed**.  Against section 82's lists (weighted bb/worst cycles a loop, the pick's estimates):

| | bytes | weighted | bb / rand / worst | |
|---|---|---|---|---|
| **in**: `handle_nest_dweller` (+ `handle_explosion`'s entry) | 197 | 35.8 | 19.5 / 12.4 / 52.1 | handlers |
| out: `suck_or_blow_all_objects` | 119 | 20.5 | 13.5 / 17.0 / 27.6 | |
| out: `set_object_x_y_tx_ty_to_square_x_y` | 17 | 2.3 | | |
| out (data): `energy_by_range` | 10 | 1.2 | 1.3 / 1.1 / 1.1 | |

Room: **bank 21 bytes free** (`SUBSQ=1` 9, `VWM=1` 71), **cold area 229 free**.  Handler entries in the bank: 25 -> **27** (none
leave).  The warmest left cold, by value a byte: `suck_or_blow_all_objects`, `handle_switch` (40 B, 5.6), `handle_big_fish` (437 B,
60.6), `handle_maggot` (134 B, 15.5), `handle_bird_red`, `handle_plasma_ball`.

### 83.3 Measured

- **Real time, the 108 windows** (82.4's method, `g83/tools/winan.py`, `runs/f-rt` against `g82/runs/gb-rt`; 16,104 loops compared):
  mean random windows 3.547 -> 3.549 (+0.07%), worst windows 5.686 -> 5.688 (+0.03%); the installed build's worst 1% (161 loops)
  13.242 -> 12.919 (-2.44%), each build's own worst 1% 13.242 -> 13.224 (-0.14%); worst 0.1% (16 loops) 17.125 -> 16.938 (-1.09%),
  own 17.125 -> 17.062 (-0.36%).  The means are within the noise: the round's 16 cycles and the pick's ~12 are under 0.05% of a loop.
- **Timing-neutral, the whole regression recording**: `free_cycles` 3,178,630,717 -> 3,178,360,701 (-0.01%).
- **Page crossings** (`place/tools/cross.py`, each build's own worst profile): the support search's loop (`consider_next_support` ..
  its last back branch, &A41D-&A48F) stays in one page; its taken crossings 3.6 cycles a loop (`sup_j0`, after the loop; section 82
  7.2 at `csr_a6`); all taken crossing branches 77.3 a loop (section 82 107.9); indexed reads of bank data paying a crossing 284.1
  (262.4: `L2A8C`'s object-stack reads as before, one `L2A8C+16` base now at &80FB).

### 83.4 The gate (`tree-f`; logs in `g83/`)

- `bfinal.sh` on `tree-f` (`bfinal/`): the whole recording timing-neutral **identical to section 78's reference at all 115,570 loops**
  (trace and `game_time`); the 112 underground positions **identical, all 34,382 loops** (against `g82/runs/gb-tn`).
- `min/grind/gate.sh` over the whole recording (`ggate-whole/`): oracle binaries unchanged, its trace right; step 4 (`VWM=1`)
  identical throughout, 115,570 loops, 2,010 pictures 0 wrong; step 4b 2,016 pictures 0 wrong; `pfid` PASS: **GATE PASS**.
  `KB=1` 3,000 (`ggate-kb/`): `kbtest` 80 tests 0 wrong, **GATE PASS** 3.25 fields a loop.
- **Save and restore** at 3,000, 20,000, 60,000, 100,000 to the end: **PROOF PASS** at all four.
- **Edge test** seeds 301-360: 0 border-lit, 0 display-mismatched, G and g 0 in all 60.
- `p2b.sh f`: forced water, flash, earthquake (A, B, C) 0 wrong; uiflow PASS on both machines; firstloop EQUAL; the title's wait 400;
  worldtb exit 0; `gate.sh` 3,000 GATE PASS 3.25.
- **The bed** (`g83bed`, 12 runs, J=3, HOTBYTES 3,060 refit): no late frames, background errors or lit borders; against `g82bed`
  throughput within 0.6% everywhere, wrong frames within 1.3% but load8 -4.3% (fewer); against `v5bed` the same N1/BG/lit 0.

### 83.5 Installed

Installed 2026-12-15 by `build/min/stage/g83/install.sh` (`INSTALL.lock`; section 82's images checked against `g82/installed.md5`;
sources checked against `g83/src-base`; before-copies in `g83/install-before/`; rebuilt afresh to the same images byte for byte).
Sources: `min/exile.6502`, `min/part.6502`, `min/redraw.6502`, `min/cold.txt`, `min/banked.txt`; `min/grind/repick3.py`,
`min/grind/remap.py` fixed (83.2), `min/grind/align.py`, `min/grind/psum.py` new; round 2's tools (`min/grind/apply.py`, `bapply.py`,
`bfinal.py`, `bfinal.sh`, `BRIEF-bytes.md`, `README.md`).  Images: `GAME.rom` `c0329564a3c4624fe835c20a20820ad1`, `LOWIMG`
`dd4215737b49e398e350f81e7cbb6dda`, `LOADER.bin` `793a891cd7aa92b9ca72a0dfda1e97f9`, `AUXUI.bin` `3b0f8922a80c2669a62e47f204f73a87`,
`exile-min.ssd` `e8392245056de01e67428524d2b3bb57`; the sprite and playfield banks, AUX, `SUPER.bin`, `SPLOW*.bin` as section 82's.

cold area 229.**  `docs/engine-api.md` (`g83/docpatch83.py`).  autoplay's pin3 unchanged.

### 83.6 Next

- The bytes freed went to one handler group; the gain is below the windows' noise.  All handlers in the bank still needs about 1,500
  bank bytes (82.3): `vw_make` to AUX (470) is the one lever of that size.
- A grind round that keeps a block's label when it moves its entry under `ELSE` would spare the pick 83.2's trap; `repick3.py` now copes.

## 84. Structural size cuts: process_keys' shared held test, rare code outlined, the placement picked again (2026-12-15)

The byte grind is dry (round 3: 4 bytes from 190 windows, `build/min/grind/bytes3/proposals/`).  This section looks for savings no
64-byte window can see.  Work area `build/min/stage/g84/` (`src-base` the live sources at the start; `src-s`/`tree-s` the structural
edits on section 83's placement, the tree the profiles and the pick are made on; `src-p5`/`tree-p5` with the new lists, installed;
`edits/` the edit scripts, `tools/` the analyses, `knap/` the picks, `runs/` the windows).

### 84.1 What was looked for, and what there is

- **Duplicated code** (`g84/tools/dups.py`: tails ending in the same RTS/JMP whose last instructions match, branches by target or by
  offset in the run; repeated straight runs).  Almost nothing: the shared tails of 5 bytes or more total about 30 bytes, and the
  repeated runs are the deliberately inlined hot leaves (`increment_timers` five times, each copy 1-10 times a loop; the square
  memo's lookup three times, 34 a loop): un-inlining any costs 12 cycles an execution for 15 bytes.  Not done.
- **`process_keys` rolled into a table-driven loop.**  Its every-key way (`pk_all`, 607 bytes) runs 0.13 (pc) / 0.09 (rand) / 0.18
  (worst) times a loop; the unrolled test of an idle key is 9 cycles (`LDA KB_BUF+c : AND #m : BEQ`), a loop's 19-20 (Y saved round
  the key functions, which read Y and V).  Rolled: about 480 bank bytes for +290 cycles a `pk_all`, +26 (rand) to +52 (worst) cycles a
  loop: a loss at the exchange rate (84.3).  **Done instead (84.2a): the tests stay unrolled, the held test is shared.**
- **The state block's cold tables** (`g84/tools/stprice.py`, accesses a loop on the four profiles priced at main memory's cost):
  `background_objects_type` 129 bytes, 0.6-1.0 cycles a loop; the secondary stack's four 32-byte tables 128 bytes, 18 a loop
  (`secondary_object_stack_y` 7.3-8.0, `_x` 5.8-6.5); everything else in the block 38-106 a loop each.  At 0.13 cycles a byte only
  `background_objects_type` pays (about +16 a loop), and moving it splits the block that the save (`min/uiaux.6502`'s four-page copy),
  the loader's restore, `mkgame.py`'s first state, `mkpos.py`'s positions and the trace (by offset from `game_time`) all take as one
  run.  **Not done**: 16 cycles a loop (0.04%) for a new save format, loader, harness and trace mapping.
- **Dead code** proven by the analyser over the whole program: 14 instructions unreached (`zero_memory_and_loop_endlessly`'s, and the
  patched-opcode path at `L3AA7`: not dead).  Oracle-only tables still in the build: `sprite_offset_a_lookup`/`_b` (131 bytes) are read
  through `sprite_height_lookup`'s end with indices the analysis cannot bound (plan 14): not removable on proof.  Nothing found.
- **Rare code inside warm routines** (`g84/tools/rare.py`: maximal runs whose every instruction runs at most 0.05 times a loop on all
  four profiles, 12 bytes or more): about 600 bytes of such runs (14 bytes or more) sit in the bank's code in pieces the placement cannot move (they are tied to
  hot code by branches and fall-through), and the cold handler groups carry rare arms that make them dearer to bring in.  **Done
  (84.2b): outlined.**

### 84.2 The changes (`min/exile.6502`, MIN side only: the oracle's images byte for byte; `min/layout.6502` one assertion)

**(a) `process_keys` (`g84/edits/pk.py`)**: each of the 29 column keys of `pk_all` keeps its test and its `pk_dK` label (kbtest's
hit counter) but calls `pk_col` (`pk_col1` for a bit-0 key, whose test is now `LSR A : BCC`): `pk_col` patches its `LDA KB_PREV+c`
and `AND #m` from `pk_kc` (each key's column, 33 bytes in the cold area) and A (the key's bit, as its test left it) and joins
`pk_dn8`'s `CMP #1` into `pk_down`.  X, Y, V and C at the key's function as before (A and N/Z are not read there).  **141 bank bytes**
(812 -> 671 to the stubs), +33 cold; about +17 cycles a column key's press (0.09-0.14 a loop: +1.5-2.4 a loop).  And
**`function_table` names `move_left`, `move_right`, `move_down` themselves** (`g84/edits/stubs.py`; their `p_kf_` stubs gone,
`min/layout.6502` asserts the three are in the bank): **9 bytes, -3 cycles a movement key (1.3 a loop: -3.9 a loop).**
Round 3's two `process_keys` proposals are inside this rewrite; its third (`create_jetpack_thrust` `BEQ L1F91`) is refused: the oracle's
areas put `L1F91` in another block (streams' branch-across-areas check fails the oracle build).

**(b) Rare runs outlined (`g84/edits/outline.py`, spec `edits/spec1.txt`, 39 runs after splitting at block labels and dropping a
`JSR play_sound`'s data at a run's end)**: in place, MIN assembles `JMP o_NAME` (and, for each label of the run that code outside
reaches by a branch, JMP or JSR, that label on a `JMP` into the copy: 3 runs); the run itself goes, its labels renamed `p_oNAME_*`, into
a block of its own `.o_NAME` (body under `IF MIN`), inserted before the next named block that follows an unconditional end in both builds,
in the same area tag, and not inside a branch that the block would push out of reach; branches out of the run go to trampolines (`JMP`,
or an `RTS` where the target is one); a run that falls through JMPs back.  Refused: runs whose labels are reached as data (a patched
operand), block-starting labels inside (split there instead), IF/brace imbalance.  **23 runs from the bank's code (631 bytes; their stubs
78), 16 from cold handlers' (366 bytes; stubs 57).**  Checked statically (`g84/tools/verify.py`, installed as `min/grind/outverify.py`):
every one of the 451 moved instructions against the installed build's, opcode and operand, internal branches to the same place in the
copy, external ones to a trampoline to the same label, the stub in place and the way back: 0 problems.

### 84.3 The pick, and the tool's two bugs

Profiles of `tree-s` (structural code, section 83's lists, the outlined blocks in the bank): **worst** and **rand** the 108 windows in
real time with `PCPROF` (`runs/s-rt`); **bb** place2's `seg/bbfull.bin` carried by **`remap2.py`** (new: `remap.py` anchors labels only
within a region, so every block that has moved between the bank and the cold area since section 80 lost its counts: on the installed
build `handle_nest_dweller`, `handle_teleport_beam`, `handle_turret` had none; remap2 anchors every label wherever it is: 99.8% of the
executions kept) and **`fixo.py`** (the outlined copies take their runs' counts from the installed build's profile, instruction by
instruction).  `min/grind/repick3.py`, two fixes:
- **a DATA run already in the cold area was taken to be in the bank**: every pick since section 82's install overstated the bank's
  room by the 2,638 bytes of tables moved then (section 83's pick happened to send them all out again, so its build fitted);
- **the new `banked.txt` dropped lowhot-tagged blocks that the old one had already put in the bank** (their area is hot, so not
  "source lowhot"): they would have gone cold unseen (this pick's first build overflowed the cold area by 750 bytes).

With both fixed, the value of bank room on these profiles (EXTRA, `knap/E*`): +150 bytes -21 weighted cycles a loop, +300 -43,
+600 -86, +1,000 -139, +1,500 -189: about **0.14 a byte** to 1,000 bytes (the brief's 0.13 holds).  The pick (`knap/P5`, weights bb 0.5,
worst 0.5, pinned: the three move functions, `handle_big_fish`):

| | bytes | weighted cycles a loop | |
|---|---|---|---|
| **in**: `handle_big_fish`'s group (346 B after its arms went out; 8 handler entries) | 346 | 50.6 | handlers |
| in: `suck_or_blow_all_objects`, `take_damage` | 231 | 36.2 | |
| in: `handle_switch`, `handle_flask` (+`_full`), `handle_explosion_type_00` | 99 | 14.1 | handlers |
| in: `set_object_x_y_tx_ty_to_square_x_y`, `energy_by_range`, `compare_extra_with_1_and_f` | 33 | 4.4 | |
| out: the 21 bank-origin outlined blocks, `handle_explosion_type_80` (3 B, 0 cycles) | 692 | 6 | |

Objective -99 weighted (bb -120, worst -79, rand -41).  The knapsack's own unpinned pick (`knap/P4`) brings
`background_sprite_lookup` (579 bytes of tables, 91 weighted) back instead of `handle_big_fish`'s group: -108; P5 chosen for the handlers
(below: the two measure the same within the noise).  **Handler entries in the bank: 27 -> 38.**  Room: **bank 18 bytes free**
(`SUBSQ=1` 6, `VWM=1` 68), **cold area 38 free**.

### 84.4 Measured (real time, the 108 windows, like for like against section 83's `runs/f-rt`; `g84/tools/winan.py`)

| fields a loop | installed (83) | tree-s (no pick) | P4 | **P5 (installed)** |
|---|---|---|---|---|
| mean, random windows (5,873 loops) | 3.549 | 3.547 (-0.07%) | 3.545 (-0.12%) | **3.546 (-0.10%)** |
| mean, worst windows (10,231 loops) | 5.688 | 5.685 (-0.06%) | 5.678 (-0.17%) | **5.680 (-0.15%)** |
| the installed build's worst 1% (161 loops) | 13.224 | 12.981 (-1.83%) | 12.820 (-3.05%) | **12.913 (-2.35%)** |
| each build's own worst 1% | 13.224 | 13.193 (-0.23%) | 13.174 (-0.38%) | **13.193 (-0.23%)** |
| the installed build's worst 0.1% (16 loops) | 17.062 | 16.812 (-1.47%) | 16.938 (-0.73%) | **16.812 (-1.47%)** |
| each build's own worst 0.1% | 17.062 | 16.875 (-1.10%) | 17.000 (-0.37%) | **17.000 (-0.37%)** |

Page crossings (`place/tools/cross.py`, P5's own worst profile `prof/worst-p5.bin`): taken crossing branches 77.3 -> 90.2 cycles a loop
(the support search's loop, `consider_next_support` &A2C4 .. its last back branch, straddles &A300 again: `L2A8C+39`, `+54`, `sup_j2`
13.6; `not_player+2` 10.1); indexed reads paying a crossing 284.1 -> 278.0.  Moving the loop by pinning other groups made it worse in
four tries (`trypin.sh`); the windows above include the cost.  Timing-neutral, the whole recording: `free_cycles` 3,178,360,701 -> 3,178,561,405 (+0.006%: the surface recording hardly runs the handlers; the outlined stubs cost their JMPs).

### 84.5 The gate (`tree-p5`; logs in `g84/`)

- `bfinal.sh` on `tree-p5` (`bfinal-p5/`): the whole recording timing-neutral **identical to section 78's reference at all 115,570
  loops** (trace and `game_time`); the 112 underground positions **identical, all 34,382 loops**.  The same on `tree-s` (the code before
  the pick, `bfinal-s2/`).  `tn.sh p5` (`tn-p5/`) against `place/ref`: identical at every loop.
- `min/grind/gate.sh` over the whole recording with `TRACESYM` (`ggate-p5/whole.out`): oracle binaries unchanged, its trace right; step
  4 (`VWM=1`) **identical throughout, 115,570 loops**, 2,013 pictures 0 wrong; step 4b 2,019 pictures 0 wrong; `pfid` PASS: **GATE
  PASS**.  `KB=1` 3,000 (`ggate-p5/kb.out`; and on `tree-s`): `kbtest` 80 tests 0 wrong, **GATE PASS** 3.25 fields a loop.
- The outlined copies checked instruction by instruction against the installed build (`outverify.py`): 451 instructions, 0 problems.
- **Save and restore** at 3,000, 20,000, 60,000 and 100,000 to the recording's end: **PROOF PASS** at all four (restore = save-and-continue, trace and
  `game_time`).  Against the run never saved: 100,000 identical but the map lookup's scratch; 3,000, 20,000, 60,000 part (window lag
  after the restart, plan 67.7), as sections 78-83.
- **Edge test** seeds 301-360 (`etlogs/`): 0 border-lit, 0 display-mismatched, G and g 0 in all 60.
- `gate.sh p5` (`gate-p5/`): `lwtest`, `tcheck`, `ebtest`, `kftest`, `pslot_t` (1,040 slots 0 off), `pstep_t`, `pmake_t`, `kbtest`, `pcal`;
  `pf/sim.py` x4; `sqcheck` 0 wrong, `memcheck`; `pftb` 8 runs 0 ring errors, 0 wrong, every field 158/8; the oracle's images as
  `min/grind/oracle.md5`; edge seeds 305-307 0; strict PASS run alone (in the battery the `pf_x` assertion of sections 78-83: the
  battery's `PFSYM` is the present playfield's, strict's image section 31's); `simx` the same BG8 assertion as before (the harness).
- `p2b.sh p5`: forced water, flash, earthquake (`fxt` A, B, C) 0 wrong; uiflow PASS on both machines; firstloop EQUAL; the title's wait
  400; worldtb exit 0; `gate.sh` 3,000 GATE PASS 3.25.
- **The bed** (`g84bed`, 12 runs, J=3, HOTBYTES 3,060 refit) against `g83bed`: no late frames, background errors or lit borders;
  throughput within 0.2% everywhere; wrong frames within 1% but load16 -1.9% and load8 +5.3% (section 83's load8 -4.3% the other way: the bed's noise).
- Not run: `full.sh` (the real-time whole recording: neither the interrupt's code nor the engine changed; the windows ran 16,104
  real-time loops on the build).

### 84.6 Installed

Installed 2026-12-15 by `build/min/stage/g84/install.sh` (`INSTALL.lock`; section 83's images checked against `g83/installed.md5`;
sources checked against `g84/src-base`; before-copies in `g84/install-before/`; rebuilt afresh to the same images byte for byte).
Sources: `min/exile.6502`, `min/layout.6502`, `min/cold.txt`, `min/banked.txt`; `min/grind/repick3.py` (84.3's two fixes),
`min/grind/README.md`; new `min/grind/outline.py`, `outverify.py`, `remap2.py`, `fixo.py`.  Images: `GAME.rom`
`3a57b62cda5b6eb4239a4067899f3de4`, `LOWIMG` `02819d3a89c425f5fa766b3192f65711`, `LOADER.bin` `035ac1305bd1afe572058a78ec270714`, `AUXUI.bin`
`44b279a415fd9e401d3c8cd6b7e7b9fd`, `exile-min.ssd` `1c81ae9786813b0187fee45222a890e8`; the sprite and playfield banks, AUX, `SUPER.bin`,
`SPLOW*.bin` as section 83's.  
free, cold area 38.**  `docs/engine-api.md` (`g84/docpatch84.py`).  autoplay's pin3 unchanged.

### 84.7 Next

- Room is worth about 0.14 weighted cycles a byte up to 1,000 bytes; 44 handler entries are still cold (`handle_plasma_ball` 274 B
  39.5, `handle_bird_red`, `enemy_fire_velocity_calculation`, `handle_frogman_red`, ...).  `vw_make` to AUX (470 bytes) remains the one
  lever of that size; more outlining at a lower threshold (runs of 8-11 bytes, or 0.05-0.1 a loop) is the next cheapest.
- The support search's loop should be kept in one page by the placement itself (repick3 knows nothing of pages).

## 85. process_keys' every-key way rolled into a table-driven loop, the placement picked again (2026-12-15)

Section 84 kept the column keys' unrolled tests (9 cycles each) and rejected rolling the every-key way (`pk_all`) up, against zero.  This
section builds the roll-up and judges it at the exchange rate (repick3's bank room, about 0.14 weighted cycles a loop per byte) and on the
worst loops.  Work area `build/min/stage/g85/` (`src-base` the installed sources, 7c92027; `edits/roll.py` the edit; `src-r`/`tree-r` the
roll-up on section 84's lists; `src-p`/`tree-p` with the knapsack's own pick R0; `src-q`/`tree-q` with the handler pick R2, installed;
`tools/winan85.py` the windows with the every-key way's frequency by loop class; `runs/{r,p,q}-rt` the 108 windows; `prof/`, `knap/`).

### 85.1 The roll-up (`g85/edits/roll.py`; `min/exile.6502` MIN side only, the oracle's images byte for byte)

`pk_all` (37 down to 0, every key) is one loop, two keys a pass (odd keys in its first half, even in its second; 17.5 cycles a key):
`LDX pk_dc,Y : LDA KB_PREV,X : AND pk_m,Y : BNE pk_hit`.  `pk_dc` (38 bytes, bank) is each key's down byte as an offset from `KB_PREV`:
`KB_BUF` + its column, `KB_PK` for the eight packed keys (as the unrolled code read them), and for key 13 `PK_F` (&2F6C, new in
`pf/ipc.6502`: `kb_fire` copied there at `pk_all`'s start, in reach of `KB_PREV,X`; `PK_FH` &2F6D the history shifted left, bit 6 into bit
7; no key function writes `kb_fire`); `pk_m` (38, bank) its bit; `pk_hc` (38, the cold area, read only for a key down; replaces `pk_kc`)
its held byte: the column of `KB_PREV`, `KB_PKH`, `PK_FH`.  The edit reads the tables off the unrolled code (asserted); they agree with
`min/h/keys.mjs`'s map.  Y (the key functions read it) is kept in `pk_y` round the loop; X = the key, C = held; nothing in the loop
touches V.  `pk_col`, `pk_col1` and the every-key way's `pk_dK`/`pk_aK` labels go; it has one call, `pk_call`.  The few-keys way is as it was.

`min/h/kbtest.mjs`: a build with `pk_call` (or `KBROLL=1`) counts every call in the patched `pk_down` itself (`PHP : PLA : STA
function_table,X : INC function_table_h,X : RTS`, the counts zeroed after each loop's read) instead of by the per-key labels.  On the
installed build of section 84 `KBROLL=1` gives the label count's result exactly (505 calls, 0 wrong, latencies {"1":97,"2":4}).

**Bytes: the bank 18 -> 329 free (311 bytes), the cold area +5 (`pk_hc` 38 for `pk_kc` 33).**  (Section 84's "about 480" was counted
against section 83's 607-byte `pk_all`, before 84.2a's shared held test took 141.)

### 85.2 What it costs: how often the every-key way runs, and its time

`pk_all` a loop, worked out per loop from the recording's keys (`pk_srv`'s test on what the harness gives: `KB_SO` >= &10, `kb_fire` bit 7,
`KB_SO`'s low four bits), checked against elkx's count of `pk_all` (XHITS: the same to within a window's last loop, all 108 windows):

| loops | `pk_all` a loop |
|---|---|
| random windows (5,873 compared loops) | 0.085 |
| worst windows (10,231) | 0.181 |
| the worst 1% (161 loops, the installed build's) | 0.199 (32) |
| the worst 0.1% (16 loops) | 0.312 (5) |

It does run more in the busy loops: twice the random rate in the worst windows, 3.7 times in the worst 0.1%.  The keys that send a loop
there: 30 (COMMA, pick up) in 389 of the random windows' 522 and 734 of the worst windows' 1,884; then 13 (SPACE) and 22 (CONTROL, 454
in the worst windows).

Its time (PCPROF in elkx's 1/16 us, / 8; `process_keys` to `pk_down`, the same windows): 177 (random) / 208 (worst windows) cycles a loop
installed, 216 / 288 rolled: **+39 (random), +80 (worst windows) cycles a loop; about +440 cycles a `pk_all`** (the way itself 389 -> 852
cycles; two key calls a `pk_all` on average).  Section 84's +290 assumed the eight packed keys stayed ASL tests: rolled, each of the 38
keys costs 17.5 cycles where a column key's test cost 9 and a packed key's 5.  Timing-neutral, the whole (surface) recording: `free_cycles`
3,178,561,405 -> 3,181,366,461 (+0.09%, about 24 a loop).

### 85.3 The pick (`g85/pick.sh`: `min/grind/repick3.py` on `tree-r`; worst and rand from `runs/r-rt` (PCPROF), bb section 84's `bb2-s` by
`remap2.py` onto `tree-r` (100.00% kept); `align.py` 99.91 / 99.92 / 100.00%; weights bb 0.5, worst 0.5)

- **R0** (the knapsack's own; with section 84's pins the same): in `background_sprite_lookup` (579 B of tables, 91.3) and
  `handle_explosion_type_80`; out `take_damage`, `handle_switch`, `handle_flask`, `handle_explosion_type_00`, `handle_cannon`,
  `handle_background_object_from_type`, `set_object_x_y_tx_ty_to_square_x_y`, `energy_by_range`, `compare_extra_with_1_and_f` (271 B).
  Objective -50 weighted (bb -59, worst -40, rand -13).
- **R2** (section 84's pins and `handle_plasma_ball`), **installed**: in `handle_plasma_ball` (274 B, 37.9; 13 blocks), `do_we_have_a_target`,
  `mark_this_object_for_removal`, `count_objects_of_type_a_in_stack` (309 B); nothing out.  Objective -42 (bb -33, worst -50, rand -30).
  **Handler entries in the bank 38 -> 39.**  Room: bank 20 bytes free, cold area 342.

By the profiles neither pick pays for the roll in the worst windows (-40 / -50 against +80): a predicted loss of 30-40 cycles a loop there
(0.015% of a worst-window loop), and about +9 a loop in the random windows for R2.

### 85.4 Measured (real time, the 108 windows, like for like against section 84's `g84/runs/p5-rt`; `g85/tools/winan85.py`)

| fields a loop | installed (84) | `tree-r` (no pick) | R0 | **R2 (installed)** |
|---|---|---|---|---|
| mean, random windows (5,873 loops) | 3.546 | 3.546 (+0.00%) | 3.550 (+0.12%) | **3.544 (-0.04%)** |
| mean, worst windows (10,231 loops) | 5.680 | 5.683 (+0.05%) | 5.686 (+0.11%) | **5.679 (-0.01%)** |
| the installed build's worst 1% (161 loops) | 13.193 | 12.932 (-1.98%) | 12.888 (-2.31%) | **12.963 (-1.74%)** |
| each build's own worst 1% | 13.193 | 13.230 (+0.28%) | 13.211 (+0.14%) | **13.193 (+0.00%)** |
| the installed build's worst 0.1% (16 loops) | 17.000 | 16.938 (-0.37%) | 16.812 (-1.10%) | **16.625 (-2.21%)** |
| each build's own worst 0.1% | 17.000 | 17.125 (+0.74%) | 17.125 (+0.74%) | **16.875 (-0.74%)** |
| `pk_all` a loop in its own worst 1% / 0.1% | 0.199 / 0.312 | 0.193 / 0.312 | 0.180 / 0.250 | 0.199 / 0.312 |

R2 wins on both means and does not lose on either own worst class, so by the brief's rule it is installed; but the margins are within
the measurement's noise (the roll alone, `tree-r`, measured +0.00% / +0.05% for a profiled +0.03% / +0.04%), and the profiles say the
change is about even in the random windows and a small loss (about 0.015%) in the worst ones.  Read it as: the roll-up costs nothing
measurable and buys `handle_plasma_ball` into the bank.  The base's worst loops (-1.7% to -2.3% for every variant, the roll alone included)
regress to the mean, as in section 84.

Page crossings (`place/tools/cross.py`, each build's own worst profile; taken branches / indexed reads, cycles a loop): installed 90.2 /
278.0; `tree-r` 94.5 / 261.0; R0 108.7 / 286.2; **R2 116.7 / 260.8**.  In R2 the support search's loop no longer straddles &A300
(`L2A8C+39`, `+54` gone: -11; `sup_j2+2` 2.5 as before), but new taken crossings appear (`hco_typed_jsr+7` 9.6, `p_acy_xi+2` 9.5,
`dws_ret+2` 7.8, `st_lv+6` 7.6, `get_wall_start_7c_7f+34` 6.7, `pwl_body+18` 6.6, `csl1_99+3` 6.0): +26.5 taken, -17.2 indexed.
The windows above include them.

### 85.5 The gate (`tree-q`; logs in `g85/`)

- `bfinal.sh` (`bfinal-q/`): the whole recording timing-neutral **identical to section 78's reference at all 115,570 loops** (trace and
  `game_time`); the 112 underground positions **identical, all 34,382 loops**.  The same on `tree-r` (the code before any pick,
  `bfinal-r/`).  `tn.sh q` (`tn-q/`) against `place/ref`: identical at every loop, trace and `game_time`.
- `min/grind/gate.sh` over the whole recording, `KB=1` (`ggate-q-whole.out`): oracle binaries unchanged, its trace right; `kbtest` 80
  tests 0 wrong (505 calls, 0 wrong; `KB_SO`/`KB_PK`/`KB_PKH` 761 loops 0 wrong); step 4 (`VWM=1`) **identical throughout, 115,570
  loops**, 2,011 pictures 0 wrong; step 4b 2,021 pictures 0 wrong; `pfid` PASS: **GATE PASS**.
- **Save and restore** at 3,000, 20,000, 60,000 and 100,000 to the recording's end: **PROOF PASS** at all four (restore = save-and-continue, trace and
  `game_time`).  Against the run never saved: 100,000 identical but the map lookup's scratch; 3,000, 20,000, 60,000 part (window lag
  after the restart, plan 67.7), as sections 78-84.
- **Edge test** seeds 301-360 (`etsweep-q.txt`, `etlogs/`): 0 border-lit, 0 display-mismatched, G and g 0 in all 60.
- `gate.sh q` (`gate-q/`): `lwtest`, `tcheck`, `ebtest`, `kftest`, `pslot_t` (1,040 slots 0 off), `pstep_t`, `pmake_t`, `kbtest`, `pcal`;
  `pf/sim.py` x4; `sqcheck` 0 wrong, `memcheck`; `pftb` 8 runs 0 ring errors, 0 wrong; the oracle's images as `min/grind/oracle.md5`;
  edge seeds 305-307 0; strict PASS run alone (in the battery the `pf_x` assertion of sections 78-84); `simx` the same BG8 assertion as
  before (the harness).
- `p2b.sh q`: forced water, flash, earthquake (`fxt` A, B, C) 0 wrong; uiflow PASS on both machines; firstloop EQUAL; the title's wait
  400; worldtb exit 0; `gate.sh` 3,000 GATE PASS 3.25.
- **The bed** (`g85bed`, 12 runs, J=3, HOTBYTES 3,060 refit) against `g84bed`: no late frames, background errors or lit borders;
  throughput within 0.9% everywhere; wrong frames within 1% (load16 +1.4%, vert +0.6%, load8 -0.9%).
- Cross: above (85.4).  Not run: `full.sh` (the real-time whole recording: neither the interrupt's code nor the engine changed; the
  windows ran 16,104 real-time loops on the build).

### 85.6 Installed

Installed 2026-12-15 by `build/min/stage/g85/install.sh` (`INSTALL.lock`; section 84's images checked against `g84/installed.md5`;
sources checked against `g85/src-base`; before-copies in `g85/install-before/`; rebuilt afresh to the same images byte for byte).
Sources: `min/exile.6502`, `min/cold.txt`, `min/banked.txt`, `min/h/kbtest.mjs`, `pf/ipc.6502` (two constants; the banks byte for byte).
Images: `GAME.rom` `8d5811fa9251890fe064bf734d3c8e9b`, `LOWIMG` `2201f9444ca2cee5c0127070159f144b`, `LOADER.bin` `edf4f2252b3be4177c680204d765fb54`, `AUXUI.bin`
`d0f144f2dfc9de8055dd50d1f0f3bd77`, `exile-min.ssd` `ffa6f1406d7e717f31941effbf13b324`; the sprite and playfield banks, AUX, `SUPER.bin`, `SPLOW*.bin` as section 84's.  
free, cold area 342.**  `docs/engine-api.md` (`g85/docpatch85.py`).  autoplay's pin3 unchanged.

### 85.7 Next

- A roll-up that does not test idle keys one by one: scan the 14 columns (and `KB_PK`, the fire byte) against a per-column mask of the
  game's keys, mark the keys found in a 38-bit set, call them from the top bit down (the twin key 9, keys 10 and 11, its own case).
  Perhaps 150 bytes fewer than this loop's, at about the unrolled way's time in the common case (one or two keys down).  Not built.
- The few-keys way could take the commonest every-key cases (30 COMMA, 13 SPACE, 22 CONTROL) if the sprite bank's slot packed them into a
  second byte: `pk_all` would then run far less often, in exactly the worst loops.
- The placement still knows nothing of pages: R2 fixed the support search's straddle by chance and made seven new crossings.

## 86. The screen that stopped following in the earthquake: the shake's stale rectangle of squares (2026-12-15)

Found by the Electron playthrough on pin3 (`autoplay/`, `docs/playthrough-plan.md` 68.3, at pin3 loop 97,6xx): while the earthquake
shudders, the true screen (the playfield's window) stops at a square's edge and does not follow the camera's target again; the man flies
off the picture, nothing near him exists (the true screen drives visibility, spawning and removal: section 76) and what he holds is put
on the secondary stack 12 squares from the stuck screen.  This section looks for it on the current build (port 8b004e0, section 85's
install), finds the cause field by field, mends it in the playfield bank and gates the result.  Work area `build/min/stage/g86/`
(`src-base` the installed `pf/pf.6502`; `src-fix`/`tree-fix` the mend; `tree-base` the installed sources built afresh, every image
byte for byte the installed one; `pos/` positions; `q/` the probes; `elkrun-pflog.mjs` a private elkrun with a per-loop (`PFLOG`)
and per-field (`PFFLD`) log of the playfield's variables).  autoplay and pin3 only read.

### 86.1 Reproduced on the current build

Positions from the p20 run (`autoplay/runs-pin3/p20/run.keys.bin`, 99,571 loops, read only) by section 81.5's
`hot/tools/harvest.mjs` (pin3 replayed, the loop's keys to the next `main_loop`, the state block, zero page and the PX bytes):
95,900, 96,632, 97,244, **97,528** (TOP: the x 1552 shaft's top, the earthquake in its first stage), 97,730, 98,136 (`g86/pos/`).
From 97,528 the p20 keys with the four pan keys (game keys 15-18) cleared (`nopan.py`; p20.44-p20.46's view guard put pans at
97,650-51, 97,674-75, 97,794-95, 97,818-19, 97,902-03, 97,926-27): the man flies west along the mushroom corridor's ceiling, then up
the x 912 shaft.  608 loops (to 98,136) through the loader's restore (`hot/tools/mkpos.py`), `qrun.sh`:

| build | mode | the window behind the game's target, most | loops a square or more behind |
|---|---|---|---|
| installed (`tree-base`) | real time | **96 columns**, 10 lines | **109** (from 97,671, one stretch) |
| installed | timing-neutral | **88 columns**, 16 lines | **95** (from 97,685) |
| mended (`tree-fix`) | real time | 3 columns, 10 lines | 0 |
| mended | timing-neutral | 4 columns, 16 lines | 0 |

**Present on the current build**: the window stops at x 616 (&268, square &4D's first column), `pf_req` 1 (left) every field, `pf_tx` =
`pf_vx` = &4D (the window's own first square: no margin west), `pf_job` 0, while the game's target goes on west (14 columns behind at
97,677, 96 at most).  It ends after 109 loops only because the flight turns.

### 86.2 The cause, field by field (`q/base-fld`: `PFFLD="97640 97672"`, each field's state after the field)

The window's rectangle of map squares (`pf_tx`, `pf_ty`; the grid `pf_vx`/`pf_vw`) is worked out again (`pf_want`, `pf_trim`) only by
`pt_bnd`: after a column step onto a square's edge (`pf_x` AND 7 = 0 going right, 7 going left) or a vertical step onto line 16 / 14 of
32.  Since section 63, `pf_want` works on the *unshaken* window (the window less the shake's offset `eq_m`), so that a shake move never
moves the rectangle; but `pt_bnd`'s test stayed on the window itself.  With an offset out, the unshaken window crosses a square's edge
one column (or two lines) away from where the window does, and `pt_bnd` sees neither crossing as its own:

| field | window x | `eq_m` | unshaken x | move | `pf_tx` (wanted) |
|---|---|---|---|---|---|
| 97,662.2 | 623 | 2 (out left) | 624 (square 78) | left | 77 (77) |
| **97,663.0** | **622** | 2 | **623 (square 77)** | left, the game's: `pt_bnd` tests 622 AND 7 = 6, not 7 | **77 (76): stale** |
| 97,663.2 | 622 | 0 | 622 | right, the shake's return: 622 AND 7 = 6, not 0 | 77 (76) |
| 97,664.0-97,666.2 | 621 .. 616 | 0, 4 | 621 .. 616 | left (the game's), up and down (the shake's) | 77 (76) |
| 97,666.8 on | 616 | 0 | 616 | left wanted: `pf_try` fails (column 615 is square 76, not in the grid) | 77 (76), for ever |

At 616 the window's next column west is in square 76, which the rectangle (77-86) does not hold, so `pf_try` fails every field and the
move stays wanted; no move is made, so `pt_bnd` (which runs only after a move) never runs again and nothing makes the rectangle again.
The stretch ends only with a step that passes `pt_bnd`'s test (the window back east a whole square, or a vertical step across the middle
of a square: pin3's view guard's pans).  The same up and down (an offset of two lines; the x 912 shaft in 68.3).  The rectangle has one
square of margin, so it takes one missed crossing to stick.

### 86.3 The mend (`pf/pf.6502`, the playfield bank; 14 bytes in `PF_G1`'s free room, one JSR's operand)

The offset changes only at a tail's end (`eq_add0`, the shake's move given to the slot), so every move made with an offset out (a slot's
move, or the tail's own vertical step, `pt_h7`) is followed by a tail that starts with that offset still out.  So the earthquake's tail
(`pt_qe`, the path taken only while `QK_EQ` or `eq_m` is not 0) now calls `pq_t` instead of `pf_tail`:

```
.pq_t                           \ (in PF_G1, before pf_g1free: 35 -> 21 bytes free there)
    LDA eq_m
    BEQ pq_t1
    JSR pf_want                 \ the unshaken window's rectangle, made again
    JSR pf_trim
.pq_t1
    JMP pf_tail
```

and `pq_p`'s `JSR pf_tail` is `JSR pq_t`.  With an offset out the rectangle is worked out again at the start of every tail; `pf_want`
and `pf_trim` change nothing when it is right (the grid cut to the same rectangle), so the only effect is that a missed crossing is
seen one field later.  With no offset out `pt_bnd`'s test is exact (the window is the unshaken window).  Nothing else moved: the bank
differs from section 85's in 16 bytes (&8BD4-&8BE1, &BCF4-&BCF5); `GAME.rom`, `LOWIMG`, the sprite bank, AUX, `LOADER.bin`, `SUPER.bin`,
`AUXUI.bin`, `SPLOW*.bin` byte for byte.  **Cost: none outside an earthquake** (the path is `pt_qe`'s earthquake branch: the timing-
neutral whole recording's free cycles are section 85's to the cycle, 3,181,366,461); in an earthquake 10 cycles a tail with no offset
out, about 400 (`pf_want` with `pf_try` and `pf_sqs`, `pf_trim`'s no-change path) a tail with one out (a third of the shuddering
fields).  The other ways considered: testing in `pt_bnd` (its room is full to `PF_SLW_AT`, and it would cost every tail outside an
earthquake too); `pt_bnd`'s test on the unshaken window (more bytes, the same room).

### 86.4 The regression test (`min/h/eqstick.sh`, new; `min/h/eqstick/`: `97528.pos`, `keys.bin`, `mkpos.py`)

`min/h/eqstick.sh [BUILD_E] [rt|tn]`: 86.1's run, self-contained in the port (the position, the 608 loops of keys with the pans
cleared, and section 81's `mkpos.py`), `min/h/elkrun.mjs` with `PIC=5` (its lag, every loop, and the pictures).  PASS: the window
never 8 columns or 32 lines behind the game's target, all 608 loops run, every picture checked right.

| build | rt | tn |
|---|---|---|
| section 85's (installed before this section) | **EQSTICK FAIL**: 96 columns and 10 lines at most | **EQSTICK FAIL**: 88 and 16 |
| this section's | **EQSTICK PASS**: 6 and 10; pictures 0 wrong | **EQSTICK PASS**: 6 and 16; pictures 0 wrong |

### 86.5 The gate (`tree-fix`; logs in `g86/`)

- **The regression test** `min/h/eqstick.sh` (86.4): FAIL on section 85's build (rt and tn), PASS on this one (rt and tn).
- `bfinal.sh` (`bfinal-fix/`): the whole recording timing-neutral **identical to section 78's reference at all 115,570 loops** (trace and
  `game_time`); the 112 underground positions **identical, all 34,382 loops**.  `tn.sh fix` (`tn-fix/`) against `place/ref`: identical at
  every loop, trace and `game_time`; **free cycles 3,181,366,461, section 85's to the cycle** (the recording has no earthquake: the mend
  costs nothing outside one).  `tn-fixv` (`VWM=1`) against `clip/tn-c12` and the oracle variant `eq/otrace-eq.bin`: identical.
- `min/grind/gate.sh` over the whole recording, `KB=1` (`ggate-fix-whole.out`, `TRACESYM` default): oracle binaries unchanged, its trace
  right; `kbtest` 80 tests 0 wrong (505 calls, 0 wrong; 761 loops 0 wrong); step 4 (`VWM=1`) **identical throughout, 115,570 loops**,
  2,011 pictures 0 wrong; step 4b 2,021 pictures 0 wrong; `pfid` PASS: **GATE PASS**.
- **Save and restore** at 3,000, 20,000, 60,000 and 100,000 to the recording's end: **PROOF PASS** at all four (restore = save-and-continue, trace and
  `game_time`).  Against the run never saved: 100,000 identical but the map lookup's scratch; 3,000, 20,000, 60,000 part (window lag
  after the restart, plan 67.7), as sections 78-85.
- **Edge test** seeds 301-360 (`etsweep-fix.txt`, `etlogs/`): 0 border-lit, 0 display-mismatched, G and g 0 in all 60.
- `gate.sh fix base` (`gate-fix/`): `lwtest`, `tcheck`, `ebtest`, `kftest`, `pslot_t` (1,040 slots 0 off), `pstep_t`, `pmake_t`, `kbtest`,
  `pcal`; `pf/sim.py` x4 (the tail 226-7,598 cycles, mean 1,808: section 85's); `sqcheck` 0 wrong, `memcheck`; **`pftb` 8 runs 0 ring
  errors, 3,999 pictures each 0 wrong, the lock 158/8 throughout**; the oracle's images as `min/grind/oracle.md5`; edge seeds 305-307 0;
  strict PASS run alone (in the battery the `pf_x` assertion of sections 78-85); `simx` the same BG8 assertion as before (the harness).
- `p2b.sh fix`: **forced water, flash, earthquake (`fxt` A, B, C) 0 wrong** (A 3,675 displayed pictures; B 936, 127 in a shudder, the
  shake's protocol 1 sequence 0 wrong; C 1,314, 121 in a shudder, 1 sequence 0 wrong).  The forced earthquake runs had the defect too,
  unremarked: the window 9-16 columns behind its target in 41 loops (B) and 49 (C) on section 85's build, 1 and 0 on this one (at most 9
  and 2 columns; C's lines at most 14 against 44).  (Their fields a loop, B 3.06 against 2.83, C 2.94 against 2.93, are not like for
  like: the real-time game parts from section 85's where the window no longer sticks.)  uiflow PASS on both machines; firstloop EQUAL;
  the title's wait 400; worldtb exit 0; `gate.sh` 3,000 GATE PASS 3.25.
- **The bed** (`g86bed`, 12 runs, J=3, HOTBYTES 3,060 refit as section 85's) against `g85bed`: **every run's report identical** (wrong
  frames, late frames 0, background errors 0, lit borders 0, throughput): the bed has no earthquake.
- Not run: `full.sh` (the real-time whole recording: the interrupt's code, the engine and the game are unchanged, and outside an
  earthquake so is the tail).

### 86.6 Installed

Installed 2026-12-15 by `build/min/stage/g86/install.sh` (`INSTALL.lock`; section 85's images checked against `g85/installed.md5`;
sources checked against `g86/src-base`; before-copies in `g86/install-before/`; rebuilt afresh to the same images byte for byte).
Sources: `pf/pf.6502`, `pf/PF.bin` (the durable bank image), new `min/h/eqstick.sh` and `min/h/eqstick/` (`97528.pos`, `keys.bin`,
`mkpos.py`).  Images: `pf/PF.bin` `7cce104217af1dc0df37b64efdde0da3`, `build/min/e/PF.bin` `dc9479829d85e9061ab52a5552f136e7`, `exile-min.ssd`
`921601c684567526ee635287d65462c9`; `GAME.rom`, `LOWIMG`, `LOADER.bin`, `AUXUI.bin`, the sprite bank, AUX, `SUPER.bin`, `SPLOW*.bin` as
section 85's.  `min/h/eqstick.sh` on the installed port: **EQSTICK PASS** real time (6 columns, 10 lines at most) and timing-neutral (6, 16); pictures 0 wrong.  **Room: the playfield bank's `PF_G1` 35 -> 21 bytes free; the
rest as section 85's.**  `docs/engine-api.md` (`g86/docpatch86.py`: the header's note, 2.14).  autoplay's pin3 unchanged.

### 86.7 For the playthrough

pin3 still has the defect (its own bank); the view guard (`ctl/viewguard.mjs`) is what kept the destinator there.  On a build with
this section's bank the guard has nothing to do; p20.44-p20.46 would play differently from p20.42 on (68.8's note).

## 87. Two fidelity defects from v2's M2: the bullet colour fix's carry, and L3A8F's `npc_speed` (2026-12-15)

Found by v2's M2 work (`port2/docs/m2-report.md` 3.1 and 3.2, read only).  Both are in the game's logic, shared by the Electron build
and the oracle (`min/exile.6502` outside `IF MIN`), so the port's own oracle had them too and its gate could not see them.  Work area
`build/min/stage/g87/` (`src-base` the installed sources; `src-fix`/`tree-fix` the fixes; `tree-base` the installed sources built
afresh, every image byte for byte the installed one; `tree-c` the colour fix alone; `tree-oqb`/`tree-oq` the oracle variant
before and after; `fix.py` the edits; `refswap.sh`, `refs.md5`, `refs-gbtn.md5`, `old-refs/` the references).  autoplay, pin3 and
port2 only read.

### 87.1 The defects

**(a) The bullet colour fix cleared the carry.**  Section 1's validation against the genuine standard Model B (fix 3,
`min/v/fixes.py` BULLETCOL) made `create_bullet_particle_trail`'s read of `bullet_particle_colour_table` explicit for type &44 (a bullet
`move_bullet` has just exploded, which reads &40, &31 bytes past the table, in the original): `LDA #$40 : CPX #$44 : BEQ set : LDA
table,X`.  The `CPX` leaves C = 0 (C = 1 for &44), where the original's `LDA table,X` leaves the caller's carry.  The routine ends in
`JMP add_particle`, which in the port hands the carry straight back (the oracle's `add_particles` is an RTS; the Electron's `pq_push`
is `PHP` ... `PLP`), and `target_processing`'s `ADC timer_4` after `JSR increment_timers` reads it: the bullet's random step, then the
RNG, then objects part (v2's instruction traces: B2 74905's first loop).  The genuine game could not show it: its `add_particle` makes
particles and always leaves a carry of its own (`CLC` before the place test), so the genuine comparison passed with the defect, and
the defect exists only where particles are isolated from the logic (PISO: the oracle and the Electron build).

**(b) L3A8F's `npc_speed`.**  The original (the man's movement helper, `exile_disassembly/exile.6502`) starts `LDA #&1F : STA
npc_speed` and stores 0 only on L3AC5's way when `acceleration_x` is 0; the ground source's rewrite (a grind: the Y-negative loop
folded to `LDA #$09`) stored &1F only on L3AC5's way, so L3A9C's way out through the L3AA7 loop left `npc_speed` (&04) stale.  Confirmed
against the disassembly: a departure of the port's, not of the original's.  In the genuine comparison it never showed at a loop's
end (the recording and its tours), as in v2's B1; in 11 of the 112 underground positions it shows in &04 alone.

### 87.2 The fixes (`min/exile.6502`; the same two in `min/strict/exile.6502`, and in `min/v/fixes.py` for the genuine comparison)

```
    LDX this_object_type
    TXA                         ; bit 6 is set only in &44 of the types that come here (&13-&17, &44): A = &40
    AND #$40
    BNE p_bullet_col_set
    LDA bullet_particle_colour_table-first_bullet_type,X
.p_bullet_col_set
    STA particle_colour_table+particles_icer
```

`TXA`, `AND`, `BNE` leave C and V as the original's `LDA` does (N and Z are the next `LDY #`'s); the read is the same (&40 for &44, the
table for &13-&17, the &20 after it for &17); 8 bytes (9 before), the same cycles (10 the table's way, 7 &44's).  L3A8F is the
original's again: `LDA #$1F : STA npc_speed` first, L3AC5's `BNE L3AD0 : STY npc_speed : LDA #$01` (the `L3AC5nz` block gone): 2
bytes fewer, 5 cycles more a call on L3A9C's ways and 3-5 fewer on L3AC5's.  In the strict tool's source (a frozen build, its
`cold.txt` names `L3AC5nz`) only the first store was added.  Game bank 20 -> 23 bytes free; the cold area as before (its bytes
change only by the bank addresses that moved).  Timing-neutral free cycles over the recording 3,181,366,461 -> 3,181,280,349
(-0.003%).

### 87.3 Validation against the genuine standard Model B (`min/v/runall.sh`, `build/stdb`)

`min/v/fixes.py`: BULLETCOL is the carry-neutral form; NPCSPEED (new) puts the original's first store in L3A8F.  The ground source
built as the unmodified standard Model B game (SRAM=0, full view, particles, sound, keys by interrupt) against the genuine ExileB
(disc/Exile.ssd, N to sideways RAM), the whole recording and the eight tour/ship runs: **all nine PASS, 115,570 loops each, the same
results as section 1's** (base identical throughout; z99's soft loops 1/1/2/4 in tour1000, tour500, ship, shiptour).  As 87.1 says,
the genuine game cannot referee (a) (its `add_particle` sets the carry itself) and the recording never shows (b) at a loop's end: the
comparison shows that neither fix changes the genuine-configuration game; the referees for the logic are the original's code (87.1)
and v2 (87.4).

### 87.4 Effect, and the regenerated references

- **Whole regression recording: no change in any compared byte.**  The oracle (`ORACLE=1`) before and after, the oracle variant
  (`eq/tree-oq`) before and after, the build's timing-neutral run (`tn-fix`) against `place/ref`, the `VWM=1` build (`tn-fixv`) against
  `clip/tn-c12` and against the new oracle variant: identical at all 115,570 loops (`game_time` too).  The raw traces differ only in
  &9B (`play_sound2`'s return address: the code moved; tracecmp leaves it out).  The oracle's first 300 loops keep md5
  `8933636da00d3bebad8efc6400885b22` (gate step 3 unchanged).  The rebuilt variant before the fix reproduced `eq/otrace-eq.bin` to the
  md5 (`3ae92d3e...`), so the pipeline is the one that made it; and the installed oracle's whole trace equals `build/min/otrace.bin`
  (section 1's, 22 November) in every compared byte.
- **Underground, the 112 positions** (34,382 loops, timing-neutral, against `g82/runs/gb-tn`): 98 identical; **3 part in play**
  (33,000 from loop 236, 47,437 from 132, 74,905 from 0: each identical to the build with the colour fix alone, `tree-c`, so all three
  are (a)); **11 differ in &04 alone** (39,000, 40,303, 55,950, 58,304, 58,812, 59,000, 59,056, 63,000, 66,139, 67,000, 67,896: (b),
  &1F where the installed build left 0, &10 or &18), as v2's report counts.  (v2 lists 21,477 for (a) and not 33,000: its B2 runs use
  its own key file, `ref/p20-full.keys.bin`, so they are not these runs; not compared further.)
- **References regenerated in place** (old copies gzipped in `g87/old-refs/`; `g87/refs.md5`, per-position `g87/refs-gbtn.md5`):

| reference | old md5 | new md5 |
|---|---|---|
| `build/min/otrace.bin` (the oracle, `tree-fix/build/min/o`) | `25f14bcf81728ee818c224458cb50974` | `720a568127ba3d9a46c4be410701769a` |
| `eq/otrace-eq.bin` (oracle variant, `eq/tree-oq` = `g87/tree-oq`: source and images replaced) | `3ae92d3e905f4fab618b78ae883813f5` | `9c36d8952261935156cffb5341d2bc00` |
| `place/ref/tn.trace` (`tn-fix`) | `c58a59a52846ca32acf0a58a573fc69e` | `d626a8bcfdd666fcdfa3216acc963d30` |
| `place/ref/gt.bin` | `91041a7d44052dd33570736aac283e0c` | unchanged |
| `place/ref/symbols.txt` | `4db8d87a04c29511755f3ff4f088a516` | `43d4e2649bbba76ca13d019764d8429d` |
| `clip/tn-c12/tn.trace` (`tn-fixv`, `VWM=1`) | `7234a20fb5a1cf08ef2f1f3fcf20ac16` | `122c6e53d4799efccfad7a999a0e4e62` |
| `clip/tree-c12/build/min/e/symbols.txt` (the trace's symbols, `TRACESYM` default) | `0fb402927bcbd76e28fcc1ad8eead551` | `bc2cdb77e1a460582b58768c88d88607` |
| `pm/tn-f5/gt.bin` | `fa74e4d2c5470a03346adcc645cae4b1` | unchanged |
| `g82/runs/gb-tn` (112 traces concatenated) | `da6d35192101dfd3c101bdd149e61e79` | `37585062b494ba91fe847464b43630bc` |
| `g82/tree-gb/build/min/e/symbols.txt`, `GAME.rom` (`POSREFSYM`, bfinal's check) | `67072568...`, `55509fb7...` | `43d4e264...`, `dfbd68e8...` (the installed build's) |

  The symbols files go with their traces (tracecmp takes the pointer pages from them: `map_data`'s page is &20 in today's build, &8F
  in section 53's).  `min/grind/oracle.md5` holds the oracle's new images (EXL `468ca05f...`, EXH `8b474bed...`; EXC, EXMC as before).

### 87.5 The gate (`tree-fix`; logs in `g87/`)

- `bfinal.sh` (`bfinal-fix/`): the whole recording timing-neutral identical to the (new) reference at all 115,570 loops, trace and
  `game_time`; the 112 underground positions identical, all 34,382 loops: **BFINAL PASS** (a reproducibility check: the references
  are this tree's; the comparison with the old ones is 87.4).
- `min/grind/gate.sh` over the whole recording, `KB=1`, `TRACESYM` default (`ggate-fix-whole.out`): oracle binaries as the new
  `oracle.md5`, its 300-loop trace right; `kbtest` 80 tests 0 wrong (505 calls, 761 loops 0 wrong); step 4 (`VWM=1`) **identical
  throughout, 115,570 loops**, 2,011 pictures 0 wrong; step 4b 2,002 pictures 0 wrong; `pfid` PASS: **GATE PASS**.
- **The strict tool** (`min/strict/gate.sh`) over the whole recording against the new `otrace.bin`: **STRICT GATE PASS**, all 115,570
  loops identical, 2,312 pictures 0 wrong.
- `min/h/eqstick.sh`: **EQSTICK PASS** real time (6 columns, 10 lines) and timing-neutral (6, 16), pictures 0 wrong: section 86's.
- **Save and restore** at 3,000, 20,000, 60,000, 100,000 to the end: **PROOF PASS** at all four; against the run never saved as
  sections 78-86 (100,000 identical but the map lookup's scratch; the others part: window lag after the restart).
- **Edge test** seeds 301-360: 0 border-lit, 0 display-mismatched, G and g 0 in all 60.
- `gate.sh fix base` (`gate-fix/`): `lwtest`, `tcheck`, `ebtest`, `kftest`, `pslot_t` (1,040 slots 0 off), `pstep_t`, `pmake_t`,
  `kbtest`, `pcal`; `pf/sim.py` x4 (tail 226-7,598, mean 1,808); `sqcheck` 0 wrong, `memcheck`; `pftb` 8 runs 0 ring errors, 3,999
  pictures each 0 wrong, lock 158/8; the oracle's images as `oracle.md5`; edge seeds 305-307 0; strict (run alone: PASS, above; in the
  battery the `pf_x` assertion of sections 78-86); `simx` the same BG8 assertion as before.
- `p2b.sh fix`: forced water, flash, earthquake (`fxt` A, B, C) **0 wrong** (A 3,676 displayed pictures; B 849, 128 in a shudder; C
  1,615, 291 in a shudder; every protocol sequence 0 wrong); uiflow PASS on both machines; firstloop EQUAL; the title's wait 400;
  worldtb exit 0; `gate.sh` 3,000 **GATE PASS 3.25** fields a loop (section 86's).
- **The bed** (`g87bed`, 12 runs, J=3, HOTBYTES 3,060 as section 86's) against `g86bed`: late frames (N1) 0, background errors (BG) 0, D/T/L 0, lit borders 0 in every run, as section 86's.  Unlike
  section 86's (byte-for-byte the same game bank) the reports are not identical: the bank's code moved by 2-3 bytes from &ADA0, so the
  game's real-time pace in the bed shifts (load8 3,329 -> 3,348 loops in 10,000 fields); wrong frames (the S/SL/ST classes of a
  moving picture) within 1.5% either way (main 17,835 -> 17,852 per 100,000, vert 40,469 -> 40,216, load8 16,418 -> 16,661).
- Not run: `full.sh` (the real-time whole recording; the logic change is the gate's above, the engine and interrupt unchanged).

### 87.6 Installed

Installed 2026-12-15 by `build/min/stage/g87/install.sh` (`INSTALL.lock`; section 86's images checked against `g86/installed.md5`;
sources against `g87/src-base`; before-copies in `g87/install-before/`; rebuilt afresh to the same images byte for byte; the port's
oracle rebuilt to `oracle.md5`).  Sources: `min/exile.6502`, `min/strict/exile.6502`, `min/grind/oracle.md5`, `min/v/fixes.py`.
Images: `GAME.rom` `dfbd68e872aa17a37e36a24a1eeda3d1`, `LOWIMG` `4b4b510f53df81c3749963c00c70ccfa`, `exile-min.ssd`
`87629760c938590afd4b2efd22db5816`; the sprite and playfield banks, AUX, `LOADER.bin`, `SUPER.bin`, `AUXUI.bin`, `SPLOW*.bin` as section
86's.  `docs/engine-api.md`: the header's note, the changes to Exile (layout-independence fixes), the oracle variant's md5.

### 87.7 For the playthrough

autoplay's pin3 is on an older build and is not affected.  A later playthrough on this build plays (a)'s bullets as the original
logic does; where an exploding bullet's carry fed `target_processing` it parts from a run on section 86's build (as 74,905 does).

## 88. The v3 logic track's patches ported to the current build (2026-12-16)

The user (2026-12-16): "Port the logic changes back to v2 in parallel" (v2 = this build).  Source: the v3 repo's `logic` branch
(`port3/v3-logic`, 6b20e06: `docs/v3/LOGIC.md`, `patches/0016-0041`) and the `elk` branch's Electron merge (`docs/v3/AMEND.md` A9,
A23-A31: LOT, NFZ), read only.  Work area `build/min/stage/g88/` (`src-base` the installed sources, 755ba73; `src-NAME`/`tree-NAME` the
variants, `mkvar.sh NAME EDIT.py...`; the edit scripts and the per-patch analyses in the session's scratch `an/`, copied to `g88/an/`;
`tools/lprof.py` cycles a loop per label from a summed pcprof, `tools/meas.sh` the windows' figures, `tools/ovr.py` the bytes past the
over-read tables, `tools/to` a process-group timeout; `runs/*-rt` the 108 windows, `prof/` the summed profiles, `knap/` the picks).

### 88.1 Each v3 patch against this build

Every site was compared with this build's MIN side, cycle by cycle (four analyses, one per area).  Most of the v3 series repeats work
this build already did (often better: zero-page operands, the bank's scratch bytes, rare tails out of line).

| v3 patch | here | why |
|---|---|---|
| MEMO | not taken | the same design as `min/memo.6502` and dearer per hit (143 against 105 cycles a `determine_background` hit: v3 restores V, &9C and the type pointer, which this build's memo already treats as dead); +200 bank bytes, 512-768 of index tables, a 2K memo |
| WST | not taken | 768 bytes of tables in main memory for about 250-340 / 190 cycles a loop: no room (see 88.5) |
| GWM | **taken, in a new form (GWM)** | the idea, not the code: this build's `gw_slow` and the in-line site's slow path entered `determine_background` before its place calculation, so a get_wall_start on a square the memo does not hold (background objects: about 8 a loop in the worst windows) worked the memo's place out two or three times; now once.  +7 bytes |
| GWS2 | redundant | the hot X = 0 copy at L2F01 exists; the rest (an SMC offset) is unsafe: get_wall_start can nest through handlers |
| GWM option B | **taken (GWMB)** | the probe's x/y result handed to `determine_background` in the carry (`p_gwb_e: BCS p_gwb_h`; `CLC` at `p_gwb_m`, `p_wl_m`), so the compares are not done twice.  +4 bytes |
| LOS | **taken, in a new form (LOS)** | the line-of-sight loop with the count in X, the velocities as patched immediates, `distance`/`distance_left` written only at its exits, and the wall test made only when a square is not open.  No tables: a square is open when `get_wall_start` leaves the pointer's low byte 0 and the base &00 (sprite bit 7 set) or &FF (clear), checked over all 256 square bytes (84 open, none wrong).  The obstruction exits keep V (PHP/PLP).  An opcode is patched (JMP/BIT at `p_lg_los_op`).  +161 bytes |
| LOT | not needed | LOS above needs no open-square table |
| SUP, SOV, CSC | redundant | the overlap test is unrolled (L2A8C..), its carries kept by branches, `consider_side_collisions` in line at both sites (`csl1_*`, `csr_*`) |
| SCU | not taken | ~70 cycles a loop for 565 bytes; elk measured no gain (A29) |
| CWO | **taken, in a new form (CWO)** | a 6-byte test at `collision_width_loop`'s entry and an out-of-line test of both squares (after `L300B`'s always-taken branch, for branch reach): both open runs only the loop's counting, same exits.  +56 bytes |
| wall collisions reverted | no | logic-ratio.md's "2x" compares the Electron with the BBC; on the Electron this build's rewrite is the original less about 340 (chunk loop) and 325 (side collisions in line) cycles a loop |
| INL | **taken at 9 of 18 sites** | the other 9 were in line already.  `make_positive`/negation in `calculate_object_centre_deltas`'s tail and L2B51, the two `increment_timers` in the support scan (L2B10, L2B1A; `BPL L2B2F` then out of reach: pointed at the identical `JMP consider_next_support`, `p_lg_inl_cns`), three `prevent_overflow`s (process_collision_velocities, L2BE0, L2BE5).  +47 bytes |
| INLX (new) | **taken** | the two `make_positive` calls in `get_object_distance_from_screen_centre` (L355B).  +8 bytes |
| CMX, INL4 | redundant | `calculate_object_maxes` unrolled and in line at `not_held_object` already, the rare carry out of line |
| WLX, INL3 | not taken / redundant | the 256-byte table is ~28 cycles a loop slower than this build's range-2-first test; `process_object` has its own copy (`pwl_*`) |
| WFP | redundant | the zero-wind path at `wind_h2`, with a one-load test |
| MVI, INL2 | redundant | `move_object` in line (since section 78); INL2's six sites in line, three in better forms |
| ANG | **taken: `calculate_object_centre_deltas` only** | the two passes written out on zero-page operands, `make_positive` as `EOR #$FF : ADC #$00` after the SEC (same A, C, V, N, Z), the first pass's dead `STA some_kind_of_velocity` dropped, `LDY #0` kept for L2323.  The angle loop (`calculate_angle`, `ca_tmp`) and the velocity multiply (`dva_tmp`) are unrolled already, better than v3's.  +12 bytes |
| ACX, AXJ, GOV | redundant | `accelerate_object` unrolled (line 7665; the cold copy runs only for L4B44), in line at L1D2B with the overflow off the hot path; `get_opposite_velocities` in line since section 77, cheaper than v3's |
| OHT | redundant for speed | this build dispatches from absolute tables already; the stray-type hazard: 88.4 |
| FRZ, NFZ | not taken here | 88.4 |
| ZPMOVE | not taken | the gate compares zero page &00-&DF (a move needs a harness overlay and save/position format changes); the sprite bank reads `this_object_x/y` and `skip_sprite_calculation_flags` in zero page, `redraw.6502` `square_x/y`; a plain zero-page load is only ~0.34 cycles dearer than a bank load here (the most it could give is ~1,470 / 920 cycles a loop for ~1,750 bank bytes) |
| (found) SNDU | **taken** | `sp_add`'s `STA snd_used` (min/sndg.6502) is dead: &E4 is the driver's scratch, read only by `st_m2`/`st_m3` after `st_div`'s `STY snd_used`.  -2 bytes |

All edits are on the MIN side (`IF MIN` new `ELSE` original `ENDIF` in shared code, or inside MIN-only code): the oracle's images are
`min/grind/oracle.md5`'s.  New labels are `p_`-prefixed (no new placement blocks; LOS's `los_loop`/`los_ignore_water`, defined in both
branches, count two blocks more in streams.py, as `gain_one_energy_point` does).

### 88.2 The placement

Room: the set needs 87 bank bytes more, and the `SUBSQ=1` build (gate step 4's) has 12 bytes fewer free than the product build (11
before this section), so the binding build is that one.  The pick was made again on the installed build's code (section 85's recipe:
`repick3.py` with `FREEB=312`, bb remapped by `remap2.py` from g85's `bb2-r` (100.00% kept), worst/rand from the installed build's own 108
windows; `align.py` 99.97% / 99.97% / 100.00%; weights bb 0.5, worst 0.5): **11 groups, 298 bytes out to the cold area, 3 in; predicted +31
cycles a loop (worst), +25 (rand)** (`knap/F312`).  Section 85's pins.  Result: product build **25 bytes free** (23 before), `SUBSQ=1` build 13.

### 88.3 Measured (real time, the 108 windows, like for like against the installed build run afresh: `runs/base-rt`; `tools/winan.py`)

| fields a loop | installed | a1 (ANG, INL, INLX; F90) | a2 (+LOS, CWO; F312) | a3 (+GWM, SNDU) | **a4 (+GWMB), installed** |
|---|---|---|---|---|---|
| mean, random windows (5,873 loops) | 3.543 | 3.534 (-0.25%) | 3.509 (-0.96%) | 3.486 (-1.61%) | **3.481 (-1.73%)** |
| mean, worst windows (10,231) | 5.681 | 5.650 (-0.55%) | 5.601 (-1.41%) | 5.559 (-2.14%) | **5.545 (-2.40%)** |
| the installed build's worst 1% (161 loops) | 13.236 | 12.658 (-4.36%) | 12.466 (-5.82%) | 12.429 (-6.10%) | **12.379 (-6.48%)** |
| each build's own worst 1% | 13.236 | 13.012 (-1.69%) | 12.832 (-3.05%) | 12.739 (-3.75%) | **12.640 (-4.50%)** |
| the installed build's worst 0.1% (16 loops) | 16.938 | 16.312 (-3.69%) | 15.562 (-8.12%) | 15.750 (-7.01%) | **15.812 (-6.64%)** |
| each build's own worst 0.1% | 16.938 | 16.750 (-1.11%) | 16.312 (-3.69%) | 16.125 (-4.80%) | **16.375 (-3.32%)** |
| logic: game bank + main memory, cycles a loop, worst windows | 53,401 | 53,047 | 52,431 | 51,901 | **51,731 (-1,670)** |
| the same, random windows | 33,719 | 33,585 | 33,260 | 32,974 | **32,890 (-829)** |

(a1 used a smaller pick, F90: 72 bytes out.)  a4 against a3: better on both means and the own worst 1%; the own worst 0.1% (16 loops)
+0.25 fields, i.e. four loops a field longer, within that class's noise; its logic cycles -170 / -84 a loop as GWMB's estimate.  Page
crossings (`place/tools/cross.py`, each build's own worst profile): installed 108.3 taken / 260.8 indexed cycles a loop; a4 105.9 / 281.6.

### 88.4 Code read as data

This build's reads past table ends (A9/A31's list) are unchanged in kind: the gargoyle tables (+129..+147) and `sucker_attracted_lookup`
(+128..+154) are in the cold area, so the bytes they read past their ends are code whose JSR operands move with every pick (`tools/ovr.py`:
the installed build and a4 differ there only in addresses, as every pick since section 78 has); the bullet colour read is explicit (section
87) and the &3962 read frozen (`port_orig_3962_code`).  None reaches compared state on the whole recording or the 112 positions (the gates
below).  Found by the analysis, **not fixed here** (they change the Electron side against its oracle, or need references regenerated):
- against the genuine Model B, 11 of 24 reachable gargoyle reads and 4 of 54 sucker reads already differ (NFZ-like fix: the sucker
  tables after the gargoyle ones with the genuine bytes at the reachable offsets, +128 bytes of main memory, `an/NFZ.py`);
- `port_orig_3962_code` holds ExileMC's bytes, not the standard Model B's: 11 of 221 differ, X = &FE among them (`an/FRZ.py`; both
  sides, so the references would be regenerated as in section 87);
- a stray type (&B8, v3's b2-47112) would JSR to &7555 here (the genuine game: `JMP add_particle`); a full fix is 670-775 bytes of main memory.

### 88.5 The fifth bank (the user's ruling of 2026-12-16: "Updated current build is allowed five banks for now")

Not used in this install.  Every patch worth taking fitted by the pick at a measured price (298 bytes out for about 30 cycles a loop: 0.1
cycles a loop a byte).  What is left wanting room is WST (768 bytes of tables, read by game-bank code, so main memory or the game bank, not a
fifth bank) and NFZ (128 bytes of main memory).  A fifth bank holds only what runs with the game bank paged out (the object block, the memo
and the tables are in the game bank or main memory), so its use is the engine's (a hot sprite set, as v3's SPRITE2) or a move of main-memory
residents that never touch the game bank (UI, save, loader) to make main memory for WST/NFZ; each needs the loader, the Supervisor and the
save format to carry the fifth bank (v3 A40: CT_B5 in AUX's control bytes) and its own measurement.  Left as the next step.

### 88.6 The gate (`tree-a4`; logs in `g88/`)

- `bfinal.sh` (`bfinal-a4/`): the whole recording timing-neutral identical to section 78's reference at all 115,570 loops (trace and
  `game_time`); the 112 underground positions identical, all 34,382 loops: **BFINAL PASS**.  Also PASS on a1, a2, a3.
- `min/grind/gate.sh` over the whole recording, `KB=1`, `ROOT=tree-a4` (`ggate-a4-whole.out`): oracle binaries as `oracle.md5`, its trace
  right; `kbtest` 80 tests 0 wrong (505 calls; 761 loops 0 wrong); step 4 (`VWM=1`) **identical throughout, 115,570 loops**, 2,006 pictures 0
  wrong; step 4b; `pfid` PASS: **GATE PASS**, bank 25 bytes free.
- `min/h/eqstick.sh`: **EQSTICK PASS** real time (6 columns, 10 lines) and timing-neutral (6, 16), pictures 0 wrong.
- **Save and restore** at 3,000, 20,000, 60,000, 100,000 to the end: **PROOF PASS** at all four (restore = save-and-continue, trace and
  `game_time`); against the run never saved as sections 78-87.
- **Edge test** seeds 301-360: 0 border-lit, 0 display-mismatched, G and g 0 in all 60.
- `gate.sh a4 base`: `lwtest`, `tcheck`, `ebtest`, `kftest` 0 differences, `pslot_t` (1,040 slots 0 off), `pstep_t`, `pmake_t`, `kbtest`,
  `pcal`; `pf/sim.py` x4 (tail 226-7,598, mean 1,808); `sqcheck` 0 wrong, `memcheck`; `pftb` 0 ring errors, 0 wrong; edge seeds 305-307 0;
  strict run alone **STRICT GATE PASS** (in the battery the `pf_x` assertion of sections 78-87); `simx` the same BG8 assertion as before.
- `p2b.sh a4`: forced water, flash, earthquake (`fxt` A, B, C) **0 wrong** (A 3,662 displayed pictures, B 845, C 1,554); uiflow PASS on both
  machines; firstloop EQUAL; the title's wait 400; worldtb exit 0; `gate.sh` 3,000 GATE PASS 3.23 fields a loop.
- **The bed** (`g88bed`, 12 runs, J=3, HOTBYTES 3,060 as section 87's) against `g87bed`: late frames (N1) 0, background errors 0, lit
  borders 0 in every run; wrong frames within 2.1% either way (main 35,235 -> 35,238, follow 4,132 -> 4,219, vert 10,070 -> 9,992),
  throughput within 1%.
- Not run: `full.sh` (the real-time whole recording: the interrupt and the engine are unchanged; the windows ran 16,104 real-time loops).

### 88.7 Installed

Installed 2026-12-16 by `build/min/stage/g88/install.sh` (`INSTALL.lock`; section 87's images checked against `g87/installed.md5`; sources
against `g88/src-base`; before-copies in `g88/install-before/`; rebuilt afresh to the same images byte for byte; the port's oracle rebuilt to
`oracle.md5`).  Sources: `min/exile.6502`, `min/sndg.6502`, `min/cold.txt`, `min/banked.txt`.  Images: `GAME.rom`
`aceba591677910d35459b318fa177371`, `LOWIMG` `c23f02ec69473473b5715de8972e2f2b`, `LOADER.bin` `9dafe83737837c62d58b392dd6bb5291`,
`AUXUI.bin` `cc2d796c9e42f28017862c73bdc1b515`, `exile-min.ssd` `e5741981689f74a32f6e78bab627f668`; the sprite and playfield banks, AUX,
`SUPER.bin`, `SPLOW*.bin` as section 87's.  `min/grind/gate.sh` on the installed port (`g88/ggate-inst.out`): **GATE PASS** 3.23 fields a loop.  **Room: game bank 25 bytes free (`SUBSQ=1` 13).**  `docs/engine-api.md` (`g88/docpatch88.py`).
autoplay's pin3 unchanged (it is on an older build).  The references (`place/ref`, `g82/runs/gb-tn`, `otrace.bin`) are unchanged: the game's
state is identical at every loop.

### 88.8 Next

- The fifth bank (88.5): a measured use (the engine's hot set, or main memory made for WST's tables and NFZ).
- 88.4's fidelity items: NFZ and the &3962 copy's standard bytes on both sides (references regenerated), the stray-type dispatch.
- WST if main memory is found (about 250-340 / 190 cycles a loop).

## 89. The square memo kept for more squares, and the kept hash index off the sentinel (overnight study 3, 2026-12-17)

The overnight studies of 2026-12-16 (`build/min/stage/OVERNIGHT-1216.md`: the brief, the rules and the coordinator's log) asked of the
section 88 build: (1) are the fixed-slot jobs worth it, (2) what else can move into fixed slots, (3) memoisation or caches in spare space,
(4) a cheap "updates always drawn, at most one loop late".  This section installs study 3's answer (`build/min/stage/o3-memo/REPORT.md`, its
full pricing of every candidate); section 90 study 1's queued item.  Work area `build/min/stage/g89/` (`src-base` the installed sources,
e4bf3d9; `src-us` = `src-base` + `o3-memo/tools/q.py us`, byte for byte study 3's `src-us2`; `tree-base`, `tree-us`; g88's scripts
retargeted; `tools/bfinal_nt.py` bfinal with six times the whole recording's timeout, for a loaded machine).

### 89.1 What changed (`min/exile.6502`, MIN side only; `min/memo.6502` comments)

- **u: get_wall_start's memo keeps a background object's square that has no hash entry.**  Such a square's sprite is
  `lookup_for_unmatched_hash`'s (all nine are &10 or more), so no handler runs and the outcome is the square's alone; before, every
  background type went the long way.  `mm_wv` holds the final square byte (never 0) in place of a flag, `mm_d` the final `zp_various_9d`
  (for these squares f_xy is dead: `bg_lt16` stores the type over it); the two fast ways read sprite and orientation from `mm_wv`.  The
  store's test is the outcome's (`new_object_data_pointer` = 0, which no found entry can give, checked over all nine ranges; sprite >= &10).
  Two dead stores went: the fast ways' `STA dbg_eor+1` and the slow way's PHP/PLP of the carry (the fast way never set it: section 20).
- **s: the kept hash index (section 28) no longer pays for the sentinel.**  The fetch of the sentinel's old byte, the sentinel and its undo
  are the search's alone; the undo is made as the search ends (`L173D_found`).  (X at determine_background's return differs: no caller
  reads it, section 14.)
- Room: game bank 25 -> **28 free** (`SUBSQ=1` 13 -> 16); the cold area, main memory, AUX, the sprite and playfield banks unchanged.

Study 3's other candidates (a larger memo, a cheaper hash, a two-way memo, keeping found entries whose handler did not run, the mapped read
from AUX, calculate_background in a fifth bank, line-of-sight memo, angle tables, more colour tables) were built or simulated and priced
there: none pays here.  Its note for WST: the mapped read from AUX's copy of the map would free 1,024 bytes of main memory, if tracecmp
accepted "raw equal, or the page delta" for `map_address_high` (&A5).

### 89.2 Measured (real time, the 108 windows, like for like against section 88's own runs `g88/runs/a4-rt`; `tools/meas.sh us`)

| fields a loop | installed (section 88) | **us (installed here)** | |
|---|---|---|---|
| mean, random windows (5,873 loops) | 3.481 | 3.451 | **-0.88%** |
| mean, worst windows (10,231 loops) | 5.545 | 5.495 | **-0.90%** |
| the installed build's worst 1% (161 loops) | 12.640 | 12.099 | -4.28% |
| each build's own worst 1% | 12.640 | 12.453 | **-1.47%** |
| the installed build's worst 0.1% (16 loops) | 16.375 | 15.688 | -4.20% |
| each build's own worst 0.1% | 16.375 | 16.312 | -0.38% (16 loops: noise) |
| logic: game bank + main memory, cycles a loop, worst windows | 51,731 | 51,140 | **-591** |
| the same, random windows | 32,890 | 32,551 | **-339** |

Study 3's figures reproduced exactly by the integrator's own run (`runs/us-rt`).  Whole recording timing-neutral `free_cycles` (study 3's
`tn-us`): 3,155,542,077 -> 3,138,414,237 (-0.54%).  Page crossings (`place/tools/cross.py`, us's own worst profile `prof/worst-us.bin`):
taken branches 100.7 cycles a loop (section 88: 105.9), indexed reads 281.5 (281.6).  Display: no drawing code touched.

### 89.3 The gate (`tree-us`, frozen; logs in `g89/`)

- `tools/bfinal_nt.py tree-us --no-bisect` (bfinal with six times the timeout: the machine's load reached 195): the whole recording
  timing-neutral identical to section 78's reference at all 115,570 loops (trace and `game_time`); the 112 underground positions identical,
  all 34,382 loops: **BFINAL PASS** (`bfinal-us.out`).
- `min/grind/gate.sh 115570`, `ROOT=tree-us`, `TRACESYM` = clip/tree-c12's (`ggate-us-whole.out`): oracle binaries unchanged, its trace right;
  step 4 (`VWM=1`) **identical throughout, 115,570 loops**, 2,013 pictures 0 wrong; step 4b 2,024 pictures 0 wrong; pfid PASS: **GATE PASS**,
  bank 28 bytes free.  (KB not needed: the keyboard untouched; `kbtest` in the tool gate below 0 wrong.)
- `min/h/eqstick.sh`: **EQSTICK PASS** real time (6 columns, 10 lines) and timing-neutral (6, 16), pictures 0 wrong.
- **Edge test** seeds 301-360 (`etsweep-us.txt`): 0 border-lit, 0 display-mismatched, G and g 0 in all 60.
- `p2b.sh us` (`p2-us/`): `fxt` A, B, C **0 wrong** (3,667 / 918 / 1,563 displayed pictures); uiflow PASS on both machines; firstloop EQUAL;
  the title's wait 400; worldtb exit 0; `gate.sh` 3,000 GATE PASS, 3.21 fields a loop.
- `gate.sh us base` (`gate-us/`): `lwtest`, `tcheck`, `ebtest`, `kftest` 0 differences, `pslot_t` 1,040 slots 0 off, `pstep_t`, `pmake_t`,
  `kbtest` 0 wrong, `pcal`; `pf/sim.py` x4; `sqcheck` 0 wrong, `memcheck`; `pftb` 0 ring errors, 0 wrong; edge seeds 305-307 G/g 0; oracle as
  `oracle.md5`; strict run alone **STRICT GATE PASS** (`strict-us.out`; in the battery the `pf_x` assertion of sections 78-88); `simx` the
  same BG8 assertion as before.
- Not run: save/restore proofs (save, boot and banks untouched; the memo tables' layout and initial bytes unchanged), the bed (no drawing
  code touched).

### 89.4 Installed

Installed 2026-12-17 by `build/min/stage/g89/install.sh` (`INSTALL.lock`; section 88's images checked against `g88/installed.md5`;
sources against `g89/src-base`; before-copies in `g89/install-before/`; rebuilt afresh to the same images byte for byte; the port's oracle
rebuilt to `oracle.md5`).  Sources: `min/exile.6502`, `min/memo.6502`.  Images: `GAME.rom` `ced0c1bb8dd667be5e91da82e9956514`, `LOWIMG`
`8e498aca5bfb3217f39c9b29df53becf`, `LOADER.bin` `5c74165a5c0944ec360d4a84baee54dd`, `AUXUI.bin` `0b228ef526317b1b156289cd167ed8b5`,
`exile-min.ssd` `3f437fc0a482b13f3d2c486165dddcca`; the sprite and playfield banks, AUX, `SUPER.bin`, `SPLOW*.bin` as section 88's.
**Room: game bank 28 bytes free (`SUBSQ=1` 16).**  The references are unchanged: the game's state is identical at every loop.

### 89.5 Queued for the user: the fidelity defects section 88.4 found (the next candidates)

Not fixed by sections 89-90 (each changes the Electron side against its oracle, or both sides with the references regenerated).
Room each needs, as 88.4's analyses priced them (`g88/an/`):

| defect | what happens | fix | room |
|---|---|---|---|
| gargoyle and sucker tables read past their ends | the gargoyle tables (+129..+147) and `sucker_attracted_lookup` (+128..+154) sit in the cold area, so the bytes read past their ends are code whose JSR operands move with every placement pick; against the genuine Model B 11 of 24 reachable gargoyle reads and 4 of 54 sucker reads already differ | NFZ-like: the sucker tables after the gargoyle ones, with the genuine Model B's bytes at the reachable offsets (`g88/an/NFZ.py`) | **+128 bytes of main memory** (the cold area has 47 free) |
| `port_orig_3962_code` holds ExileMC's bytes | the frozen copy read as data at &3962 is ExileMC's, not the standard Model B's: 11 of 221 bytes differ, X = &FE among them | the standard bytes on both sides (`g88/an/FRZ.py`); the references regenerated as in section 87 | **0 bytes** (same size; references `place/ref`, `g82/runs/gb-tn`, `otrace.bin` regenerated) |
| a stray type (&B8, v3's b2-47112) | dispatch through the type tables would JSR to &7555 here (the genuine game: `JMP add_particle`) | a full fix: dispatch tables extended to cover every reachable type byte | **670-775 bytes of main memory** |

None reaches compared state on the whole recording or the 112 positions.  The user's instruction of 2026-12-17 ("fix fidelity defects")
gives them to a separate install after this one.

## 90. The sprite bank's hot set picked again from the whole playthrough (overnight study 1's queued item, 2026-12-17)

Study 1 (`build/min/stage/o1-jobs`; the coordinator's log in `build/min/stage/OVERNIGHT-1216.md`) found the line-loop and sheet jobs worth
keeping and queued one change: pick the hot set again, weighted by fields a loop on the p20 playthrough (out of sample -2.2% at its own
worst 1%), with `tools/addqall.py` first (the `q_all` label elkrun's `PLOG` needs) and the free bytes below the timed code (227 since
section 80) refitted.  The installed hot set was picked from the regression recording's plotted bytes (`sp/hotuse.json`, `sp/hotuse.py`),
in which the man is almost always in his ordinary colours (palette &3E); on the p20 playthrough his alternate colours (palette &33) are
42% of all the weighted bytes plotted.  Work in `build/min/stage/g89/` on section 89's install.

### 90.1 The pick: whole playthrough, out of sample

- **Training use** (`runs/p20-rt`, `runsetp.sh`, `PLOGW=1`): section 89's build (`tree-uq`: `tree-us` + the `q_all` label, the same
  images) run in real time from each of the 44 positions at every 2,000th loop of p20 (`hot/pos/1000.pos` .. `87000.pos`) for 2,000 loops
  (the last 519): 86,519 loops, the plotter logged.  `tools/hotwx.py` (study 1's `hotw.py`) weights each image's bytes by its loop's fields
  (power 1) and **leaves out every loop inside the 108 windows** (15,717 loops): `hotwP1.json`, 5.2M images, 664 kinds.  Weighted share
  by palette: &33 42.2%, &3E 26.7%, the rest under 3% each.  (Real time from a restore parts from pin3's game within the 2,000 loops at
  times; the use is still the man's and the world's of that stretch.)
- **Refit** (`mk.sh`: study 1's, `DATA_AT` fixed, `place.py`, then `fit.sh`: the largest `HOTBYTES` that builds once the timed code is
  placed, then the best coverage within 40 bytes under it).  Two candidates:
  - **hp**: the pick as it falls: `HOTBYTES` 2,975, 25 images of 18 pairs (3,056 bytes at both alignments): the man in both colours for
    sprites 0, 1, 2, 4 (both ways), &03 &33 as it is, &00 &3E as it is; and &0B &00, &21 &34, &63 &4F, &76 &4F, &08 &2D, &08 &7E, &16 &2E,
    &71 &35, &71 &63.  65.1% of the weighted use.
  - **hf**: the user's instruction of 2026-12-17 ("force alternate colour man hot"; with no fifth bank, "fit the man's palette &33 images
    in the sprite bank with priority even if that means dropping lower-value hot items (measure the net effect)"): all 16 of the man's &33
    images (sprites 0-7, both ways: 2,683 bytes with tables) forced first (`tools/force33.py`: `FORCE` in `sp/mksp.py`), the rest by the
    pick: `HOTBYTES` 3,043, 22 images; the man's &3E images of sprites 0, 1, 3, 5, 6, 7 go out to the sheet.  52.9% of the weighted use.

### 90.2 Measured (real time, the 108 windows, like for like against section 89's own runs `runs/us-rt`; `tools/winan.py`; display
figures by study 4's loggers, `o4-drawn/o4run.sh` + `tools/o4an.py`, runs `o4-drawn/runs/g89-{us,hp,hf}`)

| | section 89 (installed) | **hp (installed)** | hf (&33 forced) |
|---|---|---|---|
| mean, random windows (fields a loop) | 3.451 | **3.408 (-1.23%)** | 3.458 (+0.20%) |
| mean, worst windows | 5.495 | **5.431 (-1.16%)** | 5.474 (-0.39%) |
| the installed build's worst 1% (161 loops) | 12.453 | 11.795 (-5.29%) | 11.814 (-5.14%) |
| each build's own worst 1% | 12.453 | **12.168 (-2.29%)** | 12.261 (-1.55%) |
| the installed build's worst 0.1% (16 loops) | 16.312 | 15.062 (-7.66%) | 14.875 (-8.81%) |
| each build's own worst 0.1% | 16.312 | **15.500 (-4.98%)** | 15.688 (-3.83%) |
| positions never shown: all / the man's | 9.36% / 25.89% | **5.91% / 15.33%** | 7.90% / 21.59% |
| ops half drawn: all / the man's | 4.95% / 4.01% | **3.90% / 0.43%** | 4.60% / 2.73% |
| the man's lateness, mean fields | 1.60 | **1.42** | 1.54 |

**hp is installed: it wins at the worst 1% (-2.29%) and the worst 0.1%, and at the mean (-1.2%), and it gives the man what forcing was
meant to give him** (his half-drawn ops 4.01% -> 0.43%, ten times fewer; his positions never shown 25.9% -> 15.3%).  The forced set hf is
worse than hp on every figure, the man's tearing included (2.73%): to hold all sixteen &33 images it sends six of his ordinary &3E images
to the sheet, and those (10-14K-cycle sheet draws as well) tear in their turn.  The p20 pick already holds the man's commonest images in
both colours (sprites 0, 1, 2, 4 both ways); his &33 images left out (&03 across, &05-&07) are his rarest.  (Study 1's in-sample pick,
`hotw1`, measured on the windows it was trained on: own worst 1% -2.2%; this one, out of sample, -2.29%.)  Logic unchanged (game bank +
main memory 51,080 cycles a loop on the worst windows, as section 89 within the profile's noise).  Page crossings (`cross.py`, hp's own worst
profile): 100.3 / 281.4 cycles a loop.

### 90.3 The gate (`tree-hp`, frozen; logs in `g89/`)

- `tools/bfinal_nt.py tree-hp --no-bisect`: the whole recording timing-neutral identical to section 78's reference at all 115,570 loops;
  the 112 underground positions identical, all 34,382 loops: **BFINAL PASS** (`bfinal-hp.out`).
- `min/grind/gate.sh 115570`, `ROOT=tree-hp`, `TRACESYM` clip/tree-c12's (`ggate-hp-whole.out`): oracle unchanged, its trace right; step 4
  (`VWM=1`) **identical throughout, 115,570 loops**, 1,996 pictures 0 wrong; step 4b 2,020 pictures 0 wrong; pfid PASS: **GATE PASS**.
- `min/h/eqstick.sh`: **EQSTICK PASS** real time (6 columns, 10 lines) and timing-neutral (6, 16), pictures 0 wrong.
- **Edge test** seeds 301-360 (`etsweep-hp.txt`): 0 border-lit, 0 display-mismatched, G and g 0 in all 60.
- `p2b.sh hp` (`p2-hp/`): `fxt` A, B, C **0 wrong** (3,666 / 844 / 1,422 displayed pictures); uiflow PASS on both machines; firstloop
  EQUAL; the title's wait 400; worldtb exit 0; `gate.sh` 3,000 GATE PASS (3.28 fields a loop: see 90.5).  Save and restore proofs at 3,000, 20,000, 60,000, 100,000: running at the commit; the result is added below (90.7).
- `gate.sh hp us` (`gate-hp/`; the sprite bank's own tools): `lwtest` 0 wrong, `tcheck` (1,067 instructions &B58D-&BF10, the timed code
  placed by `place.py` where section 89's was) 0 wrong, `ebtest` 20,000 plots, `kftest` 0 differences, `pslot_t` 1,040 slots 0 off,
  `pstep_t`, `pmake_t`, `kbtest` 0 wrong, `pcal`; `pf/sim.py` x4; `sqcheck` 0 wrong, `memcheck`; `pftb` 8 runs 0 ring errors, 0 wrong;
  edge seeds 305-307 G/g 0; oracle as `oracle.md5`; strict run alone **STRICT GATE PASS** (`strict-hp.out`).
- **The bed** (`bedbj.sh hp`: BEDC = 1, the hot set refitted for the bed's bank by `fitj.sh`, 2,915; `bedx.sh g89-hp g89bedp "" 50000`,
  12 runs, J = 3) against `g88bed`: late frames (N1) 0, background errors 0, lit borders 0 in every run; wrong frames within 4.8% either way
  (main 35,238 -> 35,535, vert 10,070 -> 9,864, load16 2,345 -> 2,232, load8 1,596 -> 1,671); throughput 1-5% lower (main 0.723 -> 0.711,
  follow 0.780 -> 0.744): the bed draws every sprite and palette of its pool alike, which the old pick (the regression recording's) served
  better.  The bed is not the game; the windows are the measure.
- Page crossings (`cross.py`): 100.3 / 281.4 cycles a loop (section 89: 100.7 / 281.5).

### 90.4 Installed

Installed 2026-12-17 by `build/min/stage/g89/install2.sh` (`INSTALL.lock`; section 89's images checked against `g89/installed.md5`;
sources against `g89/src-base`; before-copies in `g89/install2-before/`; rebuilt afresh to the same images byte for byte, `sp/SP.bin` the
rebuilt bank; the port's oracle rebuilt to `oracle.md5`).  Sources: `sp/mksp.py` (`HOTBYTES` 2,975), `sp/hotuse.json` (`hotwP1.json`:
the p20 playthrough's weighted use), `sp/plot.6502` (the `q_all` label, no bytes), `sp/SP.bin`.  Images: `SP.bin`
`c4e195465b09c043b4cfb2996398b6dd`, `LOWIMG` `91aabf51eaf3fb6c1ae1b5ccbade6d5b`, `exile-min.ssd` `44cf292df9a3b9143e9684fa517268ed`,
`SPLOW.bin` `2b617adfd5a9b6270154ffb4fa65dd91`, `SPLOW2.bin` `0b1021bf0d19914ff71d99dfce728fd1`; `GAME.rom`, `LOADER.bin`, `AUXUI.bin`,
the playfield bank, AUX, `SUPER.bin` as section 89's.  (A lesson for tree builds: `min/build.sh` takes `sp/SP.bin` unless `SPBIN` is given,
and some gate tools run it so; a tree whose sprite bank changed must have its `sp/SP.bin` replaced by the rebuilt bank, or a later build in
the tree pairs the new game with the old bank and the game hangs at boot, as hf's first gate run did.)  Committed locally; the push is left to
the coordinator (the user's instruction of 2026-12-17).

### 90.5 What the pick costs elsewhere

On the regression recording (the old game, the man almost always in palette &3E) the new set holds fewer of the man's ordinary images
(&03, &05-&07 in &3E are out): its `VWM=1` whole-recording run averages 2.85 fields a loop against section 89's 2.82 (+1.1%), and the
first 3,000 loops 3.28 against 3.21.  The 108 windows of the p20 playthrough are this project's measure (the user's own play, heavy loops
first), and there the set gains at every figure; the regression recording is kept as the logic's reference, not as the frame rate's.

### 90.6 For the user

- **Forcing the man's &33 images** (the instruction of 2026-12-17) was built and measured (hf, 90.2) and **not installed**: with no fifth
  bank, holding all sixteen sends his ordinary images to the sheet, and he tears more (2.73% of his ops against hp's 0.43%), at +0.2% mean
  and -1.55% at the worst 1% (hp: -1.23% / -2.29%).  hp holds his commonest images in both colours.  `tools/force33.py` makes the forced
  set again if wanted (`FORCE` in `sp/mksp.py`).
- With hp, the man's half-drawn ops are already 0.43% (one in 230): study 4's d6 ("fix 4": every position shown, at most a loop late) tore
  him on 15.5% because his &33 images fit no tail; on hp most of them are hot, so d6's rule 4 should fire far less.  d6 should be measured
  again on this build before it is decided.

### 90.7 The save and restore proofs (finished after the commit)

`proof.sh` on `tree-hp` at 3,000, 20,000, 60,000 and 100,000 to the end of the recording: **PROOF PASS** at all four (restore =
save-and-continue, trace and `game_time`: 112,569 / 95,569 / 55,569 / 15,569 loops identical; `g89/proof-hp-*/proof.txt`).  The gate of
section 90 is complete.

### 90.8 Resume note

Sections 89 and 90 are installed and committed (303cf1c pushed; section 90's commits local, the push left to the coordinator).  Queued for
the user: 89.5 (the fidelity defects of 88.4, with their room), 90.6 (the forced &33 set measured and not installed; d6 to be measured again
on this build).  Not installed by this integrator, as asked: study 2's sound-in-slots (fails the edge test) and study 4's d6.  The study 4
display runs of this section were written under `build/min/stage/o4-drawn/runs/g89-{us,hp,hf}` (that study's loggers need its directory).

## 91. Every update drawn, at most a loop late (study 4's d6), and the man's hot block in the colours he wears (2026-12-17)

The user's instruction of 2026-12-17 (`build/min/stage/OVERNIGHT-1216.md`, item A): "force alternate colour man hot and apply fix 4", with
the later ruling "don't use bank 5": the man's palette &33 images (sprites 0-7, both ways round, both alignments) hot within the four banks,
and study 4's candidate d6 (`build/min/stage/o4-drawn/REPORT.md`: every published position shown, none more than one loop late) on top.
Work in `build/min/stage/g91/` on section 90's install (`src-b90`, `tree-b90`, byte for byte the installed images).

### 91.1 The man's block: hot in whichever colours he wears

The man's sixteen images (sprites 0-7, each way round across, each at both alignments: 32 rectangles, 2,504 bytes) are about the size of
the whole hot set, so holding them in both his colours (&3E ordinary, &33 with the protection suit) leaves the rest of the world almost
nothing (section 90.6: the forced &33 set made him tear more, 2.73%).  But he wears one of the two at a time: &3E until he has the suit,
&33 after it (`change_palettes_for_player_like_objects`: with the suit and its energy &400 or more always &33; at &300 75% of loops, &200
50%, &100 25%, 0 almost never).  So the sprite bank keeps **one block of his images, in the palette he wears**, and turns it over when that
changes:

- `sp/mksp.py`: his use in both palettes counts for one class (`mxu`), kept first; the rest by section 90's pick.  His 32 rectangles are
  placed last of the hot ones, each page filled by the best subset of them (`MX_LO`..`MX_HI`, &8792-&91A5 now: his and nothing else, the
  sheet's images just after); `mx_t`, 64 bytes, the involution between the two palettes' screen bytes (16 pairs, the four common ones fixed).
- The game, once a loop (`gfx_sync`'s `JSR mx_sync`, main memory, the cold area: 15 bytes): the palette he steadily wears, Y bit 7 = &33
  if he has the suit and its energy is &200 or more, to the sprite bank's loop start (`sp_dr`, d6's).
- `sp/po.6502` `mx_go` (at `sp_dr`'s end, after d6's drain): if the wanted palette is not the block's, and no record (the 32, drawn or
  wanted) holds a hot image inside the block and no line-loop job is queued, the block's 2,579 bytes go through `mx_t` (23 cycles a byte,
  about 60,000 cycles, interrupts on: tails go on drawing the other slots) and `sp_hp`'s entries for sprites 0-7 in &3E/&33 flip; else it
  tries again at the next loop (the man's own records go cold within two loops of his change, as the sheet draws him).  The foreground is
  in `sp_dr`, so nothing is published meanwhile; a tail draws only what is queued, and nothing queued is in the block.  XOR-correctness:
  a hot and a sheet image of the same sprite, palette, way round and alignment are the same bytes, so a record drawn from either is
  undrawn by either.  It happens once in the playthrough (the suit), at each restore or window start after it, and if his suit runs low.
- 186 bytes of sprite-bank code and table (`mx_go`, `mx_t`), 12 more at `sp_dr`.  No fifth bank; AUX, the playfield bank untouched.

### 91.2 d6 (study 4's "fix 4"), as measured there

`o4.patch` unchanged: a publish waits for its slot's undrawn op; `gfx_sync` drains the ops published two loops ago (`sp_dr`); while the
foreground waits, the tail draws the awaited op at once; a man's op that fits no tail is drawn at the first tail.  Its harness parts:
`o4-harness.patch` (the TN stall mark `sd_w:SPB:1` in `build/min/stage/win/tools/elkrun.mjs` and `hot/base/h/elkrun.mjs`), and three
harness fixes that were in study 4's tree but not its patch (`o4-extra.patch`: `etoracle.py` and `bedoracle.py` skip `sp_po`'s X = &80
call; `ebtest.py` knows `sp_po`'s `TXA : BMI sp_dr`).

### 91.3 Measured (real time, the 108 windows, like for like; `tools/o4an.py`, study 4's figures)

Real time from the 108 windows' restored positions (`o4run.sh`: the o4 loggers on `emu/elkx-o4`), loops from the fourth on where the man
is at the same place in every set (5,873 random, 10,231 worst-window loops).  b90 = section 90 as installed; bd6 = b90 + d6 alone (hot set
refitted: 2,904); c = this section (d6 + the man's block; `HOTBYTES` 2,852).  `o4an-b90-bd6-c.txt`.

| fields a loop | b90 | bd6 | c |
|---|---|---|---|
| mean, random windows | 3.408 | 3.503 (+2.79%) | 3.453 (+1.31%) |
| mean, worst windows | 5.431 | 5.532 (+1.86%) | 5.471 (+0.74%) |
| b90's worst 1% (161 loops) / 0.1% (16) | 12.168 / 15.500 | -1.33% / -0.81% | -0.61% / -2.02% |
| each build's own worst 1% / 0.1% | 12.168 / 15.500 | +3.83% / +5.65% | +3.83% / +5.24% |
| most fields in a loop | 19 | 20 | 20 |

| display (all ops / the man's) | b90 | bd6 | c |
|---|---|---|---|
| positions never shown | 5.91% / 15.33% | 0 / 0 | **0 / 0** |
| ops half drawn (torn) | 3.90% / 0.43% | 4.74% / 3.44% | **3.77% / 0.21%** |
| lateness, loops (all): 0 / 1 / 2+ ; max | 85.9 / 13.9 / 0.21% ; 5 | 84.4 / 15.6 / 0 ; 1 | 85.3 / 14.7 / 0 ; **1** |
| the man's lateness in fields: mean, p99, max | 1.42, 7, 26 | 1.51, 8, 19 | **1.38, 6, 17** |
| waits: publish (a loop, cycles) / loop-start drains that waited | - | 0.049, 2,005 / 59 | 0.037, 1,574 / 30 |

- Every published position is shown and none more than a loop late (d6's guarantee), and with the man's block hot in his colours he is
  torn half as often as on section 90 (0.21%, 25 of 11,780 ops) and all ops a little less (3.77%).  d6 alone tears him eight times as
  often (3.44%: his ops that fit no tail drawn at the first tail).
- The price is d6's: the waits it adds land on the heaviest loops (own worst 1% +3.8%, 0.1% +5.2%), the means +1.3% / +0.7%; the man's
  block buys back about half of d6's mean cost (bd6 -> c: -1.4% random, -1.1% worst windows).
- Earlier runs on section 88 (e4bf3d9) agree: base -> d6 -> d6 + block: man torn 3.99% -> 15.50% -> 0.22%; mean +4.13% -> +0.30%
  (`o4an-base-d6-mx.txt`); and on section 90's forced-&33 candidate hf: d6 tears him 9.47%, the block 0.21% (`o4an-h-hd6-hmx.txt`).
- Timing-neutral whole recording (`tn-hmx2`, VWM=0): free_cycles 3,277,072,925; its `game_time` exceeds section 78's reference by the
  run's extra stalls exactly (12,407 against 12,407, less one), as d6 by construction (the waits are stalls).

### 91.4 The brake on top (the study 2 debug's item: the tail's tick charge x1.5, x2)

Measured on section 90's hf base with the block (`w-hmx`) against the same with `SND_C0`/`SND_CC` x1.5 (12/17) and x2 (16/22)
(`o4an-brake.txt`): mean random -0.19% -> +0.19% -> +1.08%, worst windows +0.14% -> +1.05% -> +2.22%, own worst 1% +3.82% -> +6.07% ->
+9.38%, own worst 0.1% +4.00% -> +6.00% -> +8.80%; publish waits 0.038 -> 0.087 -> 0.157 a loop; the man late a loop 8.6% -> 12.8% ->
21.5% of his ops; torn 0.21% -> 0.24% -> 0.31%.  Under d6 the brake's undrawn work becomes foreground waits: worse at every figure, the
heaviest loops most.  **Not installed.**

### 91.5 The gate (`tree-hmx2` = `tree-c`, byte for byte; logs in `g91/`)

`tree-hmx2` (sources `src-hmx`) and `tree-c` (`src-c`: section 90's installed sources + `o4.patch` + `o4-extra.patch` + `edits/mx.py`,
`HOTBYTES` 2,852) build every image byte for byte the same.
- **Timing-neutral, VWM=1, whole recording** (`tn-hmx2v`, the o4 stall mark): **identical at all 115,570 loops** to study 4's `tn-d6v`
  (itself identical to section 88's); **the 112 underground positions** (`posab.sh hv hmx2v`): **0 not identical**, 34,382 loops.
  (VWM=0 parts by construction, as d6: 91.3.)
- `min/grind/gate.sh 115570`, `KB=1`, `ROOT=tree-hmx2` (`ggate-hmx2-whole.out`): oracle binaries unchanged, its trace right; `kbtest` 80
  tests 0 wrong; step 4 (VWM=1) **identical throughout, 115,570 loops**, 2,002 pictures 0 wrong; step 4b as section 88; `pfid` PASS:
  **GATE PASS**, bank 25 bytes free.
- **Edge test** seeds 301-360: 0 border-lit, 0 display-mismatched, G and g 0 in all 60 (`etsweep-hmx2.txt`).
- `min/h/eqstick.sh`: **EQSTICK PASS** real time (6 columns, 14 lines) and timing-neutral (6, 10), pictures 0 wrong.
- **Save and restore** at 3,000, 20,000, 60,000, 100,000 to the end: **PROOF PASS** at all four (restore = save-and-continue, trace and
  `game_time`); against the run never saved: 3,000 and 20,000 identical (the suit taken after the save: the swap on the way), 60,000 and
  100,000 part (after a restore the sprite bank starts with the block in &3E and turns it over at the first loop: three fields the never-
  saved run did not spend, which VWM=0 counts; the same kind of parting as sections 78-87's window lag after the restart).
- `fxt` A, B, C **0 wrong** (3,672 / 884 / 1,471 displayed pictures); **uiflow PASS on three machines** (default; `ELKFS=4 ELKRAM=0123`;
  `ELKFS=3 ELKRAM=4567`); firstloop EQUAL; the title's wait 400; worldtb exit 0.
- `gate.sh hmx2 h`: `lwtest`, `tcheck`, `ebtest` (20,000 plots), `kftest`, `pslot_t`, `pstep_t`, `pmake_t`, `kbtest`, `pcal`, `sim` x4,
  `sqcheck`, `memcheck`, `pftb` x8 (3,999 pictures each, 0 wrong), the oracle's images as `oracle.md5`.  (`strict` stops at its build,
  "pf_x &8AE4, the image &8B0D", as on section 89's and 90's trees; `simx` needs a BG8=0 playfield tree, as there: the playfield bank is
  untouched.)
- **The bed** (`bedbj.sh hmx`, `bedx2.sh g91-hmx g91bed "" 50000`, the sprite bank byte for byte `tree-c`'s): late frames 0 in all nine
  sets; wrong frames per 100,000 within 1% of study 4's d6 everywhere (main 18,147 against 18,190).
- `place/tools/cross.py` on the worst windows' profile: 100.2 cycles a loop of taken page-crossing branches (section 90: 100.7).
- Bytes: sprite bank code 26 free below the timed code (section 90: 4; the hot set 3,104 -> 2,773 bytes of rectangles, the man's block
  2,579 of them); game bank 25 free (28; `SUBSQ=1` 13); main memory's cold area +15 (`mx_sync`); AUX, the playfield bank, the Supervisor,
  the loader untouched.

### 91.6 Installed

`build/min/stage/g91/install.sh` (INSTALL.lock; refuses unless the port's sources are section 90's, `src-b90`, and its images
`tree-b90`'s; before-copies in `g91/install-before/`), from `tree-c`: `sp/po.6502`, `sp/plot.6502`, `sp/dx.6502` (d6, `mx_go`),
`sp/mksp.py` (the man's class and block, `mx_t`, `HOTBYTES` 2,852), `sp/SP.bin`, `min/gfx.6502` (`JSR mx_sync`), `min/exile.6502`
(`mx_sync`, in the cold area, `IF MIN`: the oracle's images unchanged), `min/h/elkrun.mjs` (the stall mark), `min/edgetest/etoracle.py`,
`world/bed/bedoracle.py`, `sp/ebtest.py` (the harness fixes); `o4-harness.patch` on `build/min/stage/win/tools/elkrun.mjs` and
`build/min/stage/hot/base/h/elkrun.mjs`.  The installed sources rebuilt afresh give every image byte for byte; the oracle build as
`min/grind/oracle.md5`.  Images: `sp/SP.bin` `f7c877dfb0e14cb5e6b94879d438d354`, `GAME.rom` `4dd65a681e644d52b0785b66d29d044b`, `LOWIMG`
`7114ea68eae5d5b71b3b297e9bb20407`, `exile-min.ssd` `c478ce5a46ce20c76e4d5b625496e2fc`; the playfield bank, AUX, `SUPER.bin`, `LOADER.bin`
as before.

**Every TN run of this build needs the stall mark `sd_w:SPB:1`** (`min/h/elkrun.mjs` adds it from the sprite bank's symbols; other harness
copies need `o4-harness.patch`'s line).  A harness that calls `sp_po` must let X = &80 pass (gfx_sync's `sp_dr`), as the three fixed here.

### 91.7 For the user

- The man's alternate colours are hot without a fifth bank: one copy of his images, turned to the colours he wears.  When he flashes at a
  low suit (&100-&1FF: 25% &33) the block stays &3E; at &200-&3FF it is &33 and his &3E loops draw from the sheet.  A swap costs about
  60,000 cycles once (three fields), at the suit, after each restore, and when his suit runs down or is charged across &200.
- d6's guarantee (every position shown, none more than a loop late) costs +1.3% / +0.7% mean and about +4-5% at each build's own worst
  1% / 0.1%: the waits fall on the heaviest loops.  The tick-charge brake makes that worse under d6 (91.4).

## 92. Section 88.4's fidelity defects: the original's bytes where code is read as data, and every handler index dispatched as the original (2026-12-17)

The user (2026-12-17): "fix fidelity defects" (item B of the brief, `build/min/stage/OVERNIGHT-1216.md`), with the ruling "don't use
bank 5": room found within the four banks.  Work area `build/min/stage/g92/` (`src-base` the installed sources; `fix92.py` +
`fix92disp.py` the edits, also installed as `min/v/fid92.py` + `min/v/fid92disp.py`; `check92.py` the static check; `tree-g` the installed tree (`tree-f` the same on section 90's base, `tree-t3` the first candidate);
`v/` the genuine-game tools).  The genuine bytes come from `exile_disassembly/B.MAIN` and its listing `tmp/exileb.lst`: byte for byte the
genuine game's memory at run time in every place used here (dumped from the genuine ExileB on beebjit at loops 0 and 2,000: `v/dumpgen.mjs`).

### 92.1 The defects (88.4), in both builds

All three are in shared code: the oracle (`ORACLE=1`) had them too, so the gate could not see them; the referee is the genuine game.
- (1) **The gargoyle's and the sucker's tables read past their ends.**  A background gargoyle or sucker marked offscreen indexes with its
  data + &80; the original then reads its own code 128-154 bytes on.  Here those bytes were whatever code the placement put there: against
  the genuine game 11 of the 24 reachable gargoyle reads and 4 of the 54 sucker reads differed (an offscreen gargoyle's bullet type among
  them: the original fires &0B, &69 or &A2).
- (2) **`port_orig_3962_code` held ExileMC's bytes**, not the standard Model B's: 11 of 221 differed, X = &FE (the comment's "NPC's leftover
  index") among them.
- (3) **A stray object type dispatched into the wrong code.**  The original's handler index is type + &14 (it wraps); past the table's 121
  entries it adds whatever bytes follow to `handlers_start`.  Here the tables stopped at 121: type &B8 (v3's b2-47112) JSRed to &7555.  The
  same stray type also read the port's own per-type copies of `object_gravity_flags` (`ogf_hot`, `gravity_flags_hi`, `gravity_flags_18`)
  past their ends: not the original's bytes either (147 of the 256 reads of `object_gravity_flags,X` differed, counting the handler tables'
  bytes the Electron build had replaced by flags).

### 92.2 The fixes (`min/exile.6502`, shared code: both builds; generated by `min/v/fid92.py`)

- **`frz`** `port_orig_3962_code`: the genuine 221 bytes (B.MAIN &3985-&3A61).  0 bytes, 0 cycles.  Also in `min/strict/exile.6502`.
- **`oht`** `object_handler_table` and `_h`: the genuine 242 bytes in both builds (the Electron build had LO(port handler) and flags only;
  the oracle LO(port handler) and the masked offsets).  The port never reads them as addresses (dispatch is `object_handler_lo/_hi`); its
  readers use bits 4-7 of entries 0-&F (`BIT background_processing_flag`) and bits 6-7 (`p_explode`'s `AND #$C0`), the same in the genuine
  bytes.  `handler_address_mask` gone.  ASSERTs: `object_handler_table = object_gravity_flags + 101`, `_h = table + 121` (the reads past
  `object_gravity_flags` and `p_explode`'s `_h+20,Y` land on the genuine bytes).  0 bytes, 0 cycles.
- **`nfz`** (elk's NFZ, both builds): the sucker's three tables follow the gargoyle's (all `lowhot`), then the gap the reads never reach,
  then `p_nfz_lit`, the genuine 46 bytes at +129..+174 (gargoyle +129..+147, sucker +128..+154).  The gap (82 bytes) holds three rare
  outlined blocks moved there (`o_b14`, `o_c20a`, `o_c20b`: each entered by a JMP, left by JMPs; MIN-only, so on the oracle side the gap
  is zeros), then `SKIP` to +129; ASSERTs tie every offset.  The `bullet_particle_colour_table + 4 = handle_crew_member` ASSERT (type &17's
  read).  Main memory +128 - 75 (the moved blocks) = about +53 bytes.
- **`grav`** `ogf_hot` (a byte-for-byte copy of `object_gravity_flags`, both in main memory since section 81) gone: its two readers read
  `object_gravity_flags`.  `gravity_flags_hi` and `gravity_flags_18` (101-byte derived copies) gone: computed from the flags already in A
  (`AND #$30 : LSR x4 : TAX`, C = 0 as before; `AND #$18`).  A stray type now reads `object_gravity_flags` past its end as the original
  does: the genuine handler-table bytes.  -303 bytes of main memory, +9 bank bytes; +8 cycles an object at `static_object`, +2 at the
  `L1D2B` test.
- **`disp`** `object_handler_lo/_hi`: 256 entries each, by type (entry t = handler index (t + &14) AND &FF, as the original's ADC #&14
  wraps); `handle_current_object`'s indices 0-&13 read +&EC (types &EC-&FF are those indices).  The typed dispatch reads `lo,X`/`hi,X`
  (no +&14): the same cycles.  +270 bytes of main memory.  The 135 stray indices (types &65-&EB):
  - **38 go to the port's copy of the original's target instruction** (28 places, each a `p_sx_XXXX` label, XXXX the original's address,
    found by walking the original's instructions from the routine's label and checked by hand: the same instruction and the same code from
    there to the routine's way out, no self-modified operand in reach; in both IF branches where the port outlined the code):
    &3E1D handle_background_object_emerging+2 (types &75, &AB); &3E27 +12 (&B0); &3E33 L3E29+10 (&E5); &3E3E L3E29+21 (&EA);
    &3EA1 handle_background_door+9 (&A5, &A6); &3EA3 +11 (&A7-&AA); &3F1E handle_background_object_random_wind+6 (&CE); &3F28 L3F24+4
    (&CB-&CD: v3's second stray, index &DF); &4028 reserve_object_for_background_type_X+11 (&CA, &D4, &D5); &422A handle_green_slime (&BA);
    &4328 handle_cannonball+2 (&D9: `o_c20a` / the ELSE branch); &4425 L4425 (&B1); &443B move_bullet+7 (&65); &444C L4447+5 (&70); &44AC
    L44AC (&67); &44E1 L44DC+5 (&E2); &44E8 L44DC+12 (&7E); &450B L4504+7 (&68, &69: an offscreen gargoyle's bullet); &45E4 L45C1+35
    (&AF); &45E9 L45E8+1 (&B7); &4628 handle_bird_red+7 (&C2); &46A3 handle_mushroom_ball+11 (&7B); &46E9 create_bullet_particle_trail+16
    (&B8: v3's b2-47112; the port's `JMP add_particle` after the rewritten colour read); &4AA1 L4A92+15 (&A4); &4C1D
    handle_engine_thruster+8 (&76); &4E23 L4E0B+24 (&AC: `o_b14` / ELSE); &4F54 L4F42+18 (&EB); &4F85 L4F75+16 (&E8).
  - **97 go to `p_stray_rts`** (the RTS at L4166: the object is processed without a handler), because the original's target is not code
    the port can run as the original: 45 are in screen memory at run time (&6000 up: the original executes the picture), 34 the middle of an
    instruction (a misaligned stream, reading the original's ROM and memory at its addresses), 17 data (sprite and map data, tables, inline
    sound data), and one (&4CCB, type &66, mid `L4CA8`'s door code) code the port rewrote with self-modified operands where the original
    pulls its own pushes off the stack: entered there the original unbalances the stack.  These have no faithful equivalent anywhere.

### 92.3 Room (four banks: the user's ruling "don't use bank 5")

| | game bank | cold area (main memory) |
|---|---|---|
| section 91 (installed) | 25 free | 32 free |
| dispatch tables by type (2 x 256 for 2 x 121) | | +270 |
| the gargoyle/sucker block: + 46 genuine bytes + the 82-byte gap, less the 75 bytes of `o_b14`, `o_c20a`, `o_c20b` moved into the gap | | +53 |
| `ogf_hot`, `gravity_flags_hi`, `gravity_flags_18` gone | | -303 |
| `p_gfh4t` (funny_table_19a7 at stride 4) | | +9 |
| the computed gravity bits (`AND #$30 : LSR : LSR : TAX`, `AND #$18`, `LDX #$0C` for `INX`) | +6 | |
| **section 92** | **19 free** (`SUBSQ=1` 7) | **3 free** |

The first form (`LSR` x4 to the original's X, no table) cost +0.30% timing-neutral free cycles; the stride-4 form (X = 4 x the original's,
`CPX #$08`, `LDX #$0C`, `funny_table_19a7`'s bytes at +4/+8/+12) +0.18%.  A full 256-entry `gravity_flags_hi`/`_18` (no cycles) needs
+310 bytes of main memory that the four banks do not have (room need of a cycle-neutral form: about 300 bytes; noted for the user).

### 92.4 Against the genuine standard Model B

- **Static** (`check92.py`, the built images against B.MAIN, both builds): every reachable read past a table's end now reads the original's
  byte: `port_orig_3962_code` 221 of 221 (11 differed); `object_gravity_flags,X` to &FF 256 (147 differed); `object_palette_lookup,Y` 256
  (54); `object_sprite_lookup` +0..+356 (54); `p_explode`'s `_h+20,Y` 256 (101); gargoyle 24 (11); sucker 54 (4); bullet colour 5 (0).
  Dispatch: all 121 real indices at their handlers; 38 stray indices at `p_sx_` labels whose first opcode is the original's at its target,
  97 at `p_stray_rts`.  **CHECK92 PASS** on the Electron build and the oracle.
- **The genuine game, a stray type put in a live object** (`min/v/cmp.mjs`, `POKE=3000,object_stack_type+4,TT`, the genuine ExileB against
  the ground source built with the same fixes, `min/v/fid92.py` through `prep.py`; 200 loops on): of the 38 mapped types, **27 identical to
  the genuine game** at every loop; 7 make the genuine game itself hang (`v/gpoke.mjs`: entries that pull the handler's return address off
  the stack: types &7B, &B7, &CA, &D4, &D5, &E5, &EA), so there is nothing to match; 4 part in other state (&70, &76, &B0: `this_sprite_b`,
  the plotter drawing a stray sprite number; &C2: the bird's tables read past their ends): reads by stray types outside this section's
  scope.  The unfixed ground source **hung** for &B8, &CB and &69 (the old dispatch jumped into garbage); fixed, all three identical.
  Of the 97 `p_stray_rts` types, 74 time out (the genuine game running screen memory or data) and 7 happen to match.
- **`min/v/runall.sh`** (the ground source built as the unmodified standard Model B game with `min/v/fid92.py` applied by `prep.py`, against
  the genuine ExileB, the whole recording and the eight tour/ship runs: **all nine PASS, 115,570 loops each**, z99's soft loops
  1/1/2/4 in tour1000, tour500, ship, shiptour as section 87's (`runall-t3.out`; the logic is the same as the installed tree's).
- The cost: TN free cycles over the whole recording 3,277,072,925 (section 91, `tn-h`) -> 3,282,836,797 (`tn-g`, +0.18%, about 50 cycles a
  loop; on section 90's base the same +5,814,560: the gravity bits computed, +5 cycles an object, and page-crossing branches, by
  `place/tools/cross.py` on each build's own TN profile on section 90's base, 64.4 -> 73.7 cycles a loop: the static_object code is 6 bytes
  longer); indexed reads of bank data paying a crossing 0 in both.

### 92.5 The references

The game's state is section 91's at every loop (92.6), and section 92's own references stay valid: on section 90's base the build's
timing-neutral run equalled `place/ref` (trace and `game_time`), the `VWM=1` run `clip/tn-c12` and the oracle variant's trace, the 112
positions `g82/runs/gb-tn`.  The port's new oracle's whole trace (`traces/o-t3.bin`; its images are the installed `oracle.md5`'s) equals
`build/min/otrace.bin` in every compared byte: it differs only in &9B (`play_sound2`'s return address) and the clock bytes after
`game_time`.  So no reference has to change for this section's gates.  Regenerated references (as section 87's) are staged in `g92/`, with
`g92/refswap92.sh` to put them in place: **not run** (it writes outside `g92/`: the user's instruction of 2026-12-17; for the coordinator,
who should also decide whether `place/ref` and `g82/runs/gb-tn` move to section 91's `VWM=0` behaviour, which d6 changed).  Old -> staged:

| reference | old | staged |
|---|---|---|
| `build/min/otrace.bin` (the oracle, `traces/o-t3.bin`) | `720a568127ba3d9a46c4be410701769a` | `c11e566ccb2de35ec81b24e7278eb6e7` |
| `place/ref/tn.trace` (`tn-g`) | `d626a8bcfdd666fcdfa3216acc963d30` | `a68ad94bffc2781257e62d1c27033ca8` |
| `place/ref/gt.bin` | `91041a7d44052dd33570736aac283e0c` | `0bb7f757fc5ce8e4c353ad5abe24d565` (d6's stalls) |
| `place/ref/symbols.txt` | `43d4e2649bbba76ca13d019764d8429d` | `dcd8eccbbab3764dfc30ac242a44069c` |
| `clip/tn-c12/tn.trace` (`tn-gv`, `VWM=1`) | `122c6e53d4799efccfad7a999a0e4e62` | `df03f32385c5353b29ad76514dacd776` (compared bytes identical) |
| `clip/tree-c12/build/min/e/symbols.txt` | `bc2cdb77e1a460582b58768c88d88607` | `42c2b27f17f06ff9bc1ba0140aa39601` |
| `pm/tn-f5/gt.bin` | `fa74e4d2c5470a03346adcc645cae4b1` | `ad3f0f11dfb4e3cd9ac0e18e19716995` (d6's stalls) |
| `g82/tree-gb/build/min/e/GAME.rom` | `dfbd68e872aa17a37e36a24a1eeda3d1` | `6006f7575e504a1c46e258d628f29e5c` (the installed) |
| `g82/runs/gb-tn` (112 runs, `bfinal-g/r_0/pos`) | `37585062b494...` (concatenated) | staged |
| `min/grind/oracle.md5` (**installed**) | EXL `468ca05f...`, EXH `8b474bed...` | EXL `979b508dc2560945e2fbec54830cc36e`, EXH `2207db234d55d9c29fae2952541b5866`; EXC, EXMC as before |

The oracle variant (`eq/tree-oq`, an older source kept for the `VWM=1` comparison) with these edits applied parts from its own trace from
loop 0 (the `nfz` and `grav` parts together; each part alone, and the others, leave it identical): not investigated; `eq/` is left as it
is, and its trace still matches the new build.

### 92.6 The gate (`tree-g`: section 91's sources + `fix92.py`; logs in `g92/`)

Section 91's d6 makes the `VWM=0` timing-neutral run part from section 78's reference by construction (its waits are stalls: `bfinal`
fails on the installed build itself), so, as section 91 did, the logic is gated like for like against the installed build:
- **Timing-neutral whole recording, `VWM=0`**: `tn-g` against the installed build run afresh (`tree-h`, byte for byte the installed images,
  `tn-h`): **identical at all 115,570 loops, trace and `game_time`** (`tncmp-g-h.txt`).
- **`VWM=1`**: `tn-gv` against `clip/tn-c12` and the oracle variant's `eq/otrace-eq.bin`: **identical at every loop** (`tncmp-g.txt`).
- **The 112 underground positions** (`posab.sh gv hv`, `VWM=1`, timing-neutral, against the installed build's own runs): 0 of 112 differ,
  34,382 loops.
- On section 90's base (`tree-f`, before section 91 landed): `bfinal_nt.py` **BFINAL PASS** (whole recording against section 78's reference,
  trace and `game_time`; 112 positions against `g82/runs/gb-tn`).
- `min/grind/gate.sh 115570`, `TRACESYM` default (`ggate-g-whole.out`): oracle binaries as the new `oracle.md5`, its 300-loop trace right
  (`8933636d...`); step 4 (`VWM=1`) **identical throughout, 115,570 loops**, 0 pictures wrong; step 4b; `pfid` PASS: **GATE PASS**, bank 19
  free (`SUBSQ=1` 7).
- **Strict tool** alone over the whole recording (`strict-g.out`): **STRICT GATE PASS**, 115,570 loops identical, 2,312 pictures 0 wrong.
- `min/h/eqstick.sh`: **EQSTICK PASS** real time (6 columns, 10 lines) and timing-neutral (6, 14), pictures 0 wrong.
- **Save and restore** at 3,000, 20,000, 60,000, 100,000 to the end: **PROOF PASS** at all four.
- **Edge test** seeds 301-360 (`etsweep-g.txt`): 0 border-lit, 0 display-mismatched, G and g 0 in all 60.
- `p2b.sh g`: `fxt` A, B, C **0 wrong**; uiflow PASS on both machines; firstloop EQUAL; the title's wait 400; worldtb exit 0; `gate.sh` 3,000
  GATE PASS.
- `gate.sh g f` (`gate-g.out`): `lwtest`, `tcheck`, `ebtest`, `kftest`, `pslot_t`, `pstep_t`, `pmake_t`, `kbtest` 0 wrong, `pcal`; `pf/sim.py`
  x4; `sqcheck` 0 wrong, `memcheck`; `pftb` 0 ring errors, 0 wrong; edge seeds 305-307; oracle as `oracle.md5`; strict in the battery and
  `simx`: the `pf_x` and `BG8` assertions of earlier sections (strict alone passes, above).
- `place/tools/cross.py`: 92.4.  Not run: the bed (no drawing code touched).

### 92.7 Installed

Installed 2026-12-17 by `build/min/stage/g92/install.sh` (`INSTALL.lock`; section 91's images checked against `g91/installed.md5`; sources
against `g92/src-base3`; before-copies in `g92/install-before/`; rebuilt afresh to the same images byte for byte; the port's oracle rebuilt
to the new `oracle.md5`).  Sources: `min/exile.6502`, `min/strict/exile.6502` (`frz` only, as section 87's practice for the frozen tool),
`min/grind/min_config.py` (the analyser's dispatch targets: all 256 by type), `min/grind/oracle.md5`, `min/v/prep.py` (applies
`min/v/fid92.py` to the ground source for the genuine comparison; `NOFIX=FID92` leaves it out), `min/v/fid92.py` + `min/v/fid92disp.py` (new:
the edits, reading `exile_disassembly/B.MAIN` and `tmp/exileb.lst`), `min/v/cmp.mjs` (`POKE=loop,label[+hexoffset],hexbyte`).  Images:
`GAME.rom` `6006f7575e504a1c46e258d628f29e5c`, `LOWIMG` `4b0352614b450d5d7ebf7c48f0932eb4`, `LOADER.bin` `9f7e439348d39b0573398f4248a62ea2`,
`AUXUI.bin` `f7b2570cbdc7ad5b65a990ecde240a1c`, `exile-min.ssd` `a964c36e6faca2d5325aa8f449829e8e`; the sprite and playfield banks, AUX,
`SUPER.bin`, `SPLOW*.bin` as section 91's.  `min/grind/gate.sh` on the installed port (`g92/ggate-inst.out`): **GATE PASS** 3.27 fields a
loop.  **Room: game bank 19 bytes free (`SUBSQ=1` 7), cold area 3.**  Committed locally, not pushed (the coordinator pushes).

### 92.8 Left, with the room each needs

- **The gravity bits without cycles**: full 256-entry `gravity_flags_hi`/`_18` by type (no computation, no `p_gfh4t`): about +300 bytes of
  main memory; would give back the +0.18%.
- **The 97 stray indices with no equivalent** (screen memory, data, mid-instruction, the door's stack-unbalancing entry): nothing faithful
  exists to run; each could only be emulated per target (a stub that executes the original's misaligned bytes against the original's
  memory map), not attempted.
- **Other reads by stray types** seen in 92.4: the plotter's sprite tables for a stray sprite number (`this_sprite_b`), the bird's tables
  (`bird_damage_lookup - first_bird_type + X`) and the like: the per-handler tables read past their ends with a stray type, outside 88.4's
  list; a survey (v3's `XRD` method) would size them.
- The staged references (92.5) and the oracle variant's divergence: for the coordinator.

## 93. The sheet, its drawing and the particles in AUX; the OS's memory no longer kept; the sprite bank for hot images (study 5, 2026-12-17)

The user's instructions of 2026-12-17 (`build/min/stage/OVERNIGHT-1216.md`, study 5, and the later rulings "crush the OS preservation: the
original doesn't need it" and "you need to move particles to aux"): the cold sprites and their renderer in AUX, the sprite bank for hot
images (the man first), the sheet jobs dropped, the particles in AUX, `AUX_OS` removed.  Work in `build/min/stage/o5-aux/` (`REPORT.md`,
`NOTES.md`; delegates: `osr/` the way out, `pa/` the particles), rebased once onto section 92 (f48bd4e).  Sheet jobs alone, dropped on the
installed build of the time (`w-nsj`): +0.7% mean random, +2.3% own worst 1%; the bigger hot pool repays that many times over.  The man in
both palettes at once (no conversion block) was measured at each step (`w-b`, `w-pb`) and was worse every time: the block stays.

Base: section 92 as installed (f48bd4e; rebased once).  Candidate **tree-d** = `src-d` = `src-b92` + `o5.patch` (the sheet in AUX) +
`osr/osr.patch` (AUX_OS gone) + `pa-merge.patch` (the particles in AUX; `pa/pa.patch` less its stop-gap uiaux/loader hunks).
Durable images: `sp/SP.bin`, `sp/AXC.bin`, `sp/AXB.bin`, `sp/PAX.bin`.  Delegates' notes: `osr/`, `pa/NOTES.md`.

### 93.1 What moved where (AUX, bank 7, after)
| AUX | what | survives the Supervisor? |
|---|---|---|
| &8000-&8A66 | the map lookup (unchanged) | yes |
| &8A67-&8BFF | `ax_span`: the sheet loop and its set-up (sp/ax.6502) | no: AUXC reload |
| &8C00-&8CFF | `a_ctp`: the sixteen colour tables | no: reload |
| &8D00-&976A | the sheet: 86 images, 2,667 bytes (149 free to &97FF) | no: reload |
| &9800-&A977 | the particles (sp/pa.6502): kp_c (keys kx/ky folded in), kp_s, four lookup tables, kp_tab/x8/kp_gadd/kp_ptx, r576 copy, their variables and clip copies, `pa_forget`, `pa_clpa`, `pa_init`, the timed unit (step, new, open1/2, make, pads) &A276-&A977 | no: reload |
| &A978-&AFFF | **free (1,672)** | (reload area) |
| &B000-&B3FF | AUX_CTL (+CT_COLD), AUX_F9 (now the OS re-initialisation, to &B151), its copier | yes |
| &B400-&B8FF / &BA00-&BEDF | AUX_P / AUX_D (unchanged) | yes |
| &B900-&B9CD | `ax_iq`, `ax_ct`, the colour tables' palettes and index tables (51 free) | yes |
| &BEE0-&BF0F, &BF35-&BF66 | the thunks TH_AX (sheet span, colour table) and the particles' (same bytes in the sprite bank) | yes |
| &BF20-&BF34 | TH_MAP (unchanged) | yes |
**AUX_OS is gone.**  The disc's `AUXC` (AUX &8A00-&AFFF, 38 pages) is loaded again by `ld_run` when SV has run (`CT_COLD`).

### 93.2 The way out without the OS's memory (osr)
As the original does (its save path zeroes its sideways RAM's &8007 and lets BREAK rebuild the machine): SHIFT+f9 keeps the position in
AUX_P as before, takes the banks' numbers, wipes main memory &0000-&2FFF, sets the page-2 bytes a soft BREAK keeps as a hard one would
(&0283=5, &0284=&FF, &0286=&0A, &028C=&80, &028F=&FF), puts an 18-byte stub at zero page &00, points the BREAK intercept &0287 at it,
sets &70-&74, and `JMP (&FFFC)`: the MOS rebuilds vectors, VDU, sound, the ROM table (our banks have no "\0(C)": none taken for a ROM);
the paged ROMs claim their workspace; at the intercept's second call the stub pages AUX: wait for no key down, OSBYTE &8F (service 3,
no boot) selects the filing system, MODE 6, `*RUN SUPER`.  LOADER no longer takes a snapshot (730 bytes, 38 free).  SHIFT+f9 to the Supervisor: 126 fields (117 before).  Also fixes a defect of the installed build: a second SHIFT+f9 in a
session read past AUX_OS (its pointer was only ever stepped) and hung.

### 93.3 The sprite bank (after)
Sheet images, colour tables, sheet loop, sheet jobs (qs_q, ks_go, cq_1; kj_go's dispatch: KJ_P +11) and the particles (timed code
2,304 -> 573 bytes) out.  **Hot rectangles 2,773 -> 8,122 bytes (25 -> 92 images, 16 -> 63 pairs; HOTBYTES 2,852 -> 8,584), 89.4% of
the p20 playthrough's weighted use (65% before)**, the man's block (g91) kept: the man in both palettes at once (8,395 bytes) measured
worse on every figure (pa: +0.5% mean, +0.8% own worst 1%), so the conversion block stays.  69 bytes free below the timed code.
Main memory: &0118-&012E (the span's and the particles' staged state, the stack page's foot), AX_BANK &2F00; low2 +1 byte.

### 93.4 Measured (real time, the 108 windows, like for like against the installed section 92 run afresh: `o4an-b92-c-d.txt`)
| fields a loop | installed (b92) | sheet in AUX (c) | **final (d)** |
|---|---|---|---|
| mean, random windows | 3.455 | 3.415 (-1.18%) | **3.426 (-0.86%)** |
| mean, worst windows | 5.474 | 5.384 (-1.64%) | **5.387 (-1.58%)** |
| own worst 1% | 12.571 | 11.950 (-4.94%) | **11.957 (-4.89%)** |
| own worst 0.1% | 16.188 | 14.625 (-9.65%) | **14.562 (-10.04%)** |
| most fields in a loop | 20 | 16 | **16** |
| ops half drawn: all / the man's | 3.77% / 0.22% | 1.51% / 0.31% | **1.38% / 0.26%** |
| positions never shown | 0 | 0 | 0 |
| lateness, fields: mean, max (all); the man's mean, max | 1.34, 17; 1.38, 17 | 1.24, 14; 1.38, 14 | **1.22, 14; 1.38, 14** |
The man's torn ops are all d6's forced draws (waiting 9 -> 16, huge 17 -> 15); his ordinary ops are never torn.  The particles' move
costs +0.3% mean against (c) (staging through main memory in sp_field; pa suggests registers and change-only staging to win it back);
the hot pool it frees gains at the worst loops.  Timing-neutral VWM=1 free_cycles 3,199,657,853 (installed 3,222,450,525: -0.7%;
TN counts d6's waits as stalls); VWM=0 TN plays another game by construction (the window follows drawing speed): its game_time
excess equals its extra stalls exactly (-3,991).

### 93.5 Gates (tree-d; logs in o5-aux/)
- Save and restore proofs at 3,000, 20,000, 60,000, 100,000 to the end: **PROOF PASS** at all four (restore = save-and-continue, trace and game_time).
- **Logic**: timing-neutral `VWM=1` whole recording (`tn-dv`) identical at all 115,570 loops to `clip/tn-c12` and to the oracle variant
  `eq/otrace-eq.bin` (`tncmp2.sh d`); the 112 underground positions (`posab dv hv`, against section 92's `g92/tree-hv`): 0 of 112 differ,
  34,382 loops.  `VWM=0` (`tn-d`) plays another game from loop 1,236 (the window follows drawing speed, as section 91 noted); its
  game_time excess equals its extra stalls exactly.
- `min/grind/gate.sh 115570` (KB=1; `ggate-d-whole.out`): oracle binaries unchanged, trace right, kbtest 80/0, step 4 identical throughout,
  2,016 pictures 0 wrong; step 4b 2,025 pictures 0 wrong: **GATE PASS**.  3,000-loop gate (p2b) PASS, 3.28 fields a loop.
- Edge test seeds 301-360 (`etsweep-d.txt`, the edge harness taught where the particles are, `KPSLOT`): 0 border-lit, 0 display-mismatched,
  G and g 0 in all 60.  eqstick rt/tn PASS.  fxt A/B/C 0 wrong (3,686 / 784 / 1,591 pictures).  worldtb exit 0; the title's wait 400.
- **uiflow** (tools/uiflow.py SECOND=1: a second SHIFT+f9, the overlay, F0 again, AUX's sheet as the disc's after the reload, the saved file
  checked): **PASS, 28 checks, on all four machines**: default (ElkSD layout), `ELKFS=4 ELKRAM=0123`, `ELKFS=3 ELKRAM=4567`, and the ElkSD128
  latch model (`rhw/elkx-sd ELKSD128=1`); the installed sv uiflow PASS on three.  Real saves: F5 saves `SAVED` through the 1770 DFS 2.20 in
  every model and F4 loads it back.  **MMFS itself cannot be exercised** (elkx has no SD card; the latch model runs the DFS), nor ACP DFS
  (no ROM here).  firstloop: EQUAL with &2F00 (`AX_BANK`) excepted (`osr/t/firstloop-ax.py`; the stock test flags that byte).
- Sprite-bank tools (`gate-d.out`): lwtest, tcheck + patcheck, ebtest 20,000, kftest, pslot_t 1,040/0, pstep_t, pmake_t, kbtest, pcal,
  jcal (SHEET=0, units 506: 0 off), sqcheck, memcheck, pftb x8 0 wrong, edge 305-307; oracle images as `oracle.md5`.  (strict stops at its
  build as on sections 89-92; simx needs a BG8=0 tree: the playfield bank is untouched.)
- **The bed** (`bed/runs/o5bedx-*`, the bed's harness taught the particles' bank: `KPSLOT`, `pa_lo`): late frames 0 everywhere; wrong frames
  within 2% of section 91's g91bed (main 18,154 / 18,147 per 100,000; part 16,307 / 16,307).
- Bytes: game bank as section 92 (GAME.rom byte for byte, so page crossings as section 92); playfield bank untouched; sprite bank 69 free;
  AUX 1,672 + 149 + 51 free; LOADER 38 free; low2 +1 (3 free); cold area unchanged.

### 93.6 Notes
- Found on the way: the installed build hung at a second SHIFT+f9 in a session (`AUX_F9`'s restore pointer was only ever stepped); gone
  with `AUX_OS`.  Dropping the sheet dispatch took 11 cycles from `kj_go`, not the 9 counted: `KJ_P` 33 (jcal, pslot exact).
- The edge test's and the bed's harnesses read the particles' kept pixels from the sprite bank: taught `KPSLOT` (min/edgetest, world/bed;
  `build/min/edgetest/elkx-et` rebuilt at the install; the stage's `win/emu/elkx-bed` is not in the repository: rebuild it from
  `world/bed/mkelkx-bed.sh` before the next bed run on this build).
- Not done: a real MMFS card (no SD emulation); winning back the particles' +0.3% (pa: pass the clip and step in registers, stage only on change).
