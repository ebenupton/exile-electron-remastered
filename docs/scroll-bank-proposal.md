# Proposal: a scroll bank for the Electron port

Status: proposal, nothing built. Written 2026-11-20 after the row renderer (docs/scroll-elkgame.md
section 15) showed that the present split cannot reach two lines a field. Third turn: decoding
straight into the display (section 2) replaces the decoded-tile cache of the second.

Decided: cut elkgame's hosted image as needed; slot 6; object squares ignored for now.

## 1. Why

Today the work is spread over three banks, each full:

| Bank | Holds | Free |
|---|---|---|
| Engine (6) | elkgame's scanout, one edge buffer (HBUF), the transposed sheet, the column renderer | 19 bytes |
| Cold (5) | game code, the game's sheet, the row renderer squeezed into the end | 26 bytes |
| Main RAM | the descriptor grid (map square mod 8 x 8), glue | 2 bytes |

Every speed-up I found needs space. What the measurements say (2 MHz cycles; a field gives the scroll
units 4,041):

- Main RAM is 1 MHz. A ring store through the zero page costs about 12, `STA abs,X` about 8,
  `STA abs` about 5.5. A vertical step is 144 ring bytes, so stores alone are 1,150 to 1,700.
- Rendering from the sheet through a palette table costs 26 to 30 a byte on top. A column (128 to 136
  lines) is about a field (0.864 columns a field saturated). A row pair is about 3,100 all-empty,
  4,200 typical, 6,000 all-full.
- Squares that are not full 16 x 32 tiles go a pixel at a time: 3,703 each. They are 4.4% of squares
  but come in runs.

So rendering from the sheet at the edge, every time, is the cost. The proposal is to stop doing that.

## 2. The idea: decode straight into the display, a tile's worth at a time

The present renderers pay a tile's set-up (descriptor, palette table, mirror, sheet pointers) for
every column and every line pair, and then deliver one byte column or two lines. The second turn of
this plan cached decoded tiles and copied from them. Your suggestion is better placed: decode once,
**into the place the display reads**, and take a tile's worth of structure each time.

### 2.1 Columns: a square column into eight edge buffers at once

A square is 8 byte columns wide. Decode the whole square column beyond the window's edge in one job,
by sheet line: each sheet byte gives two adjacent screen bytes, stored into two adjacent column
buffers. Eight buffers hold the next eight column steps.

- **No copy and no patching in the tails.** elkgame's tails already do `ldy hrow` / `lda HBUFk,y`.
  Lay the eight columns side by side in each phase array (`HBUFk[20 c + row]`, 160 bytes a phase,
  1,280 in all): a commit just sets `hrow = 20 c + row`. The tails' `inc hrow` still walks the rows.
- **Twenty rows deep**, as HBUF is now: the 17 the window can show and three of look-ahead, so a
  vertical step usually needs nothing from the column side. When the band moves past them, one cell
  row of 8 columns (64 bytes) is decoded onto the end.
- **Both edges kept warm.** A strip each for the left and the right edge (2,560 bytes), so a reversal
  does not wait for a decode. Switching sides patches the tails' sixteen buffer operands at a commit.
- The commit also writes the entering column's cells in the look-ahead rows where they are due
  (2.2), from the buffer, and zeros the leaving ones: a fixed couple of dozen stores, as `colop` did
  for the demo.

Cost: 136 lines x 8 columns = 1,088 bytes a square column. At 15 a byte (one sheet read, two
table lookups, two stores to sideways RAM) that is about 16,500, or **~2,100 a column step**,
spread over the eight fields before it is needed. Today a column is 3,500 to 4,600, all in its own
field. Set-up per square is paid once per eight steps instead of every step.

### 2.2 Rows: the demo's notch, decoding whole cells into the ring

elkgame's own vertical step (notch.s) keeps this invariant on the two look-ahead rows, with phase
k = (wy AND 7) / 2 and class = (map column >> 2) AND 3:

- a cell of the row below is right if its class <= k;
- a cell of the row above is right if its class <= 3 - k.

A two-line step in either direction makes exactly one (row, class) newly due: five 4-cell blocks,
20 whole cells, 160 bytes. The row is complete just as it comes into view. I would adopt it as it
stands, with the tile decoder in place of the demo's pattern:

- **Constant work per step, either way.** Nothing is rendered ahead and nothing is wasted on a
  reversal, so the banked pairs, the step stage and the `elk_oxg` gate of my row renderer all go.
