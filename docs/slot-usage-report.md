# How the four fixed slots are used (a measured report, 2026-11-24)

A study only: no bank, game image or tool was changed, nothing was committed. The build measured is the installed one:
`pf/PF.bin` (md5 3ce58d21...), `sp/SP.bin` (md5 0dab9a83...), the game `build/min/e` (its `PF.bin` is the game's copy,
with the one `JSR pf_tail` pointed at `low`). Emulated Electron only (a scratch copy of `build/min/elkx`). Cycles are
2 MHz cycles of wall time unless a line says otherwise: a figure measured on the emulator includes the 1 MHz stretching
of every main-memory access (screen, stack, the request ring, `low`'s code). **[M]** marks a measured figure, **[C]**
one read from the code or its calibration constants, **[E]** an estimate.

Charts: `build/min/stage/slots/*.png`. Raw data and tools: `build/min/stage/slots/` (section 7).

## 0. The answer in brief

| | long slot | slot 6 | slot 7 | slot 8 |
|---|---|---|---|---|
| place | display end (line 256) to the lock; `pf_slot` JSR..RTS from 256/~950 to 309/~810 | line 0/792 to 9/872 | 13/104 to 19/872 | 19/1000 to 29/568 |
| length, measured, every normal field | 6,764 (6,758-6,766 by path) | 1,162 | 864 | 1,226 |
| owner | playfield bank does the step, hands the rest to the sprite bank, which burns it | sprite bank: 2 particle units | sprite bank: 1 unit, or `low`'s keyboard read once a loop | sprite bank: 2 units |
| useful work, whole recording [M] | **13.2%** (893 a field) | **31.3%** (363) | **29.8%** (257) | **18.6%** (228) |
| fixed overhead [M] | 2.1% | 14.2% | 12.4% | 13.6% |
| pad / burn / idle [M] | **84.6%** | 54.5% | 57.8% | 67.8% |
| useful, first 100 loops [M] | 2.9% | 10.9% | 20.1% | 2.7% |
| useful, the stimulus's keys [M] | 9.6% | 34.9% | 28.6% | 23.2% |

![slots](../build/min/stage/slots/slots_composition.png)

- **The long slot is burnt in 82% of fields** (the still ones: 6,619 of its 6,764 cycles), and still burns 1,950
  (after a column step) or 1,260-1,380 (after a vertical step) when the window moves. Over the whole recording that is
  **16,574 cycles a loop burnt** [M] (15,730 still, 844 after moves), against 34,601 foreground cycles a loop: the
  largest idle resource in the machine, as the fixed-length study found.
- **The three small slots are 3,252 cycles a field; 26% of it is useful** [M] (mean 848 a field). 61.9% of the 1.56
  million particle units run found nothing due [M]; a loop has 8.3 idle units [M]. Slot 7 alone has a 246/260-cycle
  pad every field that no unit fits.
- **A particle unit is 528 cycles** from `kp_unit` to its RTS [M], 534 with the JSR: 267 us. The "1,035" of
  `min/h/pcal.mjs` (UNIT=1035) is not the unit: pcal times from `kp_unit` to `ss_7`+8, which spans the unit, the end of
  slot 6, the engine's strip build between slots 6 and 7 (416 cycles [M]) and the head of slot 7; it is a constant, so
  pads fitted to it are right, but the unit itself is 528. "24 cycles spare a unit" is right: the step's and the
  up/down leaving's pad is 24 [C, M].
- **Worth of the headroom: small**, for the reasons the fixed-length study gave (results wanted at once; the slot cannot
  see the game bank or zero page; the slot must stay one length). The candidates found here are each under 1% of the
  foreground [E] (section 5). The long slot's burnt time is only given back to the game by a different frame (the RTC
  start), not by putting work in it.

## 1. Method (how measured)

- **No existing elkx had `slent`/`slidle`/`sllog`** (searched: only `min/grind/prof-slots.mjs` names them). So a scratch
  emulator was made: `build/min/stage/slots/elkx` = `build/min/elkx.cpp` plus `patch.py` (a per-field recorder) and
  `patch2.py` (`spos`: first raster position per field of chosen PCs). Built with `elkemu/build.sh`'s command line
  against `~/elkgame/build-emu/libclkcore.a` (read only). The game's own emulator is untouched.
