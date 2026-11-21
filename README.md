# Exile for the Acorn Electron, remastered

Work towards enhanced Exile on the Electron.  The newest piece is the **playfield bank** (`pf/`): one 16K
sideways RAM image that gives a game Exile's whole world as a scrolling 224 x 128 MODE 2 window, one byte
column a field across and two scanlines a field vertically, using no main memory but the screen.  See
[`docs/playfield.md`](docs/playfield.md); `pf/PF.bin` is the image, `pf/pf.ssd` a demo disc, `pf/pf-demo.mp4`
a short tour.

Not in this repository: the display engine (elkgame, built with `PF=1`: its changes are
`docs/elkgame-pf.diff`), the map render the checkers compare against (`map/world.bin`), the Electron ROMs,
and the local tools `tools/beebasm`, `elkemu/elkx` (built by `elkemu/build.sh`) and `beebjit/`.

The rest of this file describes the BBC Micro staging build the port began from.

---

# Exile, banked: the BBC Micro staging build for the Electron port

Enhanced (sideways RAM) Exile, rebuilt so that the code and data the original kept in the
bottom half of main RAM live in a sideways RAM bank. On the Electron, sideways RAM runs at
2 MHz and main RAM at 1 MHz at best. This BBC Micro build proves the arrangement against
the regression stimulus before any Electron-specific work.

    ./build.sh              build/exile-port.ssd (the original disc, with the port's loader as
                            $.ExileMC and its images EXH, EXC, EXL); needs sideways RAM in
                            banks 6 and 7
    node harness/dsoak.mjs        the soak of the default (deferred-rendering) build against
                                  disc/ExileRef.ssd; SEED2=1: against itself with another particle seed
    DEFERRED=0 ./build.sh; node harness/loopsoak.mjs
                                  the original's behaviour exactly, soaked against the original
    ELK=1 ./build.sh              the Electron build (build/elk-*: below)
    DEFERRED=0 NARROW=1 NOSOUND=1 SYNCKEYS=1 ./build.sh; node harness/elkloop.mjs
                                  the Electron build soaked against its BBC Micro oracle

## The memory map

| Where | What |
|---|---|
| main RAM &01F0–LOW_END | **low**: the original's tables and game state at their own addresses (&0200–&0B78), the IRQ and everything it touches (sound, keyboard, palette, the sample player), shared variables, `map_data`; then the glue (`src/glue.6502`: `toH`, `toC`, `dispatch_cold`) and the stubs, then the samples (copied here by the loader) |
| &3E75–&3FFF | kept free, as the original left it |
| &4000–&7FFF | the screen, as the original |
| bank 6 &8000–&80FF, bank 7 the same | zero: the sprite plotter runs past the end of the screen by up to a page |
| both banks &8100–COMMON_END | **common**: the same bytes in both banks: the wall table, the four sprite tables (kept contiguous: they are read past their ends), `energy_by_range`, `switch_effects_table`, and leaf helpers both banks call often (`make_positive`, `make_negative`, `increment_timers`, `zero_velocities`, `copy_object_values_from_old`, `reduce_object_energy_by_one`, `has_object_been_fired`) |
| bank 6 COMMON_END– | **hot**: the original's main-RAM code (the main loop, physics, plotting, landscape, ...) and the sprite sheet |
| bank 7 COMMON_END– | **cold**: the original's sideways RAM code (the object handlers) |

## One source, emitted per area

`src/exile.6502` is Tom Seddon's disassembly in its own order, with `; Area: X` tags. A tag
is sticky: it applies to the following blocks until the next tag. A block runs from a named
label (not an `L`/`M`/`p_` label) to the next. `tools/streams.py` writes one copy of the source
per area, with the other areas' lines blanked, and `src/layout.6502` assembles them in one
beebasm pass:

- **Names.** In the cold copy every cold label becomes `NAME_C`. A cold call, jump or code
  address of a hot label becomes `xh_NAME`, a stub that pages the hot bank, calls and pages
  back. The hot side calls cold code by the label's own name, which is a stub into the cold
  bank. `NAME+k` targets get stubs of their own (`xh_NAME_pk`).
- **Checks.** No branch or fall-through crosses areas. Neither bank reads or writes the other's
  data (low and common are visible to both). Common refers only to common and low. Low code
  refers to banked code only on lines marked `; port: ok`. Lines marked `; port: direct` use
  the real cold address: the handler table's offsets and the dispatch's base.
