# Deferred sprites: plotting moved out of the foreground into the long slot and the tail (a study, 2026-11-24)

A study only. Nothing installed was changed and nothing was committed; elkgame was not touched. The build measured is
the installed one (`build/min/e`, `sp/SP.bin` md5 0dab9a83..., `pf/PF.bin` 3ce58d21...), copied to
`build/min/stage/defer/e` and `build/min/stage/defer/sp`. Everything ran on the emulated Electron (elkx). Each figure is
marked **[M]** (measured) or **[E]** (estimate). Cycles are 2 MHz cycles. A "loop" runs from `process_keys` to
`process_keys`. "First 8,000" means loops 0..7,999 of `build/min/loopkeys.bin`; "whole" means all 115,570 loops (in
real time, so a different game from loop 4,456 on, as in every section since 12).

The question (the user's): can sprite plotting be deferred from the foreground into fixed-length work in the long slot
below the window, with whatever the slot cannot take dequeued and drawn in the interrupt's **tail**? The aim is very
cheap foreground work, accepting harder reasoning about fixed time.

## 0. The answer

**Update (2026-11-24, section 9): measured, the answer is no.** Section 8's stage 1 found the logic outputs cost about 480
cycles a call exactly (not 120-270), and the planning about 2,000 a call in variable time (not 450 + 900 an image in fixed
time); the re-estimated saving is 0.02-0.11 fields a loop, under the 0.2 bar, and stage 2 was stopped (nothing installed;
docs/minimal-port-plan.md section 25). The rest of this section is the study as it was written.


**Go, as the "wanted/drawn" variant below, but only after the two measurements in section 8.** Those two numbers
decide whether the gain is a third of a field a loop or two thirds.

- **Foreground today [M, first 8,000]: 9,292 cycles a loop** go on sprites: 24% of the 38,143-cycle loop. That is the
  game bank's `plot_object` (1,320), plus 7,972 in the sprite bank behind the thunk: views 757, Exile's set-up
  2,202, image set-up 1,367, line loops 3,558, thunk 88.
- **Foreground in the proposal [E]: about 1,900 cycles a loop**, plus whatever the tail drains. Per object whose
  picture changes, the game works out only what its logic reads (on-screen flag and clipped width), then writes one
  8-byte record and a sequence byte to main memory. That costs about 125 cycles a record [E, from measured
  instruction costs: a store to main memory is 7.84 cycles] and about 3 records a loop. There is no thunk and no
  drawing.
- **Long-slot burn today [M]: 16,907 cycles a loop** (first 8,000): 6,619 in each field where the playfield does not
  step (2.33 such fields a loop), and a mean of 1,350-1,800 after a step. That is 1.8 times today's foreground sprite cost a loop, and 2.9 times the same drawing costed in fixed time [E].
  But a typical object operation (erase plus draw: about 5,900 cycles in fixed time, median [E]) is nearly a whole idle
  long slot, and work made just before a step field cannot go there.
- **Simulated against the recorded per-field workload (first 8,000) [E on the cost model, M on the workload]:** the
  long slot absorbs **65-72%** of the drawing. The tail drains **1,000-1,700 cycles a loop**. The game never waits.
  Latency is **1.5-1.75 fields** on average (today 1), with p99 2-3 fields. 0.1-1% of operations are shown half done
  for one window, against 2 fields in 16 for the player today.
- **Net [E]: about 5,500-6,200 foreground cycles a loop saved on the first 8,000 loops**, which is **0.46-0.52 fields a loop
  (3.20 to about 2.70)**. Over the whole recording (a lighter game: 0.93 images a loop against 1.62; sprites 6,141 of
  35,291 foreground cycles a loop [M]) the slot absorbs 76-82% and the saving is 3,500-3,800 (0.29-0.32 fields a loop,
  2.92 to about 2.62). In the worst case of the cost model, about 4,200 (to 2.85). If the slot absorbed everything, 7,370 (to
  2.58). If it absorbed nothing (everything in the tail), about 2,400 (to 3.0), because the logic-only work in the
  game is cheaper than running Exile's whole set-up there.
- **Hazards removed by construction:** H1, H3 and H4d, the read-modify-write race (so the rewind `lw_iq` can go) and
  the half-drawn plots seen today. **H2, H2m, H4b and H4m stay** unless the sprite bank keeps a step history.
  Deferral makes that history cheap and exact, because every screen writer then runs in the interrupt, in order.
  **New:** the tail drain must be budgeted so the interrupt never runs past display end (N1). Sprites show about
  0.5-0.75 fields later. A few operations are shown torn.
- **Why it would not repeat the failed queue:** the foreground's unit is one record per changed object per loop. The
  record says *where the object is*, not *what bytes to change*. The failed designs built per-byte or per-image work
  descriptors in the foreground, at about 5,000 cycles an image. Here all the fragmentation (column sub-units,
  budgets) is in interrupt time that is burnt today.

## 1. Baseline, measured

Tools: `min/grind/prof-cmp.mjs` (contexts and per-PC profile, `build/min/stage/defer/p8k`, `pall`), and a per-field
slot recorder (`build/min/stage/defer/rec`). The recorder is a copy of the elkx and `patch.py` that another agent
made in `build/min/stage/slots`, with this study's own categories in `rec/cats.mjs`. It records every field's
segments (the long slot, the three small slots, the tail from `JSR pf_tail` to the RTI, the rest of the interrupt, the
foreground) with time by code category and counts at marked PCs. A record runs from one long slot's entry to the
next. The first 8,000 loops give 26,184 records (25,602 fields by the harness's count; the difference, 2%, was not
traced). The recorder run's game is the profile's: 25,602 fields both.

### 1.1 Foreground cycles a loop on sprites [M]

| | first 8,000 | whole |
|---|---|---|
| game bank `plot_object`: the off-screen test and dry plot (3.28 calls a loop) | 659 | 797 |
| ... the skip of unchanged objects (4.89 tests, 1.91 hits) | 452 | 384 |
| ... the thunk's call and the on-screen flag (2.98) | 208 | 171 |
| sprite bank: `sp_po` (views `gfx_view`, `gfx_keep`) | 757 (254 a call) | 529 |
| ... Exile's `plot_sprite` set-up (four calculations, the changed test, the teleport shrink) | 2,202 (739 a call) | 1,652 |
| ... an image's set-up (`do_the_plotting`..`q_all`, spans and cells, `ct_get`, class) | 1,367 (846 an image) | 782 |
| ... the line loops: bytes, columns, cell rows | 3,558 (2,202 an image) | 1,754 |
| ... the thunk's bank-side code | 88 | 72 |
| **total** | **9,292** (24.4% of 38,143) | **6,141** (17.4% of 35,291) |
| images a loop (each unplot or plot one image) | 1.62 | 0.93 |
| bytes of rectangle worked a loop: hot / sheet; bytes stored | 106.4 / 5.3; 60.3 | 53.0 / 1.9; 29.4 |
| an image: hot bytes, sheet bytes, byte columns, cell-row entries | 65.8, 3.3, 3.05, 2.61 | |
| fields a loop | 3.200 | 2.923 |

Split of the 9,292: deciding and clipping (game side, views, Exile's set-up, thunk) is 4,367 (47%); per-image set-up
1,367 (15%); line loops 3,558 (38%). The calls that draw nothing are cheap at the game end but pay full price behind
the thunk: 2.98 thunk calls a loop give 1.62 images. Unplot and plot run the same code. The recorder cannot tell them
apart, so they are not split here; an object's two images are the same size unless its sprite changed.

### 1.2 The long slot and the tail, by field type [M, first 8,000]

| field type | fields a loop | sprite-bank burn in the long slot, a field: mean (least-most) | a loop |
|---|---|---|---|
| no step (playfield idle) | 2.33 | 6,619 (always) | 15,434 |
| column step | 0.45 | 1,805 (0-2,837) | 818 |
| vertical step | 0.49 | 1,347 (149-1,493) | 655 |
| **all** | 3.27 | | **16,907** |

- Small slots: idle particle pads 3,960 cycles a loop (slot 6 1,447, slot 7 614, slot 8 1,901). Units are 528 cycles.
- Whole recording [M]: 80% of fields idle, burn 16,504 a loop (idle 15,730, after steps 774); the tail mean 723, max
  4,383 without a vertical step and 10,661 with one (8,632 of 343,633 fields).
- The tail (pf_tail + sp_field + lw_tail), first 8,000: mean 951 cycles a field, p50 141, p90 2,181, p99 7,735, max 9,943. Without
  a vertical step in the tail it is mean 694, p99 2,949, max 4,267. With one (996 fields of 26,184) it is mean 7,463,
  max 9,943. From the window's exit to display end there are 12,544 cycles.
- Runs of consecutive step fields: 1,842 runs, mean 4.1 fields, the longest 217. In step fields the long slot's
  leftover plus a conservative tail budget (section 4) gives a mean of 8,099 a field (least 1,750). In fields where
  the tail also steps vertically it is 3,168. A loop's sprite work averages about 1,500 a field, so the queue does
  not run away even in long diagonal scrolls; that work just goes to the tail.

### 1.3 How much of today's work could fit in the burn [M workload, E costs]

- Average: 16,907 cycles of burn a loop against about 5,900 a loop of the same work done in fixed time (section 3's
  cost model). **It fits 2.9 times over, on average.**
- 64% of the work is made in a field whose next long slot is idle (71% of fields are idle). The rest meets a step
  field next.
- The granularity is the problem. An object's operation (its old image off, its new one on) costs a median of 5,920
  in fixed time [E], p90 8,510, max 13,260. 42% of operations (60% of the work) are bigger than one idle long slot
  (6,470 after overheads). The player alone (3 bytes x 22 rows, 132 bytes off and on) is about 7,400 [E].
  An operation begun in the long slot and not finished there is displayed half done.

## 2. Foreground designs

The game must keep producing at once what its logic reads of a plot: the object's on-screen flag
(`object_stack_flags` bit 0, from the skip flags' bits 0 and 2 after the plot) and `this_sprite_width` (the clipped
width, which `bob_up_and_down` reads back later, from whichever object was plotted last). The off-screen dry plot
already produces them for off-screen objects. Everything else of a plot is the screen's business.

**F1, the wanted record (recommended).** Per `plot_object` call:
1. The off-screen test and the skip of unchanged objects, as today (1,111 cycles a loop [M]).
2. Otherwise, the logic outputs. Most objects are wholly inside or far outside, which a `p_rj`-style box test
   settles in about 60 cycles; for the few cut by an edge, the new image's two clip sums (Exile's own, about 300).
   Mean about 120 a call [E].
3. The record into a main-memory table, one row per object slot: x, x low, y, y low, sprite, palette, flips,
   flags/teleport timer (8 bytes), with a sequence byte INCremented before and after (the slot ignores a row whose
   sequence is odd). About 8 x (4.34 + 7.84) + 2 x 12 = **about 125 cycles a record [E; 7.84 is the measured cost of
   `STA P_RJ,X` to main memory, 4.34 the grind's measured LDA zp]**. Written only when the object is to be shown and
   has changed (about 3 a loop), and once when it leaves the screen.

Count, first 8,000: 659 + 452 + 2.98 x (120 + 125 + 25 for the flag) = **about 1,920 cycles a loop [E]**, against
9,292 now. (Dropping the per-slot compare arrays of the skip, possible once the view is the logic's, section 5,
would save about 150 more and 112 bytes.)

**F0, a dirty flag only.** The object stack already holds the new state when `plot_object` is called (process_object
stores it just before), so the game could write one byte and let the interrupt copy the row out of the game bank. That
needs a copy routine in `low` that pages the game bank (main-memory code, about 50 bytes), and it ties the sprite bank
to the object stack's layout. It costs about 20 cycles a call [E] instead of 125 (about 300 a loop less), at the price
of a new main-memory exception. Worth keeping for later; not first.

**The view the logic outputs are worked against.** Today they are worked against the view the window had at that
moment (`SP_V*`), which is why the game's state depends on where in a loop the window steps (section 12). With
deferral they can be the original's: the game's own screen position. That gives three things. The game's logic no
longer depends on display timing, so real-time builds would stop diverging. The on-screen semantics become the
original's (the user's point about panning to keep enemies from triggering). And the oracle could come closer. The
cost is one change to the game's behaviour. The strip quirk (the original's clipped width is the strip's width after
an uncovered-strip plot) would only be reproduced if Exile's full calculations were run in the game, at about 2,000
cycles a loop more; not recommended.

