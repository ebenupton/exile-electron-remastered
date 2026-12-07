# The sprite bank: plan (superseded)

**Superseded by `docs/sprites.md`**: the bank was built, but not as planned here.  Fixed-time set-up and a
table-driven kernel proved far too slow for the slots; the design that works builds straight-line lists in
the foreground and pre-schedules them over the slots.  Kept for the record.

A second 16K sideways RAM image that adds sprites to the playfield bank's scrolling window, and a
main-memory driver that exercises both.  Grounded in `docs/sprite-combos.md` (what the game can and does
plot) and `docs/playfield.md` (the slots and the ring).

## 1. What gets built

1. **The sprite bank** (`sp/`): the repacked sprites, the blitter kernels, the queue, the deferred set-up,
   the scheduler.  Nothing else.  No main memory except the screen and the return addresses of its JSRs.
2. **Changes to the playfield bank**: an inter-bank area and four call sites, so that the three small slots
   above the window and what the scroll leaves of the big slot run the sprite bank's scheduler.
3. **A driver in main memory**: loads both banks, owns the interrupt, bounces the map and pings sprites
   about (section 7).

## 2. Between the banks

- **The inter-bank area** is the same bytes at the same address at the top of both banks (just below &C000).
  It begins as one trampoline: write the other bank's number to the paging register, and the next
  instruction is fetched from the other bank's copy.  It will grow into the shared call area.