- `tools/retag.py SRC NAME=AREA ...` moves blocks between areas. `PROF=build/prof.bin node
  harness/loopsoak.mjs`, then `tools/crossings.py build/prof.bin` and `tools/candidates.py`, measure
  the crossings between the banks and list the routines that could move to the common area.

## The port's edits to the source (each marked `Port:`)

- `handle_current_object` ends by `JMP dispatch_cold`. The handlers, all in the cold bank,
  are entered by the original's RTS trick, with a return through `back_to_H` slipped under
  them.
- `restore_stack_pointer` is in main RAM and pages the hot bank. Handlers abort through it
  to a stack pointer that hot code saved.
- The key table stores the target's high byte without bit 7, and `process_keys` sets it back
  (`ORA #&80`). Every key function is in the hot bank (asserted). The unused keys' target is
  `key_just_rts`.
- The wall table's page comes from `HI(wall_base_y_lookup)`, not `#$01`.
- The sample player addresses `samples_base`, not `$8100`.
- `compare_wall_collision_angle_with_3962` reads past its tables into the original's code
  (any X); the port keeps a copy of those bytes (`port_orig_3962_code`).
- `restore_stack_pointer`'s shared RTS (`L4095`) was moved to the cold side, and its two
  branches from cold code go through `p_restore_sp`.

## Verifying it

The scan-based regression stimulus fixes the keys at each key scan. When the screen does not
scroll, a main loop can finish inside a frame, and how many loops share one key scan then
depends on the CPU's speed. The port is slower, so past such a point the stimulus no longer
says what the player did. `harness/loopsoak.mjs` takes timing out of it:

1. It runs the original under the stimulus as recorded.
2. At each entry to `process_keys` (once a loop, where the keys are consumed), it copies the
   original's `keys_pressed` into the port at the port's `process_keys` entry.
3. It compares zero page (pointer bytes and stack-pointer copies masked) and &0800–&0B78
   (`game_time` masked) every loop, and the screen every 25 loops.

`harness/preplay.mjs` replays the stimulus scan by scan (valid until the first speed-dependent
point). `lockstep.mjs`, `storediff.mjs`, `objstep.mjs`, `objphase.mjs` and `objtrace.mjs` find
the first difference when something goes wrong. They use the port's beebjit (`beebjit/`, with
`xpc`, `xfr`, `xt`, `xgo2` and `xw`), run as `-mode inturbo`: beebjit's JIT recompiles the
sideways area on every bank switch.

## Deferred rendering (`DEFERRED=1`, the default)

The game logic must not depend on drawing, so that physics can run first and drawing later.
`../harness/mkref.mjs` found how particles leak into game logic in the original, and patched
them out of a binary (`disc/ExileRef.ssd`). The port has the same changes in its source, each
marked `Port (DEFERRED)`:
- **Particles are transparent.** Every particle call (`update_particles`, called
  `particle_evolution` here, and `add_particles`) goes through `particles_update` or
  `particles_add`. These save A, X, Y, P, zero page &87–&B7 and the waterline
  (`water_level_low`, `water_level`), swap in the particles' own RNG (`particle_rng`, &027F,
  four bytes the original never uses) and restore it all on exit.
- **Keys are scanned in `process_keys`** (`scan_keys`), not by the next vsync interrupt, so the
  CPU's speed no longer changes the inputs. Each stimulus sample is one main loop, at
  `scan_keys_read`.

`harness/dsoak.mjs` checks it. The port and `ExileRef.ssd` each take a sample's keys at their
scan point, and zero page, the tables and the screen are compared at every sample: identical
over all 32,155 samples. With `SEED2=1` it runs the port against itself with another particle
seed: the screens differ throughout, the game logic not at all.

## Deferred drawing, Electron-style (also `DEFERRED=1`)

Drawing is work that the game describes as it runs and the vsync interrupt does, in kernels of
exactly known cost, up to scanline 0. The game side is `src/deferred.6502` (main RAM); the
kernels and their scheduler are `src/kernels.6502` (the cold bank, paged in for them).

- **The queue holds descriptions, not bytes.** It is one page of 16 entries of 16 bytes, and
  each entry carries its exact cost in cycles:
  - a header per sprite plot: its palette as half-pixels, bytes a sprite line, how the line
    unpacks (stack offsets, direction), and the plotter's mode;
  - a line per pass of each screen line: source row, screen base, first offset, columns;
  - a clear run: first address and count (the scroll's edge clears);
  - a store: the CRTC's shadow.

  The game keeps running the original plotter's per-line bookkeeping (line advance, row
  changes, the &8000 straddle) with the unpack and the writes taken out, queueing one line
  entry where each pass begins. So every zero-page variable is left exactly as the original
  leaves it. A full queue makes the game wait.
