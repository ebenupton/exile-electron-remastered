# The playback plan: a keys-only playthrough of fin39 replayed from two more sideways banks

**On a real Electron the replay diverged, so playback is offered in emulation only** (the browser player, `web/`, and the
video). This page is the design as it was made; the reader and its tools are in `web/playback/`.

2026-12-26. Written before the playthrough is generated, because it decides which build the playthrough is made on and
how its keys are given. Nothing here changes port4's source or its installed images. The prototype, its tools and its
evidence are in `autoplay/runs-pin5/playback-proto/`; the harness is `autoplay/pin5` (fin39, d3690c8c).

**Requirement.** A playthrough recorded now on fin39 must replay later on a real Electron from two more 16K sideways
banks (32,768 bytes, the reader's code included), with the same game state at every loop and the same number of fields
in every loop as the recording.

**Decision.** The playthrough is recorded on plain fin39, with its keys given through the emulated keyboard's matrix
and nothing written into the game's memory. In playback the matrix read (`lw_kbd`, main/low.6502) is replaced by a
reader of exactly the same length in time on every path. The alternative (record on a build that already carries a
reader's fixed cost) is not needed.

## 1. What is proven, measured, assumed

Proven in the emulator (pin5's elkx: port4's gate emulator on the same Clock Signal core, real-time mode, product build):

| claim | how | result |
|---|---|---|
| The matrix read is one length whatever the keys | `tlog` at `lw_kbd` and `lw_ks`, 3,000 loops with keys down | 248 cycles (2 MHz) every time; always entered at line 16, h 72, in MODE 4 or 6 |
| The reader is that length on every path | `cal.mjs`, 20,000 loops, both banks | hold 16,579, stream byte 2,736, chained code 672, pointer carry 10: all 248 |
| Playback = recording | `record5.mjs` on plain fin39 with the keys in the matrix, against the variant with the reader, the banks and an empty keyboard | 4,000 and 20,000 loops: fields a loop, reads a loop, core state hash and whole state hash byte-identical (sha1 of the record e1ed2d80…, abace648…) |
| The bank switch and the end of a bank's stream | the 20,000 loops are split at read 9,000 between bank 3 and bank 2 | identical through the switch |
| A loop with no read does not upset it | 3 of the 20,000 loops had no slot 7 between two `process_keys` | identical (the stream is by read, not by loop) |
| The harness's start is the disc's | `bootcheck.mjs`: SHIFT+BREAK of fin39's disc with DFS, the Supervisor, "0" pressed at 40.000, 40.013, 42.777 and 47.333 s, then the same keys | all four byte-identical to the `ld_go` start over 4,000 loops, whole-state hash included |
| Disc boot and playback together | the disc booted with six RAM banks (the loader took 4-7), "0" at 41.2345 s, the reader and banks 3, 2 put in at loop 0, keyboard empty | 20,000 loops byte-identical to the harness's recording |
| Determinism | the same keys twice | identical at 3,000 loops |

Measured: the whole pin3 game (99,571 loops) takes 26,783 of 32,768 bytes with the prototype's coder, tables and reader
included (section 5). The pin4 thirty minutes take 6,987.

Assumed, not testable here: that the real ULA stretches 1 MHz accesses as the emulator does for the reader's access
pattern (section 3 says why this is the engine's own assumption already); that the user's card has six RAM banks free
of bits 4-7 and of 8-11; that the real machine's start is the emulator's (section 4).

Failed or dropped: giving the keys by pokes at `process_keys` (pin2-pin4's way) is not what the machine does (section
2); a nibble stream is no smaller than a byte stream (section 5); holding a loop to its recorded length through `LW_VS`
would itself change the game (section 6).

**Re-checked on fin40's candidate (27 Dec, pin6, md5 5e75fbeb…; `autoplay/mkpin-check.sh pin6`, `runs-pin6/pincheck/RESULT.txt`),
6,000 loops:** determinism PASS; `lw_kbd` to `lw_ks` 248 cycles at 1,999 of 1,999 reads (`lw_kbd` and `lw_ks` have not moved); the
disc boot equals the harness start (0 loops differing in fields, reads, core or whole hash); the reader's paths all 248; playback
equals recording; disc boot with playback equals the harness recording. A new build is pinned by `autoplay/mkpin.sh` and
re-checked by `mkpin-check.sh` in about ten minutes. The playthrough is now being made on fin40 (fin39's objects defect:
its recording would not replay on the fixed build).

## 2. One injection point: the matrix

How fin39 reads its keys. `process_keys` (game bank) ends by asking for a read (`KB_REQ` = 1). The interrupt's slot 7
(hot/part.6502 `ss_7`, `ss_7s`), in the first field after that, copies `KB_BUF` to `KB_PREV`, calls `lw_kbd` in main
memory, which pages the keyboard (bank 8) and reads the fourteen columns into `KB_BUF`, then works out `KB_SO`, `KB_PK`,
`KB_PKH` (`kp_kbd`). The next `process_keys` uses them. Later in the loop the game reads `KB_BUF` again for Shift
(three places) and the booster key (two). If no slot 7 fell between two `process_keys` the game ages the columns itself
(`o_y30`); that happens (3 loops in 20,000). The fire key's history `kb_fire` is shifted at `pk_exit` from `KB_BUF`, so
the fire key acts a loop later than the others.

So the only thing that enters the game from outside is the fourteen bytes `lw_kbd` stores, once a read. That is the
injection point for both sides:

- **Recording**: `autoplay/pin5/keys.mjs` sets the emulated matrix at each `process_keys` breakpoint (`kmat`, fourteen
  column bytes) and holds it to the next. The game's own read takes it. No memory is written. A controller that
  chooses keys at breakpoint N sees them used by `process_keys` N+1: the same one-loop latency the pokes of pin2-pin4
  had (their `put`s were applied at the next breakpoint), so the controllers run unchanged.
- **Playback**: the reader stores the same fourteen bytes at the same read.

What this changes against pin4's harness, which poked `KB_BUF`, `KB_PREV`, `KB_SO`, `KB_PK`, `KB_PKH`, `kb_fire` and
cleared `KB_BUF` at `pk_exit`: the fire key is a loop later (the game's own history); the game's reads of `KB_BUF` later
in the loop see the keys (the pokes showed them none: Ctrl's test for crawling, the booster key's in the P kick-off and
in the jetpack's thrust, Shift's in `change_to_weapon` and in f9); a loop with no read keeps the old keys. All three
are what a real keyboard does. pin3's and pin4's key logs therefore
cannot be expected to carry beyond where the game is insensitive to them; steps are re-run closed loop.

The record of a run (`record5.mjs`): ten bytes a loop: fields, matrix reads in the loop, 4 bytes of sha1 of the core
state (the sixteen object slots from `object_stack_type` to `object_stack_extra`, the player's slot number, the weapons'
energies (the fuel), the pockets, `keys_collected`, held) and 4 bytes of sha1 of the whole state (the state block's
&379 bytes and zero page &00-&DF). The stream is built from the keys and the reads column. Playback must reproduce the
record byte for byte.

Rules the recording must keep (checked by `pin5/keys.mjs` and `mkstream.py`): COPY (pause) is never pressed (its wait
makes reads of its own); Shift with 9 never (f9 with Shift leaves for the Supervisor); at most six matrix columns change between two reads (pin3's most: four); never two reads in a
loop.

## 3. The reader: the same cycles, the same memory

`lw_kbd` to `lw_ks` is 248 cycles of 2 MHz: `LDA #8 : STA ROMSEL`, fourteen `LDA column : STA KB_BUF+n`, `LDA #&0C :
STA ROMSEL`. It runs from main memory at 1 MHz; the keyboard's reads are 1 MHz too (the ULA treats bank 8 as I/O). It
is entered at one raster position, in a 40-column mode, so no access is held for the display. It has one path. The
cost does not depend on the keys.

The playback build differs from the product in main memory by eight bytes, the first eight of `lw_kbd`:

    .lw_kbd  LDA #bank          \ the playback bank (the reader rewrites this immediate at the switch)
             STA ROMSEL
             JMP rd             \ &8000 in the playback bank

The rest of the scan's 94 bytes is unused; `lw_ks` (`LDA #sprite bank : STA ROMSEL : RTS`) is kept and is the reader's
exit. No main memory is needed beyond `lw_kbd`'s own. The reader (`reader.6502`, 157 bytes) is in the playback bank,
which is sideways RAM: its state (three bytes), its tables and the stream are beside it, all at 2 MHz. That is where
the time comes from: the scan spends 224 of its 248 cycles on 1 MHz fetches, the reader's fetches are 2 MHz.

Each read: `DEC run`; not zero: pad, exit (the keys stay: `KB_BUF` is written by nothing else). Zero: the toggle set
due is XORed into `KB_BUF` (six units of `LDX column,Y : LDA mask,Y : EOR KB_BUF,X : STA KB_BUF,X`; unused units have
mask 0), the next read's bank is stored into the trampoline's immediate, and the next code is taken, from the stream
or, for a chained code, from a table; its run and toggle set are stored. Four paths (hold; code from the stream; from
the stream with the pointer's carry; chained), each padded to 248 from `lw_kbd`'s first fetch to `lw_ks`'s. The longest
path's own work is 228: 20 cycles spare with six units, 218 spare on the hold path (section 6 uses those).

What it leaves behind: `KB_BUF` as the scan would; A, N and Z from `lw_ks`'s `LDA` as the scan; C and V untouched (it
uses no instruction that changes them); X and Y changed, which the scan leaves, but the slot loads both afresh after
the call (`kp_kbd`: `TAX`, `TAY` before any use) and the interrupt's exit restores the foreground's from its own
immediates. The bank paged on return is the sprite bank, by `lw_ks`, as now. The stack is not used. The only main
memory written besides `KB_BUF` is `lw_kbd`+1.

The bank switch: the last code of the first bank's stream carries a toggle set whose next-bank entry is the second
bank; the second bank's copy of the reader starts with its state already at that point (the stream is fixed, so the
builder knows it). No state crosses. End of stream: every key let go, then a code that chains to itself: the same
cycles for ever, no key down.

Why the times agree on a real machine: a 1 MHz access after 2 MHz ones waits for the 1 MHz clock; the reader's pads
were set by measurement in the emulator, whose rule (Clock Signal's, from the FPGA ULA) is the one every fixed-time
slot of the engine was built and tuned against, and those hold their raster positions on the user's machine (zero
flicker, the cure confirmed by eye on 24 Dec). The reader adds no new kind of access: 2 MHz bank code storing to main
memory at 1 MHz is what the sprite bank's slots do all field. It is still an assumption until run on the machine;
section 6 makes a failure visible at once.

## 4. The same start

The recording starts from the harness's start (the four banks loaded, `LOWIMG`, `CALL ld_go` from BASIC); playback
starts from a boot of the disc. Checked in the emulator with a filing system (`bootcheck.mjs`, the DFS, SHIFT+BREAK,
the title, the Supervisor's default position, "0"): the record is byte-identical to the harness's over 4,000 loops
with the key pressed at four different moments (two of them an odd number of fields apart, so the field's parity does
not matter), and over 20,000 loops with playback. The whole-state hash is in that, so the random seeds and timers the
game keeps are the same; the first `process_keys` is always at line 210, h 520: `pf_start` returns at the first
window's exit, which is the sync to the display. No read of the matrix happens before the first `process_keys`
(`min_start` asks for one, the game takes the request back): the stream's first entry is the first read after it.

So the playback build needs no sync or state of its own before loop 0 beyond the product's own start, given: the
default position (nothing loaded with F4), the same images, and the eight bytes and the two banks in place before the
first `process_keys`. The banks' numbers do not matter (the disc's loader chose 4, 5, 6, 7 in other roles than the
harness's 6, 5, 4, 7).

Not covered: MMFS on the ElkSD128 in place of the DFS (it only changes what happens before `ld_go`, as the DFS did
against BASIC's `CALL`), and anything a real machine has that the emulator has not (section 6).

## 5. The stream: format and size

Measured on the real logs (`evidence/coders.txt`):

| | pin3, the whole game | pin4, 30 minutes |
|---|---|---|
| loops | 99,571 | 30,524 |
| loops where the keys change | 19,301 (19.4%) | 4,141 (13.6%) |
| distinct key states / toggle sets | 137 / 163 | 52 / 58 |
| most keys changing at once | 4 (in 4 columns) | 4 |
| holds of 1 loop / 2 loops | 5,181 / 4,514 | 676 / 675 |
| entropy, (hold, toggle) pairs, order 0 | 16,157 bytes | 3,372 |
| two bytes an event (hold, state) | 38,604: too big | 8,284 |
| a byte: 4 bits hold, 4 bits toggle, escape | 23,254 | 5,030 |
| a nibble for the 15 commonest pairs, else three | 23,890 | 4,623 |
| a byte from a codebook of 256 pairs | 22,568 | 4,439 |
| the same with escapes and 100 two-event codes | 18,402 | 3,722 |
| Huffman over pairs (bit-serial; not constant-time friendly) | 16,222 + its table | 3,385 |
| **the prototype's coder, everything in the two banks** | **26,783 of 32,768 (82%)** | **6,987 (21%)** |

The prototype's coder: one byte a code; a code is "hold RT more reads, then toggle set TT"; 256 codes a bank, chosen
from that bank's half of the stream: the holds 256, 64, 16, 4, 2, 1 with no toggle, (1, T) for every toggle set T (so
anything can be said), the commonest (hold, toggle) pairs, and up to 80 chained codes (a pair followed, with no byte,
by another code). Per bank: reader 157, state 3, code tables 768, 13 bytes a toggle set, the stream. pin3: streams
11,153 + 10,667 (1.75 bits a loop), 108 and 129 toggle sets.

The controllers' dithering does not make the run too big: half of pin3's events are holds of one or two loops, and it
still fits with 6 KB to spare. pin4's tools press less. So generation is not constrained now. The size is measured as
the run grows (`size.py` on each route's keys); if it heads past about 28 KB the levers are, in order: escapes for rare
toggle sets instead of a code each (about 3 KB at pin3's size; one more padded path), four units instead of six (1 KB),
and only then longer holds in the controllers.

The reader stays constant-time whatever the coder: every code is one table lookup, every path is padded, the pads are
set by measurement (`cal.mjs`) and the whole stream is replayed against the record before it is believed.

## 6. Divergence on real hardware (recommended, not built)

What could part a real machine from the recording: a difference between the real ULA and the emulator in a stretched
access (systematic: it would show within seconds); the start (section 4). There is no asynchronous input left: one
interrupt source, no keyboard, no filing system during play.

**A check, free in cycles.** The hold path has 218 cycles of padding and four reads in five take it. In that time the
reader can compare main-memory bytes with bytes carried in the stream. The best witness is `lw_fld` (&0409), the
stub's count of fields: any loop a field longer or shorter than the recording shows there and stays. A second byte of
game state catches a parting of logic with the fields still in step; it has to be in main memory (the game bank is not
paged in the slot), so a zero-page byte the game changes often (to be chosen with the port's owner). Every 256 reads
(about 13 seconds), at the first hold read after the boundary: two bytes a check, about 800 bytes for the whole game,
no cycles. On a mismatch the reader latches the read's number and what it saw into its own bank (readable afterwards)
and lets every key go, so the man visibly stops. Cost in the event of no mismatch: nothing but the bytes.

**Holding a loop to its recorded length.** Carrying fields-a-loop in the stream and making the game wait is possible
only through `LW_VS` (the count `vs_wait` waits on), and the particles read `LW_VS` too (pv4): a reader that always
biased it would change the game against a recording made on plain fin39. So not as a standing mechanism. As a repair
after the check has seen the field count behind the recording, one `DEC LW_VS` makes the next loop a field longer and
puts the count back in step; being ahead can be repaired only when a loop's work fits in one field. Whether the state
then stays the recording's is likely (the logic is the same at every timing the gates have tried) but not certain
(particles, what is in view). Recommendation: build the check and the latch with the banks, run it on the machine, and
add the repair only if the latch shows slips that are occasional rather than systematic.

## 7. The hard rules

- Paging: the trampoline writes the playback bank's number (bits 4-7 clear, not 8-11) and the reader leaves by
  `lw_ks`, the sprite bank's number, as now. No write of 8 or 12 is made in playback. The banks must be two of the
  card's RAM banks that the loader does not take; the playback loader finds six.
- The interrupt finds its bank: nothing the stub or the foreground reads is changed (`cur_bank`, `lw_*`, the thunks'
  immediates); the reader runs inside slot 7 with interrupts off and returns into the sprite bank where the scan did.
- &7E07: the reader stores only into `KB_BUF` (the column indexes are the builder's, 0-13), `lw_kbd`+1 and its own bank.
- Flicker: slot 7 is the same length on every path (measured), so every raster-timed write is where it was.
- Normal play: the product build is not changed: no byte, no cycle. The playback disc is the product's files with the
  eight bytes poked after LOW is loaded and two more banks loaded; a loader's job, outside the game.
- Two more banks: 26.8 KB of 32.8 KB at pin3's size, reader and tables included.

## 8. What the banks' builder will need from the playthrough (kept by pin5's runs)

`run.keys.bin` (39 bytes a loop) and the record (`*.loops.bin`, ten bytes a loop) of one replay from loop 0 to the end;
`mkstream.py` turns them into the two banks' images and the patched low image. Both are regenerated by `record5.mjs`
from the keys alone on fin39. The prototype is two banks of the real format already, without the check of section 6
and without escapes; the real build is the loader's part and those two.
