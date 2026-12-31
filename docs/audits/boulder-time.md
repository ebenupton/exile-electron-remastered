# The boulder's time: what the next round needs

Measured 2026-12-23 on E43 (the pool: the boulder hot at both alignments), real time, the four B2 scenes that have it (52718, 53000, 53205, 75317; 300 loops each; the first
three are one stretch of the game). `bench/boulder.sh NAME` makes the runs and prints all of this (`bench/boulder.py`). 180 ops, 167 of them a pair (old image off, new one on).
Units are the executor's: 64 cycles of 2 MHz; 187 is the most a tail has after its sound tick (189 less the tick's least). Nothing here is built.

## What a pair takes, and what there is

| units | least | 10% | 25% | median | 75% | 90% | most |
|---|---|---|---|---|---|---|---|
| the tail's time at its start | 124 | 168 | 189 | 189 | 189 | 189 | 189 |
| after the sound tick | 93 | 146 | 169 | 181 | 187 | 187 | 187 |
| after the scroll (L) job | 93 | 146 | 169 | 181 | 187 | 187 | 187 |
| left in the budget (xb) when its op starts | 0 | 0 | 0 | 159 | 181 | 187 | 187 |
| left by the clock (its tail still under way: 180 ops) | 32 | 114 | 135 | 184 | 186 | 186 | 186 |
| a hot pair takes (untorn ops: 21) | 182 | 187 | 188 | 188 | 188 | 188 | 189 |

- **A pair needs 182 to 189 (11.7K to 12.1K cycles). It does not fit**: 146 of the 167 had a display in them, 29 of the 39 that began with 187 left among them. The time of a
  pair is known only from the 21 that finished, so its true middle may be higher.
- **The tails are good ones.** 159 of 180 are in fields with no step and no playfield tail (189 units). The scroll job takes nothing here, the tick 9 on average.
- **What takes the rest is the ops before it, the man's above all**: 56 of the ops had the man's before them in the tail (46 units median, 101 most).
- **The budget understates what is left.** 72 of the 180 began with 0 in the budget (`xb`), and in none had a display come: by the clock 133 were left (median). Most likely `pm_dc`: when the
  man's op is drawn though it does not fit, it takes all of `xb`. That is right for the ops after it only if a display does come. (Read from the code, not traced op by op.)

How many ops would fit if a pair took less:

| a pair takes | 60 | 80 | 100 | 120 | 140 | 160 | 180 |
|---|---|---|---|---|---|---|---|
| fits by the budget | 56% | 56% | 56% | 56% | 56% | 46% | 39% |
| fits by the clock | 99% | 97% | 93% | 86% | 66% | 55% | 53% |

**So the target is about 100 to 120 units, and the budget must be put right too**: at 120 the clock says 86%, the budget would allow 56%.

## How far it moves between draws

Pixels across, lines down, of 167 pairs: one line 74, one pixel across 55, two lines 24, one and one 6, three lines 4, one across and two down 3, one across and three down 1. **It never moves more
than one pixel across, and 153 of 167 moves are one pixel or one or two lines.**

## Which screen bytes really change

| bytes, a pair | least | median | most |
|---|---|---|---|
| gone over now (both rectangles) | 512 | 544 | 576 |
| of them not empty: read, changed and written | 284 | 297 | 310 |
| in the union of the two rectangles | 264 | 288 | 315 |
| that differ between the old picture and the new | 140 | 233 | 278 |

| move | ops | union | differ | written now |
|---|---|---|---|---|
| one line | 74 | 280 | 266 | 297 |
| one pixel across | 55 | 288 | 140 | 297 |
| two lines | 24 | 289 | 177 | 297 |
| one across, one down | 6 | 296 | 272 | 297 |
| three lines | 4 | 298 | 242 | 297 |

**Writing only the bytes that differ saves less than it sounds.** For the commonest move, one line, 266 of 280 still change (most of the boulder is dithered: every other line of a column is empty, 142 bytes of 256 are not, so one
line's move turns nearly every byte on or off, and two lines' move fewer). It halves the writes only for a move across.

What a single pass over the union would save is mostly the going over: 288 bytes once, not 544, one column set-up, not two. A byte of it must read two images
(`LDA old,Y : EOR new,X`: about 8 cycles more than one), test for no change, and then change the screen. By the loop's own instruction times (25 cycles a byte written, 12 a byte passed
over, hot/loops.6502) that is about 30 to 34 a byte written and 17 to 20 a byte passed over: **some 8.5K to 9.5K cycles, 130 to 150 units, for a one-line move, and 6.5K to 7.5K, 100 to 120, for one pixel across**, with
no line jobs. An estimate, not a count: nothing has been written. On those figures it fits a one-pixel move most of the time and a one-line move about half to two thirds of the time.
A single pass has a second merit: a display that falls in it shows the new picture above and the old below, with nothing missing, so a miss is a shear and not a gap.

## Ideas to weigh, in the order the figures suggest

1. **The budget after the man's op** (`xb` by the clock, not all taken): no drawing changes. It helps only once a pair is under about 130 units.
2. **The one-pass union**, above. The hot bank has nothing free: it costs small hot images again.
3. **The boulder before the man** when both are due and the man's op still fits after it: the 56 ops behind the man would begin with a full tail. The man must never be shown torn, so his fit comes first.
4. **More line jobs**: the queue takes 16 byte columns, 1,400 cycles' worth; a pair is 64 to 90. Rows drawn by the units are free, but only in fields whose long slot does not step.
