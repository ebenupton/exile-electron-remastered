# The playfield bank (port/pf)

One 16K sideways RAM image, `pf/PF.bin` (built to `build/pf/PF.bin`), that gives a game Exile's whole world
as a scrolling playfield on the Electron: a 224 x 128-pixel MODE 2 window (56 byte columns by 16 character
rows) that moves one byte column a field across and two scanlines a field up or down.  `pf/pf.ssd` is a disc
with a demo host (`PFDEMO`: Z X : / or the cursor keys) and the image on its own (`PFBANK`, load &8000).

It holds everything: elkgame's display code (the raster lock, the window's scanline loop and its
horizontal-blanking column strip, the display parameters), the tiles, Exile's map generator, the blitters and
the bookkeeping.  It uses no main memory except the screen (&3000-&7FFF), the stack its JSRs need, and one
read of &3000 a field for the raster lock.  Its variables are in the bank.

## What the host supplies

- The image in a sideways RAM bank, and that bank paged whenever it calls in.
- `JSR &8000` (pf_init) once: A = the bank's number, X, Y = the map square (0-255 each) of the window's top
  left corner.  Interrupts off.  It clears the screen, draws the first picture, starts the display and
  returns at the first window's exit (about line 158).  The host then enables the display-end interrupt only
  (`LDA #&04 : STA &FE00`) and `CLI`.
- A display-end interrupt handler that clears the interrupt and pages the bank in a fixed number of cycles
  (the demo's is `LDA #&0C : STA &FE05 : LDA bank OR &30 : STA &FE05`), then `JSR &8003` (pf_frame) with
  A = the move wanted next: bit 0 left, bit 1 right, bit 2 up, bit 3 down.  pf_frame returns at the window's
  exit with A = the moves made since the last call, as the same bits (pf_x and pf_y are the position).  The slot's
  length is calibrated for the demo's handler (`pf/demo.6502`, d_irq): a handler that takes longer before the
  JSR needs PF_BURN_IDLE, PF_BURN_COL and PF_BURN_V (pf/pf.6502) reduced by half its extra cycles.
- The game has the time from the window's exit to display end (lines 158-255), less the tail (below).

The window's position can be read from the bank: pf_x (2 bytes: byte column, 0-2047) and pf_y (2 bytes: map
line, 0-8191, even); their addresses are in `build/pf/symbols.txt`.  The world wraps both ways.

A move wanted in one field's call is chosen in that field's tail and made in the next field's slot: two fields
from the call to the picture.  With both axes wanted the column step is the slot's and the vertical step is
made in the tail itself (it writes nothing the window shows): a diagonal moves a column and two lines every
field, the vertical step a field sooner than the column step, at the cost of the game's time (below).

## A field

1. **The slot** (pf_slot): from the display-end interrupt to the raster lock, 6,719 cycles of the bank's own
   2 MHz time (more with the 1 MHz stretching of its screen and stack accesses), fixed length whatever it does:
   every path is the same number of cycles by construction (pf/sim.py counts them), and the lock read lands
   within 6 microseconds of the same place in every field.  It does the move the last tail chose:
   - *a column step* (6,207 cycles and its stretching; 250 burnt): the entering column's twenty character rows
     decoded into the strip buffer (5 or 6 tiles' set-up at 258 cycles; 20 rows at 165: eight patched operands
     and an 8-line kernel of `LDX column / LDA table,X / STA buffer,Y`); the two of its off-window rows the
     window shows a part of copied to the ring; the leaving column's seven off-window cells zeroed;
   - *a vertical step* (5,917 cycles; 284 burnt): the half tile of the phase's class (16 cells, clipped to the
     window: the rest go to a row of the ring far from the window) and four gap cells, straight into the ring;
   - *nothing* (all burnt).
2. **The engine**: the next field's display parameters, the lock, the three free slots above the window
   (left as delays: not used), then the window: on each of its lines the strip stores one byte of the
   entering column from the buffer and zeroes one of the leaving column, just ahead of the beam.
3. **The tail** (pf_tail), in the game's time, any length: after a column step, the entering column's three
   wholly hidden rows copied from the buffer to the ring (about 470 cycles: what of a column step does not fit
   the slot); up to two map squares into the grid (189-1,326 cycles each, mean 412: about one a field at full
   speed); the next field's move.  Measured by the demo's idle loop against a still window, the foreground
   keeps 90% of its time while scrolling across flat out and 96-97% scrolling up or down.
   With both axes wanted the tail also makes the vertical step (about 6,400 cycles with its stretching: half
   the time between the window's exit and display end): the foreground then keeps 31-35%.  The tail's worst
   case (that, the copy, two of the slowest squares) is about 10,600 of the 12,400 cycles there are; no field
   of the soaks started late.

## How the picture is kept

The ring is elkgame's: &3000-&7FFF as a tape of 2,560 eight-byte cells, 72 to a row (56 window, 16 gap, kept
zero).  The bank keeps `pa0`, the address of the window's first cell, and steps it 8 a column, 576 a row.

With y the window's top line, H = y >> 4 its half row and k = (y & 15) >> 1 the phase, and a column's class
its map square column & 7 (keyed to the world, not the screen):

- every window column holds the map in twenty rows: from row 2H if its class < k, else from 2H - 2 (so the
  top and bottom of the column edge are whole half tiles);
- the gap cells are zero in the rows the window shows and the one above, and in the half rows beyond them
  as far as the vertical steps have brought them in.