- **The kernels.** The line kernel unpacks the source row onto the stack as the original does
  (75 cycles a source byte), then plots the columns in the mode its header gave (41 a column,
  +1 for each screen read that crosses a page: counted when the line is queued). Line cost:
  179 + 75 (bytes + 1) + 41 columns + crossings. Header 138, clear 38 + 10 n, store 39.
- **Addressing, costed for the Electron** (zero page and main RAM are 1 MHz there, and an
  indexed store reads its target first):
  - per-line and per-sprite constants are patched into absolute operands;
  - the screen is reached by `abs,Y` off a base patched once a line;
  - counters are in sideways RAM;
  - no `(zp),Y`;
  - sprite rows are 32-byte aligned, so source reads never cross a page. The 32 bytes before
    the sheet are the original's (the end of `map_data`): the plotter reads a little before
    the sheet, and in the `DEFERRED=0` build particles turn that into game logic;
  - each kernel and loop is kept within a page.
- **The scheduler** (`k_sched`) runs the next unit while its cost fits in the field's budget,
  then waits out the remainder exactly (16 cycles a pass, then a ladder that gives any
  count). It always takes the same number of cycles.
- **The timeline.** T1 of the user VIA is locked to vsync at start-up. At each vsync interrupt:
  1. the original's work runs first; sound is off;
  2. `sync_ts` aligns to a fixed T1 value, to the cycle;
  3. `k_sched` runs, for a fixed number of cycles;
  4. `kp_check` is reached at scanline 0. It reads T1 and counts any field that misses the
     expected value.
- **Particles are drawn at once**, not queued. Their plots are single pixels, and their
  collision test reads the screen. The read and write are made atomic against the kernels.
  Particles can therefore meet a sprite line that is still queued, so with particles drawn
  the screen may differ from the reference where they meet. Game logic does not.

`harness/dsoak.mjs` checks all of this against `ExileRef.ssd`, sample by sample:
- The port's screen is compared after a model of the pending queue is applied (the model
  identifies each line's header through `hdr_ring`).
- `NOPART=1` disables the particle store in both builds: particles still run, but draw
  nothing, and the screens must then match exactly.
- beebjit's `xlog` reports the CRTC position and cycle at every `kp_check`; `xww` watches the
  stores to an address in both builds.

Results over the whole stimulus (32,155 samples) with `NOPART=1`:
- game state and screen identical at every sample;
- all 230,375 kernel phases ended at character 0, scanline 0, row 0, each exactly a field after
  the last;
- T1 read its expected value every time.

The game takes about 7.2 fields a sample (the original takes 2). Kernel time per byte is now
the cost to cut.

## The Electron build (`ELK=1`)

Exile on the Acorn Electron, on elkgame (`~/elkgame`, built `HOSTED=1 SCRMODE=2`): elkgame
provides the hardware-scrolled MODE 2 window; the game does all its own drawing.

**The frame.** elkgame holds the CPU from the top of each field to its window's exit at line 200
(the raster lock and the scanline loop: interrupts off). The game runs from there to display end
(line 249). Display end's interrupt (`elk_irq`, `src/elk.6502`, main RAM):
1. pages the engine's bank (through 12, in case the keyboard is paged);
2. gives the engine the window position (`elk_wx`, the view's character in the ring) and colour 0;
3. calls `frame_irq`, which does the bottom of the frame's fixed work and the next field's window,
   returning at its exit (line 200);
4. does the original vsync interrupt's work: the palette handshake, the pause key, game time.

There is no sound. elkgame's `frame_tail` is `CAL_HOST` (208) cycles shorter when hosted, for
the interrupt's entry, so the lock read lands where the demo's does (line 0, h 448-576). The game
gets about 6,000 cycles a field, and takes about 13 fields a loop.

**The view.** elkgame's window is 57 characters by 170 lines, so the view is 7 x 5 squares (56
characters by 20 rows: `NARROW`). The view is game logic (background handlers run as squares
scroll into view, objects off the view go to the secondary stack), so the Electron game is not the
BBC Micro's; `NARROW=1` builds the same game for the BBC Micro. Its other changes:
- the player is kept at square 3 across and 2 down;
- the radius around the view for "off screen" is widened in y, as the standard version's short
  view does;
