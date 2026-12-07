# The playfield bank (port/pf)

One 16K sideways RAM image, `pf/PF.bin` (built to `build/pf/PF.bin`), that gives a game Exile's whole world
as a scrolling playfield on the Electron: a 224 x 128-pixel MODE 2 window (56 byte columns by 16 character
rows, from screen character 16 of 80) that moves one byte column a field across and two scanlines a field up
or down, or four scanlines a field up or down when there is no column to move (since 2026-11-22: "Two vertical
steps in a field", below).  `pf/pf.ssd` is a disc
with a demo host (`PFDEMO`: Z X : / or the cursor keys) and the image on its own (`PFBANK`, load &8000).

It holds everything: elkgame's display code (the raster lock, the window's scanline loop and its
horizontal-blanking column strip, the display parameters), the tiles, Exile's map generator, the blitters and
the bookkeeping.  It uses no main memory except the screen (&3000-&7FFF), the stack its JSRs need, and one
read of &3000 a field for the raster lock.  Its variables are in the bank.

The engine is elkgame as of its `51d78c0` (21 November 2026: the version run on a real Electron), with the
bank's changes (`docs/elkgame-pf.diff`; branch `pf-lock1` of `~/exile/elkgame`): the raster lock is one
stalled read in line 0, and the window is 56 wide at character 16 (its first pixel at h 127 of the emulator's
1,024 a line; it was 119).  The leak byte is let be (below).

## What the host supplies

- The image in a sideways RAM bank, and that bank paged whenever it calls in.
- A jump (pf_init again somewhere else) is 27 fields of the game's time (it was 46): the picture is made in
  MODE 4, where the display does not hold the processor up as it does in a 20K mode, and the slots' leftover
  is not burnt meanwhile.  What is left: the ring's clearing 6 fields, the rows copied to the ring 5, the
  decoding and the grid about 9, boot_sync and the first window 2 to 3.  (Clearing only the gap cells the
  window needs, 3K of the 20K, would save 5 more: about 25 bytes the bank has not got.)
- `JSR &8000` (pf_init) once: A = the bank's number, X, Y = the map square (0-255 each) of the window's top
  left corner.  Interrupts off.  It clears the screen, draws the first picture, starts the display and
  returns at the first window's exit (about line 158).  The host then enables the display-end interrupt only
  (`LDA #&04 : STA &FE00`) and `CLI`.