**What is not needed in the foreground any more:** the thunk (2.98 crossings a loop), `gfx_view`/`gfx_keep`, Exile's
calculations of the old image, the changed test, the strip logic, every image set-up and every line loop.

## 3. Fixed time in the long slot

**The constraint.** The long slot's length must stay exact. The lock read lands within about +-14 us of the middle of
line 0's fetches, so a few cycles of error are the most it can take. There is no readable timer or raster on the
Electron, and the slot cannot be handed back early (only the rejected RTC frame would allow that). So every cycle of
sprite work in it must be known before it is done.

**Proposed: exact budget accounting, with sub-units and a variable remainder burn.** Not fixed-size units with pads.
- The slot gets its budget B from pf_givu (6,656 less overheads when the playfield is idle; 250 + 12X after a step).
- The scheduler starts a sub-unit only if that sub-unit's exact cost fits what is left. Sub-units: an operation's
  set-up (per path: hot/sheet, flip, clip case; a few dozen paths, each measured as the particles' ways are by pcal);
  a column of r bytes (a + b x r exactly); a cell-row entry; the operation's end.
- What is left is burnt by an exact variable delay: a 5- or 8-cycle loop plus a jump into a short NOP/BIT run for the
  remainder, about 40 bytes.
- **The byte loop must be data-independent.** Today a hot byte costs 7 when it is zero (BEQ taken) and about 29 when
  drawn (section 13). Fixed, every byte pays the drawn path, with balanced branches for the zero test and the
  background (BMI) test, and a dummy screen access on the short path so that the 1 MHz stretching matches. Every loop
  iteration is an even number of cycles, so that each screen access meets the same 1 MHz phase. That is about 30
  cycles a byte [E], against today's measured mean of 25.8 (2,740 cycles for 106.4 bytes). The particles' timed code
  proved this style exact (pcal, pslot_t, tcheck); the same tools would cover it.
- **The tail does not need any of this.** There the fast variable-time loops of today (`sp/loops.6502`) are used, with
  only a worst-case cost per column for the budget.
- Worst case. The long slot never overruns, by construction: a sub-unit's exact cost is checked before it starts. The
  risk is only in calibration, as for the particles. The largest sub-unit (a 32-row sheet column, about 1,500 [E]) is
  far under an idle slot, but larger than what a step field leaves (0-2,837), so step fields take only small pieces or
  nothing.

**Cost model used for the slot [E]:** 450 an operation (diff, record read, clip against the history), 900 an image's
set-up, 30 a hot byte, 45 a sheet byte, 40 a column, 180 a cell-row entry, 150 a slot of scheduling. **For the
tail:** 350, 780, 25.8 (today's measured mean), 37, 36, 100. On the first 8,000 loops that makes 5,901 slot cycles or
4,831 tail cycles of work a loop. Per image this is close to today's measured line-loop and set-up costs; the
decision part replaces Exile's 993 a call (`sp_po` + calculations). A factor `ks` = 1.3 on slot costs stands for the
model being optimistic.

**The small slots.** Five 528-cycle particle units a field; 67% find nothing due (section 10). A unit cannot hold a
whole operation, and an operation split across the window shows half done, so the small slots are useful only to
**finish an operation the tail began** (no window comes between the tail and the next small slots). Used that way, they
cut the torn operations from 6.4% to under 1% in the simulation. Using them takes units from the particles only when
particles are idle.

## 4. The tail, the slot, and the simulation

**Order in a field:** long slot, small slots, **window**, tail, foreground. Work the game makes in field i's foreground
can first be served by field i+1's long slot. If drawn there, it is visible at window i+1, as today's foreground
plot is. If drawn in field i+1's tail, it is visible at window i+2: one field later.

**Rules that keep pictures whole:**
1. An operation begun in a long slot must end there or in the small slots (before the window). The long slot begins
   only operations that fit whole.
2. An operation begun in the tail may run on into the next long slot and small slots: no window lies between them.
3. The tail knows the next field's move (pf_tail chose it, and sp_field gets it), so it knows whether the next long
   slot is idle (6,470 to spare) or a step slot (little). **"Planned drain":** the tail does only enough that what is
   left fits the next long slot, stopping between sub-units; the next long slot finishes the operation it was on.
4. **Tail budget.** The drain runs after pf_tail and sp_field, with interrupts off. It may use 12,544 less a margin
   less a bound on what the tail has already spent. Without a timer that bound comes from the path taken: pf_tail
   reports whether it made a vertical step and how many squares, and sp_field how much it forgot. The simulation's
   "class" bound is the measured maximum of each kind (4,267 without a vertical step, 9,943 with one) plus a margin
   of 1,000. That leaves the drain 7,277 or 1,601 a field. It changed the results by under a point. (The whole recording's
   maxima are higher, 4,383 and 10,661, which would leave 883 in vertical-step fields: a real bound must come from the
   paths' worst cases, not from a run.)
   **The other way, rejected: a re-entrant drain** (interrupts enabled in the tail, so display end can interrupt the
   drain and the drain resumes after it). That would need no bound. But the long slot that interrupts it must not
   touch the operation in progress (a lock: that slot burns). The drain's read-modify-writes are exposed again (the
   rewind must stay). A step can happen in the middle of an operation (H1/H3 come back unless the clip is re-read
   after every sub-unit). The nested interrupt runs its own tail, which must not drain. The stub's stack and
   `cur_bank` handling would be nested. Every property that makes deferral worth having would be lost for the
   drained work.
5. **The game never waits.** The wanted table has one row per object slot. A newer state overwrites an undrawn one
   (stale work is dropped for free), so the backlog is at most 16 objects. A jump or a redraw clears the drawn
   table (the playfield rebuilds the picture) and leaves the wanted table, so every shown object is drawn again as the
   display resumes.

**The simulation** (`rec/sim2.py`, against the recorder's per field: the work each field's foreground made, by its
measured counts of images, bytes, columns and cell rows, run through the cost model above; each field's real
long-slot burn, tail length and next move):

| first 8,000 loops | slot absorbs | tail drain, cycles a loop | latency, fields: mean / p90 / p99 | shown torn |
|---|---|---|---|---|
| greedy (slot first, tail drains all at once) | 23.8% | 3,682 | 1.64 / 2 / 2 | 0.4% |
| planned drain | 65.5% | 1,665 | 1.75 / 2 / 3 | 6.4% |
| planned drain, small slots finish what the tail began | 65.6% | 1,663 | 1.70 / 2 / 2 | 0.95% |
| ... one pass over the union (cost 0.6 of two passes) | **71.7%** | **1,025** | 1.47 / 2 / 2 | 0.14% |
| ... slot costs x1.3 (two passes) | 54.7% | 2,186 | 1.87 / 2 / 3 | 8.9% |
| ... slot costs x1.3, one pass, small slots | 67.0% | 1,198 | 1.60 / 2 / 2 | 0.39% |
| class budget (above), one pass, small slots | 72.5% | 998 | 1.48 / 2 / 3 | 1.1% |
| tail waits a field longer (age 2), one pass, small slots | 75.5% | 890 | 1.87 / 3 / 3 | 0.42% |

Whole recording (343,633 records; 0.93 images a loop, a lighter game than the first 8,000; 80% of fields idle; burn
16,504 a loop [M]):

| whole recording | slot absorbs | tail drain | latency mean / p90 / p99 | torn |
|---|---|---|---|---|
| greedy | 32.9% | 1,692 | 1.53 / 2 / 2 | 0.26% |
| planned drain | 75.6% | 616 | 1.66 / 2 / 4 | 8.6% |
| ... small slots finish | 75.6% | 614 | 1.59 / 2 / 2 | 1.45% |
| ... one pass (0.6), small slots | **81.8%** | **338** | 1.37 / 2 / 2 | 1.2% |
| ... slot costs x1.3 | 64.5% | 894 | 1.80 / 2 / 4 | 11.1% |
| ... slot costs x1.3, one pass, small slots | 76.9% | 428 | 1.51 / 2 / 2 | 1.3% |
| class budget, one pass, small slots | 82.3% | 328 | 1.38 / 2 / 2 | 1.8% |
| age 2, one pass, small slots | 84.9% | 281 | 1.64 / 3 / 3 | 1.4% |

- The planned drain matters most. If the tail drains everything at once, the slot gets only a quarter of the work,
  because most operations made in a field are bigger than the next slot's room. Holding work for later long slots
  buys little (age 2: +4 points for +0.4 fields of latency).
- "One pass over the union" is worklist item 5. An object that moved within the same image is drawn as
  `LDA old,Y : EOR new,Y : EOR scr,Y : (background test) : STA scr,Y`, with both image operands indexed by the screen
  row (bases patched), over the union of the two rectangles. A background byte is left alone by both passes today
  (an image byte never has a top bit), so one pass gives the same result. It reads and writes each screen byte once
  and has one set-up, not two. 0.6 is an estimate for small moves of the same image; a change of sprite or a large
  move falls back to two passes.
- Some operations wait long (max 59 fields in two configurations). That is the simulation's first-in-first-out order
  holding a large operation at the head. The real scheduler would not order across objects. It would serve the others
  and finish a very large operation in a tail with room, or as a last resort split it once across a window.
- The simulation keeps today's field pattern. With fewer fields a loop there are fewer long slots a loop (about 15%
  fewer at 2.7 fields), so absorption would be somewhat lower than shown [E].

## 5. Latency and picture consistency

- **Latency.** Today a plot made in field i's foreground is seen at window i+1. Deferred, it is seen at window i+1
  when the next long slot takes it, and i+2 or later when the tail does. The simulation gives a mean of 1.5-1.75 and
  p99 2-3: **about 0.5-0.75 fields later than today on average**. A static object shows no lag. A moving object
  lags its logic place by that much more. The player during a scroll is the case to look at (section 8).
- **Torn images.** A long-slot operation is never split across a window (rule 1). A tail-begun operation that does not
  finish before the next window (0.1-1% of operations, given rules 2-4 and the small slots) is seen once in two halves:
  part of the old image off and the new one partly on. Today the plot runs in the foreground beside the display, and
  the player was seen half drawn in 2 of 16 consecutive fields (section 13).
- **Erase and draw together.** An operation is "the drawn image off (what survives of it), the wanted image on", done
  in one sitting under rules 1-2. That is the "whole object in one unit" option. One pass over the union is the same
  thing, cheaper. Double-buffered descriptors are not needed: the wanted row's sequence byte makes each read whole, and
  the drawn table is the sprite bank's own.
- **What the game reads of plotting.** Only the logic outputs (section 2), produced at once in the foreground. The
  off-screen dry plot stays as it is (section 17's directive: no dry plot of on-screen objects; here the on-screen
  objects get no plot in the foreground at all, only the logic outputs and the record). `lines_in_sprite` and the
  pixel-colour slots are not written by the MIN build already.
- **The unchanged-object skip** stays in the game, for the logic outputs only: an unchanged object in an unchanged
  view writes no record. The drawing side needs no skip, because an object whose row has not changed simply has no
  operation. **Uncovered parts are new work for the slot:** when the window steps, an object cut by the clip may
  show more. Today that is the strip drawn at the object's next plot. Deferred, the step marks such objects for an
  operation, served like any other (about the same amount of work as today's strips, but it comes in scroll fields,
  where the slot is small, so mostly in the tail).
- **Particles.** Unaffected in their slots. Sprites and particles no longer interleave inside a byte's
  read-modify-write, since both run with interrupts off. The draw order of a sprite and a particle on one byte still
  decides the background test, as today. `p_hold` is already dead.
- **Falling behind.** Bounded by the table (16 rows). A row overwritten before it is drawn costs nothing. The game never
  waits. If an extreme case keeps the tail budget near zero for many fields (long diagonal scrolls with squares), the
  backlog's latency grows. The simulation's worst stretch (217 step fields) did not run away.

## 6. Hazards (docs/edge-thrash-report.md)

| hole | today | deferred |
|---|---|---|
| **H1** a step shown during a plot that read the full view | open | **gone by construction**: an operation's every sub-unit runs with interrupts off, against the clip "window now ∩ the next window" (the next move is known in the long slot and in the tail); the strip's stores in the following window cannot reach a column the clip excluded |
| **H3** two or more steps during one plot | open | **gone**: one step at most between any two sub-units (one long slot), and a tail-begun operation that continues in the long slot is re-clipped there: the scheduler re-reads the clip at each sub-unit |
| **H4d** a row re-rendered by a vertical step during a plot | open | **gone**, as H1 for rows (the tail's vertical step is done before the drain; the slot's is done before the sprite part) |
| **H2, H2m** a column left and came back between two plots of an object | open | **open unless a step history is kept** (the drawn rectangle is stale knowledge). Deferral makes the fix cheap and exact: every screen writer is now in the interrupt in one known order, so sp_field appends each step to a small ring and an erase cuts the drawn rectangle to the columns held continuously since it was drawn (a scan of the steps since: a few a loop); re-entered columns of an unchanged object are marked for redraw |
| **H4b, H4m** the same for rows | open | as H2: the history per row class, at the erase |
| **P5 / the read-modify-write race; the rewind** | handled by `lw_iq` (83 bytes of low, about 10 cycles every interrupt, 40-60 when the foreground is in the sprite bank) | **gone**: the foreground never reads or writes the screen. `lw_iq` and its asserts can go |
| **N1** the interrupt past display end | 0 late fields in t-h5 since section 22 | **a new risk**: the drain adds to the tail. Handled by the budget (rule 4): the drain checks its bound before every sub-unit, the bound is a measured worst case per tail path plus a margin. To be proved with the edge test's t-h5 and a longer drain-stress run |
| half-drawn objects seen (IDEAL's "plot under way", 25 million byte-fields in the hour) | by design | **mostly gone**: only the torn tail-begun operations (rule 2 fails 0.1-1%) |
| **new**: torn operations, latency | | as section 5 |
| **new**: the slot's exactness | | calibration of the sub-units (as pcal for the particles); a wrong constant shifts the lock read. The lock's margin is +-14 us, so it would show as a raster fault, not a picture fault |

## 7. Cost, bytes, risks, and the earlier queue

**Foreground, first 8,000 loops (cycles a loop)**

| | today [M] | deferred [E] |
|---|---|---|
| plot_object: off-screen test, skip | 1,111 | 1,111 |
| logic outputs, record, flag | 208 (call, flag) | 805 (2.98 x 270) |
| sprite bank behind the thunk | 7,972 | 0 |
| tail: drain (simulation), scheduler and history | 0 | 1,000-1,700 (+ about 180) |
| **total** | **9,292** | **3,100-3,800** (worst model case about 5,100) |
| **saved** | | **5,500-6,200 (0.46-0.52 fields a loop; 3.20 -> about 2.7)** |

- Tail time is foreground time: the drain costs exactly what it draws. The gain comes from two places only. **(a)
  The burn absorbed:** 3,200-3,900 cycles a loop of the 16,907 put to use. **(b) Each object's deciding done more
  cheaply:** about 270 in the game plus 350-450 in the interrupt, against Exile's general set-up of about 1,000 a call
  plus the game's side. Even with (a) at zero (everything drained in the tail), (b) would save about 2,400 [E].
- Fields a loop use today's 11,920 foreground cycles a field (38,143 / 3.200). The upper bound with everything in the
  slot is 7,370 saved (to 2.58).
- Whole recording (2.923 fields a loop, 12,074 foreground cycles a field, sprites 6,141 a loop [M]): deferred about
  1,840 + 340-610 drain + 150 = 2,330-2,600 [E], **saved 3,500-3,800 (0.29-0.32 fields a loop: 2.92 -> about 2.62)**;
  worst model case about 2,500 (0.2); upper bound 4,300 (0.36); all in the tail about 1,600 (0.13).  The saving is
  smaller there because that game draws less (0.93 images a loop against 1.62), not because the slot copes worse (it
  absorbs more: 76-82%).

**Bytes [E]**

| | change |
|---|---|
| sprite bank | out: `sp_po` and views (about 590), Exile's calculations and changed test (about 460), most of the image set-up (about 560 replaced). In: scheduler and budget (200), set-up from a wanted row: world to ring, clip, image lookup reusing `q_locate`/`ct_get` (500), history ring and erase clip (250 + 64 data), drawn table (16 x 12 = 192, the bank's own RAM), fixed-time loop variants (300), exact remainder burn (40). **Net about +300 to +500**, taken from the hot set (3,394 bytes, 90.0% coverage; to about 86-87%). Hot coverage now costs slot time, not foreground time, except for drained work, so the trade is cheap |
| game bank (19 free) | in: logic outputs (about 120), record write (about 40); out: the TH_SPDRAW call path, and with the logic view the skip's seven per-slot compare arrays (112) and their code (about 70). **Net about 0** |
| main memory (`cold_end` &2B80, KB_PREV &2F20: 928 bytes free) | wanted table 16 x 9 = 144 bytes (a parameter area, like the particle requests); `P_RJ` (16) is freed |
| `low` | `lw_iq` (83) can go. F0 would need about 50 back |
| playfield bank | pf_tail and sp_field report their path for the drain's bound: a few bytes |

**Risks.** (1) The cost model. The slot side's decision and set-up costs (450 and 900) are not measured: they are the
first thing to prototype. (2) Exact calibration of a data-independent byte loop with 1 MHz screen accesses; the
particles show it can be done. (3) The tail drain's bound: a wrong bound brings N1 back. (4) Latency for the player
during scrolls is not looked at yet. (5) Changing the logic outputs to the logic view changes the game (deterministically,
towards the original). (6) A rewrite of the sprite bank's foreground half, with the sprite bank full.

**Against the queued designs that failed** (sections 8-9; `sp/sp-queue.6502`, `sp/sp-records-layer.6502`; the
memory notes):

| | queue / records layer (2026-11-21/22) | this design |
|---|---|---|
| foreground's unit | an image's record or a list of byte operations, built from Exile's set-up | one object's place (8 bytes), from the object's own state, only when changed |
| foreground cost | about 5,000 an image (set-up and record building), 15,000 for a player list | about 270 an object, no per-image or per-byte work |
| where derivation happens | foreground (lists went stale when the window stepped) | interrupt, against the window as it is at that moment |
| interrupt's variable time | lists built in sp_field: overran (N1-like) | none in the slots; the tail drain is budgeted and takes only what the next long slot cannot |
| why it fragments less | per-byte/per-image | per object, and the fine cutting (columns) is done where time is free |

## 8. Recommendation and what to measure next

**Recommendation: go, as F1 + planned drain + one pass over the union + small slots finishing tail-begun
operations, with the logic outputs against the game's own view.** Expected 0.45-0.5 fields a loop [E]. Build it in two
stages, each stopping for review:

1. **Measure first (a day's work, scratch only):**
   - (a) The slot-side cost of one operation, by prototyping the wanted-row set-up (world to ring, clip, image lookup,
     erase replay) and the fixed-time hot loop in py65/elkx, against the model's 450 + 900 + 30 a byte. If it comes
     out 30% worse the gain drops to about 0.35 fields.
   - (b) The real cost of the logic outputs in the game bank (box test plus edge clip) and the record write (model
     270 a call).
   - (c) A per-operation workload log (per object, not per field) to replace the equal split per field in the
     simulation, and the simulation re-run over the whole recording with one-pass sizes from real moves.
2. **Then build** the record table, the logic outputs, the slot scheduler with exact accounting (pcal-style
   calibration), the tail drain with its bound, the step history (H2/H4b), and remove the rewind. Gate:
   timing-neutral logic proof is not needed for the drawing (the logic changes once, by the view choice); picture
   checks, the edge test (all classes, and N1 with t-h5 and a drain-stress run), raster, slot lengths.

**Not done / uncertain.** Every slot and tail cost of the new design is an estimate. The simulation splits a field's
work equally among its operations. Unplot and plot were not measured apart. Teleport shrink, the redraw and
uncovered-strip work were not modelled separately (they are in today's counts). Bytes are estimates. Real hardware.

## 9. Stage 1: the measurements (section 8's three, 2026-11-24)

Measured on the section-24 build (`sp/SP.bin` e48d4d01...; 8,000 loops 25,517 fields, 38,010 foreground cycles a loop),
and on a working prototype of the drawing built in a staged tree (`build/min/stage/s25d/tree`: the drawing in the tail,
correct in the real game: 288 pictures, 0 wrong). Everything else nothing installed. Files: `build/min/stage/s25d/`
(`tools/`, `ana/`, `rec/`, `log/`, `proto/`, `prof/`). Sprite cost today (recorder, first 8,000): **9,278 foreground
cycles a loop** (game side 1,322; sprite bank 7,956: views 753, Exile's calculations 2,194, image set-up 1,363, line
loops 3,558, thunk 88).

**(a) The slot side of an operation.**
- *The span* (`sp/ex.6502`, the byte loop with balanced branches, the background's way storing the screen's own byte back,
  no indexed read across a page; py65 over 1,500 random spans, every byte checked against a model, the cost a function of
  the span's shape alone): **exact** bare cycles, r cell rows, c columns, b bytes:
  hot upright -50 + 264 r + 75 rc + 24 b; hot up-down -47 + 275 r + 77 rc + 26 b; sheet 4/7 + 263/274 r + 97 rc + 40 b;
  plus two 1 MHz screen accesses a byte (about +3 a byte, to be calibrated on elkx). An average image (3.05 columns,
  2.61 cell rows, 65.8 hot and 3.4 sheet bytes): **about 3,160 cycles**, against the model's 900 + 30 b + 40 c + 180 r
  = 3,620 *including* set-up. The byte (27 with stretching) is as modelled; the cell row (264) and the column (75) are
  worse than the model (180, 40): every cell row stores the operands of all three loops. (Today's loops cost 2,202 an
  image, data-dependent.)
- *The planning* (the wanted row read, its clip to the region, the image found, the drawn image's alive parts by the
  step history and per class rows, the uncovered-part check, the drawn record): written (`sp/dr.6502`, about 2,500 bytes
  as first written) and measured in the real game (2,000 loops, elkx per-address profile): **about 2,000 cycles a call**
  (1.76 calls a loop: 0.82 full operations at about 2,800, 0.94 region checks that found nothing to draw at about 1,200),
  with its tables in main memory (1 MHz: the bank had no room). The model said 450 an operation and 900 an image. It is
  **variable-time**: putting it in the long slot needs its exact cost before it starts, i.e. its tables in bank RAM and an
  accounted or padded form (no JSR, no main memory, every path counted), which was not attempted: in what was measured it
  runs in the tail, in the game's time.

**(b) The logic outputs.** A model of an exact fast path (every axis of the old and new image wholly in or wholly out of its
view, or skipped; nobody teleporting; the skip flags' pairs equal), checked against the sprite bank's own calls
(elkx logging at sp_po and plot_sprite, first 8,000 loops: 23,904 calls): it applies to **75.5%** of them and gives the
same skip flags, `this_sprite_width` and `plotter_x` in **every one (0 mismatches of 18,059)**; 15.5% involve a teleporting
object, 9% an image an edge cuts (Exile's own code, kept, as the fallback). **Built** (`sp/po.6502` fp_go, in both staged
trees) and **proved**: the timing-neutral run of the deferral's logic with the fast path (drawing switched off so that the
interrupt is as light as before) is **identical to section 24's at all 115,570 loops**. **But it is not fast**: measured
in the real game, **about 480 cycles a call** (the deferral's form; 600 with the extra stores today's drawing needs), against
**651** for Exile's own calculations; with the fallback for a quarter of the calls the saving is **about 300 cycles a loop**,
and in today's build (where it must also leave the drawing's places and sizes) it made the 8,000 loops **slower**: 25,700
fields and 38,294 foreground cycles a loop, against 25,517 and 38,010. The study's 120-270 cycles a call assumed most of the
work was not needed; it is: the exact outputs need the same four sixteen-bit clip tests of the two images against their
views, on zero page (1 MHz on the Electron), and Exile's code for that was already tight. The wanted row's write (`dr_rec`):
**350 cycles a loop** measured (0.82 a loop; main memory), against the model's 125 a record.

**(c) The per-operation workload and the simulation** (`ana/ops.py`: every image the plotter draws, with its object and
field; `rec/sim4.py`: the recorded fields' slot burn, tails and next moves): first 8,000 loops **8,495 operations** (1.06
a loop: 4,429 an old and a new image, 4,066 one only); their spans cost **5,389 cycles mean**, median 4,846, most 17,098;
the player's 7,000-10,000, more than an idle long slot's 6,456. With the planning in the tail (each operation planned
once), the spans in the long slot when the whole operation fits, the tail drawing what will not fit the next slot (and
beginning an operation the next slot finishes):

| first 8,000 loops | tail: planning + spans drawn there, a loop | slot: spans a loop | latency mean / p99 | torn |
|---|---|---|---|---|
| planning 2,000 an op (as measured) | 2,068 + 2,008 = **4,076** | 2,605 | 2.58 / 10 | 65 ops (0.8%) |
| planning 1,200 an op | 1,241 + 2,059 = **3,300** | 2,620 | 2.53 / 9 | 70 |
| planning 800 an op | 827 + 2,074 = **2,901** | 2,623 | 2.50 / 9 | 85 |
| whole recording, planning 1,200 | 802 + 1,056 = **1,859** | 1,553 | 2.42 / 8 | 1,136 (1.4%) |

The slot takes only 56% of the span work (the study's 65-72% assumed one pass over the union and smaller costs): the
operations are big against the slot, and a step field's slot takes almost nothing.

**Re-estimated saving, first 8,000 loops** (foreground cycles a loop; today 9,278 on sprites, of a 38,010-cycle loop):

| | game side | sp_po: views + logic | wanted rows | tail: planning + spans | scheduling | **total** | saved | fields a loop |
|---|---|---|---|---|---|---|---|---|
| today (section 24) | 1,322 | 2,947 | - | (drawing in the foreground 4,921 + thunk 88) | - | 9,278 | - | - |
| deferral, planning 2,000 an op (as measured) | 1,322 | 2,947 | 350 | 4,076 | ~300 | 8,995 | 283 | **0.02** |
| deferral, planning 1,200 an op (if it were trimmed 40%) | 1,322 | 2,947 | 350 | 3,300 | ~300 | 8,219 | 1,059 | **0.09** |
| ... and the exact fast path (measured: ~300 a loop) | 1,322 | ~2,650 | 350 | 3,300 | ~300 | 7,920 | 1,358 | **0.11** |

(A field is 11,915 foreground cycles on these loops: 38,010 / 3.19.)

**Verdict: below the 0.2 bar. Stage 2 stopped** (docs/minimal-port-plan.md section 25 has what was built of it before
the fast path's real cost was measured, and why it would not have passed anyway: the sprite bank has no room for it, and an
operation is often bigger than a long slot and a tail together). The two assumptions of this study that did not hold:
the cheap logic outputs (sections 2 and 7: 120-270 cycles a call; measured ~480, the axis arithmetic cannot be skipped
exactly), and a slot-side planner of 450 + 900 an image in fixed time (the planning as written is about 2,000 a call,
variable-time, and would need an exact-cost form and bank RAM it does not have). What the measurements leave standing:
the span loop in fixed time is as cheap as modelled per byte (24-27 cycles), so if planning were ever cheap and exact, the
long slot's burn could take about 56% of the byte work (more with one pass over the union, which is worth about a quarter
of a pair's span work in fixed time).

## Files

`build/min/stage/defer/`: `e/`, `sp/` (copies of the installed build), `p8k/`, `pall/` (prof-cmp profiles: ctx.json,
pcprof.bin), `rec/` (recorder: `elkx` and `elkx.cpp`/`patch.py` copied from `build/min/stage/slots`, `cats.mjs`,
`run.mjs`, `parse.py`; `f8k.bin`, `fall.bin` per-field records; `a1.py`-`a3.py` summaries, `sim.py` (the first,
greedy/tear policies), `sim2.py` (the planned drain), `summary.sh`, `summary-8k.txt`, `summary-all.txt`).