- in the ship at the start, the view shows the top of the original's.

The screen outside the view is kept zero (elkgame's margins show the ring's gap cells): scrolling
clears the leaving column or rows, not the entering ones, and a jump of the view clears the whole
screen first. `harness/narrow.mjs` checks this every loop (and draws pictures of the screen).

**The screen ring.** elkgame's ring is &3000-&7FFF, rows of 576 bytes (72 characters), wrapping at
&8000 to &3000. The view's first character is at ring offset `64 u + 8 c`, with
`u = (9 R + S) MOD 320` (R its first row, S its first square across, c its character in that
square). The sprite plotter's address, its step up a row, its &8000 straddle (now &7F <-> &30), the
particles' address and the scroll's clears do this arithmetic (`elk_page`, `elk_row9`, and in the
cold bank `elk_screen_offset`, `elk_clear_column`, `elk_clear_rows`).

**Memory.**
- Main RAM holds the low area, &01F0-&1F0E (no samples), elkgame's dummy page at &2F00 and the
  screen.
- Sideways RAM slots 4, 5 and 6 hold the hot bank, the cold bank and the engine.
- Exile's palette is in &FE0A-&FE0F (fixed); colours 0, 2, 8 and 10 are in the palette line's
  &FE08 and &FE09 values, which the interrupt sets.
- The keys are on the Electron's matrix: f0-f9 are 0-9, @ is `;`, TAB is FUNC.

**Start-up.** `elk_start` stands in for the BBC Micro's loader: it copies the state the
supervisor (ExileSR) would have left (`build/state.bin`, from `harness/getstate.mjs`), clears zero
page, starts the engine, and runs `intro1`. `intro2` resynchronises the engine to the field
(`boot_sync`) before turning its interrupt on.