- **A block is half a tile wide and one cell row high**: two sheet bytes by eight lines. One set-up
  serves 32 bytes, against one per square per line pair now.
- **Stores as `nstore` does them**: `STA page+line,X` with X the cell's low byte and the page patched
  per block (blocks are 32-aligned and never cross a page). That is ~8 a ring byte, against 12 to 14
  through the zero page.
- About 15 of the 20 cells are the window's and 5 are the gap's (zeros).

Cost: 120 decoded bytes at ~23 (sheet read, pair-table lookup, `abs,X` store) and 40 zeros at 8,
plus five block set-ups: **~3,600 a step**. With palette tables indexed by the raw sheet byte (no
AND; 512 bytes a key, a few keys kept) ~16 a byte: **~3,000 a step**. Today a step is 3,100 (empty)
to 6,000 (full), and far more on narrow sprites.

### 2.3 Against the decoded-tile cache

| | Decode into the display (this turn) | Decoded-tile cache, then copy (last turn) |
|---|---|---|
| A column step | ~2,100, spread over 8 fields | ~1,300 |
| A two-line step | ~3,000 to 3,600 | ~1,700 |
| Both in one field (budget 4,041) | no: ~5,100 to 5,700 | yes: ~3,000 |
| Worst case | known and the same every step | a cache miss waits a field or more |
| Space | buffers 2,560, tables ~1,500 | cache 3,150, one buffer |
| Moving parts | the demo's invariant; no cache, no banking | cache index, eviction, decode-ahead, banking |

All these costs are estimates from the measured store and read times, not from running code.

**Recommendation: decode into the display.** It meets the target you set (a column a field, or two
lines a field), its cost does not depend on the tile mix, and it reuses a scheme elkgame has
already proved. What it gives up is both at once: a sustained full-speed diagonal would run at
about 0.75 of each axis, with the window's lag (15 columns, 16 lines) taking up bursts. If that
matters later, the cache can be added behind the same two interfaces.

**Narrow and offset sprites** (4.4% of squares) need a decoder path with per-byte validity, perhaps
35 a byte. A row of them takes a step past a field; because units are a block each, it is slower
there, not stalled.

## 3. What lives in the bank

As you said: the tiles, the map, the blitters, the scanout span code and the edge buffers. The span
code and edge buffers must share the bank because the tails read the buffer in the visible part of
the line, and the assembler writes it.

### 3.1 elkgame's scanout, read in detail

The hosted image is 9,133 bytes, but the span code is what you expected. By label, from
`build/hosted/elk.lbl` and the sources:

