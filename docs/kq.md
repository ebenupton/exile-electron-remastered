# The 128-line display-end build: the frame, the fixed slots, the kernel queue

`ELK=1 ./build.sh` (defaults `NVH=4 EY0=30 KQ=1 PISO=1`). The view is 7 x 4 squares, 128 lines.
The engine is woken by display end, as elkgame's own demo is; nothing depends on the RTC.

**State (2026-11-19).** Gameplay identical to the oracle over the whole stimulus (32,166 loops),
every field locked, every kernel unit on its declared time. 4.3 fields a loop on the first 3,000
loops, 4.9 over the whole stimulus: the target is 4.0. Not yet done: the per-field display
position that seeks the game's (smooth 50 Hz scrolling: the frame has the engine's 2-line
vertical steps for it), the scroll's column strips as kernel units, the in-line stores (the
waterline's palette change is their intended use), the cross-bank thunks, the main-RAM audit.

## The frame (banded: `EY0=30`)

    line 255        display end: the interrupt; the host's handler gives the engine the window's
                    position and the palette and calls frame_irq
    line 256-311    the engine's fixed work; one slot of it is the host's (HSLOT: 5,966 cycles)
    line 0-1        the lock
    line 1-29       the band and the rows above the window (the engine's 2-line vertical steps).
                    Its free time is three more slots of the host's: 1,042 cycles (kernels),
                    318 (the keyboard's matrix read), 1,235 (kernels)
    line 30-157     the window: 128 lines
    line 158-255    the game: 98 lines a field

`EY0=8` (one row above the window, no band, no 2-line vertical steps) gives the game 120 lines:
that was 3.99 fields a loop on the first 3,000 loops and 4.2 over the whole stimulus, before
smooth vertical scrolling was made a requirement.

## Where things live (sideways RAM; main RAM holds as little as it can)

| bank | holds |
|---|---|
| hot (4) | the game's logic and object handlers |
| cold (5) | the plotter, the sprite sheet, the scroll; the particles: their table, the code that makes them, the units that evolve them |
| kernel (7) | the kernel queue, all of it: the queue, kq_try and kq_clear that fill it, the scheduler and units that empty it, their tables; a copy of the cold bank's common area and sprite sheet at the same addresses |
| engine (6) | elkgame |

The plotter (cold) reaches kq_try and kq_clear through thunks in the common area
(`src/glue-common.6502`: the same bytes in every game bank). Each slot runs the kernel bank's
scheduler, then the cold bank's particle scheduler with what is left of the slot (in X, Y).

## What runs in the fixed slots

**Sprites** (the exclusive-or plots: every object). `kq_try` queues a description (16 entries of
48 bytes); the scheduler draws queued sprites a line at a time while the next line's cost fits,
then waits out the rest exactly.

**The scroll's clears** (leaving rows and columns): units in the same queue, in order.

**Particles** are the kernels' alone, and leave no trace in the game. The reference (`PISO=1`,
the BBC Micro oracle) has no particles at all: `add_particles` returns at once and nothing
evolves them, so nothing of theirs can reach the game's logic. The Electron's whole build, its
particles included, is compared with that reference on everything the harness compares; the
game's side of it writes nothing of the game's.
- **Asking** (`pq_push`, the game's time, cold bank): `add_particles` keeps A, X, Y and the flags,
  makes the original's test of the place against the view, and puts what the original's code is
  given (kind, how many, the place, the angle, the object's motion and size: 15 bytes) in a ring
  of eight requests. There are no wrappers and no particle code in the game's build.
- **Making** (the kernels): `kp_open` works a request out as the original does but in fixed time
  (the angle from the motion by its five-step division, the speeds along the angle by its
  five-step multiplication, the place moved by the object's size) and `kp_make` makes one particle
  of it (when the table is full a particle at random is displaced and its pixel taken off; the
  kind's randomness from the kernels' own random numbers).
- **Evolving**: a particle's whole step is one fixed-time unit (`kp_u1`), by pages of tables
  indexed by the byte itself (some by a patched operand) and balanced pairs of branches; a
  particle that has gone is taken out by `kp_u2`.
- **Where**: the first slot above the window (1,042 cycles) is theirs alone (`kp_lean`, a tree of
  ways through, each padded to the same 1,022 cycles: a view jump's clearing out; a taking out
  left over; a particle made; a request opened; a step, with the taking out at once if the
  particle has gone; a pass begun and its first step; nothing due). The other two slots give
  them what the queue leaves (`kp_sched`: 378, 133, 489 and 356 microseconds for a step, a taking
  out, an opening and a making). `KPC=1` makes the third slot theirs alone as well.
- **Tests**: `harness/kstep_t.mjs` (the step against a model, random particles about the view),
  `harness/kcreate_t.mjs` (opening and making against a model, random requests),
  `harness/klean_t.mjs` (every way through the slot forced, and timed). `KPSTAT=1` counts the
  loops whose pass had not begun when the next came (those particles miss a step): 34% of the
  first 3,000 loops, 21% with `KPC=1` (which costs 0.45% of the game's speed).
They are not the original's to the pixel, and they have their own random numbers.

**The keyboard**: the matrix's fourteen columns are read in the 318-cycle slot, every field.

## Exact costs

Costs are in microseconds. A unit starts and ends at a main-RAM access, which the ULA aligns to
its 1 MHz clock, so its time is a whole number of microseconds; three things had to be made so
for that to hold whatever the data:
- a sprite byte's skip (a screen byte with bit 7 set is left alone) stores to a dummy page
  instead: the same instructions, the same time;
- no branch in the kernels crosses a page, and no indexed table read does (ALIGN, ASSERT);
- the slot's first unit starts on the same half-microsecond as one that follows another's RTS.

What is left is counted: a screen read that crosses a page takes a microsecond more, and the
columns that do are known from the row's address (`kq_cross`).

The constants (`KQC_*`) are measured, not derived: elkx's `span` probe times every unit between
arrivals at the scheduler's loop top and tags it with its parameters; `tools/kqfit.py` checks
that each class of unit always takes the same time, and that it is the time the scheduler was
told (`SPAN=1 node harness/elkloop.mjs`: "units whose time differs from the declared: 0").
The lock is the second witness: with `TIMING=1` every field's palette line is at 7/712 and its
exit at 136/8.

| unit | microseconds |
|---|---|
| a sprite's header | 296; 493 or 494 with the pair table's build |
| a line | 125-129 by its loop, + 21 and 23-24 for its two single pixels, + 26 a column (30 for the odd loop's second pair), + 1 a column that reads across a page |
| ... a row's last line | + 82 |
| ... the sprite's last line | - 11 (10) |
| a clear's header | 121 |
| a clear's step | 76 + (29 + 6 a byte) a run; its last + 13 |
| a particle's step, its taking out, a request's opening, a particle's making | 378, 133, 489, 356 |
| the queue scheduler's way out to the particles' | 128, whichever way; then 27 out of that |

## Why the order does not matter (much)

Queued sprites are drawn later than the game asked. The picture and the game's logic come out
the same because:
- A queued sprite's bytes have bits 7 and 6 clear (kq_try draws a sprite with such a palette at
  once, in order, after emptying the queue), and it leaves alone a screen byte whose bit 7 is
  set. So two sprites' plots commute, whichever are queued.
- A particle is one pixel exclusive-ored in, with bits 7 and 6 clear: it commutes with the
  sprites; and the particles' collision test reads bits 7 and 6 of the byte it has plotted
  (background), which no queued sprite changes. Particles are drawn at once, the read and the
  write with interrupts off (a kernel between them would be undone).
- The overwriting plots (background squares, the scroll's strips) store a byte with bit 7 set
  as it is, and exclusive-or the rest. Against a sprite's plot, either order gives the same
  byte: so they too are drawn at once, with the queue as it is.
- A clear does not commute with a sprite. Clears are in the queue, in order. What is drawn at
  once could meet a queued clear only where cells that left the view come back: a new scroll
  whose entering side is the side a queued clear's cells left by empties the queue first.
- A view jump empties the queue (it clears the screen).

`KQFL=1` builds the game with the queue emptied at each loop's compare point, for the harness's
screen compare: the screens are then identical at every loop.

## plot_object's short cut

Most objects, most loops, have not changed and the view has not scrolled; the plotter works out
both images, finds them the same and returns, after a trip to the other bank. `plot_object` now
checks that itself (position, sprite, palette, flip, not teleporting, the scroll's velocity
zero, no pass flags) and that the slot's last plot was of this object like this, and returns.
Of what the plotter leaves, the game reads the on-screen flag (the same again) and
`this_sprite_width` (kept a slot and put back: `find_wall_underneath_y` reads the last
plot's). The plotter's other variables are written before they are read in every plot, and the
harness leaves them out of its comparison (&4C-&4E, &57-&66, &6E).