A step down draws class k of half row H + 9; a step up draws the new phase's class of the half row above.
Either zeroes four gap cells: of the half row's first row for a phase below 4, its second otherwise; the
columns with (column >> 2) & 3 = phase & 3.  A column step's leaving column is zeroed in all twenty-two rows
either class reaches (a row lower going right: its cell there is the row above's gap cell).

The map: Exile's generator (`determine_background` and the palette code, cut from the game's source by
`tools/scroll/mkwmap.py` and `pf/mkpfmap.py`, its zero-page variables moved into the bank) fills a 16 x 8
grid of squares around the window, a column or row of squares at a time, at most two squares a field, a
square ahead of the window in every direction.  A move is made only if the grid holds every square the
window would then need.  Each square is a tile (51 of them, as 256 distinct 8-line columns pre-split into two
0-15 indices), its mirrors, and one of 68 sixteen-byte palette tables.

## The image

| | |
|---|---|
| &8000-&8CAC | elkgame, PF=1 build (3.2K): entries, frame top, the window's 16 line blocks and gadgets, lead-in variants, strip build, display set-up, WRAPHI, variables, the 168-byte strip buffer.  The bank's variables (from &8B0D: pf_x, then pf_y), small tables and the move's trial sit in its four gaps |
| &8D00-&9CFF | the tiles' columns (es_ca, es_cb: 2 x 8 pages) |
| &9D00-&A13F | 68 palette tables |
| &A140-&A6FF | clip table, tile and block index tables (each within a page), palettes, the grid (3 x 128), background sprite tables; untimed routines in the room between |
| &A700-&B018 | the slot: dispatch, burn, column step (tiles, rows, copy, zero), vertical step |
| &B019-&B371 | the tail: grid upkeep, the move's choice, a square's tile and table |
| &B372-&BDB9 | Exile's map code and its tables (the mapped data alone is 1,024 bytes) |
| &BDBA-&BEEC | pf_init |
| &BEED-&BFFF | free (247 bytes) |

## Building and checking

- `pf/build.sh`: elkgame (`~/exile/elkgame`, `PF=1`, `cfg/pf.cfg`), the map code, `pf/pf.6502`, `pf/mkpf.py`
  (tables, the image, the demo and disc).  The engine's changes are in `docs/elkgame-pf.diff`.
- `python3 pf/sqcheck.py`: all 65,536 map squares through pf_sq on a bare 6502 against the game's own
  (`tools/scroll/squares.bin`): 0 wrong.
- `python3 pf/sim.py FIELDS SEED`: the bank on a bare 6502 with a model of the strip: window, region and gap
  cells against `map/world.bin` every field, and the slot's cycle count by move (GRP=1 groups the column
  step's; they must be one number each).  (py65's DEC abs is 3 cycles; the scripts correct it.)
- `python3 pf/memcheck.py`: every access outside the bank and the screen, on a bare 6502: only the stack, and
  the ULA at start-up.  (On the emulated Electron: no store below &3000 from the bank's code but to the stack.)
- `PF=1 node harness/pftb.mjs FIELDS` (env SEED, KFIX, KMASK, PFX0, PFY0, PICEVERY): the same on the emulated
  Electron, plus the displayed picture against the map and every field's raster timing.
  `FPGA=1` runs the engine's other lead-in schedule (ENG_SCHED = 0) against the emulator's FPGA ULA model.
  Results for the image as it stands (2026-11-21): held keys, 1,198 of 1,200 fields move in each of the four
  directions (1 column a field; 2 lines a field) and 599 + 599 on each diagonal; random walks of 30,000
  fields x 2 seeds and 8,000 x 4 starts (the map's wrap-round corners among them): 0 ring errors, 0 wrong
  pictures of 18,000 compared, every field `pal 29/712 exit 158/8`, the lock read at h 320-512 of line 0.
  A last walk of 100,000 fields: the same (19,999 pictures).  With the diagonal's vertical step in the tail
  (the image as it now stands): held diagonals move both axes in 1,198 of 1,200 fields; walks of 30,000 x 2
  and 8,000 x 2 fields: 0 ring errors, 0 wrong pictures of 15,196, every field's timing standard.  (The build before the last tail changes:
  200,000 fields, 66,666 pictures, the same.)

## Calibration

- `CAL_PFB` (elkgame cal.inc): the top-of-frame delay that replaces what the shorter strip build no longer
  takes: the line 19 write must be at 19/920 and the palette line at 29/712 (the harness's `io`).
- PF_PAD_SEG: a column step over five whole tiles padded to one over six (pf/sim.py GRP=1).
- PF_BURN_IDLE, PF_BURN_COL, PF_BURN_V (3304, 125, 142 microseconds): each move's burn, set so the lock read lands near
  h 464 of line 0 (the harness's `timing`; sweep with scratch cal1/cal2-style scripts: patch the immediates).

## What does not fit the slot, and why

- **Map squares** are made by the game's own generator, whose time depends on the square (189 to 1,326 cycles):
  the slot must be one length, so they are the tail's.  About one a field at full speed.
- **Three rows of a column step** (the entering column's wholly hidden ones): the slot has 250 cycles left in
  a column step's field and they take about 530 with their stretching.  What would bring them in: a kernel
  for each of the four (half, up-down) variants instead of patching eight page bytes a tile (about 350 cycles
  a column, about 500 bytes: the image has 247 free).
- **Both axes in one field**: a column step and a vertical step are 6,207 and 5,917 cycles of a 6,719 slot.
  So on a diagonal the vertical step is the tail's, every field.
- The three slots above the window are untouched (they are the engine's delays, CAL_TA, CAL_TB + CAL_PFB,
  CAL_TC: 3,151 cycles a field).