| Part | Bytes | Needed by the host? |
|---|---|---|
| **Span code**: the 16 line blocks and their tails (LOOP, LOOP2), the lead-in variants, the row gadgets, the frame tail and boot sync | **1,602** | yes |
| Frame control (`frame.s`: interrupt entry, the slots' calls, the lock) | ~650 | ~450: the commit and behind-field paths never run (below) |
| Display parameters (`setup_frame`, `rowaddr`, `addrow`) | 306 | yes |
| Strip build (`build`, `bld_cols`) | 532 | ~430: about 100 of it computes the demo's colour pairs |
| `colop`: the demo's edge rows on its own commits | 1,182 | **no** |
| Hash pattern tables PERM, PE, PO, PEM, POM, and MOD160 | 1,536 | **no** |
| BEH (the engine's own two-column commit table) | 256 | **no** |
| `nstore` and its plan (the demo's vertical step) | ~165 | **no**: not called under HSLOT, still linked |
| Demo tables (SCRIPT, KDX/KDY, RDX.., MLINE, LE, COFF.., XIN/XOUT) | ~290 | **no** |
| Address tables: R576L/H (640), RINGHI, MAPHI, WRAPHI, MOD2560H (256 each) | 1,664 | yes, as written |
| Lead-in and block tables (VSP.., BLK.., TAIL.., HK.., GOFS, KEEP/TAKE, SCHKEEP/SCHSET) | ~480 | yes |
| `init`, variables, one edge buffer | ~470 | ~400 |

Why the dead parts are dead: the host commits by setting `smode`, `sxin`, `sxout`, `k0` and `hrow`
itself. The engine's own commit pipeline (`cnext`, `cnext2`, `hnew`) stays at zero (I watched all
three for 1,300 fields), so `colop`, the behind-field path and BEH are never reached. Under HOSTBUF
the tails load the edge buffer, so the hash pattern's colour pairs are computed and never shown.

So the scanout the host needs is about **5,350 bytes**, and about **3,800 can go**. A further ~1,000
could come from the four 256-byte wrap tables (a compare and subtract instead of a lookup, a few
cycles each in fixed-length setup code); I would leave that until the space is needed.

Cutting these is a change to elkgame's hosted build only, like the HOSTBUF changes already there.
The cut code sits in fixed-length paths, so the frame's delays (`cal.inc`) need retuning afterwards;
the timing histogram is the gate.

### 3.2 The bank's budget

| Item | Bytes (est.) |
|---|---|
| elkgame hosted scanout after the cuts | ~5,350 |
| Edge buffers: two strips of 8 columns x 20 rows (replacing the one buffer) | 2,560 |
| Source tiles: one sheet copy, row-major | 1,900 |
| Palette tables: the pair table, and raw-byte tables for 2 keys | ~1,300 |
| Map: the procedural map code and its data | ~1,500, to be measured |
| Tile decoder: column-strip and block forms; full, mirrored, narrow, odd start | ~1,400 |
| Vertical step: the plan and the block stores | ~500 |
| Column commit: the look-ahead cells, the side switch | ~300 |
| Scheduler: units never dearer than a field | ~500 |
| **Total** | **~15,300 of 16,384** |

About 1,000 bytes spare, or 2,000 with the four wrap tables replaced by code.

## 4. The map in the bank

Today the game writes square descriptors into a main-RAM grid as its view moves, and the renderers
read it. That grid is why a row can only start when the window is level with the view across, and
why the testbed has to refill it.

With the map code in the bank, the scroll side computes any square's descriptor itself, for the
squares just beyond the window's own edges. The window no longer depends on what the game has looked
at. The game keeps its own copy by the collision code, as you suggested.

Two things I need to settle before relying on it:

- **Time.** `calculate_background` is variable-length. I would measure it over all 65,536 squares in
  the emulator and charge each call its worst case, in its own unit. Descriptors are needed for 5 to 9
  squares per edge strip, once per strip, not per step.
- **Background objects.** Squares that stand for objects (sprites below &10: doors and the like) get
  their picture from the object's handler, which reads game state. The map copy alone cannot know a
  door is open. Either the game posts those few squares' pictures to the bank, or the bank reads the
  same state. This needs a look at how many such squares there are and what they read.

## 5. Scheduling

One scheduler in the slot below the window, same accounting as `ex_sched` (microseconds in and out,
every unit charged its exact cost, fixed-length paths). Units:

- **Describe**: the map code for one square beyond an edge.
- **Strip**: one square of a square column decoded into the edge strip (32 lines x 8 columns, ~3,900;
  split in two if that proves too near a field).
- **Extend**: one cell row added to a strip when the band moves.
- **Block**: one 4-cell block of a vertical step decoded into the ring; a step is five.
- **Commit**: the column step (hrow, sxin, sxout, the look-ahead cells).

The vertical step comes first in a field when one is due, since the window cannot move without it;
strip decoding takes what is left, ahead of need. No unit may cost more than a field.

## 6. What carries over, what goes

Carries over: the ring geometry, the exact-cost scheduler, the pair-table decode and its four
mirror and phase variants, the testbed and `harness/scrolltb.mjs` (128-line window, vertical-aware,
clamp and timing counts), and the three fixes found on the way (`es_m26`, the generation bump on a
band move, fixed-length `es_addr`).

Goes: the transposed sheet and the per-column segment machinery (`src/engr.6502`), the row
renderer's banked pairs (`src/engrow.6502`), the main-RAM grid, the `elk_oxg` gate. From elkgame's
hosted image: `colop`, the hash tables, BEH, the demo's plan builder. `nstore`'s store pattern
stays, as the block unit's.

## 7. Steps, each gated on the testbed

1. Cut elkgame's hosted image to the scanout the host uses (section 3.1), retune its delays, and
   confirm every field standard with the present renderers. Find the one-line-late fields of the
   all-directions walk. Measure the map code's size and worst-case time.
2. The map copy and the describe unit in the bank; check descriptors against `build/squares.bin`.
3. Edge strips: the tails reading `HBUFk[20 c + row]`, the strip decoder, commits from a strip.
   Gate: 0 wrong pixels, every field standard, 1 column a field sustained, reversals included.
4. The vertical step by blocks, with the notch invariant, and the commit's look-ahead cells.
   Gate: 2 lines a field sustained on any row of full tiles; narrow-sprite rows slower, never stalled.
5. The all-directions walk: no field at a clamp at a column or a step a field; measure the
   sustained diagonal.
6. Back into the game build.

## 8. Open questions for you

1. Is "a column a field or two lines a field, not both sustained" acceptable for now, with the
   decoded-tile cache held back as the way to both?
2. Raw-byte palette tables (512 bytes a key) buy about 600 cycles a vertical step. Worth the space
   from the start, or begin with the pair table alone and measure?

## 9. Implementation notes (go-ahead given 2026-11-20; step 1 done)

Step 1 result: elkgame's hosted image is 5,297 bytes (the estimate was ~5,350). The engine bank is free
from &97A5 to &BFFF, 10,330 bytes, once the present renderer's extension at &A800 goes. Every field is
standard in the pure-horizontal walk on the cut image.

Worked out in detail since the proposal:

**The strip (columns).** One strip = one map square column, 8 byte columns by 20 cell rows:
`HBUFk[20 c + b]` is map column 8 sx + c, map line 8 (RB + b) + k. Tails unchanged (`ldy hrow`,
`lda HBUFk,y`, `inc hrow` at a row's end); a commit sets `hrow = 20 c + (row of line oy + 1) - RB`.
- **Two strips, A and B**, because one cannot be read and refilled at once. Switching patches the
  sixteen tail operands (once per eight columns, ~200 cycles). Moving: the strips are the square
  column in use and the next one that way. Idle: the right edge's and the left's. A reversal that
  finds no strip waits for one (about five fields; the window's 15-column lag covers it).
- **No extend unit.** A strip is decoded with RB one row above the window's top, so it serves the
  window from one row up to two rows down. Outside that it is decoded again. On a diagonal the next
  strip arrives before the band has drifted that far.
- **Decoded a cell row at a time**: 8 lines by 4 sheet bytes, straight code: `LDY #32 l + i` /
  `LDA (SZ),Y` / `TAY` / `LDA TCC,Y` / `STA HBUFk+20c,X` / `LDA T33,Y` / `STA HBUFk+20c+20,X`, X the
  strip row. About 30 cycles a sheet byte, ~1,040 a cell row of eight columns, ~20,800 a strip:
  2,600 a column step if all 20 rows are decoded, spread over the eight fields before.
- **Variants cost space**: mirror across and mirror up-and-down each need their own straight code
  (~620 bytes each way: four in all). Start-pixel phase is removed at build time instead: every
  background sprite gets a byte-aligned copy in the bank's sheet (engsplice already does this for
  odd start pixels).

**Raw-byte palette tables.** `TCC[s]` and `T33[s]` for a key (palette, mirror): 512 bytes, filled
when a key first appears (~2,500 cycles), a few keys kept.

**The map copy is deferred.** The main-RAM descriptor grid stays for now, fed by the testbed as
today. It is not needed for speed, and the stop condition is speed. The grid's limit (rows only
when the window is level with the view across) goes when the map copy comes.

**Order of work**: A. strips and the cell-row decoder for columns, commits from a strip (gate: one
column a field, every field standard). B. vertical steps as five blocks with the notch invariant.
C. both together. D. the map copy.

## 10. Stage A design as built (strips), and the tile set

**Tiles** (`tools/scroll/tiles.py`, input `tools/scroll/squares.bin`, the map dump): 51 tiles, 102
blocks of 32 bytes (8 lines x 4 sheet bytes), block 0 all zero. `--check` renders all 65,536 squares
from the tiles with mirrors and palette and compares with `map/world.bin`: 0 of 33,554,432 pixels
differ. (983,136 pixels are colour 0 that the world shows as water: the palette's doing.) Sprite &3B
has two tiles, picked by (yl bit 7) EOR (up-down mirror). Logical colours 8 + c show as c.

**The grid moves into the bank**: 16 x 8 squares (map square mod 16 x 8), three bytes a square (tile or
&FF, mirrors, palette), written through a main-RAM thunk. Sixteen columns so that the square column
beyond the view's edge can be decoded ahead. The main-RAM `sqd_*` arrays go.

**Palette**: tables indexed by the raw sheet byte, `TCC` and `T33`, 512 bytes a key, four keys kept;
a decoder variant's 64 table operands are patched when its key's slot changes (declared in its cost).

**Units**: prep (a strip row's tile block, variant, key: fixed), fill (a key's two tables, when not
kept), row (one cell row of the strip: 32 sheet bytes, ~1,000), commit. A commit no longer ends the
field: decoding goes on in the other strip. Strips are 18 rows (the 17 the window can show and one).
