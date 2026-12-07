# Sprite drawing in interrupt context: design memo with a measured performance case (phase 1, 2026-12-04)

The user's directive: "Find a way to move sprite drawing into the interrupt context variable work under the window; the goal
here is to have all drawing happen in interrupt context so that we can get rid of the artefacts; you are forbidden to sacrifice
performance versus current state of the art."  This memo is phase 1: a design and its performance case.  Emulated Electron only
(our elkx builds).  Nothing installed, nothing committed; elkgame untouched.  Work area `build/min/stage/s43/`.  Each figure is
**[M]** (measured on elkx) or **[E]** (estimate, with its basis).  Cycles are 2 MHz cycles; "a loop" is `process_keys` to
`process_keys`; "8k" is loops 0..7,999 of `build/min/loopkeys.bin`; "whole" is all 115,570 loops.

The bar (section 40's build, installed): **8k: 23,350 fields, 34,410 foreground cycles a loop; whole recording, timing-neutral:
`free_cycles` 3,203,036,212.**

## 0. The answer

**Design S, "synchronous records": the foreground keeps all of Exile's plotter except the line loops; each span it would have
drawn becomes a short record, and each op (an object's old image off and new one on) is committed whole.  Every committed op
is drawn in interrupt context before the foreground runs again: first by the next long slot, in exact fixed time, if the whole
op fits there; otherwise by the interrupt's tail, after `sp_field`, with interrupts enabled.**  There is no deferral beyond the
next interrupt, so there is no backlog, no "alive parts" planning of stale work and no wanted-row protocol.  This is what makes
it different from section 25's s25d.

- **Its pictures are right in the real game** [M]: prototype P1 (S without the long slot: all drawing in the tail) drew 3,000
  loops with 458 pictures checked, 0 wrong.  Its timing-neutral trace is identical to its control's (section 3a).
- **P1 broke about 10 fields' raster in 8k** [M].  The cause is the code that ran with interrupts off after its drawing, which
  can end just before display end.  The design removes it (section 6).
- **The tail-only half costs more than today, by about 630-710 cycles a loop** [M]: P1 plays 8k in 23,835 fields against its
  control's 23,410.  Its overheads were measured per routine: the record writer 127 cycles a span, the tail's reader 143 a span,
  the commit 41 an op, and low's hook about 230 a field that draws.  These are 1.7-2 times what I first estimated.
- **The long slot earns that back and more, but only with a new exact-time kernel** (section 2.4).  This kernel exploits the
  fact that 44.7% of the hot images' plotted bytes are zero [M], and these are known statically, so it costs about 1.15 times
  today's loops, not s25d's 1.55.  Run against the recorded per-field workload of today's build, it gives:

  | per loop | 8k | whole |
  |---|---|---|
  | long slot takes, share of today's loop cycles (pessimistic slot overheads, kernel 1.15x) | 27.5% | 31.8% |
  | **net saving, with P1's measured overheads** | **+441** | **+302** |
  | ... with phase 2's trimmed overheads | +628 | +408 |
  | ... with the small slots' units given to sprites first (S+U) | +1,844 | +1,022 |
  | break-even: kernel at 1.3x, measured overheads, no units | +46 | +120 |

  Less about 40 cycles a loop for the hot-set bytes S takes (section 5), the net is **+260 to +590 cycles a loop for S, and about
  +1,000 to +1,800 for S+U** [E on the long-slot side, M on everything else].  As fields: S is about 0.02-0.05 fields a loop
  faster, which is 60-150 fields on 8k.  That margin is smaller than the real-time run-to-run noise of the 8k measure (±60
  fields between builds that play the same game differently after loop 4,456), which is why the gate uses the timing-neutral
  measure.
- **What decides it.**  S meets the bar if the long slot's kernel is exact and costs at most about 1.2 times today's loop.
  It breaks even at about 1.3 times with P1's untrimmed overheads; the planned trims add about 100-190 a loop of margin.
  **S+U is robust**: it stays positive at kernel 1.3x with untrimmed overheads (+1,314 on 8k, +727 whole).  So I recommend building S, gating it, and adding U if S's
  measured margin is under about 300 cycles a loop.
- **Artefacts:** S removes H1, H3, H4d and N1 by construction, and the read-modify-write race in the foreground with them.  H2,
  H2m, H4b and H4m go with an exact step history, which is cheap now that every screen writer runs in the interrupt in a known
  order (section 8).  The bed's L class (images lagging a scroll step, its biggest today) goes because the interrupt
  redraws the entered parts from its drawn table (section 2.6a).  Over the whole recording, timing-neutral, the tail half alone
  measured +332 cycles a loop like for like, and its trace is byte for byte its control's (section 3a).  New behaviour:
  - ops drawn by the tail appear one field later than today (40-60% of ops; the player during scrolls, mostly);
  - when the tail's batch runs past display end, it is shown half done for one field and that field has no tail.  P1
    measured this in 152 of 23,835 fields (0.6%) [M]; in S, an estimated 0.3-0.5% [E] (section 6).

## 1. What was measured: today's workload and the time available

Logging emulator `s43/tools/elkx-log` (elkx with `mlog`/`mpt`, as s25d's), on the installed build.  Logs: `s43/log/w8kb.txt` (8k)
and `wall.txt` (whole, real time).  Every span `q_span` drew was logged with:
- its shape, image pointer, place and object;
- its start and end time (direct timing for 10,338 of the 13,121 8k spans whose time no interrupt broke);
- every long slot's kind (idle `ss_lq`/`ss_lf`, or after a step `ss_mv`, with its leftover);
- the window exit, `PF_TAIL`, `PF_FREND` and the RTI of every interrupt.

Parser: `s43/ana/parse.py`.

| [M] | 8k | whole |
|---|---|---|
| spans a loop / ops a loop (an op: one object's images in one plot) | 1.64 / 1.05 | 1.02 / 0.63 |
| today's line loops, cycles a loop (`q_span` to its RTS, measured) | 3,671 | 1,994 |
| an op: mean / median / p90 / max (today's loops) | 3,507 / 3,240 / 5,614 / 16,894 | |
| the player's share of ops (0.92 a loop; mean 3,663 an op) | 88% | |
| ops in a field's foreground: 0 / 1 / 2 (no field has more) | 64% / 35% / 0.4% | |
| hot spans / full height (no vertical clip) | 95.6% / 92.6% | |
| hot plotted bytes that are zero; of them at a column's ends | 44.7%; 82% (36.6% of all bytes) | |
| today's loop per byte (fit, sd 20 cycles a span): image byte not zero / zero | 26.0 / 12.2 | |
| long slots idle / after a step | 72.1% / 27.9% | 77.1% / 22.9% |
| idle long slot's burn (`ss_lq`: `KP_LQ` + 12 x 505 + `KP_LP`) | 6,346 | |
| leftover after a step (`ss_mv` to its end): mean / least / most | 2,010 / 379 / 3,055 | 1,764 / 379 / 3,055 |
| today's tail (window exit to RTI): mean / p99 / most | 928 / 7,652 / 9,710 | 810 / 7,784 / 10,548 |
| time from the RTI to the next long slot: mean / least / p1 | 13,316 / 6,676 / 9,648 | 13,277 / 6,216 / 9,772 |

Three facts shape the design:
1. **The work is one op per field at most, nearly always, and it is the player's.**
2. **A typical op is about 70% of an idle long slot.**  It fits whole if the kernel is near today's cost; it does not fit at
   s25d's 1.55x (6,800 against 6,346).
3. **Zero image bytes are 45% of the bytes, and they are static.**  A per-stored-column count makes an exact-time loop that
   skips them possible.

## 2. The design (S)

### 2.1 The unit of work: span records, committed as whole ops

The foreground runs `plot_object` → `TH_SPDRAW` → `sp_po` exactly as today: the views (`gfx_view`, `gfx_keep`), Exile's
`plot_sprite` calculations (everything the game reads back), and the per-image set-up (`q_blit` .. `q_all`, `q_each`).  The
only change is at `q_span`.  Instead of running the line loops, it writes a record of the span into a buffer in the sprite
bank's own RAM:
- hot spans, 11 bytes: kind, up-down, first line in its cell, first cell (2), lines, image row, columns, image pointer (2),
  image rows;
- sheet spans, 16 bytes: those plus the loop's direction, pair, pair step, way round, colour table.

The image set-up's patches into the loops (`qu_h`, `qd_h`, `q_ct`, `q_dir`, `qs_kd`) become plain variables that the record
carries.  The loops, `q_span`'s body and `qu_nx` get their own variables (`x_*`), so the interrupt's drawing never touches
anything the foreground's set-up is using.

An op is committed when both images' records are written.  Under `PHP : SEI`:
- if no field came since the op began (`fl_seq`), or one came that did not move the window (a new `wm_seq`, counted by
  `sf_step`), `dr_wr` moves past the op's records and main memory's `LW_DQ` is set;
- otherwise the op's set-up is done again.  The redo's clip must then be the window's present clip, `cl_x`/`cl_w` (H1's old
  cause): a column clamp in `q_sn` on the redo path only.

The game's logic outputs (skip flags, `this_sprite_width`, `plotter_x`, the on-screen flag) come from code that is unchanged.

The ring addresses are world-fixed while a column or row is held.  So a record made against the view published at tail F
(`W_F ∩ W_after its prepared step`, rows valid across that step) is valid until the next interrupt's tail, provided at most
the prepared step happens before it is drawn.  The protocol guarantees that.

### 2.2 Where the drawing runs, in order

| when (field F+1's interrupt) | what | timing |
|---|---|---|
| long slot, after its step (if any) | whole committed ops whose exact cost fits what is left; any subset (exclusive-or commutes, so order across objects does not matter) | fixed time: the slot's length is unchanged |
| (optional, S+U) the three small slots | an op begun in the long slot finished, or small ops begun, in units particles do not take | fixed time |
| window F+1 | shows everything the long slot and units drew | |
| tail: `PF_TAIL`, `PF_FREND` (`sp_field`) | exactly as today, interrupts off | today's N1 status |
| tail: `sp_exec` | every committed op not yet drawn, with today's fast loops, **interrupts on** | foreground time; never delays an interrupt |

### 2.3 The tail executor (`sp_exec`, the bank's `&8006`)

- Low's stub, after `JSR PF_FREND`:
  - if `LW_DQ` is set, it saves the foreground's context (`lw_rx`, `lw_ry`, `&FC`, `cur_bank`);
  - it pages the sprite bank, sets `cur_bank` to it and raises `lw_bz`;
  - it does `CLI : JSR &8006 : SEI`, then restores the context.

  P1 does this in low (main memory): about 230 cycles a field that draws.  Phase 2 moves it into the bank and keeps X and Y
  on the stack from the stub's entry, which is about half.
- **Rows after the tail's own vertical step.**  `PF_TAIL` may step vertically (Y≠0, 4% of fields).  That step can re-render a
  row a record touches, for some column classes.  When `sp_field` reports Y≠0, the executor tests each record's lines against
  the band every class holds after the step.  Records outside it are drawn by the per-class cut (`q_each`'s rule) against the
  present `w_y`.  This was not in P1; its pictures were all right in 3,000 loops, but the case is rare there.
- **A display end during the drawing (preemption) is not rare.**  P1 measured 152 nested display ends in 8k [M], 0.6% of fields
  and 2.4% of the fields that draw (`s43/log/bat8k.txt`):
  - 119 started late, after a long `PF_TAIL` (its own vertical step and squares end the tail at line 200-231, which leaves
    3,200-7,000 cycles for a player op of about 4,900);
  - 33 were big batches: sheet ops, and the redraws after a jump (up to 128 bytes of records).

  My simulation, from today's tail timings, had predicted 6-11; it underestimates the late starts.  S takes most idle-field
  ops into the long slot, but fast vertical scrolls make step slots *and* late tails together, so S keeps an estimated 0.3-0.5%
  of fields [E].  Phase 2 can cut this by ordering `PF_TAIL` as vertical step, move, **drawing**, then the square fill.  The
  fill would run with interrupts on, under the same postponement, since only a step's strip reads the squares.
  - The nested interrupt sees `lw_bz` and runs only its frame: long slot, small slots, window.
  - It skips its tail and its long-slot drawing.
  - `lw_iq`'s rewind applies as it does to today's foreground: `cur_bank` is the sprite bank.
  - **Its long slot must not step.**  It would make the move `PF_TAIL` F+1 prepared, under a span the executor may have half
    done; re-clipping only the spans not yet begun would not cover that one.  So the playfield bank's long-slot dispatch reads
    `lw_bz`.  When it is raised, the dispatch runs the idle job (strip build, `GATE7S`) and keeps the move for the next field.
    This is about 8 bytes of the playfield bank (10 free), the slot's length unchanged (the test padded into both ways).  It
    is consistent everywhere:
    - the sprite bank's `w_x`/`w_y` already assume that move "at the next long slot", and the skipped tail means none is
      chosen meanwhile;
    - records the foreground commits after the outer RTI are drawn after the postponed step, which is what their view assumed.
  - The only screen writers left in the nested field are the particle units, which `lw_iq`'s rewind covers.  So no step and no
    other writer touches a half-done span.  This answers "can a slot step the ring under a half-done span": in S only a
    preempting display end could, and S makes that field still.
  - In real time a preempted field has no tail and no step (the window lags a field).  In the timing-neutral run it never
    happens (section 2.7).
  - (P1 did not postpone.  Its 3,000 checked loops are unaffected because no batch there was long enough; the whole-recording
    real-time count of nested display ends is `lw_pre`.)

### 2.4 The long-slot executor: exact time, zero bytes skipped by count

The idle long slot's burn (`ss_lq`, `ss_lf`; 6,346 cycles) becomes: `sl_draw`, then an exact remainder burn.  After a step,
`ss_mv`'s X units of 12 cycles are the budget.

- **Accounting.**  The slot starts with its budget B (a constant per gate, or 12 x X).  For each committed op not yet drawn:
  - work out its exact cost (below), at a cost that is itself exact (a fixed part plus a part per span and per column);
  - if it fits, draw it, mark it drawn and subtract.
  
  Then burn what is left exactly: a 5-cycle loop and a jump into a NOP/BIT sled (the particles' pad style, about 40 bytes).
  An op is never begun unless it ends in this slot (in S+U: in this slot plus the units reserved for it), so nothing is shown
  half done.
- **The kernel** (hot images, upright and up-down): today's loop shape with every branch balanced on the screen's data.  The
  background byte's way stores the XOR result to a dummy main-memory byte at the same cycle offset, so the 1 MHz stretching
  matches.  The zero image byte keeps its short way, `BEQ` to `DEY`.  Its cost is therefore exactly:

  cost = A + R x cell rows + C x cell rows x columns + N x bytes not zero + Z x zero bytes

  - Bare: N = 28 + 2 screen accesses (the fast loop's 22 + 6 of balance), Z = 12.  On elkx the stretching is 2 a screen access,
    from the fit of today's loop: 26.0 measured against 22 bare.  So N ≈ 32, Z = 12.
  - Every iteration even, no image column across a page (`sp/mksp.py` places them), the column step's page way padded.
  - The zero count of a full-height span (92.6% of hot spans) is a table lookup: one byte per stored column of the hot set,
    about 250 bytes, so a span costs a sum over its columns.  A vertically clipped span uses the balanced way for zero bytes
    too (N for every byte).
  - Sheet spans (4.4%) go to the tail in S.  A fixed sheet loop (s25d's style) is optional.
- **Expected cost against today's loop** [E, by construction from measured per-byte costs]:
  - today 26.0 / 12.2 a byte not zero / zero, about 19.8 on average;
  - the kernel 32 / 12, about 23;
  - with the structure's balance, about 1.15x today's span.

  The simulation's `--nz 1 --kfix 1.15` (section 4) is this or worse.  s25d's all-bytes-balanced loop was about 1.55x, and
  with it the long slot takes only 21% of the work (and +167 net: not enough).
- **Exactness** is calibrated as the particles' units were (`pcal`, `pslot_t`), with a new span calibrator (`xcal`: random
  spans on elkx, slot length against the formula).  The lock read tolerates a few cycles.

### 2.5 The extension U: the small slots' units, sprites first

The three small slots (1,171 / 1,273 / 1,235 cycles: six 506-cycle units and pads in a still field) come after the long slot
and before the window.  So an op begun in the long slot can finish there with nothing shown half done.  Small ops can also be
drawn whole there in step fields, whose long slot is full.  Particles are demand-limited: 11.64 units a loop find nothing due
[M, today's profile].  They do not feed the game's traced state.
- "Sprites first" means a slot gives its units to an op in progress before particles.  Particles then lag in heavy fields (a
  pass waits; today 8.7% of loops already have no pass of their own).
- The sprite chunk is a span's cell row of one column (at most about 300 cycles), resumable by `(span, cell row, column)`.
- This is timed code (0 timed bytes free today), so `KP_TB` moves down by about 300 bytes, from the hot set.  The simulation's
  `--units 2500 --unitsstep 1500` is the assumption.

### 2.6 Step history and alive tracking

Every screen writer now runs in the interrupt in a known order: steps in the long slot and the tail, drawing in the long slot
and the tail.  So:
- `sf_step` appends each window position to a 32-entry ring (`wm_seq`, x, y);
- the executor stamps each slot's drawn image with `wm_seq` when it draws it (two values per field are possible: before and
  after the tail's vertical step; the stamp is the one current).
- At the next op of that slot, the foreground's old-image set-up (`q_sn` for X = 1):
  - if the stamp is `wm_seq`, the drawn image is whole: 52% of ops, measured as "no long-slot step since the object's last op";
  - else it folds the ring since the stamp into the least and greatest x and y.  The columns held throughout are
    `[max x, min x + 55]`; the rows every class held throughout are the band at both extremes.  The erase is cut to them:
    the column clamp of 2.1, and `q_in`/`q_each` with the narrower band.

This is H2/H4b's fix.  For H2m/H4m (an unchanged object's strip trusts columns that left and came back): when the fold says a
column or row of the old image is no longer whole, the drawing side does "erase what is whole, draw the full new clip" in
place of Exile's strip.  Exile's strip code still runs for the logic; the full clip is kept before it changes
`this_sprite_a`/`_width`.  Cost [E]: about 15 cycles an op for the fast test, plus about 25 a step folded: about 35 a loop.

### 2.6a The L class (an image lagging a scroll step until its next plot): redrawn by the interrupt

The bed's biggest class today is L: 17,116 wrong frames per 100k.  A column that enters, or a row a vertical step re-renders,
shows the map where an unchanged object should be, until the game plots that object again (H2m is the same thing seen
by the plotter).  In S the interrupt knows both halves: every step, and every object's drawn image (the executor keeps a
**drawn table**, one row per slot of 10 bytes: the image's pointer, rows, way round, kind, colour table, and its world
rectangle unclipped; 160 bytes).  So:
- after each step `sp_field` records what entered (a column or a cell row);
- the executor, before the batch, draws for every drawn row whose world rectangle meets what entered the image clipped
  to just that column or row.  It does this in the tail; also in the long slot's leftover after the step, when that fits
  in exact time (a column of one object is at most 32 bytes, about 1,000 cycles; the leftover is 2,010 on average);
- the erase of the next op is then the whole drawn rectangle as held, which the step ring already gives.

L becomes at most one field (the step shown by window F+1, its sprite parts by window F+2 when the tail draws them), and
none when the long slot's leftover takes them.  Cost [E]: a scan of the drawn rows after each step (about 15 cycles a slot
in use, say 100 a step) plus the bytes drawn, which today's game draws later anyway as strips.  This also replaces
Exile's uncovered-strip drawing on the drawing side (the logic's strip code still runs).  About 250 bytes.

### 2.7 Logic visibility: the timing-neutral proof

The game reads nothing new and nothing later.  The code that makes its outputs is byte-for-byte today's, up to `q_span`.
- In the timing-neutral emulator, interrupts are taken only at the game's marked PCs (`gfx_sync`, `p_found`, `L1DFA`), never
  inside the plotter, so the redo path never runs.
- The commit's few cycles with I set do not move a field.
- The tail's drawing runs with I clear, which the timing-neutral run must count as foreground.  The stock TN emulator counts
  a CLI'd tail as time (the stall is still active), which could push the next interrupt in a heavy field.  So
  `s43/tools/mkelkx-tn43.sh` treats I-clear cycles inside the stall's interrupt as free.  Then the drawing never moves a field,
  and **`free_cycles` includes it: the like-for-like measure stays honest.**
- The installed build gives the same trace in either emulator (section 3).

### 2.8 How it plugs into the world scroller's sprite bed

The drawing is reached only through the sprite bank's entries and three things a host provides:
- `&8003` (`sp_po`, by `TH_SPDRAW`): the plot.  It now writes records and commits ops; nothing is drawn.
- `&8009` (`sp_field`, via `IPC`): as today, plus the step ring.
- **`&8006` (`sp_exec`, new)**: the host's stub calls it after `sp_field`, with the sprite bank paged, `cur_bank` set to it, a
  "drawing" flag raised and interrupts enabled.  A display end that finds the flag raised runs only its frame, and its long slot
  does not step.
- The long-slot gates (`GATE_LQ`, `GATE_LF`, `GATE_MV`) as today: the executor is inside the sprite bank's slot code.
- Main memory `LW_DQ` (&2F00): the commit's "records in hand", which the stub tests.
- **The bed's request contract** (`world/bed/README`, `mkbed.py --draw irq`): the op's header carries `bd_cur` (&2EEF) and the
  slot, read at `sp_po`'s entry (2 bytes more a record, about 10 cycles an op).  The executor stores the number at
  `bd_done + slot` (&2EF0+, the 17 bytes before `cold_end`, kept free) when the op's last span is drawn, in the long slot
  or the tail.  An op with nothing to draw is reported at commit.

A bed with the playfield bank and the same stub needs nothing else.  For an exact picture oracle the bank can count ops drawn by
the slot and by the tail.  Every op is shown at window F+1 or F+2 of the field it was committed in.

## 3. Prototype P1 (the tail half of S), built and measured

Staged trees, built from section 40's sources:
- `s43/tree` rebuilds the installed images byte for byte;
- `tree-c` is the control: the hot set cut by 650 bytes and the cold area 88 bytes later, the space P1 uses;
- `tree-p` is P1.

The patch is `s43/proto/apply_p1.py` (record writer, commit, `sp_exec`, `x_*` variables, `wm_seq`, low's hook and nested-display-end
skip, `LW_DQ` at &2F00, `sp_init` empties the buffer).  The picture check waits a loop when records are in hand
(`s43/tools/elkrun.mjs`, by `dr_wr`).

| [M] | control `c` | P1 `p` |
|---|---|---|
| 8k: fields (real time) | 23,410 | **23,835 (+425, +1.8%)** |
| 8k: foreground cycles a loop (prof-cmp; P1's tail drawing is counted as "interrupt" there) | 34,505 | 31,083 |
| ... the interrupt, cycles a loop | 82,638 | 88,187 |
| line loops (`qu_*`, `qd_*`, `qh_nc`, `qu_nx`, `qu_cell`...), cycles a loop | about 3,500 (foreground) | about 3,500 (tail): the same |
| record writer `q_span` / tail reader `xe_1`+`xe_2` / commit (`object_needs_redrawing` grew) | - | 220 / 231 / 36 |
| low's stub, cycles a loop | 443 | 666 (`lw_dr` 198) |
| pictures, 3,000 loops, PIC=5 | | 458 checked (16 put off a loop: records in hand), **0 wrong** |
| raster | every locked field `pal 29/712 exit 158/8` | **about 10 broken fields in 8k** (`pal 29/728`..`29/1016`, `30/712 exit 159/8`); the lock read up to h 864 (today 168-360).  The cause is P1's epilogue: after the drawing, about 70 cycles of main-memory code with I set (`SEI`, restore, `lw_iq`, RTI).  When the drawing ends near display end, that delays the interrupt.  The commit's `SEI` adds up to about 20 cycles (3,000-loop run: h up to 504).  Fixed in the design (section 6), not in P1 |
| timing-neutral, whole recording (s43's TN emulator) | (see section 3a) | **identical to the control's trace at all loops** (section 3a) |
| hot set | 40 images, 27 pairs, 4,250 bytes; coverage 94.1% (installed 45, 29, 4,881; 95.5%) | the same |

P1's overhead, about 630 cycles a loop from the fields and 710 from the profiles, is the price of "records" before any long-slot
gain.  My first estimate was about 340.  The phase-2 trims, each small and local, are:
- the set-up storing straight into the record, not copied after: about -40 a span;
- the record as a code stream of immediates (`LDA # : STA`), not a copy loop: about -40 a span in the tail;
- the context save in the bank, with X and Y on the stack from the stub's entry: about -110 a field that draws;
- the lock-free commit (2.1 / section 9): about -15 an op.

### 3a. Timing-neutral runs (whole recording, `s43/tn.sh`, s43's TN emulator)

| [M] whole recording, 115,570 loops | trace | `free_cycles` | a loop |
|---|---|---|---|
| installed (section 40) in s43's TN emulator | **byte for byte section 40's trace** (`s38/v/f1/tn.trace`) | 3,204,069,689 (stock emulator: 3,203,036,212; the +9 a loop is the RTI's last two cycles, which s43's emulator counts as free) | 27,724 |
| control `c` (hot set -650 bytes, cold area +88) | differs from section 40 only in `z9b` (`play_sound`'s leftover return address: the cold area moved; section 14, `TNZ`) | 3,208,886,265 | 27,766 (+42) |
| **P1 `p`** | **byte for byte the control's, at all 115,570 loops** | 3,247,209,769 | **28,098 (+332 against the control)** |

So over the whole recording, like for like, the tail half of S costs **332 cycles a loop**.  The simulation's -462 was
pessimistic; on 8k, real time, the cost was 630-710 (a heavier game: 1.64 spans a loop against 1.02).  The hot-set cut and
cold shift cost 42 a loop, about section 35's rate.  Scaled to the whole recording's lighter load, S's net is about +300 to
+500 a loop on the long side (section 4's table, whose tail-only row is now -332 measured, not -462).

## 4. The performance case

`s43/ana/sim.py` replays the logged fields: each segment's ops, their measured today-cost, the next long slot's kind and leftover,
the tail's room.
- The long slot takes whole ops, any subset, that fit its budget less its overheads, at the kernel's cost.
- The rest go to the tail at today's measured cost plus the reader's.
- The foreground pays the writer and commit on every span and op; every field pays low's test of `LW_DQ`.

Calibration: with the long slot switched off, the simulation's tail-only design costs **-742** cycles a loop against P1's
measured -630 to -710.  It is slightly pessimistic.  Runs: `s43/ana/runs.sh`.

Abbreviations:
- **meas.**: P1's measured overheads (writer 127 a span, commit 41 an op, reader 143 a span, 228 a field that draws, 7 every
  field).
- **trim**: the phase-2 targets (90 / 25 / 110 / 110 / 7).
- **pess.**: slot overheads of 300 a slot, 150 an op and 150 a span (about twice my first guess).

| net saving, cycles a loop (foreground + tail, against today's same work) | 8k | whole |
|---|---|---|
| tail only (P1) | -742 (P1 measured: -630 to -710) | -462 (P1 measured in TN: **-332**) |
| S, kernel as s25d's (1.55x) | +167 | +208 |
| S, nz kernel 1.0x, meas. | +1,149 | +634 |
| S, nz kernel, meas., pess. | +920 | +528 |
| **S, nz kernel 1.15x, meas., pess.** | **+441** | **+302** |
| S, nz kernel 1.15x, trim, pess. | +628 | +408 |
| S, nz kernel 1.3x, meas., pess. (break-even) | +46 | +120 |
| **S+U, nz kernel 1.15x, trim, pess.** | **+1,844** | **+1,022** |
| S+U, nz kernel 1.3x, meas., pess. | +1,314 | +727 |

Less the bytes (section 5: about 2,000 sprite-bank bytes at section 35's measured rate, 36-41 cycles a loop for 2,383 bytes,
so about 35-40):

| against the bar | foreground cycles a loop, 8k (34,410 today) | fields, 8k (23,350) [E: 11,850 foreground cycles a field] | whole, TN `free_cycles` a loop (27,715 today) |
|---|---|---|---|
| S, realistic (nz 1.15x, meas., pess.) | about 34,010 (-400) | about 23,080 (-270) | about 27,450 (-265) |
| S, trimmed | about 33,820 (-590) | about 22,960 | about 27,345 |
| S, break-even case | about 34,400 (±0) | about 23,350 | about 27,630 |
| S+U, trimmed | about 32,600 (-1,800) | about 22,130 | about 26,730 |

(Foreground here is the foreground plus the tail's drawing, the time the game loses.)

Per field [M budgets, E work]: in an idle field the long slot draws about 2,000 cycles of a 6,346-cycle burn on average (8k:
1,486-1,994 a loop over 2.10 idle fields a loop, with pess. overheads); 4,300 cycles of burn are still idle.  The tail draws
nothing in about 82% of fields, and when it draws, a mean of about 4,500 cycles (p99 8,000-9,700, most 17,224).

## 5. Bytes

| place | change [E unless marked] (the L redraw of 2.6a adds about 250 bytes and a 160-byte drawn table to the sprite bank's total below) |
|---|---|
| sprite bank | P1's record writer, commit, reader, `x_*` and 256-byte buffer: **601 bytes [M]** (31 bytes of variables in `kp_c`'s gaps: 5 left).  Long-slot executor: scheduler and exact cost about 250, hot kernel upright and up-down about 250, remainder burn 40, zero-count table about 250.  Row re-cut about 120.  Step ring 96 + fold and clamps about 230.  Lock-free commit 30.  **About 1,900 in all; 2,200 with U** (U's chunked executor in the timed area).  Paid from the hot set (5,172 → about 3,100 bytes: coverage about 95.5% → about 89-90%; section 35's rate gives 30-40 cycles a loop) |
| low (main memory) | the stub's hook: P1 +75 bytes [M]; phase 2 about +20 (the context save in the bank, X and Y on the stack): `COLD_ORG` moves by that much |
| main memory | `LW_DQ` (1 byte, &2F00); nothing else |
| playfield bank | the long-slot dispatch's test of `lw_bz` (postpone the step while a tail batch is under way): about 8 bytes of 10 free, the slot's length unchanged |
| game bank | nothing |
| fourth bank | **not needed**.  If the hot set's loss is to be bought back, section 37's first row (sheet data fetched from a fourth bank) is the cheapest place |

## 6. Worst cases, N1, ops too big for the time

- **N1 by construction, if nothing after the drawing has I set.**  The part of the interrupt with I set is today's: the
  frame, `PF_TAIL`, `sp_field` (0 late fields since section 22), plus a prologue of about 40 cycles before the `CLI`.  The
  drawing runs with I clear, so a display end is taken at once.
- **P1 showed the trap** [M]: about 10 broken fields in 8k.  Its epilogue (`SEI`, context restore, `lw_iq`, RTI: about 70
  cycles of main-memory code) ran with I set, and the drawing can end anywhere, including just before display end.
- **The design's epilogue runs with I clear.**  The outer keeps the foreground's A, X, Y and bank on the stack; a nested
  interrupt saves and restores its own context (`lw_rx`/`lw_ry`, `&FC`), so it is transparent to the outer.  The epilogue:
  - pages the foreground's bank (`STA cur_bank : STA &FE05`: a nested exit in between pages the same bank);
  - pulls Y, X, A and returns by RTI, never touching low's shared bytes.
  
  Nothing after the drawing has I set.
- **The commit's `SEI` (about 20 cycles) is replaced by the lock-free commit** (section 9, risk 3).
- With both, the display end is never delayed by anything S adds.  The gate checks every field's raster and the lock range.
- **An op too big for the long slot** goes whole to the tail (40-60% of ops in S, 30% in S+U).  None is split across a window.
- **A batch too big for the time left** (P1: 0.6% of fields; S: an estimated 0.3-0.5%) is preempted by display end and
  finishes after the nested field, whose long slot does not step (2.3).  Those are the only pictures shown half done.  Most observed: 17,224 cycles of tail drawing,
  under two fields.  A second preemption is the same: another still field.
- **A batch too big for the buffer.**  P1's 256 bytes hold 16-23 spans.  The recording's most is 8 spans in a field (8k) [M].
  The edge test's scenario (16 objects at the edges) can exceed it.  Phase 2:
  - image-level records for `q_each` (one per image, not per column), 512 bytes;
  - a guard that, if full, commits nothing more until the next interrupt (the op's set-up waits for `fl_seq`, which in the
    timing-neutral run needs a marked PC: never reached in the recording, to be proved).
- **Fixed-time exactness.**  A wrong constant moves the lock read; a slot's length is checked by `espan`/`pslot_t` in the gate.

## 7. Latency and tearing

- An op committed in field F's foreground is shown at window F+1 if the long slot (or U) drew it: as today, when today's plot
  finishes before that window.  If the tail drew it, it is shown at window F+2: **one field later**.  The simulation gives:
  - 8k: 50-60% of ops later in S, 35% in S+U;
  - whole: 44-52% in S, 30% in S+U.
  
  It is mostly the player in fields after a step (the step's long slot has 2,010 cycles left on average against the player's
  4,200-4,700 in the kernel).
- Today the player is redrawn once a loop while the window steps up to once a field, so its place against the background
  already jumps within a loop.  The later fields shift that pattern; they do not add a new kind of motion.  To be looked at with
  `video.mjs` in phase 2.
- **Tearing:** an op is never begun where it cannot end before the next window: in the long slot, the units, or the tail.  Only
  a preempted tail batch is seen half done (P1 0.6% of fields; S an estimated 0.3-0.5%, less with the reordered tail of
  section 6).  Today the plotter runs beside the display: the player
  was seen half drawn in 2 of 16 consecutive fields (section 13), and the edge test counted 4.3 million "plot under way"
  byte-fields in its control alone.

## 8. The artefact classes

| class | today | S |
|---|---|---|
| **H1** a step prepared and shown during a plot | open | **gone**: an op's records are drawn at one point, after at most the step its view allowed for; a redo after a moving field re-clips to `cl_x`/`cl_w`; a preempting display end's long slot does not step (2.3) |
| **H3** two or more steps during one plot | open | **gone**: never more than one step between an op's set-up and its drawing (the commit rule; a preempted batch sees none) |
| **H4d** a row re-rendered by a vertical step during a plot | open | **gone**: the long slot draws after its step within the view's rows; the tail re-cuts rows after its own vertical step (2.3) |
| **H2** a column left and came back between two plots of an object | open | **gone with the step ring** (2.6): the erase is cut to the columns held since the draw's stamp |
| **H2m** the same, missing-column form (an unchanged object's strip) | open | **gone with the step ring**: when a column of the old image is not whole, the drawing side redraws the full clip |
| **H4b, H4m** the same for rows | open | **gone with the step ring** (the band at the history's extremes) |
| **N1** the interrupt past display end | 0 late since section 22 | **gone for drawing by construction** (I clear); the I-set additions are about 10-25 cycles (section 6) |
| P5 the read-modify-write rewind | `lw_iq`, foreground in the sprite bank | the foreground never writes the screen; the rewind stays only for the rare preempted tail (particle units in the nested field) |
| "plot under way" half-drawn objects | by design | gone but for preempted batches |

## 9. Risks

1. **The margin of S alone is thin.**  It is about 260-590 cycles a loop, about 1-2% of the foreground, and depends on the
   kernel's real cost and exactness on elkx.  The long-slot side's overheads are estimates (taken pessimistically).  The 8k
   real-time measure is too noisy to see it reliably; the timing-neutral `free_cycles` is.  U makes it robust but costs a
   rework of the timed slot code.
2. **Exact time in the long slot** with 1 MHz screen accesses: the particles' tools show it can be done; a new calibrator is
   needed.  Real hardware is unproven, as for everything.
3. **IRQ latency** from new I-set code: P1 broke about 10 fields in 8k with its I-set epilogue and widened the lock read range.
   Phase 2 needs the I-clear epilogue (section 6) and:
   - **the lock-free commit**: no SEI.  Each op carries its `fl_seq`, which the executor checks against the interrupt's.  The
     foreground re-checks after its commit store, and redoes the op only if the executor has not passed it;
   - a stub that keeps X and Y on the stack.
4. **Latency** of tail-drawn ops (one field) is visible behaviour: the user may dislike it during scrolls.
5. **Bytes**: about 2,000 from the hot set, coverage about 89-90% (costed above).  More sheet spans go to the tail in S.
6. **Complexity**: about 1,900 bytes of new bank code; the re-clip, re-cut, fold and preemption paths are rare and need
   targeted tests (py65 models as s25d's `dtest.py`, the edge test with a DESIGN oracle that knows when each op is shown).
7. **The bed's latency target** ("no longer") is likely missed by one field at p90 for tail-drawn ops (section 10).
8. **The redo's column clamp and the buffer guard** must not change logic.  They only touch the drawing's variables; the
   timing-neutral proof covers it.

## 10. The gate (each phase-2 stage)

- **Timing-neutral, whole recording**: trace identical to the stage's control (and to section 40 with `TNZ`, which removes
  `play_sound`'s code-address leftover in `z9b`).  `free_cycles` (s43's TN emulator) at or under section 40's in the same
  emulator.
- **8k real time**: fields ≤ 23,350 and foreground plus tail drawing ≤ 34,410 a loop.  prof-cmp needs a context for `sp_exec`
  so that the tail's drawing is counted as foreground.
- Pictures: the whole recording at PIC=5, 0 wrong, displayed pictures 0 wrong.
- Raster: every locked field `pal 29/712 exit 158/8`; the lock read within h 168-400.
- Slots: each one its length (1,171 / 1,273 x4 / 1,235; below the window 6,815-6,823 by kind; `espan`, `pslot_t`, `pcal`);
  `xcal` (the new kernel's exact costs) 0 off.
- `tcheck`, `ktest`/RW, `lwtest`, `kftest`, `pstep_t`, `pmake_t`, `kbtest`, `ebtest`, strict gate.
- A new `dtest`-style py65 model of the executor: ring steps, vertical steps in the tail, preemption, the fold.
- The edge test, with a DESIGN oracle where an op is shown from window F+1 or F+2 by the executor's own log: **0 events of H1,
  H2, H2m, H3, H4b, H4d, H4m; 0 late interrupts**; seeds 305-307.
- **The sprite bed** (`world/bed`, `baseline.sh NAME`).  Today's foreground drawing, per 100,000 frames over 197,000 frames:
  30,568 wrong frames (D, the holes H1-H4: 4,737; T, half-drawn plots: 12,370; L, lag after a step: 17,116; light in the
  margins: 3,025; BG 0, N1 0); 0.767 completions a field, latency p50 0, p90 1, p99 4, most 8 fields; 1.449 a field at
  `--load max`.  **S's target: every class 0** (D and lit by sections 2.1-2.6; T because nothing is drawn beside the display
  except a preempted batch; L by 2.6a; S-class 0), completions no lower.  **Latency is the conflict**: tail-drawn ops show one
  field later, so p90 1 is likely to become 2 in S (S+U less).  That is reported, not hidden; the user decides whether one
  field of latency is acceptable for the artefacts gone.

## 11. Phase 2: the build plan

Each stage is a staged tree with a control, stopping for review with its numbers.

1. **S1 = P1 trimmed.**  Measure: the overheads (writer, reader, commit, stub) against the targets 90 / 110 / 25 / 110; TN identity
   and `free_cycles` against the control; pictures; the lock range.
   - The set-up writes into the record directly; records as code streams.
   - The context save in the bank; X and Y on the stack.
   - The lock-free commit and the I-clear epilogue (no I-set code after the drawing); image-level `q_each` records; the
     512-byte buffer and its guard.
   - The tail's row re-cut and the playfield's postponed step under a preempted batch, with py65 tests and a forced-preemption run.

   Expected: the tail-only cost falls from -630 to about -400 a loop, and no broken field (P1 had about 10 in 8k).
2. **S2: the long-slot executor and the nz kernel.**  Measure: `xcal`; the slot lengths; the share of ops the long slot takes
   against the simulation (8k: 40-50% of ops); the 8k fields and TN `free_cycles` against the bar.  **Stop if under +200 a loop
   net.**
   - The zero-count table (`mksp.py`), the balanced hot kernel, exact cost, scheduler, remainder burn in `ss_lq`/`ss_lf`, and
     12 x X after a step.
3. **S3: the step ring, alive tracking and the L redraw** (H2, H2m, H4b, H4m, L).  Measure: its cost per loop (estimate about 35); the edge test
   with the new oracle (all classes 0).
4. **S4 (if S2's margin is under about 300 a loop, or to buy latency back): U.**  Measure: the units' lengths (`pslot_t`, `pcal`),
   the particles' service (requests dropped, passes waited), the share of ops drawn before the window (target about 70%), and
   the net.
   - Sprite chunks in the small slots, sprites first.
5. **Install** only when the whole gate passes on the final tree.

## 12. Files

`build/min/stage/s43/`:
- `md5-start.txt`, `e-before/`, `sp-before/` (the installed build);
- `tools/`: `elkx-log` (`mkelkx-log.sh`), `mkelkx-tn43.sh` and `tn/elkx` (the TN emulator that counts CLI'd tail work as
  foreground), `elkrun.mjs` (busy test by `dr_wr`);
- `log/` (`w8kb`, `wall`: span and field logs);
- `ana/` (`parse.py`, `sim.py`, `runs.sh`);
- `proto/apply_p1.py`;
- `tree/` (rebuilds the installed images byte for byte), `tree-c/`, `tree-p/`;
- `prof-c/`, `prof-p/` (8k profiles), `pic-p.log`, `tn-i/`, `tn-c/`, `tn-p/`, `tn.sh`.

## 13. Phase 2, stage S1: the tail half trimmed (2026-12-04)

Work area `build/min/stage/s44/`.  Nothing installed, nothing committed; elkgame's sources untouched (the playfield bank is
built against a private copy, `s44/elk/`).  The installed images' md5s were taken first (`s44/md5-start.txt`) and checked at
the end (section 15).  The patch is one script for every stage, `s44/proto/apply_s.py TREE STAGE HOTCUT`, on a copy of the
installed sources (`s44/tree`, which rebuilds the installed images byte for byte), with three new files: `proto/ex.6502`
(the sprite bank's executor and record areas), `proto/low2.6502` (the interrupt's stub) and, for S2, `proto/lx.6502`.
`s44/bld.sh NAME STAGE HOTCUT [BEDC]` builds a tree (`tree-1` is S1, `tree-c` its control: only the hot set cut by the same
1,260 bytes).

### What was built

- **The set-up writes straight into the record.**  P1's record writer (127 cycles a span) is gone.  The record is the
  set-up's own variables: `q_cl`, `q_cb`, `q_tb`, `q_hc`, `q_r0`, `q_ud`, `q_n`, `q_cp`, `q_k` became two-entry arrays
  `R_*,X` indexed by `plotter_x` (1 the old image, 0 the new), so each field is stored once, where it is worked out, at one
  cycle more a store.  `q_all` adds `q_h`, `q_hot`, the colour table and the way across, and marks the image whole (`R_v`).
  `q_each` left the foreground: an image is one record, and the executor cuts it column by column when it is not wholly in
  the rows every class holds (`xe_cut`, q_each's code on the drawing's own variables).
- **Record areas, a ring, one writer a byte.**  Area 0 is the set-up's.  When an op begins while area 0's last op is not yet
  drawn, area 0 is copied into a ring of three more areas (`ov_put`); if that is full, its oldest op is drawn by the
  foreground (counted: `ov_fl`; 0 in the whole recording in real time, 16 in 20,000 loops of the timing-neutral run, whose
  long gaps between fields hold more ops).  Every byte has one writer: the foreground writes the records, `R_pub` (the op's
  number when published), the ring's ends; the executor writes `R_dn` (the number it last found in an area) and `ex_last`.
  An area is drawn if `R_pub` is not 0, not `R_dn` and not `ex_last` (a copy and its original are never both drawn); op
  numbers avoid every `R_dn` (`op_new`).  Drawn ring areas are given back at each op's start.
- **The commit runs without SEI.**  Publish, then `LW_DQ`, then a second look at `wm_seq`: a display end that came between
  the first test and the publishing and moved the window either drew the op (`ex_last` = its number) or not, and then the op
  is taken back and done again.  A redo cuts each image's columns to `cl_x`/`cl_w` (`q_clamp`, H1's cause).
- **The context save in the bank.**  The whole stub moved to free main memory below the memo (`min/low2.6502` at &29C0;
  low has 107 bytes free now; the cold area did not move, so `play_sound`'s leftover is as installed).  Low2's tail test
  (`LW_DQ`) raises the playfield bank's `pf_hold` and jumps to the sprite bank's `sp_exec` (&8006), which pushes the
  foreground's A (&FC), X and Y (low2's immediates) and bank, enables interrupts and draws.  The epilogue is low2's `lw_ep`,
  interrupts on: `pf_hold` lowered (the playfield paged, `cur_bank` first), the foreground's bank, Y, X, A, RTI.  **Nothing
  after the drawing runs with interrupts off.**
- **The tail's rows after its own vertical step.**  `sp_field` keeps the window's top line before its step and the tail's
  own step (`x_wy0`, `x_dy`); the executor works out the rows every class holds after that step, in the records' terms, and
  any image not wholly inside them is cut column by column.
- **The playfield's postponed step.**  `pf_slot` reads `pf_hold` (the playfield bank's own byte: no main-memory access in
  the slot) and, while it is raised, does the idle job and keeps the move for the next field, branch-free (ten cycles more
  on every job; one unit fewer in `PF_U_COL`/`PF_U_V`, `KP_MV` 2, `KP_LP` 226; `vj_do` kept at its address, to the byte, by
  taking pf_slot's four bytes from two runs of never-run bytes).  A display end that finds `pf_hold` raised runs only its frame.
- **A deferral hazard found and fixed.**  The sheet's colour tables are a 16-entry cache that `ct_get` remakes in place;
  with the drawing later than the set-up, a table could be remade under a record not yet drawn (the old image's, by the new
  image's set-up in the same op).  `ct_used` keeps a table that any record in area 0 or a published area uses.
- The bed's request contract (`BEDC=1`, a separate image set): each plot's (slot, `bd_cur`) travels with its op; the
  executor (and the foreground's drawing of a full ring) stores `bd_done`; a plot with nothing to draw is an op with no images.

### Measured (S1, `tree-1`: sprite bank ...free 9, hot set 3,912 bytes, coverage about 92%)

| [M] | installed | control `c` (hot set -1,260) | **S1** |
|---|---|---|---|
| timing-neutral, whole recording: trace | (s43 `tn-i`) | identical to installed | **identical to installed and to the control at all 115,570 loops** |
| ... `free_cycles` (s43's TN emulator) | 3,204,069,689 (27,724 a loop) | 3,210,061,273 (27,776) | **3,264,306,773 (28,245: +469 on the control, +521 on installed)** |
| 8,000 loops, real time: fields | 23,350 | 23,381 (hot set -1,180) | 24,009 |
| ... foreground + tail drawing, cycles a loop | 34,410 | 34,461 | 35,350 (foreground 31,029, tail 4,322) |
| whole recording, real time: pictures (PIC=5) | 15,858, 0 wrong | | **17,374 checked, 0 wrong**; displayed pictures as installed |
| ... raster | every locked field `pal 29/712 exit 158/8`, lock h 168-360 | | **every locked field `pal 29/712 exit 158/8`, lock h 168-360** |
| ... slots below the window | 6,821 idle; 6,815/6,821 column; 6,817-6,823 vertical | | the same, by kind and count |
| ... fields that draw in the tail | | | 54,767 of 302,192 (18.1%) |
| ... display ends that interrupted a tail batch (`lw_nst`) | | | **1,137 (0.38% of fields; 2.1% of fields that draw)** |
| ... ops done again (`onr_redo`) / taken back after publishing (`onr_chk`) | | | 2,339 / 62 |

The 8,000-loop real-time figures are not like for like: the builds play different games after loop 4,456, and S1's game
there runs 3.00 fields a loop against 2.92.  The timing-neutral figure is the measure.

**Overheads.**  From the 8,000-loop profiles (S1 against the control): the foreground's plot context (op logic, commit,
ring) +154 cycles a loop; the set-up with its record stores 1,003 a loop (the control's set-up and loops together 4,624);
the tail's drawing 3,650 a loop of line loops (the control's loops about 3,620: the same work) and **522 a loop of executor
around them** (`sp_exec`, the band, the areas, the per-image reader: about 320 a span at 1.64 spans a loop).  Over the
whole recording the tail half costs **+469 cycles a loop** like for like, against P1's +332: the writer's saving (P1 127
a span) was spent again in the executor's band work and per-image set-up, the ring and the redo clamp, and the extra hot-set
cut (1,260 bytes against P1's 650).  **S1 did not meet its target** (the memo's -400 a loop); it meets every correctness
requirement it was given (identity, pictures, raster, slot lengths).

## 14. Phase 2, stage S2: the long-slot executor (2026-12-04)

`tree-2` (hot set 2,172 bytes, about 83% coverage: S2 needs 1,740 bytes more than S1).  `proto/lx.6502`, `proto/lxcost.6502`.

### What was built

- **The kernel** (`lk_img`): one kernel for both ways up (up-down: its image read patched to `LDA abs,X` and its two NOPs to
  INX, as long), today's loop shape with the background's way storing to `LK_DUM` (&2F08) at the same cycle, the zero byte's
  short way, the screen's page step made once a cell row whether it happens or not, every stretch between main-memory
  accesses even.  Its cost on a bare 6502 (py65, main-memory accesses counted at their phase as elkx times them:
  `s44/tools/elkcost.py`) is exactly `164 + 312 x cell rows + 51 x cell rows x columns + 14 x bytes + 16 x nonzero bytes`
  (residual 0 over 1,030 random spans, both ways up); on elkx, 3 more a cell row's column.
- **The cost table, not a count table.**  A long-slot image must be whole across as well as down; then its cost is a constant of the image, so `sp/mksp.py` writes each hot image's cost (`sp_cl0`/`sp_ch0`, by
  4 x pair + 2 x across + alignment; one cell row more from a 16-entry table) from `lxcost.6502`, and the record carries the
  image's number (`R_ii`, &FF if clipped across or the sheet's).  No hot image's column crosses a page (`mksp.py` pads).
  The per-column zero-count table of the memo (346 entries with its index table, 538 bytes, and four multiplications in the
  slot) was built first and dropped for size.
- **The scheduler** (`sl_go`, `sl_ar`, `sl_img`): every area looked at in a fixed 869 cycles (both images' flags and costs
  branch-free), in op order, drawn if in hand, drawable and leaving at least `SL_DEC`; passed over if not in hand; else the
  scan stops.  rem is decreased by each stretch's exact cost as it is taken; every way to the burn subtracts its own constant.
- **The burn** (`sl_burn`): exact for every rem from 82 to 8,000 (py65: 0 off of 7,918).
- The entries replace `ss_lq`, `ss_lf`, `ss_mv`; the budgets reproduce the old burns (py65: the old `ss_lq` 6,350,
  `ss_lf` 6,300, `ss_mv` 12 X + 10).  `x_busy` (the tail's or the foreground's drawing under way) sends the slot straight to
  its burn.  Placement: `s44/lxpad.sh` finds the bytes before the code (`LX_PAD`) for which no branch crosses a page and no
  record array does (`tools/lxcheck.py`).

### Exactness

| check | result |
|---|---|
| py65 (`tools/lxcal.py`, `lxpath.py`): every way through the slot, rem's account against the time | equal on every way (empty, busy, drawn, one image only, stop, ring and area 0, too big) |
| elkx (`tools/xcal.mjs`): 500 random ops of real hot images put in area 0 at idle slots | not drawn: 153 of 153 slots 6,821; drawn: **327 of 347 6,821, 20 at 6,819** |
| elkx, the game in real time (3,000 loops, `ESPAN`) | idle slots 6,821 (29 at 6,819, 7 at 6,823 of 7,577); column steps' 6,815/6,821 with some 6,817/6,823; lock h 168-360 |

The remaining two-cycle errors are a main-memory phase effect elkx shows and the py65 model does not, in some cell rows whose
columns cross a screen page; I compensated the common case (a crossing row, measured two cycles longer) and left the rest
(about 6% of drawn ops; the lock read is unaffected).  Not exact to the cycle, as the memo required: open.

### Why S2 draws almost nothing in the long slot

| [M] | |
|---|---|
| ops in hand at the long slot, the whole recording in real time | **drawn there 4,826 times, stopped 38,486 times (11%)** |
| why (the last op at each loop's start, 1,663 ops): both images eligible / a sheet image / clipped / out of band | 74% / 20% / 6% / 0.1% |
| eligible ops' cost in this kernel: p10 / median / p90 | **2,186 / 6,736 / 8,506 cycles** |
| what an idle slot leaves for an op (6,264 less one area's look, 869, less `SL_DEC`) | about 5,260 |

The memo costed the kernel by its bytes (1.15 x today's loops).  The bytes are about that (14 and 30 against 12 and 26), but
balancing the column step (a 16-bit image step: 20 cycles against today's 9; the screen's step and count) and the cell row
(the page split, the image's row by way up, both screen operands, the next cell row with its wrap: 312 against about 70) puts
the player's op at about 1.8 x today's, past what an idle slot holds.  **S2's net is negative**: 8,000 loops real time 24,230
fields and 35,707 cycles a loop (S1: 24,009, 35,350); whole recording, timing-neutral, 28,356 a loop against the bar's 27,724 (s43's
emulator): **-632 a loop**.  Two bugs were found and fixed on the way (an area passed over as a copy's duplicate was not
marked, so the tail drew it again; then a carry spoilt the mark): the figures are the fixed build's.

### The stop rule, and S4

S's net is under +200 a loop, so the brief says S4 (the small slots' units, sprites first).  **S4 was not built.**  With this
kernel an S+U op would have to be split across the long slot and the three small slots at a resumable point, in timed code
that the particles' calibration covers (`pcal`, `pslot_t`), and the median op (6,736) still needs the long slot's whole
budget plus most of the units; and S1's overhead (+469 a loop) is already over the margin the simulation gave S+U at 1.3 x.
Section 16 says what would have to change first.

## 15. Checks common to both stages, the bed, bytes

- **Timing-neutral identity.**  S1: identical to the installed build and to its control at all 115,570 loops (above).
  S2: identical to the installed build at all 115,570 loops; `free_cycles` **3,277,108,015 (28,356 a loop: +632 on installed, +580 on S1's control, +111 on S1)**.
- **The whole recording in real time** (PIC=5, `ESPAN`): S1 above.  S2: 316,100 fields; **17,207 pictures checked, 0 wrong**; every locked field `pal 29/712 exit 158/8`, lock h 168-360; the long slot drew an op in hand 4,826 times and stopped 38,486 times (11%); display ends that interrupted a tail batch 1,269; ring flushes 0.  Slot lengths: idle 6,819 in 234,502 fields, 6,821 in 6,907 (the per-area elkx stretch correction of the last build, +12, is 2 too many: SL_BQ should be 2 more; not re-run), column steps 6,815-6,825, vertical as installed; the lock read is unaffected.
- **The playfield bank** (`pf_hold`, the postponed step): the demo builds; `pftb` on S1's bank, 20,000 fields each, default,
  `KFIX=2` and `PFX0=255 PFY0=255`: 0 ring errors, 0 wrong pictures (3,999 compared each), every field locked
  `pal 29/712 exit 158/8`.  The world scroller (`world/worldtb.mjs`, 20,000 fields, its own engine fork, elkgame's sources
  unchanged): **0 wrong**, exit 0.
- **The bed** (`world/bed`, irq builds with `BEDC=1`: `tree-1b`, `tree-2b`; two main-mix seeds of 20,000 fields and
  `load16` of 10,000, against the installed `fg` baseline's four seeds of 50,000).  In irq builds the bed has no DESIGN
  rules, so every sprite-related wrong byte is class S (D, T, L and the holes are not told apart):

  | per 100,000 frames | fg baseline | S1 | S2 |
  |---|---|---|---|
  | wrong frames | 30,568 | 42,053 | 46,878 |
  | S (all sprite-related) | (D 4,737, T 12,370, L 17,116) | 40,893 | 45,884 |
  | lit (margins) | 3,025 | 3,117 | 2,524 |
  | BG / N1 | 0 / 0 | 0 / 0 | 0 / 0 |
  | completed a field (main mix) / with `--load max`, 16 objects | 0.767 / 1.449 | **0.588 / 0.954** | **0.456 / 0.832** |
  | latency median / p90 / max fields | 0 / 1 / 8 | 1 / 3 / 200 | 1 / 4 / 200 |
  | requests superseded | 1 | 9,696 | 14,618 (the long slot does not report `bd_done` for the ops it draws: a bed-build omission) |

  The S-class wrong bytes are short-lived (median 1 field, p90 4) and the bed counts thousands of requests superseded,
  so completions fall below today's: **the throughput requirement is not met.**  I did not find the cause in this phase;
  the candidates are the contract (a request is reported when the op that carries it is drawn, and a plot with nothing to
  draw is reported in its turn: the bed may expect otherwise) and the foreground's drawing of a full ring (the bed's ops
  come faster than the game's).  The latency (median 1 field) is the accepted trade.  L and the holes were not expected to
  fall before S3; T's share cannot be read from these classes.
- **Bytes.**  S1: the sprite bank's executor and record areas about 1,040 bytes of code and 210 of data (with the hot set cut
  by 1,260 bytes to 3,672: coverage 92.4%, installed 95.5%); low2 (the stub) 148 bytes of free main memory below the memo
  (low is 107 bytes shorter); the playfield bank 4 bytes more (6 free).  S2: the long-slot executor about 1,700 bytes more
  (code 1,330, the cost tables 192, its variables), the hot set 2,048 bytes: **coverage 81.3%**.
- **Installed images**: unchanged (md5s at the end as at the start: `s44/md5-start.txt`, section 17).

## 16. What the stages leave for review, and the risks for S3

- **The bar is not met by S or by what was built.**  S1 (tail only) costs +469 cycles a loop over the whole recording, like
  for like; S2 adds the long slot but it draws about 3% of the ops in hand.  The memo's case rested on two estimates that
  measurement has now replaced: the tail half's overhead (estimated -400 after trims; measured -469) and the kernel's cost
  (estimated 1.15 x today's loops; built, exact, about 1.8 x for the median eligible op, because balanced column and cell-row
  steps cost three to four times today's, not because of the bytes).
- **What would have to change before S4 is worth building**, in order of leverage:
  1. *A kernel near 1.2 x*: the column step's 16-bit image step disappears if no hot image straddles a page (`mksp.py` would
     pad whole images, about 700 bytes); the cell row's work could be done once an image (its first and last rows only
     differ); separate upright and up-down kernels save 2 cycles a byte (a second cost table, 96 bytes).  Estimate [E]: the
     median op from 6,736 to about 4,500, inside an idle slot.
  2. *The executor's 522 a loop*: the band work is needed only after a vertical step or for a cut record (both rare); the
     per-image reader copies eleven fields into the line loops' variables where it could patch the loops directly.
  3. *The erase from a drawn table* (not in the memo's plan): the old image's set-up and record exist only so that the
     interrupt can erase what it drew; an executor that keeps each slot's drawn image (section 2.6a's table, needed for S3
     anyway) could erase it without the foreground's set-up, about 500 foreground cycles a loop on 8,000 loops.
- **S3 risks** (the step ring, alive tracking, the L redraw), from what S1 and S2 showed:
  - the deferral hazards are not only the window's: the colour-table cache was one (fixed), and any other cache the set-up
    reads (the image key, `q_ks`/`q_kp`/`q_ka`; the views) must be checked for the same reason;
  - the ring and the redo are rare in real time but common in the timing-neutral run (ops pile up between its fields), so
    S3's per-op cost will weigh more there than in the game;
  - main-memory timing on elkx is not fully captured by the phase model (the two-cycle residue of S2); anything S3 adds to the
    long slot must be calibrated on elkx, not counted;
  - the bed (section 15) reports many requests superseded and short-lived S-class frames in the irq builds; its contract and
    the executor's reporting must be reconciled before its classes can be trusted as S3's gate.

## 17. Files (s44) and the end state

`build/min/stage/s44/`: `md5-start.txt` (installed images at the start; unchanged at the end), `elkgame-before/` (elkgame's
sources, unchanged), `elk/` (the private elkgame copy the playfield bank is built against), `proto/` (`apply_s.py`,
`ex.6502`, `low2.6502`, `lx.6502`, `lxcost.6502`, `lxk.tmpl`/`lxexp.py` unused), `bld.sh`, `lxpad.sh`, `p8k.sh`, `tn.sh`,
`full.sh`, `tools/` (`elkrun.mjs` with the record areas' busy test, `prof.mjs`/`ctx.py` with the tail's drawing as
foreground, `lxcal.py`, `lxpath.py`, `elkcost.py`, `lxcheck.py`, `xcal.mjs`, `xcal2.mjs`, `elig.mjs`, `dbg*.mjs`), trees
`tree` (installed), `tree-c`, `tree-1`, `tree-2`, `tree-1b`/`tree-2b` (bed variants), `images.md5`, runs `tn-1`, `tn-c`,
`tn-2`, `full-1`, `full-2`, `prof-1`, `prof-c`, `prof-2`, `bed-*.txt`, `bedlogs/`, `wtb/` (world scroller), `harness/`
(pftb against tree-1's bank).  Bed runs: `build/min/stage/w1/bed/runs/s44-*`.

## 18. The rethink (s45, 2026-12-04): where S1's cycles went, what removes them, and a verdict

Work area `build/min/stage/s45/`.  Nothing installed, nothing committed; installed images' md5s at the start
(`s45/md5-start.txt`) equal at the end.  **[M]** measured on elkx (or its timing-neutral variant), **[E]** estimate with its basis.
"TN" is the bar's measure: s43's timing-neutral emulator's `free_cycles` over the whole recording, per loop (installed 27,724).

### 18.0 The answer

**Build it, as design D below; the bar is reachable with margin, and the two numbers that sank S1 and S2 are now measured.**
- S1's +469 is fully accounted (18.1): 278 is the executor's dispatch, of which 119 is one copy loop (`xi_2`); 78 the ring; the
  set-up's record stores only 49.  None of it is the line loops (+4: the same code, run elsewhere).
- **S2's kernel was slow because it balanced everything, not because exact time is costly** (18.3).  On the Electron each
  main-memory access ends at a fixed 1 MHz phase, so its stretch depends only on its own gap since the last access.  A
  kernel that is today's loop plus counters on the rare data-dependent ways, with three shape branches balanced, is
  **exact to 4 cycles on elkx on every uninterrupted real-game span (1,393 of them) and costs 1.009-1.023x today's loops** [M].
  The lock tolerates about ±20 cycles.
- **Erasing from a table of what was drawn removes the old image's set-up from the foreground: 261 TN cycles a loop** [M,
  by ablation, the game's trace byte for byte installed's].
- **Expected net for D: +500 to +850 TN cycles a loop better than installed (27,724 → about 26,900-27,200); 8k about −1,400
  to −1,900 foreground cycles a loop** [E: the long slot's share is simulated from the measured workload, kernel and
  eligibility; the slot's own overheads are estimated].  Break-even needs the long slot to take only 9.5% of loop cycles;
  the simulation gives 36-50%.  Confidence: about 75% that D meets the bar, about 60% that it clears it by 300 or more.
- **The bed's shortfall is two things** (18.5): an artefact of the irq contract (16% of requests never reach the sprite bank
  and are never reported) and a real loop slowdown in S1 (8% in the main mix, 17% at `--load max`), which is S1's per-op
  overhead: 1,100 cycles an op at load max, 420 of it the ring copy.  D removes both.

### 18.1 S1's +469, cycle by cycle [M]

A private TN emulator (`s45/tnp/elkx`: s43's, with its per-PC profiler counting only the free cycles) profiled S1 (`s44/tree-1`)
and its control (`s44/tree-c`) over all 115,570 loops (`s45/tnp-1`, `tnp-c`).  Both `free_cycles` equal s44's to the cycle, so
the profiler changes nothing.  Labels are grouped by `s45/acct.py`; the sum is the measured difference to 0.1 cycle.

| component | TN cycles a loop | where |
|---|---|---|
| record write | +49 | the set-up's stores into `R_*,X` (+1 cycle a store), `q_all`'s record (`qa_1`), the redo test (`q_nrf`) |
| record read and dispatch | **+278** | `xi_2` 119 (eleven fields copied record → `x_*`), `xe_img` 53, `xe_run` 38 (the band, every tail), `xe_area` 34, `xr_1` 22, `xa_x` 7, `sp_exec` 5 |
| per-span set-up re-done in the executor | +4 | `x_span` +87 against `q_span` −87: the same prologue, moved; `xe_cut` (q_each's) ±4 |
| commit and redo | +37 | `onr_go` 27, `onr_ok` 18, less `object_needs_redrawing` 12 |
| context save and restore | +32 | `lw_ep` 27 (the epilogue, interrupts on), `sp_exec`'s free part 5.  The pushes and `lw_dr` run with I set: real time, not TN |
| the ring and op numbers | **+78** | `on_d` 31 (an op number unlike every `R_dn`), `op_d1/op_d2/op_l/op_c` 18 (copies), `on_1`, `on_n`, `op_new` 25 |
| hot-set loss | 0 within the +469 | (S1 and its control have the same hot set; the control's own cut cost +52 against installed) |
| everything else | −2 | the loops, the game, the interrupt's free part: unchanged |
| **total** | **+469.4** | `free_cycles` 3,264,306,773 − 3,210,061,273 |

So 356 of the 469 are the executor and its ring.  The line loops cost the same wherever they run, and the record stores are
cheap.

### 18.2 What today's foreground pays for drawing, by ablation [M]

Drawing is logic-free, so switching parts off must leave the game's trace unchanged.  Four builds of the installed sources
(`s45/abl.sh`, `tn.sh`), each traced byte for byte as installed (`s43/tn-i/tn.trace`), give each part's exact TN cost:

| switched off | TN cycles a loop saved |
|---|---|
| all line loops (`q_span` → RTS) | **1,892** |
| the old image's line loops | 934 |
| the old image: set-up and loops | 1,194 |
| ... so **the old image's set-up** | **261** (46% of the 560 of all set-up) |
| all set-up and loops | 2,452 |

(the old-image switch costs 5-7 cycles a new image itself; the figures carry that, about ±4.)  A design can save at most
1,892 + 261 = 2,153 a loop in the foreground; every overhead comes out of that.

### 18.3 The long slot: an exact kernel at today's speed [M]

**Why S2 was 1.8x.**  It made every path the same length and every gap between main-memory accesses even.  That is not
needed.  In elkx (and in s44's py65 model, `elkcost.py`), a main-memory access ends at a fixed 1 MHz phase: it costs 2 cycles
if the gap since the last access is even, 3 if odd.  So any data-dependent way changes the time by a constant, provided the
cost model counts how often it is taken, and provided no way's parity can leak past an empty stretch.

**K1** (`s45/k1/kt.6502` standalone; `s45/apply_k1.py` in the real bank): today's hot loops with:
- counters on the rare ways (`INC` in sideways RAM): the background byte (`BMI` to a stub; 2.8% of nonzero bytes [M,
  control profile: 0.8% upright, 16% up-down]), the screen's page step, its ring wrap, the cell row's ring wrap, the image's page
  step;
- the cell rows' shape branches balanced (`qu_nx`'s `CMP #8`, 5 cycles both ways; `qu_cell`/`qd_cell`'s first cell, 9 both
  ways);
- the cell row step made even (one `JMP P%+3`).  A column step is already parity-neutral (35 cycles less the loop's final
  untaken branch), so all-zero column segments are harmless.

`s45/k1/kdiag*.py` found these three by listing, for every pair of consecutive access sites, the gap parities seen.

| K1 cost model | py65 (800 random spans) | elkx (the real game, 1,393 uninterrupted hot spans, `s45/kana.py`) |
|---|---|---|
| a span | 58 + 136 r + 34 r·c + 12 b + 14 nz; up-down +10 r + 2 r·c + 2 b − 12 | the same to ±0.5 |
| per background byte / page step / cell-row wrap | +2 / +34 / +8 | +2 / +34 / +8 |
| per image read across a page (static per image) | (columns padded: 0) | +1.5 |
| residual | max 1.9, rms 0.26 | **max 3.8, rms 0.56; 79% exact, 99% within ±2** |
| against today's loops on the same spans | 1.016 | **1.009-1.023** |

(r cell rows, c columns, b bytes, nz nonzero image bytes.)  The 463 spans left out each carry +37,600 cycles: one interrupt.
The elkx measure is a private emulator whose `plog` also writes the time since a second PC (`s45/elkt/elkx`), on test banks
with the kernel and a timed window around each span (`kbld.sh`, `krun.sh`; `tree-k1e`, `tree-k0e`).  Every term but the
background count is static per whole image: a table of about 430 bytes (two cell-row cases per image), built by `mksp.py`.

**Eligibility** [M, `s45/ana/elig.py` on the logged spans against the installed hot set's index]: ops whose spans are all hot
and drawn whole are **87% of ops, 90% of loop cycles (8k); 73% and 78% (whole recording)**.  The rest are sheet images (5-6%)
and images clipped down (7-19%).  S2's 54-74% came from its stricter rule (`R_ii`) and a sample taken at loop starts.

**The slot's share** [E: `s45/ana/sim2.py`, s43's logged fields, ops at today's measured span times × 1.015, only eligible ops,
slot overheads 250-400 an op, 100-150 an image record, 150-300 a slot]:

| | 8k | whole |
|---|---|---|
| long slot of F+1 only | 41-45% of loop cycles | 36-40% |
| ... or, when F+1's slot is a step, F+2's if idle (shown at window F+2, as the tail of F+1 would be) | 51-56% | 46-50% |

Calibration: this simulator, given S2's own kernel and overheads, predicted 26% of ops where S2 drew 9%.  The difference was
eligibility (it ignored S2's rule; now measured) and the player's op cost in S2's kernel (6,300-6,800 against 5,361 free: sampled
at S2's stops, `s45/tools/stops.mjs`).  The player's op in K1 is about 3,700 + 400.  The overheads are the estimate.

### 18.4 Each direction priced

| direction | price, TN cycles a loop (+ is a saving) | basis |
|---|---|---|
| **no records: the tail resumes the plotter** | S1 already stores in place (record write +49).  What remains is `xi_2`'s copy: read `R_*,X` in `x_span` → about +95 | [M] +119 removed, about −25 to index [E] |
| **erase from a table of what was drawn** | **+261** (the old image's set-up), less a held-columns-and-rows test, about −15 | [M] ablation; [E] test |
| ... with per-slot double-buffered records (slot k's drawn and pending images, X = 2k + b) | the ring and op numbers, **+78**, less a commit-order queue, about −15.  No copy at load max | [M] / [E] |
| batch per loop | at most the context (32) and `xe_run`'s band (38); adds a field of latency to ops that today show at once | [M] upper bound; not worth it |
| draw only the difference (one pass over old ⊕ new) | maybe a quarter of the loops in the tail.  But a different picture: the background rule applied once, not twice.  Free in the slot anyway | [E]; not recommended |
| **K1 in the long slot** | 0.36-0.50 × 1,892 = **680-950** | [M] kernel, eligibility; [E] share |
| cheaper tail work (`lw_iq`, the thunk) | about 0: those run with I set, not free time | [M] profile |
| fourth bank | buys back the hot set: about 4 a loop per 100 bytes (the control's +52 for 1,260) | [M] rate |
| L redraw from the drawn table (the bed's biggest class) | −50 to −120 if in the tail; less in the slot's leftover after a step | [E] |

### 18.5 The bed's completions shortfall [M]

`s45/bed/bedwhy.py` (bedrun with each request classed by whether its `plot_object` reached `sp_po`), on the same seeds and fields:

| | fg main s101 | S1 main s101 | fg load16 | S1 load16 |
|---|---|---|---|---|
| loops in the run (20,000 / 10,000 fields) | 3,080 | 2,844 (−8%) | 1,559 | 1,288 (−17%) |
| requests made, a field | 0.781 | 0.699 | 1.449 | 1.175 |
| requests that never reach the sprite bank (dry plots, unchanged skips in the game bank's `plot_object`) | 2,462 (16%) | 2,202 (16%) | 2,543 | 2,147 |
| ... completed | all (the driver reports after `plot_object`) | **none** | all | **none** |
| requests that reach it, completed | all | all | all | all |

- **Artefact:** in irq builds nothing reports the requests that `plot_object` settles without the sprite bank, so they show as
  superseded and the latency tail reaches 200.  The contract must report them in their slot's turn.
- **Real:** S1's foreground is slower, and `--load max` magnifies it.  A profiled pair at load16 (`bedprof.py`,
  `s45-prof-*-load16`) gives **+1,100 cycles an op**:
  - the ring copy 420 (every op begins before the last is drawn, so every op is copied);
  - the executor 256;
  - op numbers 114;
  - the stub 67;
  - the bed's hook 60;
  - redo and foreground drawing of a full ring 139.

D has no copy and no op numbers, and skips the old image's set-up.  Its per-op cost is under today's [E], and the contract fix
removes the artefact.

### 18.6 Design D

- **Foreground:** Exile's calculations as today; **the new image's set-up only** (its zero-page reads unindexed: plotter_x is
  always 0 there), writing slot k's pending record `R_*,(2k + 1 − b_k)`, with its K1 cost from the table when hot and whole.
  The commit: redo if a field moved the window during the set-up (S1's rule and clamp); append k to a 16-entry queue; set
  `LW_DQ`.  A new op for a slot whose pending op is undrawn takes its record back (one store) and rewrites it.  That pending
  image was never shown, so superseding it is legitimate.
- **Long slot (I set, exact):** after its step, take queued ops in order whose bound fits.  For each: erase the drawn record if it
  is still wholly held; draw the pending one with K1; flip b_k.  Subtract the exact cost (static + 2·background +
  counted ways), then burn the rest exactly (S2's `sl_burn`, exact for 82..8,000).  No main memory but the screen and one sync
  read.
- **Tail (I clear):** everything still queued that F+2's slot will not take (its job is known in the tail), with today's
  loops reading the records in place.  The drawn table erases, cut to held columns and rows (`xe_cut`'s code).
- **Kept from S1:** the stub in low2, interrupts on after the drawing, `pf_hold`, `ct_used` (now scanning drawn and pending
  records).

TN estimate against installed, a loop:
- **Gains:** +261 old set-up [M], +680 to +950 slot [M kernel, E share].
- **Costs:**
  - record stores and cost lookup −50 [M/E];
  - commit −37 [M];
  - queue −15 [E];
  - tail dispatch without `xi_2` −80 to −100 [M scaled by the tail's share];
  - held test −15 [E];
  - context −20 [M scaled];
  - hot set, about 1,900 bytes: −78 [rate M], recoverable through the fourth bank;
  - L redraw −50 to −120 [E].
- **Net: +500 to +850.**  On 8k, the same terms (loops 3,671, set-up about 1,100, overheads about 1.6x) give about **−1,400 to
  −1,900 foreground cycles a loop, about 0.12-0.16 fields a loop** [E].
- **The robustness that S was missing:** with no long slot at all, D is at about −90 to +20 against installed (tail only).
  So the slot's share only has to reach about 10% where S2's case needed its kernel to be right at 1.15x.

### 18.7 Staged build plan, each with a stop rule

1. **D1, tail only** (per-slot records, drawn-table erase, queue, lean executor; the bed's contract fix).
   - Gate: TN identity; pictures at PIC=5, 0 wrong; raster; bed completions per request made equal to fg's.
   - Expect TN 27,724 ± 100.  **Stop if TN is more than +250 over installed**: the tail side would then be twice its estimate.
2. **D2, K1 in the long slot** (cost tables in `mksp.py`, exact accounting, `sl_burn`, `xcal` on elkx: every slot its length
   within ±4).
   - Measure the slot's share of ops and loop cycles over the whole recording in real time.
   - **Stop if the slot takes under 15% of loop cycles, or TN is not at least 200 under installed.**
3. **D3, deferral to F+2's idle slot, the step ring and fold (H2, H4), the L redraw.**
   - Gate: the edge test with a DESIGN oracle, the bed's classes at 0, latency p90 ≤ 2.
   - **Stop if TN loses more than half of D2's margin.**
4. **D4 (if the margin is under 300): the fourth bank** takes the particles' code or the sheet's data, and the hot set returns.
5. Install only after the whole gate of section 10 passes on the final tree.

### 18.8 Files (s45)

- `md5-start.txt`;
- `tnp/elkx` (TN, free-cycle profile), `tnp.sh`, `tnp-c/`, `tnp-1/`, `pcattr.py`, `acct.py`;
- ablations: `abl.sh`, `tn.sh`, `tree-{n,b,a,z}`, `tn-{n,b,a,z}`;
- K1: `k1/` (`kt.6502`, `ktime.py`, `kdiag*.py`), `apply_k1.py`, `kbld.sh`, `krun.sh`, `kana.py`, `elkt/elkx`,
  `tree-k1e`, `tree-k0e`, `k-k1e/`, `k-k0e/`;
- simulation: `ana/` (`sim2.py`, `elig.py`, `runs.sh`, `s2chk*.py`);
- S2's stops: `s2cal/`, `tools/stops.mjs`;
- the bed: `bed/` (`bedwhy.py`, `bedprof.py`; runs `build/min/stage/w1/bed/runs/s45-*`).

## 19. Design D, stage D1: the tail only (s46, 2026-12-04)

Work area `build/min/stage/s46/`.  Nothing installed, nothing committed anywhere; the installed images' md5s at the start
(`s46/md5-start.txt`) equal at the end; elkgame's sources unchanged (`s46/elkgame-before.md5` against them at the end).  The
patch is `s46/proto/apply_d.py TREE 1 HOTCUT` on a copy of the installed sources (`s46/tree`, which rebuilds the installed
images byte for byte); `s46/bld.sh NAME STAGE HOTCUT [BEDC]` builds a tree.  The final D1 tree is `tree-1p` (hot set 3,722 bytes:
cut by 1,450; coverage 91.3%, installed 95.5%); `tree-1` and `tree-1o` are its first two forms.

### 19.1 What was built

- **Per-slot records in world terms.**  Two records a slot (32 entries, `R_*` in `sp/dx.6502`): the drawn one (`2k + D_b`) and
  the pending one.  A record holds the rectangle's first byte column in the world (low byte), its first line in the world
  (13 bits), its lines, its image row, columns, stored column, rows, kind and (sheet) pair and colour table.  The set-up reads
  nothing of the window: Exile's view (P_V*, a consistent snapshot by SP_GEN) gives world coordinates directly, so the set-up's
  window reads, ring address (`q_cb`, its 80-byte table), band test and `fl_seq` redo are gone, and with them S1's whole commit
  protocol (op numbers, ring copies, the redo and its clamp).
- **The old image is not set up.**  `object_needs_redrawing` (now in `sp/dx.6502`) sets `D_e` (take the drawn record off) when
  Exile's plotter would have taken the old image off, or when the op is Exile's strip; it sets up only the new image, into the
  pending record.  For a strip the full clip is kept before Exile's strip sums (`q_sv`) and set up instead, so the drawn record
  is always the whole visible image (this is also the drawing half of H2m's fix).  Exile's own logic still runs unchanged.
- **The commit without SEI.**  The foreground owns slot k from storing k in `fg_busy` to storing &FF there; the executor never
  touches an owned slot (it stops the queue there for that tail).  `D_c,k` set iff k is in the 32-entry queue (each side keeps
  that), so the queue never holds a slot twice.  A new op for a queued, undrawn slot rewrites its pending record (never shown)
  and ORs into `D_e`.
- **The lean tail executor.**  `sp_exec` (s44's context save, interrupts on, low2's I-clear epilogue) takes the queue in order:
  per slot the drawn record off (cut), the pending one on (cut), `D_b` flipped, the old drawn record emptied.  Each image is cut
  to `cl_x`/`cl_w` and, by class, to the rows held now and after the prepared vertical step (`LW_XD`, &2F04: sp_field writes the
  step's lines, low2's tail-less field writes 0).  A hot image wholly inside goes straight to its first cell (`xi_f`, no
  `x_span` re-derivation); anything else column by column (`xe_cut`).  The colour-table cache keeps any table a live record uses
  (`ct_used` scans all 32 entries; sixteen tries at most).
- **Kept from S1:** low2 (moved to &29B0: 16 bytes more room; the cold area did not move), `pf_hold` and the postponed step,
  the line loops renamed `x_*`.
- **The bed's contract fix.**  `world/bed/driver.6502` / `mkbed.py --post NAME` (default off: the fg driver is byte for byte as
  before) call the sprite bank's `sp_bdr` after every `plot_object`: a plot that drew nothing (a dry plot, an unchanged object,
  one `sp_po` settled without an op) is reported now if its slot has nothing queued, else it rides with the queued op (`D_bs`).
  Completions now equal requests made.

### 19.2 Measured

| [M] | installed | **D1 (`tree-1p`)** |
|---|---|---|
| timing-neutral trace, whole recording | (s43 `tn-i`) | **byte for byte installed's at all 115,570 loops** (also `tree-1`, `tree-1o`) |
| ... `free_cycles` | 3,204,069,689 (27,724 a loop) | **3,232,924,647 (27,973: +250)**; `tree-1` 28,002 (+278), `tree-1o` 27,984 (+260) |
| 8,000 loops real time: fields; fg + tail cycles a loop | 23,350; 34,410 | 23,734; 34,875 (not like for like after loop 4,456) |
| whole recording, real time: pictures | 15,858 checked, 0 wrong | 14,719 checked, **844 wrong** (4,950 bytes; 579 gap bytes not zero in 138); the first at loop 3,353 (open: 19.4) |
| ... raster, lock | every locked field `pal 29/712 exit 158/8`, h 168-360 | every locked field `pal 29/712 exit 158/8`, lock h 168-360; slot lengths as installed by kind |
| ... display ends that interrupted a tail batch | | (tail-drawing fields: 67,146 slots drawn by the tail over 323,191 fields) |

Where the +250 goes (free-cycles profile `s46/tnp-1` of `tree-1` against S1's same-hot-set control `s45/tnp-c`, +226 there,
`s45/pcattr.py --diff`): the per-image prologue `xi_c` +147 against the set-up's row work `q_wk` -118 and its window/band work
(`q_in0`, `q_wn`, `q_all`, `do_the_plotting`) -64; `x_span` and `q_span` the same work moved (+88 / -87); the tail's run set-up
`xe_run` +61 and band `xr_b` +25; `xi_k` +45, `xi_r` +39; the queue and slot (`xs_1`, `xr_1`, `xe_slot`, `xi_0`) +93; the
commit (`on_*`, `dp_new`) +75 against S1's -6; the epilogue `lw_ep` +27.  The gain the memo priced (the old image's set-up,
+261) is all there: `q_have`, `q_j1`, `q_up`, `q_blit` are 147 lower.  `tree-1o` (no band work without a vertical step; a fast
column test) and `tree-1p` (hot images wholly inside straight into their first cell, 190 more hot-set bytes) took 28 off.

**Stop rule (TN more than +250 over installed): not tripped, at the line** (+249.7).

### 19.3 The bed (`baseline.sh s46-d1 20000`: the same seeds as the fg baseline, 20,000 fields a main seed, not 50,000)

| per 100,000 frames | fg baseline (50,000 fields a seed) | **D1** |
|---|---|---|
| main mix: wrong frames | 30,568 | **26,799** (S 25,977: there is no DESIGN for irq builds, so D, T, L are all S) |
| ... lit (margins) / BG / N1 | 3,025 / 0 / 0 | 1,289 / 0 / 0 |
| ... completed a field (made) | 0.767 | **0.745 (0.745): lower** (the bed's foreground runs fewer loops; every request made is now completed) |
| ... latency median / p90 / p99 / max | 0 / 1 / 4 / 8 | 0 / 2 / 5 / 36 |
| `--load max`, 16 objects / 8: completed a field | 1.449 / 1.312 | **1.454 / 1.350** (p90 3, max 9) |
| osc / hfast / vert / part / follow / still: wrong frames | 64,392 / 56,847 / 39,818 / 21,873 / 24,309 / 16,297 | 52,687 / 76,219 / 44,865 / 28,130 / 38,574 / 9,469 |

The persistence of the S bytes is short (main mix median 1, p90 3 fields).  T as fg had it is gone (nothing is drawn beside the
display) except where a tail batch runs past display end and is shown half done: the bed's ops come in batches (several objects
change a loop), so its tails are long and that is common, worst with the largest sheet images (hfast, completions 0.475).  L
and the holes remain, as D1 was to leave them (D3's).

### 19.4 Open: an image part missing in the whole recording

The whole recording in real time (`full-1p`, `full-2`) shows wrong pictures that no shorter run did (2,000-3,000 loops: 0 wrong).
The first, at loop 3,353 in both builds, is 8 bytes of slot 15's image (one column of one cell row) absent while the window is
still, and it stays.  Slot 15's ops there alternate an erase-only op and a draw (`s46/s15a.txt`).  S1's executor passed the same
check (17,374 pictures, 0 wrong), so the fault is D1's: one of its cuts (columns to `cl_x`/`cl_w`, rows by class before and
after a prepared vertical step) or the strip's full-clip path draws or takes off less than the ring holds.  Not found; it must be
before any install.

## 20. Design D, stage D2: K1 in the long slot (s46, 2026-12-04)

`proto/apply_d2.py` on a D1 tree; the final D2 tree is `tree-2` (hot set 1,522 bytes: cut by 3,650; coverage 69.1%).

### 20.1 What was built

- **One K1 kernel for the tail and the slot.**  s45's K1 (counters on the background byte, the screen's page step, the ring
  wraps, the image's page step; the cell rows' shape branches balanced; the cell row step even) became the tail's own hot loops,
  cells and next cell row (`proto/k1-*.txt` into `sp/loops.6502`, `sp/plot.6502`); the slot adds only a prologue (`lk_img`, first
  cell's wrap balanced: `WRAPB`).  Two of K1's counted ways leaked parity on the model (the page step 32 or 34; the cell row's
  wrap): their extra is now even (36; 10).  No hot image's column crosses a page (`mksp.py` pads).
- **Exact accounting by a model, checked on elkx.**  `proto/dlcal.py` runs the slot on py65 with the Electron's main-memory
  timing (s44's `elkcost` rules).  Every hot image's static kernel cost is linear in its shape with integer terms on that model
  (224 + 136 r + 34 r W + 12 W H + 14 nz; up-down -16 + 14 r + 2 r W + 2 W H: residual 0 over all images, all eight first-line
  places); `dlcal tables` writes them per image and way up, and a cell row more by columns and way up.  The counted ways'
  units: background 2, page step 36, ring wrap 10, image page step 16.  The scheduler's constants (each way's: the ends, a way
  that draws one or both images, the passes over) are solved from random queues until every way is exact (`dlcalib.sh`:
  "exact" over 219 samples); `dlcal check` finds every branch across a page in the slot's code and `dlpad.sh` places it.
  Three mistakes the model caught on the way: an unsigned fit test that let a too-large op overrun the slot by 65,536 cycles; a
  stale index past a table's page (+1); and calibrating against the installed slot burn instead of D1's (`KP_LP` 226, after
  `pf_hold`), which showed on elkx as a constant +10.
- **On elkx the slot is exact** (`tools/dlx.mjs`: random ops of real images in the queue at idle slots, every way: **0 of 100-200
  not 6,821**), and a 3,000-loop real-time run gives the installed build's slot lengths by kind (idle 6,821; column steps
  6,815/6,821; vertical 6,817-6,823), every locked field `pal 29/712 exit 158/8`, lock h 168-344, 461 pictures 0 wrong.
- **The executor** (`sp/dl.6502`): the slot's budget as the old burn's; a look at each queued op in a fixed time per way (each
  image: whole hot, in the window's columns and in the rows every class holds; its static cost and bound from the record, which
  the foreground's set-up fills from the tables: `R_sl/R_sh/R_bl/R_bh`); drawn if its bound fits; ops it cannot take are passed
  over (left queued for the tail; a taken op's queue place is filled from the head); rem less each way's constant, the images'
  static costs and the counted ways; the rest burnt (s44's burn, exact for 82..8,000).  Step slots with too few units for a look
  keep the old burn (`SL_XMIN`).  `x_busy` (the tail drawing, a display end in it) sends the slot straight to its burn.

### 20.2 Measured

| [M] | installed | D1 | **D2 (`tree-2`)** |
|---|---|---|---|
| ops drawn by the slot / by the tail (3,000 loops real time) | | 0 / all | **198 / 2,007 (9%)** |
| the slot's share of drawing cycles (8k profile: the slot's kernel `lkdrw` against all drawing) | | | **about 290 of 3,700 a loop: 8%** |
| timing-neutral trace | | identical | **byte for byte installed's at all 115,570 loops** |
| ... `free_cycles` a loop | 27,724 | 27,973 (+250) | 28,226 (+502: free_cycles 3,262,134,753) |
| 8,000 loops: fields; fg + tail a loop | 23,350; 34,410 | 23,734; 34,875 | 24,029; 35,337 |
| whole recording real time: pictures; raster | 0 wrong; locked | 14,719 checked, **844 wrong** (4,950 bytes; 579 gap bytes not zero in 138); the first at loop 3,353 (open: 19.4) | 16,017 checked, **395 wrong** (the same fault as D1's, 19.4); every locked field `pal 29/712 exit 158/8`, lock h 168-360 |
| slot lengths (whole recording, espan) | 6,821 idle | as installed | as installed by kind over 309,702 fields: idle 6,821 x220,723; column steps 6,815/6,821; vertical 6,817-6,823 |

**Stop rule: tripped.**  The slot takes about 8% of loop cycles (rule: stop under 15%), and TN is not 200 under installed.

### 20.3 Why the slot draws so little [M]

A log of every op the tail drew (2,000 loops, `s46/xs.txt`) classed by the slot's own rules:

| ops the tail drew, 1,544 | |
|---|---|
| an image not a whole hot image (most of them cold: the hot set is 1,522 bytes, 69% coverage) | 772 (50%) |
| whole, but too big for an idle slot | 662 (43%): their bounds median 5,554, p10 4,770, p90 6,396 |
| whole and would have fitted (the next slot a step, or `x_busy`) | 110 (7%) |

- **The ops are bigger than the memo's case.**  The memo priced the player's op in K1 at about 3,700 + 400; on the model the
  common ops here are two images of about 2,230-2,570 each (3 or 4 byte columns by 20-22 lines) plus about 330 of bound (the
  background and page-step worst cases), so an op needs 4,800-5,500 before overheads, against an idle slot's 6,136.
- **The slot's own costs are about three times the memo's.**  A drawn two-image op costs 1,068 cycles of the slot beyond its
  images (two fixed-time looks about 440, accounting 210, the op's end 150, the queue and ways 150, the fit 100); with the
  150-cycle margin for the burn that is 1,218, against the memo's 250-400 an op and 100-150 an image.  A fixed-time look cannot
  branch on the record, so every test is carried; computing the static cost in the set-up instead took about 300 off.
- **What would fit** (from the same log): with these ops and the hot set as it is, overheads of 1,000 / 800 / 600 / 400 would
  let 14% / 18% / 24% / 32% of the tail's ops fit an idle slot (budget 6,086).
- **Bytes.**  D2 needs about 2,100 bytes more than D1 (the slot's code about 1,100, its tables and the records' cost fields
  about 520, the foreground's cost set-up about 150, alignment); the bank had none, so the hot set fell from 3,722 to 1,522 bytes
  and half the ops lost the slot because an image is cold.  This is what the plan's D4 (the fourth bank) is for, but the plan
  puts it after D3.

### 20.4 What was not built

- **D3** (deferral to F+2's idle slot, the step history for H2/H4b, the L redraw) and **D4**: the D2 stop rule tripped.
- The edge test with regenerated symbols (a D3 gate) was not run.
- No bed run of D2 (no BEDC variant: it would need the hot set cut further).


## 21. The end state (s46)

- **Stop rule tripped at D2** (the long slot takes about 8% of loop cycles; TN +502, not 200 under installed).  D3 and D4 not
  built.  Not ready for the install gate: besides the stop rule, both stages fail the whole-recording picture check (19.4).
- **What D1 showed that stands:** world-term per-slot records and the drawn-record erase work as the memo said (the old image's
  set-up is gone from the foreground, the commit needs no SEI and no redo), and the tail-only half costs +250 (at the stop line),
  against S1's +521.  The bed's contract fix makes completions equal requests.
- **What D2 showed:** K1 can be made exact on elkx (every way of the slot 6,821 to the cycle; whole-recording slot lengths as
  installed), but with the ops this game draws (two images of 2,200-2,600 cycles each) the idle slot's 6,136 holds few of them once
  the exact-time look, accounting and worst-case bound (about 1,550 together) are paid, and the bank has no room: the hot set falls
  to 1,522 bytes and half the ops have a cold image.  What would change the verdict: a fourth bank first (the hot set back), and a
  look of a few hundred cycles (at 600 of overhead 24% of the tail's ops would fit, at 400 32%).
- Installed images' md5s at the end equal the start's (`s46/md5-start.txt`); elkgame's sources unchanged.  Nothing committed.
- **Files** (`build/min/stage/s46/`): `md5-start.txt`, `elkgame-before.md5`, `bed-before/` (the bed's files before the
  default-off `--post` hook and `BED_SDUMP` debug dump); `proto/` (`apply_d.py`, `apply_d2.py`, `dx.6502`, `dl.6502`, `dlk.6502`,
  `k1-*.txt`, `dlcal.py`, `dlcost.6502`, `low2.6502`); `bld.sh`, `dlpad.sh`, `dlcalib.sh`, `tn.sh`, `tnp.sh`, `p8k.sh`, `full.sh`;
  `tools/` (`elkrun.mjs` with D's busy test, `prof.mjs` with the slot's context, `ctx.py`, `dlx.mjs`); trees `tree` (installed),
  `tree-1`, `tree-1o`, `tree-1p` (D1), `tree-1pb` (D1 for the bed), `tree-2` (D2); runs `tn-1*`, `tn-2`, `tnp-1`, `prof-1*`,
  `prof-2`, `full-1p`, `full-2`, `share2/`, `xs.txt`, `xb*.txt`, `s15a.txt`.  Bed: image set `w1/bed/s46-d1`, runs
  `w1/bed/runs/s46-d1-*`.

## 22. D1 finished (s47, 2026-12-04): the picture bug, the L job, display ends, the trims

Work area `build/min/stage/s47/`.  Nothing installed, nothing committed anywhere.  The installed images' md5s were taken at the
start (`s47/md5-start.txt`) and checked at the end (section 26); elkgame's sources are unchanged (`s47/elkgame-before.md5`).
The patch is still one script on a copy of the installed sources: `s47/proto/apply_d.py TREE 1 HOTCUT` with `proto/dx.6502`
(the executor) and `proto/low2.6502`; `s47/bld.sh NAME 1 HOTCUT [BEDC]` builds `tree-NAME`.  D1 as s46 left it is kept as
`proto-d1/` (`bldp.sh`).  The final tree is **`tree-17`** (hot set 3,062 bytes: cut by 2,110; `tree-17b` is its bed variant).

### 22.1 The picture bug (D1's 844 wrong pictures): two faults

**First: H2 made common.**  The loop-3,353 case (slot 15, column 1,250) traced with a private elkx (`s47/elkw/elkx`: a 1M-entry
store log and `plog2`, a multi-PC logger with the raster position):
- slot 15's drawn record held 8 columns (`e0`-`e7`), drawn when they were all in the window;
- the window moved left: `e3`-`e7` left the ring, then `e2` (field 10,096: zeroed by the strip);
- the window came back: `e2` re-entered at field 10,297, rendered from the map, with no image;
- Exile's strip op for the unchanged object then came, which D1 turns into *erase the whole drawn record, draw the whole
  clip*.  The erase was cut to the columns the ring holds now, so it exclusive-ored the image into fresh map bytes in `e2`,
  and the draw took it off again: `e2` stayed empty for good.

That is the edge test's H2 (and, for rows, H4b): the erase trusts a column that left and came back.  The foreground plotter has
the same hole, but rarely meets it; D1 met it on every strip op (an erase and a draw of everything, where Exile draws a strip).

**Second: the fast path drew past the cut.**  With H2 fixed, the whole recording still had 144 pictures with sprite bytes in
the gap cells (575 bytes, and once light in the margin).  `xi_f` (s46's "a hot image wholly inside goes straight to its first
cell") tested that no column was passed over at the left (`x_sk = 0`) but drew `R_n` columns, not `x_nc`: an image cut at
cl's right end was drawn whole, into the column about to leave, after the playfield had zeroed it (traced: field 95,904, a
column zeroed at 95,902 written again two fields later).  Fix: `x_n8 = 8 x x_nc`.

**Fix of the first: the ring kept consistent with the drawn records (the L job, 22.2), the drawn record always taken off.**
With every drawn record on the screen in exactly the cells the executor's cut holds, the erase (cut the same way) removes
exactly what is there, whatever the window did in between.  Exile's "take the old image off" flag no longer decides the
erase: a drawn record is always erased (it is exactly what the ring holds of it), so a record Exile thinks gone (its game bank
plotted the object dry) cannot be left behind.

**Result:** the whole recording in real time, 0 wrong pictures on every build after the two fixes (`full-6`: 17,033 checked;
`full-14`: 15,746; `full-15`: 16,166; `full-17`: see 24), 0 gap bytes, displayed pictures all right.

### 22.2 H2, H2m, H4b, H4m and L: the L job

**What it is.**  After the steps since the last tail, the executor draws, before any op, the newly entered cells of every drawn
record: the column the long slot's step brought in, and for each 2-line vertical step the sixteen lines its class's band
gained.  The steps: `sp_field` keeps the step it prepared last time (`xl_px`: made by a long slot since, exactly once, even
when display ends postponed it) and the tail's own vertical step (Y); `xl_mk` (sp_field, interrupts off, about 150 cycles when a
step was made) works out, in 8-bit world terms, the entering column and each strip (its class and first line), dropping the
long slot's strip when the tail's own step moved the same class back.  The executor (`xl_run`) draws through the existing
column-by-column cut (`xe_cut`) with one more clamp: in L mode each column keeps only the job's rows (the whole band for the
entering column; the strip for a moved class; nothing else).

**The invariant.**  Every drawn record is on the screen in exactly `rect ∩ C`, where C is the executor's cut (the columns both
windows hold, each class's rows now and after the prepared step).  Draws and erases use C; a step removes cells (they leave or
are rendered again) and the L job adds the cells that entered and are in C; cells about to leave by the prepared step are
destroyed by that step.  So the erase of a drawn record is exact: H2, H2m, H4b, H4m cannot happen.  The step history the brief
suggested is not needed: the drawn records are kept up to date instead.

**The drawn list.**  `D_l` holds the non-empty drawn records (entries), `D_lp` each slot's place: kept by `xe_slot` at each op
(15 cycles).  Records are dropped (emptied, out of the list) when the window comes back to one that was wholly out (the column
brought in is its first, moving right, or its last, moving left; or its lines 256 away): its object may have been plotted dry
by the game bank meanwhile, and nothing of it is on the ring.  The L job is done only if a drawn record meets it (a quick scan
at the executor's start: otherwise no bands are worked out and nothing is drawn); the scan is not in `sp_field`, where it made
an interrupt overrun its field once in the edge test (field 2,668, a late display: N1).

**What L does not do.**  A drawn record is Exile's clip: the part of an object outside Exile's view when it was plotted is not
in it, so it appears only at the object's next plot, as with the foreground's drawing.  Whole-image records (the object's
rectangle unclipped, cut by the executor) were built and measured (`tree-10`, `tree-11`): the bed's S class halved, but **TN
+935 and +804** (most edge objects then miss the fast path and every column step hits them) and bed throughput fell 5%;
dropped.  The one-field lag of a newly entered column (the long slot renders it, the window shows it, the tail draws its part
of the image) is by design: the bed counts it as SL (22.5).

### 22.3 T: display ends during a tail batch

The tail's time to display end is predictable from what the playfield's tail did, and the ops' costs from their records:
- **The tail's time** (`xb`, 64-cycle units): `sp_field` sets it from Y and X (no step 171, a step prepared 156, a map square
  134, the tail's own vertical step 42), a tail with no `sp_field` 179.  Measured on elkx at `sp_exec` over 3,000 loops: from
  11,498-11,942 cycles (nothing) to 3,884-6,050 (the tail's vertical step); the units leave about 600 cycles of margin.
- **An op's cost** (`xr_cost`, `xr_ci`): measured on the bed (797 uninterrupted ops, least squares): an image 500 cycles and 26.5
  a byte hot, 614, 62 a column and 52.5 a byte from the sheet.  The model (hot `8 + n (h/2 - h/16)`, sheet
  `10 + n (h - h/8 - h/16 + 1)`, kept per record in `R_cs`) is within 0.85-1.17 of the time for 80% of ops (game: p50 1.02).
  It is worked out only when the time is short or another op is queued.
- **The rule:** an op whose cost exceeds the time left waits for the next tail (with those after it); an op bigger than any
  tail (≥ 150 units, 9,600 cycles) is drawn at once, since it is shown half done whenever it starts.  After a display end in
  the middle of an op (`LW_PRE` changed), the drawing goes on in the next field's time, less that op's cost.

**Measured.**  Whole recording in real time, display ends that interrupted the tail's drawing: **625** (`full-17`; 792 in
`full-14`), against 1,137 for S1 (D1 did not count them); in a 20,000-loop log, 99 of 142 were ops of 150 units or more and 3 were the L job.  In the
bed, the ST frames that remain are ops bigger than a tail: in "still" all but one of 125 interrupted ops (`dbg/b2.log`); the
largest sheet images (16 x 32, 8 columns x 32 lines, two images an op) take 25,000-30,000 cycles, more than a field.  Without
a second buffer such an op is seen half done on at least one frame.  An earlier rule that let big ops start only at a tail's
start cost the bed 6-12% of its throughput (hfast 0.413 against 0.475) and was dropped.

### 22.4 Trims and bytes

- **Bytes are what cost.**  D1 with its hot set cut by 2,400 instead of 1,450 (`tree-d1c`, D1's code unchanged): TN +348
  against +250.  So **a hundred bytes of hot set are about 10.5 TN cycles a loop**; the code of 22.1-22.3 is about 900 bytes.
  At the same hot set (`tree-6`, cut 2,420) this build was only 21 cycles a loop over D1: its cost is its bytes.
- **`sp_init`, `po_init`, `kp_init` and `st_swap` in main memory** (`SPLOW`, &2800-&29AF, 332 bytes; they run at a jump or at
  Exile's strip only): the sprite bank's build saves `build/sp/SPLOW.bin` and the game's `layout.6502` includes it below low2;
  cold free 15 bytes.  285 bytes back to the hot set.
- **Bands worked out once a `sp_field`** (`xr_nw`), not at every tail; the per-record cost cached (`R_cs`); the fast path's
  address arithmetic (`xi_f`) shortened.
- Not trimmed: the per-image prologue (`xi_f`, `xi_c`, `xi_0`: about 280 cycles an image) is the set-up's row work moved, and
  the epilogue (`lw_ep`) and the queue are D1's design.

## 23. Measured: timing-neutral, 8k, the whole recording

| [M] | installed | D1 (`s46/tree-1p`) | **final (`s47/tree-17`)** |
|---|---|---|---|
| timing-neutral trace, whole recording | (s43 `tn-i`) | identical | **byte for byte installed's at all 115,570 loops** |
| ... `free_cycles` | 3,204,069,689 (27,724.3 a loop) | 27,973 (+250) | **3,238,836,007 (28,024.9: +300.6)** |
| hot set; coverage | 5,172 bytes; 95.5% | 3,722; 91.3% | **3,062 (2,862 used); 88.5%** |
| 8,000 loops real time: fields; fg + tail a loop | 23,350; 34,410 | 23,734; 34,875 | 24,034; 35,198 (fg 30,278 + tail 4,920) |
| whole recording real time: pictures | 15,858, 0 wrong | 14,719, **844 wrong** | **16,834 checked, 0 wrong; 0 gap bytes; displayed 841, 0 wrong** |
| ... raster | every locked field `pal 29/712 exit 158/8` | the same | **every locked field `pal 29/712 exit 158/8`; lock h 168-360** |
| ... slots below the window | idle 6,821; column 6,815/6,821; vertical 6,817-6,823 | as installed | **as installed by kind** (idle 6,821 x242,392; 1,171, 1,273 four ways, 1,235, 316/444) |
| ... display ends that interrupted the tail's drawing | | (S1: 1,137) | **625** (0.20% of fields); ops 55,196; L draws 573, records dropped 241 |
| ... stores into low's or the cold area's code | 0 | 0 | 0 |

The 8,000-loop real-time figures are not like for like (the games part at loop 4,456).  On the way (whole recording, TN a loop over
installed): `tree-1` (first L job) +421; `tree-6` +369; `tree-9` (sp_init in main memory) +342; `tree-10`/`tree-11` (whole-image
records) +935/+804; `tree-14` +316; `tree-15` (cost clamped to the window's columns, L draws charged) +342 for no fewer
interruptions (791 against 792), so not kept; `tree-17` (14 with the shorter fast path, bytes from 15) **+300.6**.

## 24. The gate (tree-17; logs `s47/gate-17/`, `full-17/`, `tn-17/`, `prof-17/`, `wtb/`)

- **Timing-neutral**: identical to installed at all 115,570 loops; +300.6 a loop (23).
- **8k profile**: 24,034 fields, 35,198 cycles a loop (installed 23,350, 34,410; not like for like).
- **Whole recording in real time**: 0 wrong pictures of 16,834, 0 gap bytes, every locked field `pal 29/712 exit 158/8`, slot
  lengths as installed by kind, 625 display ends that found the tail drawing.
- **Calibration**: `pcal` every unit way 506, slots 6/7/8 and the long slot of their lengths; `pstep_t` 2,000 0 wrong; `pmake_t`
  0 wrong; `tcheck` 930 instructions 0 wrong; `kbtest` PASS; `kftest` 0 differences (the tool now loads `SPLOW.bin`: it calls
  `sp_init`, now in main memory); `ebtest` 20,000 0 wrong; `lwtest` 842, 0 wrong.  `pslot_t`: every slot of its length (1,171,
  1,273, 1,235), but **29 of 108 keyboard-way checks wrong**: each shows a second keyboard slot inside the test's window
  (`KB_PREV` holding the matrix the first read; marks of another way), because with the tail's drawing interrupts are on and two
  fields can pass between its breakpoints (D1: 3 of the same kind).  A harness assumption, not a slot fault; not fixed.
- **`ktest` no longer applies**: it models the foreground's `q_span` and loops; there is no foreground drawing (the same body is
  `x_span`, run by the executor, which the whole-recording pictures and `lwtest`'s rewinds cover).
- **Strict gate PASS; oracle images as `min/grind/oracle.md5`.**
- **Playfield**: `sim.py` four ways 20,000 fields 0 wrong; `sqcheck` 0 wrong; `memcheck` only the stack and the ULA; `pftb` on
  tree-17's playfield bank, five runs of 20,000 fields: 0 ring errors, 0 wrong pictures, every field locked `pal 29/712 exit 158/8`.
  elkgame is unchanged, so the pf demo and the world scroller are as before: `world/worldtb.mjs` 20,000 fields, 19,700 standard,
  **exit 0**.
- **Edge test** (regenerated driver and symbols, seeds 305-307, 6,000 fields each): **0 display mismatches, 0 late fields, 0
  margin or gap bytes (H1, H3: 0), border lit 0**.  Its hole classifier (`etclass.py`) does not apply to tail drawing (it classes a
  wrong ring byte by the foreground plot that last stored it; the tail's stores are in no plot) and fails on these runs as it did
  on D1's; its DESIGN oracle counts every op as wrong for the field before the tail draws it (W/H bytes: 1-2 field episodes).
  Episodes lasting more than 4 fields: 2,728 / 2,960 / 1,822 (mostly W): the parts of edge objects outside their record (22.2)
  and ops waiting for a tail.  H2/H4 are measured instead by the whole recording and the bed (25).
- **Hot coverage**: 88.5% (27 images, 2,862 bytes).

## 25. The bed (`baseline.sh s47-17 50000`, the fg baseline's seeds and lengths; image set `w1/bed/s47-17`, tree-17b)

The bed's tools gained two irq classes (`world/bed`: the emulator records the playfield's `pf_hold` with each frame; before-copies
in `s47/bed-before/`): **SL**, a byte the playfield rendered in this field (a step's new cells, which the tail draws for the next
frame: the accepted one-field lag), and **ST**, a frame shown while a tail's drawing was interrupted.  S is any other sprite
fault.  bedreport's class table fails after the main report (the edge test's classifier, as on D1); the other reports were made
by hand.

| per 100,000 frames | fg (50k) | D1 (20k) | **final (50k)** |
|---|---|---|---|
| main: wrong frames | 30,568 | 26,799 | **26,867** |
| ... S / SL / ST | (D 4,737, T 12,370, L 17,116) | S 25,977 | **17,896 / 2,463 / 7,913** |
| ... lit / BG / N1 | 3,025 / 0 / 0 | 1,289 / 0 / 0 | **0 / 0 / 0** |
| ... completed a field | 0.767 | 0.745 | **0.700** |
| load16 / load8: completed | 1.449 / 1.312 | 1.454 / 1.350 | **1.266 / 1.212** |
| hfast: wrong frames; completed | 56,847; 0.508 | 76,219; 0.475 | **49,952 (ST 26,862); 0.464** |
| osc / vert / part / follow / still: wrong | 64,392 / 39,818 / 21,873 / 24,309 / 16,297 | 52,687 / 44,865 / 28,130 / 38,574 / 9,469 | **38,471 / 37,143 / 20,827 / 21,188 / 9,179** |
| still: S / ST | (T 16,282) | (S 9,469) | **16 / 9,163** |

- **Lit 0** (D1 1,289): the fast-path fix (22.1).  **BG and N1 0.**
- **S** (17,896): persistence median 7, p90 20.  Mostly the parts of objects outside their record (22.2: Exile's clip; they
  appear at the object's next plot, as the foreground's L class did) and objects that left Exile's view while their image was
  still in rows the ring holds: the foreground left that image there (its erase is cut to the new view), the D design erases it,
  and Exile does not plot it again when it comes back (one traced: a 2-line sprite 113, fields 1,468-1,710 of main s101, the same
  in D1).  An attempt to keep such images (an unchanged object's record kept when its new image is out of view) broke blinkers
  (still: S 59,418) and was dropped.
- **ST** is the remaining T: in "still", every interrupted op was bigger than a tail (25,000-30,000 cycles: two 16 x 32 sheet
  images); such an op is seen half done whatever it is ordered.  Not 0; reduced (hfast wrong frames 49,952 against D1's 76,219
  and fg's 56,847).
- **Throughput is not met**: main 0.700 (fg 0.767, D1 0.745), load16 1.266 (1.449, 1.454).  Two experiments on 5,000-field runs
  rule out the obvious causes: the foreground's drawing with the same hot-set cut (`s47-fgc`) keeps fg's throughput (main 0.857
  against 0.859), so it is not the hot set; this build with the time rule switched off (`s47-17n`) is no faster (load16 1.362
  against 1.362, main 0.800 against 0.795), so it is not the waiting for a tail.  What is left is per-op and per-step work in the
  bed's foreground's time: the bed's `sp_bdr` hook after every plot (bed only), the executor's per-op costing and list, and the L
  job's scan of up to sixteen drawn records at every step.  Not found further.

## 26. Bytes, files, the end state

- **Bytes**: sprite bank 12 free (and 2), the hot set 3,062 (cut by 2,110: D1 1,450); about 900 bytes of new code and data (the L
  job and `xl_mk` about 520, the time rule and costs about 200, the list about 90).  Main memory: `SPLOW` 332 bytes at &2800 (cold
  free 15); the playfield bank 10 free (D1's `pf_hold`); game bank 5.
- **Hot coverage** 88.5% (installed 95.5%, D1 91.3%).
- **Not done**: the brief's throughput (25); T to 0 for ops bigger than a tail (22.3); whole-image records (22.2, too dear).
- **Ready to install?**  On the gate as given: TN identity and +300.6 (inside the waiver), the whole recording 0 wrong, raster
  and slots, calibration (with the `pslot_t` keyboard-window and `ktest` notes), strict and oracle, playfield, the world scroller,
  the edge test's display checks all pass; **the bed's throughput target is not met** (0.700 against 0.767 main; 1.266 against
  1.449 at load max), and the bed's S and ST classes are not 0.  Left for the user's decision.
- **Install** (not run): `build/min/stage/s47/install-17.sh` (keeps before-copies in `s47/install-before/`).  Images (`s47/images-17.md5`):
  `SP.bin` 6371b344..., `PF.bin` 163c324a..., `GAME.rom` ea86f1a2..., `LOWIMG` 07f1f1c3..., `LOADER.bin` 08018ba7..., `build/min/e/PF.bin`
  0be786d7..., `SPLOW.bin` c6d4cb27....
- **Installed images**: md5s at the end equal the start's (`s47/md5-start.txt`, `md5-end.txt`); elkgame's sources unchanged.
  Nothing committed.
- **Files** (`build/min/stage/s47/`): `proto/` (`apply_d.py`, `dx.6502`, `low2.6502`; `dx-d1.6502`, `apply_d-d1.py` and `proto-d1/`:
  D1 as s46 left it; `proto-nt/`: the time rule off), `bld.sh`, `bldp.sh`, `tn.sh`, `tnq.sh`, `full.sh`, `p8k.sh`, `gate.sh`,
  `gtree.sh` (a tree made runnable for the gate's tools), `dbgrun.sh`, `bedq.sh`, `install-17.sh`; `elkw/` (private elkx with the
  long store log and `plog2`; `patchp2.py` for the bed's emulator); `dbg/` (the traces of 22.1, 22.3); trees `tree` (installed),
  `tree-1` ... `tree-17`, `tree-d1c`, `tree-fgc`, bed variants `*b`; runs `tn-*`, `tnq-*`, `full-*`, `prof-i`, `prof-17`, `gate-17`,
  `wtb`; bed image sets `w1/bed/s47-*`, runs `w1/bed/runs/s47-*`, reports `w1/bed/runs/s47-17-report-*.txt`.

## 27. One more round (s47, 2026-12-05): bed throughput, the erase, the edge lag, pslot_t

The user's round after section 26: account for the bed's throughput loss and fix what is real; make the erase at least as good
as the foreground's; price removing the edge lag; fix `pslot_t`'s keyboard failures.  Same work area, same rules (nothing
installed, nothing committed).  The final tree is **`tree-22`** (hot set 3,092: cut by 2,080; bed variant `tree-22b`, cut 2,110).

### 27.1 Where the bed's throughput goes [M]

The bed's emulator was given a whole-run per-PC profile (`elkw/elkx-bed`: `PCPROFOUT`, written at the run's end; `bprof/`) and
the load-max run (`--load max`, 16 objects, seed 206, 10,000 fields) profiled on fg and on the irq builds.  The profile changes
nothing (throughput as unprofiled to three places).  A field is 40,530 cycles in both; what differs is the foreground's work a
loop, which sets the loops a field: fg 67,750 cycles a loop of driver, game and sprite bank outside the slots (1,559 loops),
tree-17 77,090 (1,398): **+9,340 a loop, 13.8%**, which is the throughput ratio (1.449 / 1.266 = 1.145).  By label, tree-22
against fg (`bprof/diff-22.txt`, `bprof/cat.py`), cycles a loop of 16 ops:

| | cycles a loop |
|---|---|
| executor, per image (`xi_*`, `xc_*`, `x_span`, `xe_img`, `xe_cut`) | +3,958 |
| ... fg's set-up and span work no longer done (`q_wk`, `q_blit`, `q_in0`, `q_wn`, `q_class`, `q_all`, `q_span` ...) | -2,660 |
| ... the new image's set-up and commit (`dp_new`, `on_*`, `ct_used` ...) against fg's set-up of both images | -608 |
| executor, per op (`xe_slot`, list) | +675 |
| the tail's entry and exit, the queue (`sp_exec`, low2's `lw_*`, `xe_run`, `xr_*`): about seven tails a loop | +2,020 |
| op costing for the time rule (`xr_cost`, `xr_ci`) | +878 |
| the L job (the scans, `xl_mk`, `xl_rt`) | +2,214 |
| the line loops (more drawing: the L job's draws, column-by-column cuts) | +1,619 |
| the bed's driver (its contract code) | +579 |
| the rest | +96 |
| **total** | **+8,771** |

- **The bed's `sp_bdr` hook** (tree-17: about 1,600 a loop with the driver's bank switches) was the bed's own, not the game's.
  The contract is now kept in main memory (`mkbed.py --mm`, `driver.6502` BEDMM; the sprite bank's BEDC code writes `bd_q`,
  `bd_r`, `bd_k` beside `bd_done`): no call into the sprite bank after a plot, the driver's test and store with interrupts off.
  579 a loop remains (the test itself, in the driver).
- **Counting.**  Requests superseded while queued (a second request for a slot whose op had not been drawn) are 1.6% of those
  made at load max (1.289 made, 1.268 completed); the bed is right not to count them as shown, and they are not the loss: the
  loss is in *made*, the driver's loop rate.  The bed's "superseded" figure (about 2,600 in every run, fg too) counts sequence-number
  gaps from the scenario's start and is not a supersession count.
- **The L job costs about 5%** at load max (no L job, otherwise tree-22: 1.336 against 1.268); the time rule nothing measurable
  (section 25's experiment); the hot set nothing (fg with the same cut: 1.486 against 1.488).
- **What is left is the design's**: drawing in the tail costs per image what the foreground's set-up and loops cost, and more per
  op and per tail (the queue, the context, the bands, the costs).  Fixed: the scan merged (the L job's quick scan in `xe_run`
  makes the list of records it meets, `xl_h`, and `xl_run` draws only those: one scan, not two; a strip whose lines are the other
  strip's tested once) and the bed's hook.  **Not met: load16 1.268 against fg's 1.449; main see 30.**  Candidates not built:
  skipping the L draw of a record whose slot's op will be drawn in the same tail (its erase cut away from the job's cells instead:
  about half the L job's cost at load max, little in the game); fewer tails (batching ops across fields: latency).

### 27.2 The erase "fault" (sprite 113)

Traced on both builds (`dbg/b4-*.log`: every `sp_po`, `plot_sprite` and op of slot 14; `elkw/elkx-bed` with `WWRANGE`/`WWFILE`, every
store to one screen byte): **the two builds issue the same ops for slot 14** (the last, skip flags &04: new image out of view);
neither plots it again.  The image's bytes are gone in tree-17 because the playfield rendered those rows again (fields 1,005 and
1,293: a vertical step, then the window coming back), not because of the erase.  In fg's run the window, a field behind in its
loop, never reached the rows' re-rendering before the object came back into view, so the bytes fg's erase left (cut to the new
view) were still there.  So the difference is window timing on top of a hole fg shares: an unchanged object that left Exile's view
is never plotted again, and is shown only while its old bytes survive.

Three ways of matching fg were built and measured on the bed (main s101, 1,700 fields; tree-18 at 37,069 S frames per 100,000):
- the erase of an op with no new image cut to Exile's view rows (`tree-19`): 37,069, the sprite-113 episode unchanged;
- an unchanged object's record kept when its new image left the view (`tree-20`, the L job drawing it back): 46,737: ghosts of
  objects made invisible while out of view (the game bank's &F0 path never reaches the sprite bank);
- the record dropped without an erase, as fg leaves it (`tree-21`): 43,535: ghosts mid-window (the skip flags at `plot_sprite`'s
  entry do not tell an invisible object from one out of view in every case).

None is better than taking the whole drawn record off, which tree-22 keeps (as tree-17).  No image disappears in tree-22 that fg
would show *at the same window positions*: when fg's leftover survives, it is because its rows were not rendered again, and in
the D design the same object is gone only if they were.

### 27.3 The edge lag priced

The S class's main part is the edge lag: the part of an object outside Exile's clip is drawn at its next plot.  Priced with the
measured rates (10.5 TN cycles a loop per 100 bytes of hot set; the whole-image records' +804/+935):
- **Extensible records** (each record keeps the full image's extent beside its clip, `R_fl`, `R_fn`, `R_ft`, `R_fh`; the L job
  extends the clip to the cells brought in, stepping the stored column back for a left extension, hot or sheet, and drawing new
  rows across all its columns): about 130 bytes of records, 45 of set-up, 250 of L code: **about +45 TN for the bytes, +5-10 for
  the draws: +50 to +55**.  Removes the lag for every drawn object; ops still draw only the clip (the whole-image records' cost
  was the ops').
- **Exile's clip widened by a column and a band on the moving sides**: about 60 bytes and one more column per edge object an op,
  **about +15 TN**; but unchanged objects are already redrawn each loop the view moves (Exile's strip op), so it shortens only the
  lag within a loop: little of the S class.
- **Drawing the entered cells from the object's full image at step time**: needs the same data as the extensible record (the
  object stack is in the game bank, not paged in the tail): the same cost.

The finished build is at +288.9 (30); the cheapest that removes the lag (+50 to +55) does not fit the waiver without trims the
build no longer has.  **Not built.**

### 27.4 pslot_t's keyboard failures: the harness

`plib.mjs`'s `C.slot()` (no slot named) ran to low's `lw_iq`, "the interrupt's end".  In the D builds a field whose tail draws
leaves by low2's `lw_ep` and never reaches `lw_iq`, so the test ran on into the next field, whose keyboard slot read the matrix
again (`KB_PREV` held the first read; other marks).  `C.slot()` now stops at low2's return from the engine's frame (`lw_de + 9`,
every slot of the field done) when the build has low2, `lw_iq` otherwise.  **pslot_t: 1,040 slots timed, 0 not of their length;
the keyboard's way 60 of 60 right** (`gate-22/pslot.log`).  (The same fix in `min/h/plib.mjs` for the installed tree is part of
the install.)

## 28. The final tree (tree-22): measured

`tree-22` = tree-17 + the merged L scan (27.1) + the bed contract in main memory (BEDC builds only) + the byte that bought back 30
bytes of hot set.  The erase is tree-17's (27.2); the edge lag is not built (27.3).

| [M] | installed | tree-17 | **tree-22** |
|---|---|---|---|
| timing-neutral trace, whole recording | | identical | **identical at all 115,570 loops** |
| ... `free_cycles` a loop | 27,724.3 | 28,024.9 (+300.6) | **28,013.2 (+288.9)** (3,237,490,791) |
| 8,000 loops real time: fields; fg + tail a loop | 23,350; 34,410 | 24,034; 35,198 | 24,030; 35,203 (fg 30,276 + tail 4,927) |
| whole recording real time: pictures | 15,858, 0 wrong | 16,834, 0 wrong | **15,619 checked, 0 wrong; displayed 780, 0 wrong** |
| ... raster | every locked field `pal 29/712 exit 158/8` | the same | **the same** |
| ... slots | idle 6,821; column 6,815/6,821; vertical 6,817-6,823 | as installed | **as installed by kind** (6,821 x236,086 ...; 1,171, 1,273 four ways, 1,235, 316/444) |
| ... display ends that found the tail drawing | | 625 | **688** (ops 62,812; L draws 410; records dropped 223) |
| hot set; coverage | 5,172; 95.5% | 3,062; 88.5% | **3,092; 88.6%** |

(The 8k figures are not like for like: the games part at loop 4,456.)  Round's other builds, TN a loop: `tree-18` (scan merged, the
view-cut erase) +308.8; `tree-19`-`21` (27.2) not measured on TN.

## 29. The gate (tree-22: `gate-22/`, `full-22/`, `tn-22/`, `prof-22/`)

- Timing-neutral: identical, +288.9.  8k profile as 28.  Whole recording: 0 wrong, raster and slots as installed, 688 display-end
  interruptions.
- Calibration: `pcal` every unit way 506 and the slots of their lengths; **`pslot_t` 1,040 slots, 0 not of their length, the
  keyboard's way 60 of 60** (27.4); `pstep_t` 0 wrong; `pmake_t` 0 wrong; `tcheck` 930 instructions 0 wrong; `kbtest` PASS;
  `kftest` 0 differences; `ebtest` 0 wrong; `lwtest` 842, 0 wrong.  `ktest` does not apply (24).
- Strict gate PASS; oracle images as `min/grind/oracle.md5`.
- Playfield: `sim.py` four ways 0 wrong; `sqcheck` 0 wrong; `memcheck` stack and ULA only; `pftb` five runs 0 ring errors, 0 wrong
  pictures, every field locked.  elkgame unchanged (the world scroller as section 24: `worldtb` exit 0).
- Edge test (seeds 305-307): 0 display mismatches, 0 late fields, 0 margin or gap bytes, border lit 0; its hole classifier does not
  apply (24).
- Hot coverage 88.6%.

## 30. The bed at 50,000 fields a main seed (`baseline.sh s47-22 50000`; image set `w1/bed/s47-22`, `--mm`)

| per 100,000 frames | fg | D1 (20k) | tree-17 | **tree-22** |
|---|---|---|---|---|
| main: wrong frames | 30,568 | 26,799 | 26,867 | **25,280** |
| ... S / SL / ST | (D 4,737, T 12,370, L 17,116) | S 25,977 | 17,896 / 2,463 / 7,913 | **16,242 / 2,468 / 7,959** |
| ... lit / BG / N1 | 3,025 / 0 / 0 | 1,289 / 0 / 0 | 0 / 0 / 0 | **0 / 0 / 0** |
| ... completed a field (made) | 0.767 | 0.745 | 0.700 | **0.704 (0.709)** |
| load16 / load8: completed | 1.449 / 1.312 | 1.454 / 1.350 | 1.266 / 1.212 | **1.268 / 1.222** (made 1.289 / 1.314) |
| osc / hfast / vert / part / follow / still: completed | 0.845 / 0.508 / 0.741 / 0.758 / 0.787 / 0.766 | 0.838 / 0.475 / 0.729 / 0.711 / 0.722 / 0.733 | 0.737 / 0.464 / 0.676 / 0.691 / 0.743 / 0.732 | **0.746 / 0.465 / 0.678 / 0.693 / 0.749 / 0.740** |
| osc / hfast / vert / part / follow / still: wrong | 64,392 / 56,847 / 39,818 / 21,873 / 24,309 / 16,297 | 52,687 / 76,219 / 44,865 / 28,130 / 38,574 / 9,469 | 38,471 / 49,952 / 37,143 / 20,827 / 21,188 / 9,179 | **38,479 / 47,767 / 35,826 / 19,358 / 21,385 / 9,432** |

**The throughput target is still not met** (27.1 has the account).  S is the edge lag and the hole fg shares (27.2, 27.3); ST the
ops bigger than a tail (22.3); SL the one-field lag by design.  BG, N1, lit 0.

## 31. Bytes, install, end state (round 2)

- Sprite bank 0 free (the hot set takes what is left: 3,092 bytes); `SPLOW` 332 bytes of main memory at &2800 (cold free 15);
  playfield bank 10 free; game bank 5.  Hot coverage 88.6%.
- **Install** (not run): `build/min/stage/s47/install-22.sh` (before-copies to `s47/install-before/`; adds `min/h/plib.mjs`'s
  pslot fix and `sp/kftest.py`'s `SPLOW` load).  Images (`s47/images-22.md5`): `SP.bin` 7df3a7e7..., `PF.bin` 163c324a...,
  `GAME.rom` ea86f1a2..., `LOWIMG` a297f97e..., `LOADER.bin` 08018ba7..., `build/min/e/PF.bin` 0be786d7..., `SPLOW.bin` c877d2ff....
- The bed's tools changed again (`world/bed/driver.6502`, `mkbed.py`: `--mm`; before-copies of the session's first versions in
  `s47/bed-before/`); `s47/elkw/` has the bed emulator with the profile and store-watch hooks (`patchp2.py`).
- Installed images: md5s equal the start's (`s47/md5-start.txt`, `md5-end2.txt`); elkgame unchanged; nothing committed.
- **For the user's decision**: TN +288.9 inside the waiver, every gate check passes; the bed's throughput is 8-12% under fg's and
  its S and ST classes are not 0.

## 32. The edge-lag fix built and measured; not installed (s47, 2026-12-05)

The user chose to install with the edge-lag fix (section 27.3's extensible records), within about +350 TN a loop, provided bed
throughput fell no further than tree-22's; else tree-22.  Built on tree-22 (`proto-22/` is tree-22's patch kept apart):

- **Records keep the whole image's extent** (`R_fl`, `R_fr`, `R_ft`, `R_fb`: low bytes, set by `dp_full` from the object's place
  and the sprite's size; a teleporting object's is its clip).  The L job's scan tests the whole extent.
- **Growing the clip.**  First form (`tree-23`): a record the job reached past its clip had its clip erased and the whole image
  drawn (exclusive-or), the record becoming the image's.  Second (`tree-24`): not for a slot with an op queued.  Third (`tree-25`): no
  erase; the whole image drawn but for the clip's cells (`xe_cut` cuts the clip's columns to the lines above and below it).  The
  incremental form (the clip grown a column or a strip at a time, the stored column stepped back for a left growth, hot or sheet)
  was written first and needed about 950 bytes of the hot set; dropped for size.
- **Bytes:** 128 bytes of records, about 330 of code: the hot set cut by 2,630-2,790 against tree-22's 2,080 (main memory has
  only about 100 bytes free).

| [M] | tree-22 | tree-23 | tree-24 | tree-25 |
|---|---|---|---|---|
| TN a loop over installed | +288.9 | **+561.1** (trace identical) | | |
| whole recording: wrong pictures | 0 | **80** (3,569 bytes) | | |
| L draws in the recording | 410 | 3,101 | | |
| bed 5,000 fields, main: completed; S per 100,000 | 0.800; 23,071 | 0.748; 14,521 | 0.753; 14,744 | 0.765; 13,993 |
| hfast: completed; S | 0.417; 21,933 | 0.311; 9,789 | 0.315; 9,870 | 0.347; 18,075 |
| load16: completed; S | 1.373; 5,101 | 1.274; 4,165 | 1.282; 4,553 | 1.301; 9,330 |

The S class falls by about 40% in the main mix, as expected, but every form loses throughput against tree-22 (main 4-7%, hfast
17-25%, load16 5-7%), the first costs +561 TN (each growth draws the whole of a large object, again after each op), and it draws
wrong pictures in the whole recording (not traced: the form was dropped).  The third form's cost is in the bytes (+70 TN at 10.5 a
hundred) and in the L job's scan, which now meets every object that straddles an edge at every step.  **It fails the user's two
conditions (about +350 TN, throughput no lower than tree-22's), so tree-22 is installed (section 33).**  The cheaper way to the
same end, if it is wanted later: the incremental growth needs its 950 bytes from somewhere (a fourth bank, or rarer code than any
left in the sprite bank moved to main memory, which has none free).

## 33. tree-22 installed (2026-12-05)

`build/min/stage/s47/install-22.sh` run.  It kept before-copies of everything it replaced in `s47/install-before/` (sp, pf, min
sources; `min/h/plib.mjs`; `sp/kftest.py`; `sp/SP.bin`, `pf/PF.bin`; the whole of `build/sp`, `build/pf`, `build/min/e`);
`min/low2.6502` and `sp/dx.6502` are new files.  Installed images, equal to the candidate's (`s47/images-22.md5`):

| image | md5 |
|---|---|
| `sp/SP.bin`, `build/sp/SP.bin`, `build/min/e/SP.bin` | 7df3a7e74a6e86eb02f2bd0a8458c17e |
| `pf/PF.bin`, `build/pf/PF.bin` | 163c324ad0f7f0a47d91679025508ca6 |
| `build/min/e/GAME.rom` | ea86f1a2e91da6cecd28ae2dfeaaf150 |
| `build/min/e/LOWIMG` | a297f97eb9d560254a6433b417aa897d |
| `build/min/e/LOADER.bin` | 08018ba7b84296d712d05a3af1c4a648 |
| `build/min/e/PF.bin` | 0be786d71500cd1bd6f2f3e073f3e056 |
| `build/sp/SPLOW.bin` (in LOWIMG at &2800) | c877d2ff839d568e04af36695258bbe5 |

The previous installed images (`s47/md5-start.txt`): `SP.bin` ecdde629..., `pf/PF.bin` 58ab05ba..., `GAME.rom` 6101137f...,
`LOWIMG` 76efc71f..., `build/min/e/PF.bin` 750ac2e4....

Checks on the installed build (`s47/inst-*`):
- the installed sources, copied over a clean tree and built with elkgame itself, give the installed images byte for byte (`s47/rebuild`);
- timing-neutral run of the installed build: **identical to the oracle-trace build (s43 `tn-i`) at all 115,570 loops; `free_cycles`
  3,237,490,791 (28,013.2 a loop: +288.9 over the previous installed build)**, as tree-22's;
- real time, 10,000 loops: 1,324 pictures checked, 0 wrong, 0 gap bytes; every locked field `pal 29/712 exit 158/8`;
- `world/worldtb.mjs` 20,000 fields: 19,700 standard, exit 0.

The gate and the bed for these images are tree-22's (sections 28-30).  Nothing committed.