**The keys are scanned at the end of `process_keys`** (`SYNCKEYS`), as the deferred build does.
The original's interrupt scans them at the first vsync after `process_keys`, which races the loop
(`player_crawling` reads the Ctrl key's history), and the Electron's timing is not the BBC Micro's.

**Checking it.** `port/elkemu/elkx` is an Electron (Clock Signal's core, elkgame's fork) driven
over stdin (`harness/elk.mjs`). It provides:
- breakpoints that act at the exact instruction (bytes written, memory snapshotted);
- per-field raster positions of the window's writes and the lock read;
- store watches, an instruction trace, and interrupt-entry positions.

`harness/elkloop.mjs` runs the original under the stimulus and gives its keys to both the BBC
Micro oracle (`DEFERRED=0 NARROW=1 NOSOUND=1 SYNCKEYS=1`) and the Electron build at each
`process_keys`. It compares:
- zero page and &0800-&0B78 every loop;
- the view's pixels every 25 loops, each in its own screen layout.

The oracle's start state is given to the Electron. Emulators differ in the NMOS 6502's decimal
mode on invalid BCD, which intro1's decryption meets, so its decrypted result is given too.
`harness/elkdisp.mjs` compares at every object dispatch from start-up, and `elksmoke.mjs` draws
the Electron's picture.

Results over the whole stimulus (32,166 loops):
- the Electron build's game state matched its BBC Micro oracle at every loop, and the view's
  pixels at every 25th;
- about 411,000 Electron fields at 12.8 fields a loop;
- every field in the game locked on line 0 (the lock read at h 448-640), with the palette line at
  29/712 and the window's exit at 200/8, as in elkgame's demo.

The original-geometry build (`DEFERRED=0`) still matches the original (`loopsoak.mjs`).

## Inlining (`INLINE=1`, the default)

`tools/inline.py` runs between two passes of `tools/streams.py` and moves each routine that
has exactly one caller to that caller (`build/exile-inl.6502`; the source is untouched). Its
rules are in its header. Three it learned the hard way:
- an `equb $2C` (the BIT skip) before a label, or a call's inline data, means the code above
  falls into the routine;
- a routine that `JSR`s a label inside itself shares its final `RTS` with that call;
- a routine with `TSX` is not moved (a saved stack pointer returns to the saver's caller).

A branch that no longer reaches across an inlined body becomes the opposite branch over a
`JMP` (`tools/inlfix.py` records it in `src/inline-long.txt`). Zero page &6B, the plotter's
index into the stack page, moves with the stack's depth, so the harnesses mask it.

`PROF=1 PCPROF=build/elk-pcprof.bin node harness/elkloop.mjs 3000` writes a per-instruction
time profile of the Electron. `tools/pcprof.py` breaks it down by addressing mode and site.
`tools/callprice.py` lists the calls by callee, priced as JSR/RTS and as patch-jump returns,
and the stack pushes and pulls by routine.

## The speed push (Electron)

Measured costs on the Electron (`tools/pcprof.py`): zero page 4.7 cycles an access, `abs,X` into
main RAM 5.7, `(zp),Y` 9.3, `JSR` 9.6 and `RTS` 9.7, a push or pull 5.4; sideways RAM code and
data are full speed. What has been done, each step checked by `harness/elkloop.mjs` against an
oracle built with `INLINE=0` (the original-against-port comparison, `loopsoak.mjs`, is no
check for these: any change of timing trips the original's key-scan race):

- **The latest elkgame** (`~/exile/elkgame`, a clone with the `HOSTED` and `WINH` options):
  display end at line 255, and a 160-line window (`WINH=160`: Exile's view is 160 lines), so
  the game runs from line 190 to line 255. The interrupt's entry and its queue pops come out
  of elkgame's spare and idle delays (`CAL_HOST`, `CAL_HOST2`).
- **Inlining** (above), and clones of four small hot leaves (`src/inline-clone.txt`).
- **The bank switches in the common area** (`src/glue-common.6502`): at 2 MHz, A kept in a
  zero-page byte; the handler dispatch patches a `JSR` in the cold bank's copy instead of
  pushing two addresses.
- **The plotter in the cold bank** (with the strip plotter and `change_display_mode`), which
  left the hot bank 1.2K free. The clip tables it shares with the scroll are in main RAM.
- **The fused sprite line** (`src/fused.6502`): a sprite byte, masked to a pair of pixels,
  indexes a page built from the sprite's palette, giving the screen byte; no stack, no
  `(zp),Y`. Lines that straddle &8000 and the overwriting (background) mode use the original.
- **Leaving rows cleared in fixed time**: `elk_clear_rows` queues the fifteen 32-byte blocks
  that cover a leaving row's view cells; the display end interrupt gives five a field to
  elkgame's notch stores (`nstore`), which otherwise write the dummy page. `redraw_screen`
  waits for the queue to empty before the next scroll draws.

`docs/fixed-slots.md` is an investigation of what else can use the fixed-time slots, and
`tools/objbank.py` measures a split into an object bank and a render bank (object side 15.3K
today, about 17.2K with the object tables, the working copy and absolute addressing: over a
bank by about 1K unless neutral code moves across).

Since then:
- **The fused line's own line loop** (it no longer returns through the original's per-line code)
  and **the overwriting mode** fused too; `f_row` sets only the operands of the loop in use.
- **The banks re-cut by who calls whom**: the object handlers are with the main loop (hot), so
  the dispatch is a plain `JMP (dc_lo)`; the particles, the scroll and redraw code and the
  sprite sheet are with the plotter (cold). About 27 bank crossings a loop are left.
- **The plotter's set-up loop written out** (its four passes: y old, y, x old, x), the working
  copy addressed directly; a teleporting object carries on in the loop itself.

On the first 3,000 loops: 15.2 fields a loop at the start of the push, 9.9 now; the whole
stimulus (32,166 loops) runs identically at 8.5.

## The RTC build (`RTC=1 NVH=4 ELK=1`): twice the game time

The display-end build's game gets 64 lines of 312: the engine holds the rest. `RTC=1` builds on
an engine woken by the ULA's other interrupt, the RTC at line 99, with the window after it
(lines 120-247) and the game from the window's exit round to the next RTC: about 158 lines a
field. The view is 7 x 4 squares (`NVH=4`), all of it shown. 3.4 fields a loop on the first
3,000 loops. `docs/later-interrupt.md` has the frame, what had to change, the results, and what
still wants checking on real hardware.

    NVH=4 INLINE=0 DEFERRED=0 NARROW=1 NOSOUND=1 SYNCKEYS=1 ./build.sh    # its oracle
    NVH=4 RTC=1 ELK=1 ./build.sh
    NVH=4 SCR=1 node harness/elkloop.mjs 3000

(The display-end build's oracle is built without `NVH`; `harness/fullsoak.sh OUT` runs the
whole stimulus, again from the start if the harness stalls.)
