# The render queue, worked through (round eight, part B0): the design

The user: "really work the fixed-time sprite render queue concept to completion; grow the queue, stop padding to particle sizes which waste a lot of the long slot etc". Figures marked (c) are counted from the source, (m) measured,
(e) estimated.

## Today
The long slot below the window is 6,821 cycles (m) in a field that does not step: 11 units of 506 (m), each a particle's step, make or opening, a sound item, or ONE byte column of a queued cell row, whatever that needs. Slots 6, 7 and
8 have five units more. A tail may queue 16 columns.
- A unit with nothing due is 78 cycles of work and 428 of pad; a new pass 122 and 384; a dead particle 366 and 140; a step or a make 504 and 2 (hot/costs.6502).
- A job's unit: set-up from the queue about 120, then about 31 a line for 8 lines whatever the row has, then 80 to move the entry on, 33 of pad. A row of 8 columns by 8 lines is 8 units: 4,048 cycles for 2,000 of drawing.
  A row of 8 columns by 3 lines is 4,048 too.

## Items at their own length
The slot runs items back to back while the next one's length fits what is left; then one exact burn. An item's length is constant for its KIND AND SIZE, known before it starts, never a function of its data.
- What is left is kept in cycles, 16 bits: `left -= length; borrow -> the burn`. About 24 cycles a dispatch, constant (e).
- **Everything starts on the same phase of the 1 MHz clock**: each item's length is even, and so is the dispatcher's. Without that a main-memory access inside an item costs one cycle more or less by where it begins.
- **A row job is one item: `A + columns x (B + C x lines)`**, its set-up once. With C 31, B about 40, A about 130 (e): 8 x 8 lines 2,434; 8 x 3 lines 1,194; 4 x 8 lines 1,282. The length is worked out by the tail when it queues the row,
  in variable time, and stored with the entry (2 bytes).
- Particle kinds keep their code; `KP_NONE` and `KP_NEW` lose their pads (nothing due = end the slot), `KP_DEAD`, `KP_XOUT`, `KP_O2` become lengths of their own only if the kind can be known before it runs: a step's end (dead, out) cannot,
  so those pads stay.

## The queue in cycles
`JQ_G` becomes the coming slot's time less what is owed to it (a sound tick's items; the particles' share), in cycles. A row that does not fit whole is split by columns. JQN (16 entries) is enough: about 5,500 cycles is three to seven rows.
What fits: about 19 full columns where 11 fit now, 36 of three lines where 11 fit now.

## The particles' share
Fidelity must not fall in any scene. Their steps have the units jobs do not take; the items keep that order, and what is saved in pads can only add units. To be measured by gate/pfid and by steps a loop in every window.

## Order and safety, as now
Queued in a tail, done in the next long slot, before slots 6 to 8, the window and any step. An op is finished only if its queued part is certain: it is, when its length was taken from the slot's time.

## Proofs
Each kind of item over all its sizes and both sides of every branch (jcal, pcal: spans measured on the emulated machine); the slot's total over all mixes: the burn's argument over its whole range exhaustively, then random mixes; lock, palette
and exit histograms unchanged (elkrun's raster line); tcheck: no branch or indexed read across a page.

## Steps, each measured and gated by itself
1. The row job as one item, inside today's units: a job of n columns takes as many whole units as it needs (no new clock). It shows the gain without touching the slot's timing: 8 x 8 lines in 5 units for 8.
2. The slot's time in cycles: items back to back and one burn.
3. The queue filled by time; rows split; the shorter minimum rows.
4. What else rides, best first by cycles saved a byte: rows of pool images are hot rows already; the pool's fills; the playfield tail's work in vertical scrolls.