- **Four call sites** in the playfield bank, one per fixed block: the 1,042-, 874- and 1,235-cycle slots
  above the window (today the engine's delays), and the end of the big slot (today its burn).  Each passes
  the time it has; the sprite bank returns after exactly that long.
- **Position.** The sprite bank cannot read the playfield bank's variables.  The playfield bank passes the
  move it has just made in a register; the sprite bank keeps its own window position and ring address by
  integrating the moves from the same start.
- **First thing to verify**: that one write to the paging register switches directly between two sideways
  RAM banks (no intermediate bank), in the emulator and against the ULA notes.  The trampoline depends on it.

## 3. Time

| field | sprite time (cycles) |
|---|---|
| still window | about 9,700 (3,151 above the window + about 6,600 of the big slot) |
| column step | about 3,400 |
| vertical step | about 3,430 |
| diagonal | about 3,400 (the vertical step is after the window) |

The recorded game redraws about 138 screen bytes a loop, each twice (off and on), and a loop is three to
four fields: about 80 byte-plots a field.  At 20-30 cycles a byte that is 1,600-2,400 cycles a field: it
fits the small slots alone, with the scroll flat out.  The driver can ask for more than that; section 5
says what happens then.

## 4. Sprites and kernels

- **Generic path**: all 86 object sprites once as sheet data (about 2,300 bytes) with size and offset
  tables; the palette is applied at draw time through a 16-entry table built at set-up.  It serves any
  palette, the coronium's random colours and the explosions' flicker among them.
- **Hot path**: the 40 (sprite, palette) pairs of `tools/sprites/hotset.json`: final screen bytes at both
  pixel alignments, and both ways round across where the sprite is drawn both ways.  6,998 bytes, 85.7% of
  the bytes the recorded game redraws.  The 23-pair core (3,654 bytes, 68.8%) is the fallback if the bank is
  short; the set grows if it is not.
- **Plotting**: exclusive-or, as the game.  A screen byte with its priority bit set is left alone, by a
  store to a harmless place so that both ways take the same time.
- **One-pass move**: when a sprite's new place overlaps its old, one pass over the union stores old
  exclusive-or new.  Built after plain off-and-on plotting works; it should nearly halve the screen accesses
  of a small move.
- **Carried over** from the existing kernel queue: every unit a fixed number of cycles (no page-crossing
  branch or indexed read; balanced branch pairs); ring wrap handled per cell; clipping.

Byte budget (estimates):

| | bytes |
|---|---|
| inter-bank area | 64 |
| generic sheet and its tables | 2,700 |
| hot set and its index | 7,250 |
| queue (16 sprites), per-sprite palette tables, variables | 900 |
| kernels, set-up, scheduler, clipping | 3,500 |
| spare | about 1,900 |

## 5. Queue, set-up and scheduler

- **The API** (the caller pages the sprite bank and calls in; every call only records the request):
  start; place or move sprite n (sprite, world x and y in pixels, palette, mirrors); remove sprite n.
  Sixteen sprites.
- **Deferred set-up**: the address arithmetic, the clip, the choice of hot or generic path and the building
  of line units all run as fixed-time units in the slots.  Nothing is added to the time after the window.
- **Units** are small: a set-up step, or one sprite row of up to eight bytes.  Each declares its exact
  cost; the scheduler runs the next unit only if it fits what is left of the slot, then burns the remainder
  to the cycle.
- **When more is asked for than fits**: a sprite's newest request replaces one not yet begun; sprites are
  served in turn; a sprite being redrawn is finished before the next starts.  So under overload every
  sprite still moves, less often.  Nothing is drawn half-way at the moment the window is shown that was not
  already whole: a row is a unit, and an unfinished sprite shows its completed rows (the game's own
  behaviour with its kernel queue).

## 6. Sprites against the scroll

- **Entering column**: the strip writes it during the window, after the small slots, and would overwrite
  sprite pixels there.  Sprites are clipped out of that column for that field and the slice is revealed the
  field after.
- **Leaving column**: the strip zeroes it.  Each live sprite records the region actually drawn, and that
  record is trimmed as the window steps, so a later erase never touches the gap.
- **Vertical**: clipped to the window's lines; two-line slices are revealed on vertical steps.  The tile
  steps write hidden rows only, so they never meet a sprite.
- **Cost**: a sprite at the window's edge appears one field late.

## 7. The driver (main memory)

- Loads both images into two sideways RAM banks, starts the playfield at a square, starts the sprites.
- The display-end interrupt handler: pages the playfield bank, calls pf_frame with the move wanted, then
  pages the sprite bank for the field's requests.
- **The map bounces**: a random walk of held moves (all eight directions and rests, held for random
  times), as the checker's random walk does.
- **SPACE** toggles the bouncing off and on; with it off, Z X : / or the cursor keys move the window.
- **Sprites ping about the screen**: a handful (default four, to match the recorded game's 4.3 on screen),
  each a sprite and palette drawn at random with the recorded game's frequencies, moving in a straight line
  at a random speed, mirrored across by its direction, bouncing off nothing.  When one leaves the window it
  is removed and comes back as a different sprite from another edge.
- **A typical workload**: by default each sprite moves on about one field in three (the game's loop is
  three to four fields), which reproduces the recorded game's bytes a field; a build option moves every
  sprite every field to show the overload behaviour.

"Replace the internal driver inside the tile bank" is read as: this program replaces `pf/demo.6502`, which
is already in main memory.  The playfield bank's own choice of the next move stays in the bank.

## 8. Checks

- **Bare 6502 model** (as `pf/sim.py`): every unit's cycle count asserted constant; a model of the ring
  with sprites (map exclusive-or sprites, with the clip rules) compared every field.
- **Emulated Electron** (as `harness/pftb.mjs`): the ring and the displayed picture against the model every
  field, every field's raster timing, long random walks with the sprites running, the wrap-round corners.
- **No main memory**: the instrumented check and the emulator's store watch, on both banks.
- **The playfield alone** must still pass its soaks after the inter-bank area and call sites go in.

## 9. Order of work

1. Bank-to-bank paging confirmed; inter-bank area and four call sites in the playfield bank, the sprite
   bank only burning; recalibrate; the playfield's soaks.
2. Sheet repack and tables; the hot set built from `hotset.json`.
3. Kernels and units on the bare 6502, cycle-exact.
4. Queue, set-up, scheduler; clipping and reveals; the model checker.
5. The driver; emulator checks; calibration.
6. One-pass moves; then the grind on cycles and bytes; grow the hot set into what is left.

## 10. Open decisions

1. A sprite at the window's edge one field late: acceptable?  (The alternative is compositing into the
   strip buffer across banks.)
2. The stack for return addresses, as in the playfield bank: allowed?
3. The overload rule of section 5: acceptable?
4. The reading of "internal driver" in section 7: right?
