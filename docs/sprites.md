**Superseded (2026-11-21): this describes the first sprite bank, now stashed.  The bank in `sp/` is the simple version: see `docs/sprite-bank-simple-plan.md`.**

# The sprite bank

A second 16K sideways RAM image (`sp/sp.6502` -> `build/sp/SP.bin`, copy in `sp/SP.bin`) that adds sprites to
the playfield bank's scrolling window, and a driver in main memory (`sp/driver.6502`, loads at &1C00) that
runs the two.  The bank uses no main memory but the screen and the stack.  State: working and verified on
the bare-6502 model and the emulated Electron; the limits it runs into are in section 5.

## 1. How a sprite gets drawn

Drawing is exclusive-or; a screen byte with its top bit set belongs to the background and is left alone.

- **A request** (`sp_draw`, foreground): the image is found (one of the images kept ready in the bank, else
  made from the 2-bit sheet into a pool block, cached), and **its list is built there and then**: one
  straight-line operation per non-zero image byte,

      LDA byte / BPL P%+4 / BMI P%+4 / EOR #image byte / STA byte      (12 bytes)

  which takes exactly 8 microseconds on the Electron whichever way it goes.  The request is then queued.
- **Once a field** (`sp_field`, called from the driver's interrupt after the playfield's frame): each queued
  request is taken up.  The slot's old image comes off by **running its kept list again** (exclusive-or
  undoes itself); the new list goes on and becomes the slot's kept list.  The field's lists are laid out as
  one **stream already cut at the lengths of the fixed-time slots** the playfield will hand over next field:
  a slot's share ends in a jump to a few instructions that name the next share and burn the known
  remainder.  The slots decide nothing at run time (overhead about 43 microseconds a slot).
- **Scroll**: when the playfield announces a step, sprites are confined to what the old and new windows both
  hold until the new one has shown; parts outside that come off at once (so the column the playfield zeroes
  is already clean), parts newly inside go on a field later.  These pieces are drawn straight to the screen
  in `sp_field`.
- A list built for a part of an image stays valid across window steps unless the part itself changes
  (`sp_field` re-checks); otherwise that image is drawn at once instead.  An image too big for one field
  goes off and on a few columns a field.

## 2. Interface

Entries (page the bank in first): `&8000 sp_init` (A = this bank, X = playfield bank, `sp_p+1/+2` = first
square), `&8003 sp_draw` (A = slot 0-15, `sp_p` = sprite, x low/high in pixels, y low/high in lines,
palette, mirrors), `&8006 sp_sync`, `&8009 sp_field` (X, Y as returned by `pf_frame`), `&800C sp_remove`.
`sp_p` is at &800F.  The playfield's `pf_frame` now returns X = the next slot's move and Y = the vertical
step its tail just made, with bit 7 set if the tail also made a map square (little time is left that
field).  `pf_link` must be called after `pf_init`.

A slot can be asked of again as soon as `sp_field` has taken its last request up, so redraws a field apart
overlap; `sp_sync` waits until everything asked for has run.

## 3. The driver

`sp/driver.6502`: display-end interrupt -> `pf_frame`, seek target, `sp_field`; foreground game loop: each
sprite moved and asked for, `sp_sync`, at least `d_pace` fields a loop.  The map bounces by itself; SPACE
hands it to Z X : / or the cursor keys.  Sprites are drawn from the first 16 pairs of the hot set, fly in
straight lines and are replaced when they leave the window.  The banks' images must already be in sideways
RAM banks 6 (playfield) and 5 (sprites): the harness loads them; a disc loader is still to do.

## 4. Checks

- `python3 sp/sim.py FIELDS SEED` (env NSPR, KMASK, HOT, LOOPF, CHK2=1, INJ, PLAYER=4,3e REQ=n): both banks on
  a bare 6502 beside a sprite-less twin.  Compares the ring with twin-exclusive-or-sprites, checks every slot's
  length to the cycle (screen accesses counted as the Electron's), and that main memory outside screen and
  stack is untouched.  All runs: 0 wrong, every slot exact, 0 main-memory bytes touched.
- `SPR=1 node harness/sptb.mjs FIELDS | node harness/tsum.mjs` (env MODE, NSPR, PACE, KFIX, PLAYER,
  NOSYNC): the emulated Electron.  Takes each slot's recorded image off the ring and runs the playfield's
  own ring check on what is left; reports raster timing.  `harness/spspan.mjs` measures slot lengths.

Emulated Electron, latest build:

| run | fields | ring errors | fields with exact raster timing |
|---|---|---|---|
| playfield alone (regression) | 1,500 | 0 | 1,500 |
| 4 sprites, window still | 2,000 | 0 | 2,000 |
| 1 sprite, map bouncing | 2,000 | 0 | 2,000 |
| 4 sprites, map bouncing | 2,000 | 0 | 1,971 |
| player asked every field, still / right / down | 1,500 each | 0 | 1,500 each |

## 5. What it can and cannot do

- **The fixed slots are not the limit.**  A slot runs about 57 operations per 500 microseconds; the three
  slots above the window hold about 170 operations on a scroll field.  The player (sprite &04, 66 bytes, 39
  of them non-zero) off and on is 78 operations: it fits the three small slots with room to spare, and in
  every test the stream had all run before the window was shown.
- **Variable time is the limit.**  The playfield's frame holds the processor for about 28,000 of a field's
  39,900 cycles, and 34,500-37,000 on fields where its tail makes a vertical step or a map square (most
  fields of a diagonal or fast scroll).  Building the player's list costs about 6,000-7,000 cycles of
  foreground time; scheduling about 2,000 of interrupt time.
- Measured player redraw rate (one player sprite, asked as fast as it can be, no sync): window still: one
  per 1.45 fields; scrolling right every field: one per 3.1; scrolling down: one per 2.65; full-speed
  diagonal: stalls (the playfield leaves about 3,000 cycles a field).  So **"once per field" is not met**;
  the gap is list-building time, not slot time.
- With 4 sprites and the map bouncing at full speed, about 1.5% of fields still come a line late (the
  interrupt handler overruns); 1 sprite, or a still window, is exact.
- Only 5 (sprite, palette) pairs are kept ready (the bank is full: list buffer 2K, sheet 2.3K, pool 1.3K,
  code 9K); the rest go through the slow pixel-by-pixel maker in the foreground.

`docs/optimisation-worklist.md` has what to do about each of these.