- **The recorder** attributes every instruction's time (raster position delta from its opcode fetch to the next, in
  1/16 us, wrap-corrected by the field's own line count) to a **segment** and a **category**:
  - segments: the long slot (from `pf_slot`'s first instruction until S rises above its value at entry, i.e. its RTS);
    slots 6, 7, 8 (from `pf_ha`, `pf_hb`, `pf_hc` likewise; so each includes the 32 cycles of `pf_h*`/`pf_give`
    before the inter-bank JSR, hence 1,162/864/1,226 against the sprite bank's 1,130/832/1,194 from IPC's JSR);
    the tail (`pf_frame`+3, the `JSR pf_tail` after the window's exit, to the stub's RTI); the rest of the
    interrupt; the foreground;
  - 64 categories by bank and PC range (`cats.mjs`): the column step cut into head, tile set-ups, row kernel, blank
    cells, cell addresses and window advance, the leaving column's zero set-up, the three-row copy set-up, and the
    copy loop's part rows / hidden rows / zeroing / loop control (by instruction address from `build/pf/compile.txt`);
    the vertical step's set-up, cells, gaps; every KBOX pad of the sprite bank separately (each unit way's, each slot's,
    the long slot's burn loops); unit dispatch, step, take-out, new pass, open halves, make; `lw_kbd`; and so on;
  - 45 marks (PCs counted per segment per field): each unit way's pad label, `kp_unit`, `ss_7k`, the playfield's jobs,
    blank cells and tiles, `vj_do` (slot or tail), `pf_init`, `lw_t1`, `kp_forget`, `process_keys`...;
  - 16 bytes read at each field's end (`pf_last`, `pf_job`, `pf_tv`, `kp_n`, `KB_REQ`, the ring's head and tail...).
  A record is written at every entry of `pf_slot` (so a record is: long slot, three small slots, window, tail and
  foreground of one field). Every category sums to the segment's length within 4 cycles a field.
- **The runs** (`run.mjs`, the start and keying of `min/grind/prof-slots.mjs` / `prof.mjs`: the banks, low, loader,
  synchronised to the oracle trace's first `process_keys`, then each loop's recorded keys by `min/h/keys.mjs`):
  - **the whole recording**, `build/min/loopkeys.bin`, 115,570 loops, 337,838 fields (2.923 a loop), 343,632 records
    (`whole.bin`, `whole.txt`); the first 100 and 2,000 loops are the same game's start (`first100.txt`, `t2000.bin`);
  - **the stimulus**, `min/stim/run.keys.bin` (19,217 loops), from the first `process_keys` as `min/stim/ctl.mjs`
    does (`STIM=1`): 79,113 fields, 4.117 a loop (`stim.bin`, `stim.txt`). The stimulus was made on the 23 November
    build; this build is timed differently, so the game played from those keys is this build's own and need not follow
    the stimulus's route (not checked). It is a second sample of play, busier than the recording.
  - Analysis: `ana.py` (tables), `chart.py`, `timeline.py`.