- A display-end interrupt handler that clears the interrupt and pages the bank in a fixed number of cycles
  (the demo's is `LDA #&0C : STA &FE05 : LDA bank OR &30 : STA &FE05`), then `JSR &8003` (pf_frame).  pf_frame
  returns at the window's exit, its tail done and a linked sprite bank's `sp_field` called (through the
  inter-bank area: the host's handler knows only this bank), with A = bits 0-3 the moves made since the last
  call (left, right, up, down), bit 4 set when the vertical move was made twice (four lines: the slot's step
  and the tail's), bit 6 the epoch of the target being sought and bit 7 set when the window is at
  it; Y = the vertical step the tail made (3 down, 4 up) with bit 7 if it made a map square.  The slot's
  length is calibrated for the demo's handler (`pf/demo.6502`, d_irq): a handler that takes longer before
  the JSR needs PF_BURN_IDLE (pf/pf.6502) less by half its extra cycles, and PF_U_COL and PF_U_V less by a
  twelfth of them: they are 19 and 12 (since 2026-11-24, docs/minimal-port-plan.md section 21; 6 each before),
  so 144 cycles more is the most.
- Where the window is to go: `pf_seekx` (&8006: X, Y = the byte column, 0-2047) and `pf_seeky` (&8009: X, Y =
  the line, 0-8191), from the interrupt handler; or `pf_target`, the whole target at once from the foreground,
  through the gateway (below).  The window steps toward it a column and two lines a field, or four lines when
  no column is wanted and more than two lines are, the shorter way round the world.
- `pf_link` (&800C: A = a sprite bank's number, &FF none): the fixed time the scroll does not use is then that
  bank's (sp/sp.6502), and pf_frame ends with its sp_field.

### The inter-bank area (pf/ipc.6502): thunks (2026-11-22; the gateway it replaces is gone)

The top of every bank holds the same bytes: one thunk for each routine called from another bank.  `IPC`
(&BFCF, twelve bytes) is the interrupt's: the playfield calls the sprite bank's slot.  `TH_SPDRAW` (&BFDB)
and `TH_PFTARGET` (&BFEA) are the foreground's, for a game in a third bank: each loads the callee's bank from
main memory (TH_PFB &0402, TH_SPB &0403), notes it in TH_CUR (&0401), pages it, calls the routine and ends in
`TH_RET` (&BFF6), which pages TH_HOME's bank (&0400) again.  `pf_target` takes its target from the four bytes
at TH_TG (&0407) and returns the epoch in Y.  An interrupt handler pages TH_CUR's bank when it is done.

(What follows describes the gateway as it was.)

### (historical) The inter-bank area and the gateway (pf/ipc.6502)

Thirty-one bytes at &BFE0 are the same in this bank and the sprite bank.  The first twelve (IPC) are the
playfield's own calls of the sprite bank: its slots (C = 0; X, Y: the time) and sp_field (C = 1).  The other
nineteen (GW, &BFEC) are a gateway for a game in a third bank, with interrupts on:

    GW  STA GW_CUR : STA &FE05 : JSR callee : LDA GW_HOME : STA GW_CUR : STA &FE05 : RTS

`LDA #bank : JSR GW` from the game's bank enters that bank's callee and comes back.  GW_HOME (&0400) and GW_CUR
(&0401) are two bytes of main memory the game owns: its own bank's number, and the bank the foreground has
paged, which its interrupt handler pages again before `RTI` (the handler needs nothing else of the banks: it
is the demo's eleven instructions, 33 cycles by their counts, from its entry to `JSR pf_frame`).  The game's bank must hold the same bytes at
&BFEC-&BFF1 (8D 01 04 8D 05 FE) and at &BFFB-&BFFE (8D 05 FE 60): `min/mkgame.py` copies the whole
gateway from the playfield's image.  A is lost across a call; X and Y come back.

- The sprite bank's callee (`sp_gw`): Y = an entry's low byte (0 sp_init, 3 sp_draw, 6 sp_sync); the seven
  bytes of sp_p pushed before the call, the last pushed its last; X is the entry's (sp_init: the playfield's
  bank).  The caller drops the seven bytes.
- This bank's callee is `pf_target`: four bytes pushed before the call: the target's byte column low, high,
  line low, high (the last pushed).  The tail takes the target whole at the next field's end.  It returns
  Y = the target's epoch (&40 or 0, turned over at each call): the window is there when pf_frame's result has
  bit 7 set and bit 6 equal to it.  A handler that stores pf_frame's A lets the foreground wait with
  `LDA arr : AND #&C0 : CMP want` (want = the epoch OR &80), with no bank switch and no test of its own.

## A field

1. **The slot** (pf_slot): from the display-end interrupt to the raster lock, fixed length whatever it does:
   6,766 to 6,776 cycles on the emulated Electron (6,774 with no move and in a run of column steps; the
   stretching of its screen and stack accesses to the 1 MHz clock is in that).  Every path is a fixed number
   of cycles by construction (pf/sim.py counts them on a bare 6502: one number for no move and one for a
   column step; a vertical step's four, 5 cycles apart), and the lock read is issued within 6 microseconds
   either side of the middle of line 0's fetches in every field (h 232-424 of 0-648: 14 microseconds to spare
   each way).  It does the move the last tail chose:
   - *a column step* (rewritten 2026-11-24: docs/minimal-port-plan.md section 21; the three hidden rows' copy is
     now here, not in the tail): the entering column's twenty character rows decoded into the strip buffer (5 or 6 tiles'
     set-up at about 220 cycles; 20 rows at 163: eight patched operands and an 8-line kernel of `LDX column /
     LDA table,X / STA buffer,Y`); the two of its off-window rows the window shows a part of copied to the
     ring; the leaving column's seven off-window cells zeroed;
   - *a vertical step*: the half tile of the phase's class (16 cells, clipped to the window: the rest go to a
     row of the ring far from the window) and four gap cells, straight into the ring;
   - *nothing* (6,610 cycles burnt).
   **Blank cells are not drawn.**  A cell whose column of its tile's block is the all-zero column has its
   eight bytes zeroed instead of going through the kernel: exactly 84 cycles less, in a column step and in a
   vertical step (there by the 1 MHz clock too: its first store is an odd number of cycles from the test, as
   the kernel's is).  A wholly blank tile of a column step (the grid marks it: no palette table) skips its
   set-up as well: 168 cycles less, and its rows are blank cells.  A column of five whole tiles, against one
   of six parts, has a set-up fewer: 240 cycles.  Each path counts itself (pf_bn: cells; pf_bu: the rest, in
   units of 12 cycles), and what the slot has left is handed on by pf_givu as that many units of 6
   microseconds more: 6 units with nothing blank, up to 236.  So the slot is the same length whatever was
   blank, and the sprite bank gets a working slot after a move, as long as the map was empty.
2. **The engine**: the next field's display parameters, the lock (one read of &3000, issued in line 0's
   fetches: it returns at their end), the three free slots above the window (542, 393 and 574 microseconds:
   burnt, or a linked sprite bank's: pf_give), then the window: on
   each of its lines the strip stores one byte of the
   entering column from the buffer and zeroes one of the leaving column, just ahead of the beam.
3. **The tail** (pf_tail), in the game's time, any length: (until 2026-11-24, after a column step, the entering
   column's three wholly hidden rows copied from the buffer to the ring, about 400 cycles: now the slot's, section
   21 of docs/minimal-port-plan.md); a target given by pf_target taken; up to two map squares into the grid (189-1,326 cycles each, mean 412: about one a field at full
   speed); the next field's move.  Measured by the demo's idle loop against a still window, the foreground
   keeps 90% of its time while scrolling across flat out and 96-97% scrolling up or down.
   With both axes wanted the tail also makes the vertical step (about 6,400 cycles with its stretching, 84
   less for each blank cell: here the saving is the game's time): the foreground then keeps 28-40%.  The tail's worst
   case (that, the copy, two of the slowest squares) is about 10,600 of the 12,400 cycles there are; no field
   of the soaks started late.
   With only a vertical move wanted and the window more than `PF_TV` (8) lines from its target (2026-11-23: it was
   "more than one step"; docs/minimal-port-plan.md section 16), the tail makes a vertical step too, and the
   next slot the other: four lines a field (next section).

## Two vertical steps in a field (2026-11-22)

The user: "support double-rate vertical scrolling if there's no horizontal scrolling to do (so run both
interrupt mode and "diagonal"-style notch workloads)".  The diagonal's machinery, reused as it is: on a diagonal
the tail calls `vj_do` itself after the window (a vertical step writes nothing the window shows: its half tile is
half row H + 9 going down, the one above H going up, and its gap cells are off the window's rows), records it in
`pf_tv` and `pf_done`, moves the wanted rectangle (`pt_bnd`), and the next slot makes the column step.  Now the
tail's choice (`pt_h`, pf/pf.6502) is:

- a vertical step wanted (and the grid holds its squares: `pf_try`), and this tail has not made one: the tail
  makes it, here, when a column step is wanted too (the diagonal, as before) or when more than this one step is
  wanted (the distance's low byte is not the step's own 2 or -2); then it works out the moves wanted again from
  where the window now is (`pt_re`), so the grid test and the target are those of the window after its step;
- then, as before: a column step for the next slot if one is wanted, else the vertical step if one is still
  wanted (the slot's own: interrupt mode), else nothing.

So with no column to move the window goes four lines a field: one step in the tail (after this field's window)
and one in the next slot (before the next field's), both before the next window is shown, and nothing a window
shows is written while it is shown.  The step left to make when only two lines remain is the slot's (it costs the
game nothing there).  Each step keeps the invariant by itself (a step's half tile and gap cells depend only on the
window's place when it is made), so two in a field need nothing new in the ring; the grid's squares are a square
ahead in every direction and two are made a field, so the second step is refused (`pf_try`) only where the first
used up the squares made (the window then goes two lines that field).

**The cost is the game's time**, as a diagonal's vertical step is: about 6,400 cycles of the tail (with
stretching; 84 less a blank cell).  Nothing at interrupt time changes: the slot, its paths, its hand-over and the
three slots above the window are the same bytes at the same addresses (the image differs from &B09D, the tail, on,
and in four untimed operands below it), so every length and the raster lock are as they were by construction, and
were measured again (below).  The column step's share of the field (its slot work and the tail's 400-cycle copy of
the hidden rows) is not spent in such a field, so the tail's worst case is no more than a diagonal's.  The
foreground count of the demo's idle loop (pftb, 20,000 fields each): held down 219.4 a field (596 at two lines a
field), up 212.1 (599): about a third of the game's time while the window moves vertically, for twice the speed.

**pf_frame's result**: bit 4 is set when the vertical move was made twice (the slot's step and the tail's, the
same way): the moves' four bits cannot say four lines.  `pf/demo.6502` keeps its copy of the window's place by it,
and aims sixteen lines ahead (it was four, which a double step would always reach in one field, then eight, which
at `PF_TV` = 8 never doubles; its aim is one add since 2026-11-23: the sixteen single increments it took, in the
interrupt after `PF_FRAME`, made held diagonals late in 15 fields of 20,000).

**The sprite bank** is told the moves as before: sp_field's X (the next slot's move) and Y (the tail's step), so
it sees four lines (`m_dy[X] + m_dy[Y]`).  Its window copy, clip and view (`sf_step`, `sf_pub`) are by
arithmetic on any number of lines below eight (the half row changes by one at most); `kp_forget`, which forgets
the particles' kept pixels in the cells a step takes, assumed two lines and was rewritten (sp/partf.6502): a cell's
key 8 x half row + class, as a byte, is (line >> 1) & 255, consecutive steps' keys are consecutive, so a four-line
step forgets keys K and K + 1 (14 bytes shorter than before; py65 test against the old routine run twice for
every four-line step: 3,000 random cases, 0 differences).

**Where the bytes came from** (the bank had 1 free; the new choice in the tail, with bit 4 of the result, is 21
longer, its two dead `CMP #3` tests gone with the old one): `pf_fill`'s square (`square_x`, `square_y` are adjacent:
one indexed add, the strip's kind now numbered 1 row, 2 column) 15; the tail's `CMP #12` test, dead since the
request became the tail's own sums (both bits of an axis are never set) 4; a reload of `pf_y` in `pf_init` 3.
Free now: 2 at the top, and 21 in pieces of 1 to 7 bytes in the engine's gaps and before the aligned tables.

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

## The leak byte

On a real ULA a write to the mode register (&FE07) while a line is being fetched puts RAM[&7E07] on the screen
in place of that slot's own byte (elkgame's DESIGN.md 4.5), and the engine makes two such writes on every
window line, both in the margins.  &7E07 is a byte of the ring: line 7 of the cell at &7E00.  elkgame's own
builds keep it zero; **this bank lets it be** (the user's decision, 22 November 2026): it holds whatever the
map or a sprite puts there, the picture has no forced-black byte, and on a real ULA a thin bar of that byte's
colours may show in the margins beside the window while it is non-zero.  In the PF build the engine's strip
build does not zero it, and neither bank does anything about it.  (Keeping it zero was built and measured
first: 73 to 85 microseconds of every slot, about 140 bytes here and 32 in the sprite bank.)

elkx's `leak` audit (every &FE07 write in a fetch of lines 29-157, and the byte's value then) is still run by
pftb and sptb, and printed; it fails nothing.  A walk has about a third of those writes made with the byte
non-zero.

## The image

| | |
|---|---|
| &8000-&8CAC | elkgame, PF=1 build (3.2K): entries, frame top, the window's 16 line blocks and gadgets, lead-in variants, strip build, display set-up, WRAPHI, variables, the 168-byte strip buffer.  The bank's variables (from &8B0D: pf_x, then pf_y), small tables, the move's trial, pf_frame's end and pieces of pf_target and pf_givu sit in its four gaps |
| &8CAD-&8CFF | small tables; pf_givu |
| &8D00-&8FFF | (since 2026-11-24) the tile and block index tables (each within a page), palettes, the hidden rows' tables, small tables |
| &9000-&9FFF | the tiles' columns (es_ca, es_cb: 2 x 8 pages, each 8-page aligned: the kernel's column pages are patched by EOR, KHE) |
| &A000-&A43F | 68 palette tables |
| &A440-&A6FF | clip table, untimed routines, the grid (3 x 128), background sprite tables |
| &A700-&B09C | the slot: dispatch, the slots above the window, pf_give and the burn, column step (tiles, rows, blank cells and tiles, copy, zero), vertical step (and its blank cells) |
| &B09D-&B472 | the tail: a target taken, grid upkeep, the move's choice, a square's tile and table |
| &B473-&BEBA | Exile's map code and its tables (the mapped data alone is 1,024 bytes) |
| &BEBB-&BFD2 | pf_init, the end of pf_target |
| &BFE0-&BFFE | the inter-bank area and the gateway (pf/ipc.6502) |

Free (2026-11-22, after the two vertical steps): 2 bytes below the inter-bank area and 21 in nine pieces of 1 to
7 (the engine's gaps G1-G4: 1, 1, 2, 4; before the aligned tables: 7, 4, 0, 1, 1).  (Before: "33 bytes: 3 below
the inter-bank area, 1 above it, 10 at &88F6 and 19 in six pieces of 1 to 7", an older count.)
(The blank paths, the working slot's hand-over, pf_frame's end, pf_target and the gateway took about 265; the
tail's copy of the hidden rows, rewritten by table, gave back 77 and is quicker.)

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
  (Until 2026-12-07, `FPGA=1` ran the engine's FPGA ULA lead-in schedule against the emulator's FPGA model; both are gone: the real
  ULA only, `docs/minimal-port-plan.md` section 69.)
  Results for the image with two vertical steps a field (2026-11-22; `pf/PF.bin` md5 b06ea9c6e0828313b9f4c47e94d68413; the image
  before is `pf/PF-2lines.bin`), the same twelve runs of 20,000 fields: 0 fields with ring errors, 0 wrong
  pictures of 3,999 compared in every run, every field `pal 29/712 exit 158/8`; the marker read at h 200-344 over
  all (none 248-328, right or left 248-328, down or up 216-344, diagonals 200-328: as before); fields with two
  vertical steps: held down or up 19,997 of 20,000, the walk 4,762, the corner walk 6,501.  `pf/sim.py 20000 7`
  (targets now 1, 2, 3 or 32 steps ahead; NEAR=1 the old one step): 0 wrong, 4,065 fields with two vertical
  steps, the slot 6,760 / 6,506 / 6,274-6,279 as before; also NEAR=1, KMASK=12 (vertical only) and the corner
  (X0=255 Y0=255): 0 wrong, the same lengths.  `pf/memcheck.py 3000` (now driven by targets: it set `pf_req`,
  which the tail works out for itself, so its walk had not moved): only the stack, and the ULA at start-up.
  (`sptb` drives the sprite bank's old `sp_draw` interface, gone since section 13 of the port's plan, and was not
  run; the game's run checks the sprite bank's window against the playfield's at every picture.)
  Results for the image before (`pf/PF-2lines.bin`, md5 fe881d5bc8d4c128d322e1e97d25cc80 when recorded), twelve
  runs of 20,000 fields: a random walk; each of the eight held moves and none (KFIX 0, 2, 1, 8, 4, 10, 9, 6,
  5); a walk from the map's wrap-round corner (SEED=777 PFX0=255 PFY0=255); a walk with FPGA=1 (since removed).  Every one: 0
  fields with ring errors, 0 wrong pictures of 3,999 compared, every field `pal 29/712 exit 158/8`.  The marker
  read before the lock read: h 200-344 over all (none 248-328; right or left 248-328; down or up 216-344;
  diagonals 200-328); with the sprite bank linked (`sptb`, 13 runs) 200-376.  The lock read is 48 on: h
  248-424 in all, of the fetches' 0-648.  `pf/sim.py 20000 7`: 0 wrong; the slot 6,760 cycles with no move,
  6,506 a column step whatever was blank, 6,274 to 6,279 a vertical step.  `pfspan`, 6,000 fields each of
  none, the six held moves and the driver's bouncing, with and without the sprite bank: the lengths above.

## Calibration

All of it is against the emulated Electron (elkx's `io`: a field's &FExx accesses with their raster places;
`timing`; `lockr`: the least and greatest place of the marker read 3 microseconds before the lock read).

- PF_US_A, PF_US_B, PF_US_C (542, 393, 574 microseconds): the three slots above the window, as pf_give's
  times: the engine's writes on lines 9 and 19 must be at h 920 and the palette line's first at 29/712 (the
  window's exit is then at 158/8).  `sp/costs.6502` has the same three numbers (SP_S6, SP_S7, SP_S8).
  (`CAL_PFB` in elkgame's cal.inc records the second slot's length against the engine's own; nothing uses it.)
- PF_PAD_SEG: a column step over five whole tiles padded to one over six (pf/sim.py GRP=1).
- (2026-11-24, docs/minimal-port-plan.md section 21) PF_U_COL 19, PF_P_COL 9, PF_U_V 12, PF_P_V 6, PF_U_SEG 12, PF_P_SB 2,
  PF_U_AL 17, PF_PAD_SEG 7: pf/sim.py's column step is now 6,440 cycles (it was 6,506: the 66 cycles less are the 1 MHz
  stretching of the hidden rows' 24 screen stores, which the bare 6502 does not count; pfspan: 6,774 as every path);
  no move 6,760 and the vertical step 6,274-6,279 as before.  The text below gives the values before.
- PF_BURN_IDLE (3305 microseconds; SP_SB is the same number): the slot's burn with no move.  PF_U_COL, PF_U_V
  (6, 6): the units of 6 microseconds a column step and a vertical step have left with nothing blank
  (PF_P_COL, PF_P_V: cycles that trim them: 0); PF_U_CELL, PF_U_SEG, PF_U_AL (7, 14, 20): the units a blank
  cell, a blank tile's set-up and an aligned column give back (PF_P_VB, PF_P_SB, PF_PAD_SEG: the cycles that
  make each saving whole units: 2, 6, 13).  PF_GIVU_PAD (180 cycles): the slot after a move with no sprite
  bank, as long as the sprite bank's with nothing to draw (its SP_PM trims the other side).  All set so that
  the slot is the same length whatever the move and whatever was blank: `harness/pfspan.mjs FIELDS KEYS`
  (PF=1 or SPR=1) gives elkx's `lspan` from pf_slot to the engine's setup_frame by the paths taken (1 no move,
  2 column step, 4 vertical step, 8 a blank cell of a column, 10 a blank tile, 20 a blank cell of a vertical
  step): 6,774 cycles; a vertical step 6,770 to 6,776; some column steps of a diagonal 6,768; the same with
  and without blank cells and tiles, with and without a sprite bank.
  They set where the engine's last write before the lock (line 0's mode, &FE07) lands: it must be before
  line 0 begins, and is at h 728-920 of the 1,024 of the line before: 6.5 microseconds before line 0 at the
  latest (8.5 with the demo's host; the two-bank driver's interrupt is taken up to 2 microseconds later).
- `CAL_PFREM` (elkgame cal.inc, 40 cycles): the delay from that write to the lock read, which puts the read
  in the middle of line 0's fetches: the marker read at h 184-376 over every soak below, the lock read itself
  48 on, at 232-424 of 0-648.  (The engine's own frame_tail waits at least one pass of 64 cycles there: the bank's version waits
  none in a 312-line field and 128 cycles in a 313-line one, and the bank's slot has the difference.  And
  frame_irq goes to ula_apply by a jump, not a call: a return's stack reads after line 0 had begun would
  stall as the lock read is meant to.)
- A slot's length must not depend on where the code is: `ZSW`'s branch (cj_zero) asserts that it does not
  cross a page (code moved before it can make it: then pad: the `SKIP` before cj_zero), and cj_seg's and the
  hand-over's branches likewise.

## Against the engine before (30fcc10, the two-read lock)

| microseconds a field | before | on the new engine | with the blank paths |
|---|---|---|---|
| the three slots above the window | 478, 393, 574 | 542, 393, 574 | the same |
| the slot below, no move | 3291 | 3305 | 3305 |
| the slot below, a column step | 104, burnt | 120, burnt | a working slot: 36 and 42 a blank cell, 84 a blank tile's set-up, 120 an aligned column: 481 more on a walk's average (most 1,380) |
| the slot below, a vertical step | 122, burnt | 137, burnt | a working slot: 36 and 42 a blank cell: 228 more on a walk's average (most 672) |

(A walk: `pf/sim.py 20000 7`: 6.8 of a column step's 20 cells blank, 5.4 of a vertical step's 16.)  The
foreground's count (the demo's idle loop, 1,200 fields; in brackets the engine before): still 638.5 (640.5);
right 568.8 (564.8); left 566.9 (563.0); down 596.2 (597.7); up 599.1 (600.8); right-down 175.9 (159.7); left-up
252.3 (174.9); a 3,000-field walk 469.1 (457.1).  The 0.3% less with no column step is pf_frame's end (the
sprite bank's sp_field called, the result made: about 30 cycles a field, which a host's handler no longer
spends itself).  The player test of docs/sprite-bank-simple-plan.md section 13, loops in 1,500 fields (before,
new engine, now): still 1,504, 1,506, 1,504; right 806, 830, 1,018; left 766, 785, 1,088; down 835, 859, 920;
up 818, 847, 943; right-down 334, 343, 427; left-up 352, 359, 586.

## What does not fit the slot, and why

- **Map squares** are made by the game's own generator, whose time depends on the square (189 to 1,326 cycles):
  the slot must be one length, so they are the tail's.  About one a field at full speed.
- (Done 2026-11-24, docs/minimal-port-plan.md section 21: the column step was made about 570 cycles quicker and the copy moved into the slot.)  **Three rows of a column step** (the entering column's wholly hidden ones): the slot has 240 cycles left in
  a column step's field and they take about 530 with their stretching.  What would bring them in: a kernel
  for each of the four (half, up-down) variants instead of patching eight page bytes a tile (about 350 cycles
  a column, about 500 bytes: the image has 43 free).
- **Both axes in one field**: a column step and a vertical step are 6,260 and about 6,015 cycles of the bare
  6502's count, where the whole slot is 6,760 with no move.  So on a diagonal the vertical step is the tail's,
  every field.  Likewise two vertical steps (about 12,000): the second is the tail's.
- The three slots above the window are the engine's delays (CAL_TA, CAL_TB + CAL_PFB, CAL_TC): 542, 393 and
  574 microseconds, less 62 each for a sprite bank's own time.

Known: a vertical step's slot is one of four lengths 5 cycles apart on the bare 6502 model (the lock takes it);
and the engine's exit writes &FE08 and &FE09 in the first fetches of line 158 (elkgame DESIGN.md section 11).