- **Field types**, per record, from the long slot's job (marks at `pf_jidle`, `pf_jcol`, `pf_jv`) and whether the tail of
  the field before made a vertical step (`vj_do` in its tail): still (idle, no tail step); column step; **diagonal**
  (column step after a tail step); vertical step; **double vertical** (vertical step after a tail step: four lines
  that field); restart (the first three normal fields after a jump's `pf_init`). "Not normal" records are `pf_init`'s
  own 56 column redraws per jump (interrupts off, `pf_givu` returning at once: 3,806 cycles each), which are
  foreground time, not slots; they are excluded and counted separately.
- **Checks of the method.** Slot lengths come out as the gate's: every normal field 1,162 / 864 / 1,226, and the long
  slot 6,764 (6,758 some column steps, 6,760-6,766 vertical steps, as `pfspan`'s 5-cycle spread) over all 334,672
  normal fields [M]. A unit measures exactly 528.00 cycles on average over 1,557,058 units [M] (doc section 10: 528).
  Fields a loop 2.923 (sections 15-16 gave 2.93-3.06 for builds of that time). The window's lines and the lock are as
  the gate's (`pal 29/712`).

## 2. A field's timeline [M]

![timeline](../build/min/stage/slots/timeline.png)

Raster positions are line/h with h in 1/16 us (1,024 a line of 64 us = 128 cycles), from `spos` over 2,000 loops; the
lengths from the recorder over the whole recording.

| from | to | cycles | what, whose |
|---|---|---|---|
| display end, line 256 | 256/72-152 (`lw_irq`) | ~10-20 | the MOS's IRQ entry (foreground's in this accounting) |
| 256/72-152 | 256/~950 (`pf_slot`) | ~105 | `low`'s stub (`lw_irq`, pages the playfield), `pf_frame`, the engine's `frame_irq` (parity) |
| 256/~950 | 309/744-872 | **6,764** | **the long slot** (`pf_slot` JSR to RTS): the playfield's job, then `pf_give`/`pf_givu` to the sprite bank's `sp_slot`, which burns what is left |
| 309/~810 | 0/792 (`pf_ha`) | ~382 (+128 in a 313-line field) | engine: `setup_frame`, `ula_apply`, `frame_tail` (the 312/313 difference), the lock read in line 0 (h 232-424) |
| 0/792 | 9/872 | **1,162** | **slot 6** (`pf_ha`..RTS; the sprite bank's `ss_6`: two units) |
| 9/872 | 13/104 | 416 | engine: the line-9 lead-in write and the window strip build (elkgame `CAL_TA`/strip/`CAL_TB`) |
| 13/104 | 19/872 | **864** | **slot 7** (`ss_7`: one unit, or `lw_kbd`) |
| 19/872 | 19/1000 | 16 | engine: line 19's write |
| 19/1000 | 29/568 | **1,226** | **slot 8** (`ss_8`: two units) |
| 29/568 | 29/712 | 18 | engine to the palette line |
| 29/712 | 158/8 | ~16,470 | the window (the engine's scanline loop, all CPU) |
| 158/232 | RTI: 159/248 .. 231/456 | mean 742, p50 141, p99 7,615, max 10,661 | the tail: `lw_tail` (skipped in 70.3% of fields: 141 cycles to the RTI), `pf_tail` (target, map squares, next move, the tail's vertical step), the sprite bank's `sp_field` (`kp_forget`, view), the stub's exit |
| RTI | display end | mean 11,949 | the foreground (the game) |

Whole field: 312.5 lines, 40,000 cycles. The four slots are 10,016 cycles a field (25%); the window 41%; the game 30%.

## 3. Each slot: what it is, what runs in it, what it costs

### 3.1 The long slot

**Place and ownership.** From the display-end interrupt (line 256) to the raster lock in line 0: 56 lines (57 in a
313-line field), of which `pf_slot`'s JSR..RTS is 6,764 cycles [M], lines 257-309, in the vertical blank, at 2 MHz
except main-memory accesses (the screen ring, the stack). The playfield bank owns it: `pf_slot` reads the job the last
tail chose (`pf_job`: idle, right, left, down, up) and jumps to it; whatever the job does not use goes to the sprite
bank through the inter-bank area (`pf_give` for a still field with `PF_BURN_IDLE` = 3,305 us; `pf_givu` after a step
with X = units of 6 us: `PF_U_COL` 19 or `PF_U_V` 12, plus 7 a blank cell and the blank-tile and aligned-column units
the step counted). The sprite bank's `sp_slot` (`ss_big`) does nothing with it but burn: `ss_long` (KP_LN x KD KP_LI +
KP_LP) after a still field, the `sm_1` loop (12 cycles a unit) + KP_MV after a step.

**How the length is fixed** [C]: every playfield path is a constant number of cycles by construction (balanced
branches, `ESPADS` pads: `PF_P_COL` 9, `PF_P_V` 6, `PF_PAD_SEG` 7, `PF_P_SB` 2, `PF_P_VB` 2), blank cells and tiles
give back exact whole units (`PF_U_CELL` 7 = 84 cycles, `PF_U_SEG` 12, `PF_U_AL` 17), and the hand-over converts the
units into burn in the sprite bank (`KP_MV`, `KP_LN`, `KP_LI`, `KP_LP` in `sp/costs.6502`, fitted by `pcal`). A
vertical step's four lengths 2 cycles apart [M] and the column step's 6,758/6,764 are taken up by the lock.

**Order of work** (a column step) [C]: dispatch; head (entering column, class, strip index, kernel pages); five or six
tile set-ups and twenty rows into the strip buffer (blank cells zeroed); the entering and leaving cells, the window
advanced a column; the leaving column's seven off-window cells' addresses; the three hidden rows' addresses; one
8-line loop copying the two part-rows and the three hidden rows to the ring and zeroing the seven leaving cells; pad;
`pf_givu`; the sprite bank burns the units. (A vertical step: set-up, the half tile's 16 cells, the four gap cells,
`pf_givu`.)

**Work kinds and costs** (whole recording, per field of that kind) [M]:

| work | typical | min | max | note |
|---|---|---|---|---|
| dispatch + hand-over (pf_slot, pf_give/givu, IPC, sp_slot) | 138-145 | | | every field |
| strip idle set-up (`pf_jidle`) | 36 | | | still fields |
| **column step, all** | mean 4,644, p50 4,584, p90 5,946 | 3,648 | 6,258 | (doc's bare-6502 worst 6,440 incl. pads) |
| ... head | 274 | 271 | 277 | |
| ... 5-6 tile set-ups | 635 | 260 | 1,176 | a blank tile skips its set-up |
| ... 20 rows (kernel) | 1,591 | 600 | 3,308 | 163 a row bare |
| ... blank cells | 647 | 0 | 1,020 | 13 of 20 cells blank on average, 3 of 6 tiles |
| ... cells, window advance | 178 | | | fixed |
| ... leaving column zero set-up | 180 | | | fixed |
| ... **three hidden rows' copy** (set-up 134 + loop share 288) | **422** | | | fixed; section 21 said 348 bare + 66 stretching |
| ... the two part-rows (loop share) | 184 | | | fixed |
| ... zeroing seven leaving cells (loop share) | 464 | | | fixed (56 screen stores) |
| ... loop control, end pad | 39 + 30 | | | |
| **vertical step, all** | mean 5,334, p50 4,998 | 4,998 | 6,344 | 12 of 16 cells blank on average |
| ... set-up / cells / gaps | 490 / 4,018 / 774 | | cells 3,667-5,039 | |
| **leftover burnt after a column step** | mean 1,979 (154 units), p50 2,036 | 368 (19.4 units) | 2,972 (236 units) | 4.0% of column steps have under 30 units, 34% the maximum |
| **leftover burnt after a vertical step** | mean 1,291 (96 units); p50 1,628 (124) | 284 (12 units) | 1,628 | 21% at 12-20 units, 72% at the maximum |
| **burnt, still field** | 6,619 | | | |

The double step's share: the slot makes one of the two vertical steps exactly as a single vertical step (5,248 a field
mean [M]); the other is the tail's, in the game's time: 5,196 cycles mean in the 8,632 tails that made one, 388
cycles a loop over the recording [M]. On a diagonal the slot does the column step (4,047 mean) and the tail the
vertical one. Nothing of a double step or diagonal runs in the small slots.

**Measured usage** (cycles a field, mean; share of the slot):

| | first 100 loops | whole recording | stimulus |
|---|---|---|---|
| fields: still / column / diagonal / vertical / double / restart | 95.5% / 4.5% / 0 / 0 / 0 / 0 | 82.0% / 8.4% / 0.4% / 6.9% / 2.2% / 0.1% | 87.6% / 5.1% / 0.0% / 6.5% / 0.7% / 0.1% |
| column step work | 193 (2.9%) | 409 (6.0%) | 250 (3.7%) |
| vertical step work | 0 | 485 (7.2%) | 399 (5.9%) |
| overhead + strip idle | 145 (2.1%) | 144 (2.1%) | 144 (2.1%) |
| burnt, still | 6,320 (93.4%) | 5,432 (80.3%) | 5,801 (85.8%) |
| burnt, leftover after a move | 107 (1.6%) | 292 (4.3%) | 169 (2.5%) |
| **burnt a loop** (still + leftover) | 19,592 + 331 | **15,730 + 844** | 23,787 + 691 |

By field type (whole recording) [M]:

| type | fields | overhead | column work | vertical work | burnt (still) | leftover burnt | useful |
|---|---|---|---|---|---|---|---|
| still | 274,492 | 145 | 0 | 0 | 6,619 | 0 | 0% |
| column step | 28,025 | 138 | 4,674 | 0 | 0 | 1,949 | 69.1% |
| diagonal | 1,275 | 138 | 4,047 | 0 | 0 | 2,576 | 59.9% |
| vertical step | 23,043 | 138 | 0 | 5,362 | 0 | 1,263 | 79.3% |
| double vertical | 7,357 | 138 | 0 | 5,248 | 0 | 1,377 | 77.6% |
| restart (first 3 after a jump) | 480 | 135 | 1,368 | 0 | 2,206 | 840 | 20.2% |

Per-field distribution of useful cycles in the long slot: mean 893, p50 0, p90 4,996, p99 6,340, max 6,344; zero in
82.1% of fields [M]. Jumps: 160 in the recording; their `pf_init` redraws make 8,960 column steps with interrupts off
(not slots) and 1,294 fields have no slot set at all [M].

![long slot by type](../build/min/stage/slots/long_by_type.png)
![leftover](../build/min/stage/slots/leftover_hist.png)

### 3.2 Slot 6 (the first small slot)

**Place**: line 0/792 to 9/872 [M], after the lock and before the engine's line-9 write; 1,162 cycles from `pf_ha`
(`PF_US_A` = 542 us given to `pf_give`), of which 1,130 from the inter-bank JSR to its RTS. **Owner**: the sprite
bank (`ss_6`), the particles alone. **Fixed by**: two units of exactly 528 cycles each, then `KBOX KP_S6` (12) [C, M].
**Order**: `sp_slot` dispatch (sets the next small slot's entry), unit, unit, pad.

### 3.3 Slot 7 (the middle small slot)

**Place**: 13/104 to 19/872 [M], between the engine's strip build and its line-19 write; 864 cycles from `pf_hb`
(`PF_US_B` 393 us), 832 from IPC. **Owner**: the sprite bank (`ss_7`), lending itself to `low` once a loop: when the
game has asked (`KB_REQ`, set at the end of `process_keys`), `JSR LW_KBD` reads the fourteen keyboard columns into
`KB_BUF` (copying the old ones to `KB_PREV`) in place of the unit. **Fixed by**: `KBOX KP_S7` (246) after the unit, or
`KBOX KP_S7K` (260) after the keyboard read; either way 832. The keyboard read is main-memory code reading the
keyboard (paged over the banks): **510 cycles measured** for about 250 bare-6502 cycles of loads and stores [C], i.e. the 1 MHz
clock roughly doubles it [M]. 115,502 reads over 115,570 loops (0.999 a loop) [M]; the other 0.1% of loops the game
used the last read (a loop with no slot 7 in it).

### 3.4 Slot 8 (the last small slot)

**Place**: 19/1000 to 29/568 [M], ending 18 cycles before the palette line (29/712); 1,226 cycles from `pf_hc`
(`PF_US_C` 574 us), 1,194 from IPC. **Owner**: the sprite bank (`ss_8`). **Fixed by**: two units and `KBOX KP_S8`
(76).

### 3.5 What a particle unit does (all three small slots)

`kp_unit` does the most pressing of: nothing if `sp_draw` holds the screen (`p_hold`: never raised in this build, 0
units); a step of the pass in hand (old pixel off, gravity/buoyancy, colour, life, move, keys kx/ky stored, new pixel
on unless background); within a step, a particle that died / left across / left up or down is taken out (`st_rm`, the
last takes its place); else a particle made from the open request; else the request's first or second half opened;
else a new pass begun (every particle due a step; the waterline read); else nothing due. Every way is padded to 528
cycles by its own `KBOX` (`sp/costs.6502`, fitted by `pcal`, proved by `pslot_t`).

| way | pad [C] | pad region measured (KD + RTS, with the stack's stretching) | own work incl. dispatch = 528 - region [M] | units, whole recording [M] |
|---|---|---|---|---|
| nothing due | 470 | 480 | 48 | 964,328 (61.9%) |
| a pass begun | 426 | 436 | 92 | 113,417 (7.3%) |
| step (completed; incl. met background) | **24** | 33 | 495 | 179,354 (11.5%) |
| step, died | 174 | 183 | 345 | 42,435 (2.7%) |
| step, left across | 104 | 113 | 415 | 6,799 (0.4%) |
| step, left up/down | **24** | 33 | 495 | 25,649 (1.6%) |
| open, first half | 20 | 30 | 498 | 73,889 (4.7%) |
| open, second half | 18 | 28 | 500 | 73,889 (4.7%) |
| make | 18 | 27 | 501 | 77,298 (5.0%) |
| held | 508 | - | 20 | 0 |

So the longest ways (a completed step and the up/down leaving) have 24 cycles of pad: the "24 spare a unit". Of all
unit time, 27.4% is way work, 7.7% dispatch and 65.0% pad [M].

### 3.6 Small slots: measured usage

Cycles a field (mean) and share [M]:

| | slot 6 | slot 7 | slot 8 |
|---|---|---|---|
| length | 1,162 | 864 | 1,226 |
| fixed overhead (pf_h*, pf_give, IPC, sp_slot, ss head) | 84.0 (7.2%) | 81.4 (9.4%) | 84.0 (6.9%) |
| unit dispatch | 80.6 (6.9%) | 25.9 (3.0%) | 82.1 (6.7%) |
| unit work: step / take-out / pass / open1 / open2 / make | 363.2 (31.3%): 149 / 18 / 12 / 79 / 85 / 21 | 81.4 (9.4%): 51 / 6 / 1 / 3 / 3 / 17 | 227.8 (18.6%): 108 / 14 / 2 / 18 / 12 / 72 |
| keyboard read | 0 | 176.0 (20.4%) | 0 |
| unit pads | 611.7 (52.6%) | 238.3 (27.6%) | 745.6 (60.8%) |
| slot pad | 22.0 (1.9%) | 260.7 (30.2%) | 86.0 (7.0%) |

(Slot 6 does most of the openings because a request is opened in the first unit that finds one; slot 8's units mostly
find nothing: the work is done earlier in the field's order.)

| useful share (unit work + keyboard) | first 100 loops | whole recording | stimulus |
|---|---|---|---|
| slot 6 | 10.9% | 31.3% | 34.9% |
| slot 7 | 20.1% | 29.8% | 28.6% |
| slot 8 | 2.7% | 18.6% | 23.2% |
| three together, cycles a field (of 3,252) | 334 (10.3%) | 848 (26.1%) | 936 (28.8%) |
| units that found nothing due | 85.9% | 61.9% | 58.4% |
| units a loop / idle units a loop | 14.5 / 12.5 | 13.47 / 8.34 | 19.5 / 11.4 |
| particles alive at a field's end: mean; fields with none | 0; 91% | 2; 38.9% | 6; 17.2% |

By field type (whole recording; useful cycles a field and share; units doing real work a field) [M]:

| type | slot 6 | slot 7 | slot 8 | units working (of 5, or 4 + keyboard) |
|---|---|---|---|---|
| still | 350 (30.2%) | 259 (30.0%) | 216 (17.6%) | 1.69 |
| column step | 458 (39.4%) | 265 (30.7%) | 311 (25.3%) | 2.42 |
| diagonal | 438 (37.7%) | 250 (28.9%) | 276 (22.5%) | 2.09 |
| vertical step | 390 (33.5%) | 235 (27.2%) | 258 (21.1%) | 1.89 |
| double vertical | 410 (35.3%) | 241 (27.9%) | 256 (20.9%) | 1.98 |
| restart | 12 (1.1%) | 2 (0.2%) | 0 | 0.21 (a jump's `sp_init` clears the particles) |

Distributions per field (useful cycles) [M]: slot 6 mean 363, p50 43, p90 933, max 966, zero in 41.6% of fields;
slot 7 mean 257, p50 333, p90 510, max 510, zero in 45.8%; slot 8 mean 228, p50 0, p90 933, max 966, zero in 67.1%;
all three mean 848, p50 526, p90 1,997, p99 2,415, max 2,442. Units doing work in a field: 0 in 41.6% of fields, 1
in 13.7%, 2 in 6.7%, 3 in 13.2%, 4 in 13.8%, all 5 in 11.1% [M].

![units](../build/min/stage/slots/units_by_way.png)

### 3.7 After the window (not a slot, for comparison)

The tail runs in 29.7% of fields (else `lw_tail` skips it: 141 cycles to the RTI). Over the recording, per loop [M]:
`sp_field` 633 (961 a field when it forgets pixels, `kp_forget`: 0.52 such fields a loop; 391 without), the
playfield's tail code 562 (1,289 in the 8% of fields that make map squares, 98 otherwise), the tail's vertical steps
388. The tail is the game's time.

## 4. Fixed-length enforcement, summarised [C]

| slot | entry | unit of fixing | constants |
|---|---|---|---|
| long | `pf_slot` (engine `pfslot_j`) | constant-cycle paths; blank cells/tiles and alignment converted to 12-cycle units; the sprite bank burns units | `PF_BURN_IDLE` 3305 us, `PF_U_COL` 19, `PF_U_V` 12, `PF_U_CELL` 7, `PF_U_SEG` 12, `PF_U_AL` 17, `PF_P_*`, `PF_PAD_SEG`; sprite bank `KP_LN` 12, `KP_LI` 500, `KP_LP` 548, `KP_MV` 126 |
| 6 | `pf_ha`, 542 us | two 528-cycle units + pad | `KP_S6` 12 |
| 7 | `pf_hb`, 393 us | one unit + pad, or `lw_kbd` (510) + pad | `KP_S7` 246, `KP_S7K` 260 |
| 8 | `pf_hc`, 574 us | two units + pad | `KP_S8` 76 |
| a unit | `kp_unit` | each way's `KBOX` | `KP_NONE` 470 ... `KP_STEP` 24 (section 3.5) |

The lengths measured over the whole recording were each exactly one number (section 1), so nothing measured here
breaks the enforcement.

## 5. Headroom: what exists, what it could do, what it is worth

**What exists** (whole recording, per loop; 34,601 foreground cycles a loop in normal fields) [M]:

| idle resource | a loop | when | constraints |
|---|---|---|---|
| long slot, still fields | 15,730 | 82% of fields, in runs | runs in the playfield bank, then the sprite bank; not the game bank; main memory at 1 MHz; fixed length |
| long slot, leftover after a move | 844 | 18% of fields; at least 228 (column) / 144 (vertical) cycles, 4% of column steps under 360 | same, and only what the step leaves |
| unit pads (idle units 8.3 a loop x 480; others' pads) | ~4,600 | every field | sprite bank only, in 528-cycle units, before the window |
| slot pads (S6 12, S7 246/260, S8 76) | ~1,000 (2.9 fields x ~350) | every field | slot 7's 246 is the only usable piece; no unit fits |
| 24 cycles in a step's unit | ~0.4 x 24 | per step | too small for any job (a key store alone was 9-29) |

**Candidates, with honest worth** [E unless marked]:

1. **`kp_forget` (and `sf_step`'s bookkeeping) moved from `sp_field` into the long slot's leftover.** It only clears
   kept bits (no screen access) and must happen after the tail chooses the move and before any unit's "old pixel
   off": the long slot's sprite part runs after the playfield's step and before slot 6, so the order holds. Saves the
   ~570 cycles that forgetting adds to `sp_field` in 0.52 fields a loop: **~300 cycles a loop, ~0.9% of the
   foreground**. But its worst case (2,189 for 32 particles hit twice; 1,033 diagonal none hit; 507 column only) does
   not fit the guaranteed 228 / 144; it would need to be bounded by `kp_n` or made resumable across units, and the
   kept-bit invariant re-proved. Moderate work for under 1%.
2. **The tail's map squares into the long slot** (the earlier study's item 3; the playfield bank now has 246 bytes
   free, which was the blocker). A square padded to its worst path is ~1,326 cycles; the leftover is under that in
   the worst column and vertical steps, so squares would be made only when the leftover allows (the count of units
   tells the slot), else in the tail as now. Saves at most the squares' share of the tail: **~280 cycles a loop
   (0.8%)** measured as 1,191 extra cycles in the 26,844 square-making fields; less in practice, since the squares are
   needed in exactly the busy fields where the leftover is small. The move chosen would sometimes wait a field.
3. **Slot 7's 246-cycle pad.** Fits no unit; a sixth unit a field needs units of ~400 (section 10's note). The
   particles do not need more units (62% idle), so a sixth unit is worth ~0. A non-particle job of under ~230
   cycles, sprite-bank-visible and not needed at once, could go there; none was found that is worth its bytes.
4. **The idle units** (8.3 a loop, ~4,400 cycles). Work that is fixed-length, sprite-bank or main-memory only, and
   whose result can wait up to a field. `pq_push`'s copying (the game's request, ~380 cycles a loop in `cold` at
   1 MHz) cannot move: it is the hand-over itself. The broad phase for the object search (fixed-length study 4.3:
   1,000-1,900 a loop, high risk) remains the only sizeable idea, and it was refused there for its risk.
5. **The 228-cycle worst-case spare after a column step** (now 19 units, measured minimum 19.4): any job of under
   ~220 cycles that must run every step fits always. `sp_field`'s view publication and `kp_clpa` (~400 cycles a step,
   [E]) are of that size, but publishing the view a hundred lines later changes when the foreground's plots see the
   new view: a timing change with picture risk, for ~0.3%.
6. **The long slot's burn in still fields** (15,730 a loop, 45% of the foreground's cycles). Nothing in the game fits
   it: game logic needs its results at once, reads and writes the game bank and zero page, and the drawing is ruled
   out. The only measure that turns it into game time is the frame change of the fixed-length study's section 5 (the
   engine started on the RTC interrupt, no long slot): estimated there at 3.76 to ~2.3-2.6 fields a loop [E, not
   built for this engine], needing the band or window 4 lines shorter.

**What cannot move into slots, and why**:
- the game's logic, load/store, collisions, handlers, plot set-up: results needed at once by the next instruction or
  turn; state in the game bank (not paged in a slot) and zero page (the foreground's working set mid-turn);
- the drawing (`sp_draw`): ruled out by the user; it would need records (the queue again);
- the tail's vertical step on a diagonal or double step: 4,047-4,674 + 5,248-5,362 is more than one 6,764-cycle
  slot, so the second step is the tail's by construction;
- map squares in the worst fields: variable length (189-1,326), and the slot must be one length;
- anything into the small slots that needs the playfield bank: the slots above the window are handed to the sprite
  bank by `pf_give`; the playfield's own code there would cost bytes in a bank with 246 free and must not move the
  engine's line 9 / 19 writes.

**Overall worth**: items 1, 2 and 5 together are under ~2.5% of the foreground [E], each with real risk to the
fixed-length or picture invariants. The slots are under-used because there is little work of the right shape, not
because the slots are hard to use.

## 6. Not done, or uncertain

- Emulator only; the 1 MHz stretching is the emulator's model.
- The stimulus run is this build's game from the stimulus's keys; whether it follows the stimulus's route was not
  checked.
- Field types pair a slot's step with the tail step of the field before; a tail step whose partner slot did nothing
  ("tail-only") was looked for and never occurred.
- The savings in section 5 are estimates from measured costs and counts; none was built.
- `min/grind/prof-slots.mjs` was not run as it is (its emulator commands exist nowhere); `run.mjs` replaces it.

## 7. Files (all under `build/min/stage/slots/`)

`elkx.cpp`, `patch.py`, `patch2.py`, `elkx`, `elkx2` (the scratch emulators); `run.mjs` (the run: `OUT`, `KEYS`,
`STIM=1`, `SPOS=1`), `cats.mjs` (categories, marks, bytes; `node cats.mjs` writes `names.json`), `rd.py` (reader),
`ana.py FILE [LOOPS]` (tables), `chart.py FILE`, `timeline.py`; data `whole.bin` (557 MB, the whole recording),
`t2000.bin` (first 2,000 loops), `stim.bin`; reports `whole.txt`, `first100.txt`, `stim.txt`; charts
`slots_composition.png`, `long_by_type.png`, `leftover_hist.png`, `units_by_way.png`, `timeline.png`.
