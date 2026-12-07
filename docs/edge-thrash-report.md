# The edge-thrash test: drawing at the moving window's edges (2026-11-24)

A synthetic stress test of the minimal port (the installed build: `build/min/e`, `pf/PF.bin` as the game's copy, `sp/SP.bin`)
that drives the real banks, the real interrupt stub and the game bank's own plotting entry points with objects at and near
the window's edges while the window moves, and checks every field against a Python oracle.  Built, run, diagnosed; **nothing
in the banks or the game was changed**, nothing committed.  Emulated Electron only (a private copy of the harness emulator).
Tooling: `min/edgetest/` (README there).  Every figure below is measured unless it says estimate.

**In one paragraph.**  The control (the same thrash, the window held still: 715,044 fields) shows **no wrong byte**.  With the
window moving, the hour's four runs (2,991,886 fields, 507,785 game loops) found **every predicted hole, each traced to its
instructions**, and one thing not predicted:

| class | hole | what | events | wrong bytes (first sighting) | where | persistence, fields: median / most | proposed fix |
|---|---|---|---|---|---|---|---|
| **H3** | 3 | two or more column steps shown during one plot: the plot writes the column that left | 4,817 | 61,590 | margins (G 58,172; g 3,418) | 15 / 1,545 | step history (any number of steps); a two-column trailing-edge clip fixes those with two (85%), not three to five |
| **H1** | 1 | a step prepared and shown during a plot that read the full 56-column view | 2,535 | 27,287 | margins (G 25,492; g 1,795) | 12 / 1,586 | step history; or a trailing-edge clip keyed to the target as given (the target is fixed for a whole plot) |
| **H2** | 2 | a column left and came back between two plots of one object; the unplot's exclusive-or hits fresh map bytes | 2,882 | 28,863 | window (W 24,693; H 4,164) | 9 / 3,367 | step history since the slot's last plot (not the trailing-edge clip: the window reversed) |
| **H2m** | 2 | the same, missing-column form: an unchanged object's strip plot trusts columns that left and came back (section 16's loop-64,718 case) | 1,627 | 18,486 | window (W 16,280; H 2,206) | 7 / 1,332 | step history since the slot's last plot |
| **H4b** | 4 | a row re-rendered by a vertical step between two plots of one object (H2's vertical analogue) | 1,178 | 20,702 | window and held rows (W 8,810; H 11,892) | 32 / 3,348 | step history for rows since the slot's last plot |
| **H4m** | 4 | the missing-image form of H4b | 152 | 2,667 | W 1,379; H 1,288 | 19 / 1,053 | as H4b |
| **H4d** | 4 | a row re-rendered by a vertical step during a plot (H1's vertical analogue) | 236 | 3,041 | W 697; H 2,328; g 16 | 14 / 1,340 | step history for rows during the plot, or a trailing clip for rows |
| **N1** | new | the interrupt overran its field (the tail's worst case plus `sp_field` with particles): the next window displayed 1-3 lines late and the whole picture broken for that field | 34 fields | (5 events, 10 bytes, of the strip's late stores) | the whole displayed frame | 1 | something else: the interrupt's budget after the window |
| P5 | 5 | particles, the rewind | **0** (3 candidates in all the runs, each a particle drawing and erasing a pixel over a byte already wrong: classed H2 / H2m) | 0 | | | none needed |
| M, N-stale | | 2 strays found long after their plot (out of the history), 4 left unexplained by a store of their own | 2 + 4 | 11 + 73 | g; H, W | 463 / 2,506 | see section 5 |

Wrong bytes were in the displayed margins (light outside the window in the emulator's own picture) in **134,899 of the 2,968,921
checked fields (4.5%)**.  No wrong byte was caused by the read-modify-write rewind (57,814 rewinds) or by a particle (1,629,045 particle stores).
In the hour's runs every wrong byte was put right again before its run ended (the longest lived: 3,367 fields, 67 seconds);
in t-h1 an H2 ghost (11 bytes, from field 39,830) was still on the screen when the run ended 88,103 fields (29 minutes) later.
The classes' rates are this test's, not the game's: the scenario is far harsher than the recording (many large sheet images at
the edges at once, the window reversing every loop).


## 1. What the test does

**The machine.**  `build/min/edgetest/elkx-et`, made by `min/edgetest/mkelkx-et.sh` from min/h/mkelkx.sh's emulator with
the test's instrumentation added (`build/min/elkx` and `~/elkgame` are untouched).  It loads the installed `PF.bin`, `SP.bin`,
`LOWIMG` (low and the cold area) and `LOADER.bin` exactly as `min/h/elkrun.mjs` does, and a private copy of `GAME.rom`
whose only difference is `game_entry`'s jump (to the driver instead of `min_start`).

**The foreground** (`min/edgetest/driver.6502`, 510 bytes at &2C00, free main memory) replaces the game's main loop and object
logic and nothing else.  Each game loop it takes a record from a mailbox (the emulator copies the scenario's next record in as
the processor fetches `dr_top`) and does what the game's loop does with such a state:
- sets the camera (`screen_start_square_*`) and calls the game bank's **`gfx_sync`** (the target given to the playfield by
  `TH_PFTARGET`; a move of 9 columns or 33 lines is the game's **jump**: `pf_start`, `p_es_forget`);
- for each object slot: a delay loop standing in for the game's logic time; then **process_object's tail as the game has it**
  (min/exile.6502 from `L1D61`): the skip flags from the old on-screen bit and the invisible/removed carry, the flipping flags
  new and old, the flags into `object_stack_flags`, the old position, sprite and palette from the last loop; then
  **`JSR plot_object`** (the game bank's: its off-screen test and dry plot, its skip of unchanged objects with `p_es_*` and
  `SP_GEN`, else `TH_SPDRAW` into the sprite bank's `sp_po`: `gfx_view`, Exile's `plot_sprite` and its line loops, `gfx_keep`);
  then, when the record asks, **`pq_push`** (particles at the object's place);
- **`pq_tick`** at the loop's end.
The interrupt is the real one (`lw_irq`: the playfield's frame, its slots, the sprite bank's slots and `sp_field`, the rewind).

**The scenario** (`min/edgetest/etscen.py`), seeded and deterministic (a run replays store for store from its seed and options):
- the window's target in segments of 8-120 loops: still; out and back (base and base + 1-3 columns, sometimes 2-8 lines, every
  1-2 loops: across loop boundaries); a random walk (-3..3 columns, -24..24 lines a loop, reversing often); a steady diagonal;
  fast vertical (6-32 lines a loop: the playfield's double step when more than 8 lines behind); fast horizontal (2-8 columns a
  loop); jumps (9-40 columns or 33-200 lines); within a 32 x 16-square region of the map (squares x 144-176, y 74-90: cave
  walls and open space, so that sprites show: the plotter does not draw over background bytes);
- 6-16 objects, dealt afresh each segment: against an edge or corner of the target (straddling it, just inside or just outside:
  up to 24 pixels or lines either way) and moving with it; fixed in the world where an edge was (unchanged for loops on end:
  the game's skip and the plotter's uncovered-strip path); moving; blinking (appearing, disappearing); the sprite, palette or
  flipping changed now and then; held unchanged 1-6 loops at random; particles at the object 4% of the time;
- sprites: the 86 the game draws (`build/sprite-combos.json`: the sprite bank has sheet images of these only), the largest
  (16 x 24 and 16 x 32: sprites 35, 36, 57, 71) often; a third of the time a hot pair, a third the game's own (sprite, palette)
  combinations, the rest any palette without a top-bit colour; mirrored across and up-down;
- the game's logic time stood in for by a delay before each object's plot (10-200 loop units of about 5 microseconds, 4% of
  the time 1,000-4,000) and before the loop's objects (0-300; 4% of the time 800-4,000).

**The instrumentation** (`min/edgetest/et_block.cpp`).  One record a field, made at **the first instruction fetched on line 158**
(the window's exit).  The foreground cannot run between the window's first line and that point (it is all one interrupt), so
the ring's window cells then are exactly what the window displayed; this is checked every field against the emulator's own
picture of the frame (the window's 14,336 pixels: 0 differ in every field that was not displayed late: section 5, N1).  Each
record holds: the ring's changes since the last; **every screen store** since the last (the playfield bank's, with its PC: the
strip, the slot's column and vertical steps, the tail; the sprite bank's plotter and particle stores; others), each timed to
1/16 microsecond; **events**: each plot's start and end (the driver's `dr_pre`, `dr_post`), the sprite bank's `sp_po` entry,
`plot_sprite`'s entry with the views it clips to (`P_V*`, `P_SX`, `P_SY`, the skip flags, the object), every image the line
loops draw (`q_all`), `sp_field`'s two moves (the step the next slot will make: prepared; and the tail's), every interrupt with
the address and bank it interrupted, every rewind (`lw_bk`), jumps (`pf_start`), particle requests; the sprite bank's and the
playfield's window, the published view (`SP_GEN`, `SP_V*`), the particles' kept pixels (`kp_c`); and of the frame just
completed: the lit pixels outside the window, the window's pixels that differ from the ring, the palette and exit lines.

**What is checked, at every field** from three fields after the start or a jump (the jump's own restart is not checked):
- **W**: the 56 x 128 bytes the window displayed;
- **H**: the held but hidden rows of every window column (the twenty a column holds by its class, docs/playfield.md, outside
  the window's lines): the ring areas that a vertical step shows without redrawing (the column that entered in this field is
  left out of H for that one field: its three wholly hidden rows are copied by the tail, after the snapshot);
- **G**: the sixteen gap cells of every displayed row (the margins beside the window: their bytes are shown);
- **g**: the gap cells of the row above and of the rows the vertical steps have made due (they become margin when the window
  moves);
- the displayed frame: lit pixels outside the window (the emulator's picture, every field).

## 2. The oracle, and how it was checked

`min/edgetest/etoracle.py`.  The map is **exact bytes**: `min/edgetest/harvest.py` flew the real banks with no objects over the
whole region (8,951 fields) and kept every held byte of every window column: 189,688 bytes, 99.99% of the region's windows
(with 24 lines either side), **0 conflicts between sightings and 0 bytes off world.bin's colours**.  Sprite images are
`min/h/elkrun.mjs`'s model (built/min/sprites.json and the palette tables), placed and flipped as the game's tables say.  An
image is put on by exclusive-or, not over a background byte (bit 7), as the plotter does; particles' kept pixels are taken off
the screen first (as elkrun does).

**IDEAL**: the map's picture of the window with every object's image at the state of its **last completed plot**, wherever it
falls in the window; gap cells zero.  (An object's state between its plots is not the screen's business: the game itself
plots each object once a loop.)

**DESIGN** (what the documented rules intend): as IDEAL, except that an object's image is there only where
- the plot that drew it could draw: inside the view that plot was clipped to (`P_V*` index 0 and 2 at `plot_sprite`'s entry: the
  window's columns as it was and after a step the playfield had prepared, 56 or 55; the eighteen or sixteen cell rows), and
- **the playfield has not rewritten that byte since that plot read its view** (the time of `plot_sprite`'s entry, by which
  `gfx_view` has read `SP_V*`): a column that entered, or left and came back, and a row a vertical step re-rendered, show the
  map until the object's next plot ("clip the sprites to the instantaneous clip rectangle at the point in the loop where they
  start", section 12);
- an object whose plot is under way at the snapshot may be half done: each byte of its old image and of its new one either
  there or not (the plot is in the foreground while the window is displayed: section 9, 13);
- gap cells: zero, always (no exception: a sprite byte in a margin is never by design).
A byte wrong against DESIGN is a **bug**; one wrong against IDEAL only is **by design** (section 6).

**Validation.**
1. *Images* (`min/edgetest/imgcheck.py`): every sprite the game draws, three cases each (two of the game's palettes for it, one
   other; random flipping and pixel alignment), laid out in open sky with the window still, the ring less the map compared with
   the oracle's image: 200 cases (25 batches of 8) **0 wrong bytes**.  (Earlier it found two things about the test, both fixed in
   the scenario, not the banks: the sprite bank keeps sheet images only for the 86 sprites the game uses; and palettes whose high
   nibble is 8-15 give image bytes a top bit, which the plotter treats as background: the game uses none such with objects.)
2. *The control*, the same thrash with the window held still: **715,044 fields (714,991 checked), 171,686 loops, 744,901 plots,
   906,547 of the game's skips of unchanged objects, 12,700 rewinds: 0 wrong bytes in W, H, G and g, no light outside the window in
   any displayed frame, no displayed frame different from the ring.**  Every byte IDEAL alone found wrong (4,278,563 byte-fields)
   was in an object whose plot was under way at the snapshot.
   And hand-made cases (`handcase.py`): a large sheet sprite straddling the right edge (and, B, the left), unchanged, the window
   stepping 3 columns once: DESIGN 0 wrong bytes; IDEAL alone differs for 3 fields (229-231: the entered columns show the map)
   until the object's next plot, then neither; C, the same at the bottom edge with a 16-line step: 0 and 0 (the held rows already
   have it).
3. *Faults put in on purpose* (`mutcheck.py`: the control, with three screen bytes exclusive-ored by the emulator after a field's
   snapshot): a window byte, a margin (gap) byte, a hidden held-row byte: **each reported, in its region (W, G, H), from the next
   field to the end of the run**; the margin fault also seen as light outside the window in the displayed frame in every field
   (654 of 654).  The same run without the faults: 0.
4. *The snapshot is the displayed picture*: the window's pixels against the ring at the snapshot, every field: 0 differ, except
   in fields displayed late (section 5, N1: the window itself was displayed 1-3 lines lower, and broken, there).

## 3. Runs

All on one machine shared with other people's jobs, each run an emulator and its oracle (about 210 fields a second each, about
4 times real time); the hour's five ran together.  Commands: `python3 min/edgetest/etrun.py --seed S --fields 100000000
--minutes 60 --tag main-sS` (S = 101-104), the control `--seed 201 --still --tag control-s201`; the targeted ones
`sh min/edgetest/targeted.sh 12` (their options below).

| run | what | fields | game loops | checked fields | wall |
|---|---|---|---|---|---|
| main-s101..104 | the full mix (all camera modes, all object kinds, 4% particles) | 748,157 / 748,404 / 747,803 / 747,522 = **2,991,886** | 127,658 / 127,970 / 125,668 / 126,489 = **507,785** | 2,968,921 | 60 min each, together |
| control-s201 | the same, the window held still (one jump at the start) | **715,044** | 171,686 | 714,991 | 60 min |
| t-h1 | out and back only; objects against the left and right edges (2 of 3), static (1 of 3) | 127,777 | 18,417 | 127,724 | 12 min |
| t-h2 | out and back; static objects (2 of 4), edge, moving | 131,723 | 20,770 | 131,670 | 12 min |
| t-h3 | fast horizontal and walk; only the largest sheet images, at the left and right edges | 132,879 | 14,363 | 132,827 | 12 min |
| t-h4 | fast vertical, vertical out and back (`vosc`), diagonal; objects at the top, bottom and corners | 139,027 | 19,584 | 138,975 | 12 min |
| t-h5 | particles at 50% (12 times the mix); out and back, walk, fast vertical; edge, blinking, static objects | 139,076 | 20,374 | 139,024 | 12 min |

The hour, a field at a time: one emulated field is 20 ms, so the four runs are 16.6 hours of emulated time (the control 4.0 hours).


## 4. Results

**The hour (main-s101..104), by region**, wrong bytes against DESIGN summed over the fields they were wrong in (byte-fields):
window W 7,545,369; held hidden rows H 1,419,033; margins G 2,523,787; gap rows above and due g 203,418.  Light outside the window
in the displayed frame: 134,899 fields.  Fields displayed late (N1): 34.  The classes (`python3 min/edgetest/etclass.py
build/min/edgetest/runs/main-s10{1,2,3,4}`; an event is the bytes one plot (or one cause) put wrong in one field; a byte is
counted once, at the field it went wrong; a byte right again for at most 3 fields and then wrong (a plot under way at a snapshot)
continues its episode, and so does one wrong again within 64 fields with no store of its own to explain it (an exclusive-or
over a byte already wrong); persistence is fields from wrong to right):

| class | events | bytes | W | H | G | g | persistence median / most | first (run, field, loop) |
|---|---|---|---|---|---|---|---|---|
| H1 | 2,535 | 27,287 | 0 | 0 | 25,492 | 1,795 | 12 / 1,586 | main-s104, 305, 19 |
| H2 | 2,882 | 28,863 | 24,693 | 4,164 | 6 | 0 | 9 / 3,367 | main-s104, 326, 23 |
| H2m | 1,627 | 18,486 | 16,280 | 2,206 | 0 | 0 | 7 / 1,332 | main-s102, 1,060, 116 |
| H3 | 4,817 | 61,590 | 0 | 0 | 58,172 | 3,418 | 15 / 1,545 | main-s104, 320, 22 |
| H4b | 1,178 | 20,702 | 8,810 | 11,892 | 0 | 0 | 32 / 3,348 | main-s102, 3,412, 633 |
| H4d | 236 | 3,041 | 697 | 2,328 | 0 | 16 | 14 / 1,340 | main-s104, 6,582, 1,230 |
| H4m | 152 | 2,667 | 1,379 | 1,288 | 0 | 0 | 19 / 1,053 | main-s102, 3,774, 688 |
| N1 | 5 | 10 | 3 | 0 | 7 | 0 | 1 / 1 | main-s102, 40,396, 6,738 |
| M | 2 | 11 | 0 | 0 | 0 | 11 | 3 / 463 | main-s102, 674,863 |
| N-stale | 4 | 73 | 11 | 62 | 0 | 0 | 120 / 2,506 | main-s103, 192,024 |
| **all** | **13,439** | **162,730** | | | | | | |

Details (`classdetail.py`): **H1** every plot read a 56-column view and saw one column step; 96% were sheet-image plots (2,431 of
2,535), median plot length 1.97 fields.  **H3**: 3,737 events saw two column steps during the plot, 711 three, 7 four to ten (the last from the oracle's coarser count for strays found late)
(counted from the playfield's place at each snapshot; 362 more are 55-column plots whose step in hand was shown before
`plot_sprite` was entered: counted as two); 96% sheet images, plots of 2.0 fields median, 3.9 at the 90th percentile.  **H2**: the
old view 56 columns in 1,481 events, 55 in 1,401.  The H classes are seen with both view heights (16-row views, `SP_VF` bit 6,
in 1-13% of each class's events: no class is special to them).  The longest-lived wrong bytes: an H2 ghost of 3,367 fields
(67 seconds of emulated time) in the hour; in t-h1 an H2 ghost still there at the end, 88,103 fields after it appeared, and an
H2m hole of 64,170 fields (t-h1's camera oscillates about one place with static objects at the edges: a ghost in a column that
never leaves again stays until something is drawn over it).

**Targeted runs** (`etclass.py build/min/edgetest/runs/t-hN`): events by class, and fields displayed late (N1):

| run | H1 | H3 | H2 | H2m | H4b | H4d | H4m | P5 | N1 events (late fields) | other | margin-lit fields |
|---|---|---|---|---|---|---|---|---|---|---|---|
| t-h1 (out and back, side edges) | 213 | 354 | 302 | 232 | 27 | 5 | 0 | 0 | 0 (2) | 0 | 9,691 |
| t-h2 (out and back, static objects) | 141 | 207 | 135 | 228 | 1 | 0 | 0 | 0 | 0 (7) | 0 | 3,959 |
| t-h3 (fast horizontal, large sheet images) | 442 | 1,173 | 327 | 117 | 65 | 19 | 7 | 0 | 0 (0) | M 1, N-stale 1 | 28,769 |
| t-h4 (vertical) | 57 | 22 | 8 | 7 | 294 | 73 | 39 | 0 | 0 (0) | M 1, N-stale 1 | 4,203 |
| t-h5 (particles at 50%) | 142 | 224 | 77 | 84 | 83 | 20 | 18 | 0 | 39 (192) | N-stale 2 | 5,287 |

Each hole's class is commonest where it was aimed: H2/H2m with out-and-back (t-h1, t-h2), H1/H3 with fast horizontal motion
and long plots (t-h3: 1,173 H3 events in 133,000 fields), the vertical classes with vertical motion (t-h4), and late fields with
particles (t-h5: 192 late fields in 139,000, against 34 in 2,992,000 in the hour).


## 5. The classes, one by one

Times are field.line/h (h in 1/16 microsecond of a 64-microsecond line); each trace is `ettrace.py`'s output, cut.  Pictures:
`build/min/edgetest/png/`, three panels each (the field before, the field the bytes went wrong, four fields later), the window's
edge grey, the wrong bytes outlined orange, the ring outside the displayed lines dimmed; MODE 2 pixels drawn 4 x 2.

### H1 (hole 1): a step prepared and shown during a plot that began with the full view

The plot reads a 56-column view (no step in hand), an interrupt prepares a step (`sp_field`), the next interrupt's strip zeroes
the leaving column, and the plot, still running on its 56-column view, writes into that column: sprite bytes in the margin,
never erased until the column re-enters the window.  Example (`dbg-move2`, slot 2, a 13 x 9 hot sprite; `png/dbg-H1.png`):

    2337.171/0040 sp_field: next slot move 0                       (no step in hand: SP_V* = 56 columns from 1168)
    2337.254/0936 PRE slot 2 (loop 331)
    2337.255/0800 SPPO slot 2                                      (sp_po; gfx_view reads the 56-column view)
    2337.256      interrupt (the field's slot, window, tail) ...
    2338.225/0296 sp_field: next slot move 2 (left)               (column 1223, the window's right edge, will leave)
    2338.235/0552 PS slot 2: view (1168, 56, 2624, 144)           (plot_sprite with the view read before the step)
    2339.148/0600   PF store [60fd] 00->00 pc 8516                (the strip zeroes column 1223: window now 1167)
    2339.200/0504   plotter store [60fd] 00->2a pc 84dd           (q_st, the sheet loop: into the margin)
    2340.158 SNAPSHOT window 1167,2630; [60fd]=2a WRONG (G)        ... 78 fields, until column 1223 re-entered

Replay: `python3 min/edgetest/ettrace.py build/min/edgetest/runs/dbg-move2 60fd 2336 2342 2`.
**Fix**: the step history (the plotter re-reads the view between columns and clips to every view since its start) addresses it;
so does a trailing-edge clip **if it is keyed to the target as the game gives it** (at the loop's top, before the plots: the
playfield takes it only at the next tail, after this plot has read its view): the target is fixed for the whole of a plot, so
the window's direction during a plot is known when it begins.

### H3 (hole 3): two or more column steps during one plot

The view at the plot's start allows for the one step in hand (55 columns) or none (56); the plot outlasts that step, a further
step is prepared and shown, and the plot writes into the column that left.  Long plots are sheet images (16 x 32: 2 fields and
more, half of them interrupted by a double vertical step in the tail).  Example (`dbg-move2`, slot 2, sprite 36, 16 x 32 sheet;
`png/dbg-H3.png`):

    1746.204/0616 sp_field: next slot move 1 (right), tail step 4  (the view is 55 columns from 1159: 1158 left out)
    1746.225/0168 PRE slot 2;  1746.231/0504 PS slot 2: view (1159, 55, 2720, 144)
    1747.158 SNAPSHOT window 1159,2720                             (the step in hand, shown)
    1747.220/0936 sp_field: next slot move 1 (right)               (a second step: 1159 will leave)
    1747.235/0040   plotter store [67f8] 04->00 pc 84dd           (the unplot, in column 1159)
    1748.087/0216   PF store [67f8] 00->00 pc 8516                (the strip zeroes 1159: window 1160)
    1748.193/0008   plotter store [67f8] 00->0f pc 84dd           (the plot, in column 1159: now the margin)
    1748.197/0344 POST slot 2
    1749.158 SNAPSHOT window 1161,2718; [67f8]=0f WRONG (G)        ... until 1756, when 1159 re-entered

Replay: `python3 min/edgetest/ettrace.py build/min/edgetest/runs/dbg-move2 67f8 1744 1757 2`.
**Fix**: the step history fixes any number of steps.  A trailing-edge clip of two columns fixes the plots with at most two steps
shown during them (4,099 (85%) of H3's events); 718 (711 counted at three; 7 at four to ten, from the oracle's coarser count for strays found late) had three to five.

### H2 (hole 2): a column left and came back between two plots of one object (ghost, or a hole)

The object's next unplot is clipped to its old view cut to the new one; a column in both left and re-entered in between (zeroed,
then redrawn from the map), so the exclusive-or erase lands on fresh map bytes: a ghost of the old image (or, where the old and
new images overlap, a hole).  Example (`dbg-move2`, slot 1, sprite 36; `png/dbg-H2.png`):

    341.231/0744 PRE slot 1; 341.233/0680 PS slot 1: view (1186, 56, 2656, 144); x 155.30
    342.162/0616 sp_field: next slot move 2 (left)
    342.174/0520   plotter store [794f] 00->04 pc 84dd            (the image, in column 1241: the right edge, still in the window)
    343.146/0088   PF store [794f] 04->00 pc 84fa                 (1241 leaves: zeroed)
    349.162/0984 sp_field: next slot move 1 (right)
    350.146/0408   PF store [794f] 00->00 pc 84f5                 (1241 re-enters: drawn from the map)
    350.231/0824 PRE slot 1; 350.235/0920 PS slot 1: view (1186, 56, ...); old view across from 1186 size 56; x 155.50, old x 155.30
    350.252/0904   plotter store [794f] 00->04 pc 84dd            (the unplot of the old image, at 1241: over the fresh map)
    351.158 SNAPSHOT window 1186,2658; [794f]=04 WRONG (W)         ... 7 fields

The same mechanism with an object that has not moved but is redrawn whole (P_SY not 0: unplot and plot, both by exclusive-or)
leaves the image missing in the re-entered column (traced in `dbg-move`, slot 2, fields 2204-2211: `[3042]` 37 -> 00 by the
leaving column's zero, 00 -> 00 when it re-entered, then the plot's two stores 00 -> 26 -> 00).
Replay: `python3 min/edgetest/ettrace.py build/min/edgetest/runs/dbg-move2 794f,7b89 334 352 1`.
**Fix**: the step history, kept from the slot's previous plot (not this plot's start): the unplot clipped to every view since
the slot's last plot (a column that left at any time since holds none of the old image).  A trailing-edge clip does not: the
window reversed between the plots.

### H2m (hole 2, missing column): the unchanged object's strip plot trusts columns that left and came back

An object unchanged since its last plot (same rows: P_SX and P_SY 0) is given only the strip its view uncovered; the plotter takes
the old view cut to the new as still holding its image, but those columns left and re-entered since (redrawn from the map).  The
image stays missing there until the object changes or the column leaves again: this is section 16's loop-64,718 case ("why the
plot at 205,347 drew A but not B").  Example (`dbg-move2`, slot 1, sprite 57, 16 x 32 sheet; `png/dbg-H2m.png`):

    2389.244/0008 PRE slot 1; PS: view (1162, 56, 2608, 144)       (the object drawn whole; window moving right)
    2391.255/0056   plotter store [3d58] 00->03                   (column 1163)
    2392.043/0728   PF store [3d58] 03->00 pc 84fa                (1163 leaves: window 1164)
    2392.178/0136   plotter store [3d60] 00->03                   (column 1164)
    2393.043/0344   PF store [3d60] 03->00 pc 84fa                (1164 leaves: window 1165)
    2397.041/0792   PF store [3d60] 00->00 pc 84f5                (1164 re-enters)
    2398.039/0408   PF store [3d58] 00->00 pc 84f5                (1163 re-enters: window 1163)
    2398.191/0008 PRE slot 1; PS: view (1163, 56, ...); old view across from 1163 size 55; P_SX 00 P_SY 00; unchanged
    2398.205/0520 POST slot 1                                      (nothing drawn in 1163, 1164)
    2399.158 SNAPSHOT window 1163,2614; [3d58]=00 WRONG (W want 03) ... 63 fields

Replay: `python3 min/edgetest/ettrace.py build/min/edgetest/runs/dbg-move2 3d58,3d60 2385 2401 1`.
**Fix**: the step history since the slot's last plot (columns that left since count as uncovered, and are drawn).

### H4b (hole 4): a row re-rendered by a vertical step between two plots of one object

The vertical analogue of H2.  The old image's unplot covers its old view's rows whole (section 12's departure 1, cut only to
the rows each column's class holds now); a row the window left (moving down) and came back to (moving up) was re-rendered by
the playfield's vertical step for its class in between, so the unplot's exclusive-or lands on fresh map bytes.  Example
(`main-s102`, slot 5, sprite 33):

    9420.230/0664 PRE slot 5; PS: view (1160, 56, 2368, 144); y 74.38 (line 2375)
    9420.247/0232   plotter store [4d77] 00->08 pc 84dd           (line 2375, column 1166)
    9421 - 9425   the window moves down 2378 -> 2390 (line 2375's row given up by its class)
    9426.213/0888 sp_field: next slot move 4 (up), tail step 4
    9426.271/0216   PF store [4d77] 08->00 pc af7f                (the step up redraws the row for its class: the image gone)
    9430.205/0936 PRE slot 5; PS: view (1160, 56, 2368, 144); old view down from line 2368 size 144; y 73.a0, old y 74.38
    9430.227/1000   plotter store [4d77] 00->08 pc 84dd           (the old image's unplot at line 2375: over the fresh map)
    9431.158 SNAPSHOT window 1160,2374; [4d77]=08 WRONG (W)       (line 2375 now displayed)

Replay: `python3 min/edgetest/ettrace.py build/min/edgetest/runs/main-s102 4d77 9405 9433 5` (9,433 fields: about a minute).
**Fix**: the step history for rows (the unplot cut to every view's rows since the slot's last plot, per class).

### H4d (hole 4): a row re-rendered by a vertical step during a plot

The vertical analogue of H1/H3: the window moving up four lines a field (the tail's step and the slot's), a long plot, and a
row the plot's old view still covers re-rendered by a step during it, then written by the plot.  Example (`main-s104`, slot 2,
sprite 35, a 16 x 24 sheet image redrawn whole: P_SY ff):

    6579.235/0520 PRE slot 2; 6579.240/0856 PS: view (1159, 56, 2688, 144); old view down from line 2672
    6579.289/0696   PF store [7a44] 10->00 pc af76                (the step up redraws line 2684's row: the old image gone)
    6581.216/0952   plotter store [7a44] 00->10 pc 84dd           (the old image's unplot at line 2684: over the fresh map)
    6582.158 SNAPSHOT window 1159,2684; [7a44]=10 WRONG (W)

Replay: `python3 min/edgetest/ettrace.py build/min/edgetest/runs/main-s104 7a44 6570 6584 2`.
**Fix**: the step history for rows during the plot (re-read the view's rows between cell rows); or, as with H1, the target is
fixed for the whole plot, so the rows a vertical approach will re-render are known at its start (a "trailing-edge" clip for rows).


### H4m (hole 4, missing): the missing-image form of H4b

As H2m, with the byte re-rendered by a vertical step between the object's last two plots: the plot after it (an unchanged object,
or one whose old and new images overlap there) leaves the image missing.  152 events in the hour, 39 in t-h4.  Picture:
`png/H4m.png` (t-h3, field 6,152).  **Fix**: as H4b.

### The rest: M, N-stale, and what was not a class

- **M** (2 events in the hour, 11 bytes, both in due gap rows, g): found long after their store (256 fields later in the one looked at), when the window's
  rows reached a gap row the oracle had not been checking; the plot that wrote them had left the oracle's history (six plots a
  slot).  Their last playfield write was the column step's zero of the leaving column's off-window cells (`cj_zero`, &AC68) and
  their last store the plotter's sheet loop: by their stores, strays of the H1/H3 kind in a row then hidden; one stayed 463 fields.
- **N-stale** (4 events, 73 bytes; 1-2 in some targeted runs): a byte rewritten by the playfield before the object's plot before
  last and wrong after its last; not traced (one lasted 2,506 fields).  Possibly an H2/H4b byte carried on by a third plot after a
  gap of more than the classifier's 64-field cascade rule.
- **Not a class**: the oracle's first versions reported three kinds of false alarm, each traced and fixed in the oracle (not in the
  banks): a plot's reference time taken at `sp_po`'s entry when an interrupt came before `gfx_view` read the view (the view used is
  the later one: the time is now `plot_sprite`'s entry); particle "stores" that leave a byte as it was; and steps counted one field
  too far.  And the one class of genuine but separate fault found that way, N1.

**Pictures** (`build/min/edgetest/png/`; three panels: the field before, the field it went wrong, four fields later):
`dbg-H1.png` (stray sprite bytes beside the window's right edge, in the margin), `dbg-H3.png` (beside the left edge), `dbg-H2.png`
and `H2-big.png` (a ghost: in the second, a whole 16 x 32 image's worth at the window's top left corner, t-h3 field 3,360),
`dbg-H2m.png` (a two-column gap in a 16 x 32 sprite at the left edge; the margin beside it shows that sprite's H1/H3 strays too),
`H4b.png` (a ghost at the window's top edge, t-h4 field 3,307), `H4d.png` (main-s104 field 6,582), `H4m.png`, and `N1.png` (the
emulator's displayed frames, not the ring: t-h5 fields 384, 385 (late), 386; the expected window rectangle grey).

### N1 (new): the interrupt overran its field; the next window was displayed late and broken

Not a sprite-edge race: the playfield's tail and the sprite bank's `sp_field` together took longer than the time between the
window's exit and display end, so the next display-end interrupt was taken late (it interrupted the stub's own `RTI`, &0546), the
slot started late, the raster lock missed and that field's window was shown low (three lines in the first example: `lock -1/-1 pal 32/712 exit 161/8`
in elkx's `timing`; every other locked field: `pal 29/712 exit 158/8`).  The displayed frame then differs from the ring where the
window should be (4,779 pixels in the first example) and shows light outside the window rectangle (822 samples): a one-field
jump of the whole picture.  The strip's last stores (lines 158-160) then fall after the snapshot line, which is where the oracle's few unexplained window bytes came from (`min/edgetest/etclass.py` class N1).  Measured in the first example's run (main-s102's scenario, seed 102, to field 7,400, elkx `lspan` from `lw_irq` to its `RTI`, and the two parts): the longest interrupt 40,286 cycles (20,143 microseconds:
longer than a field), with every part present (a column step, the tail's vertical step, the hidden rows' copy, a map square);
the longest tail (`JSR PF_TAIL` to its return) 10,236 cycles; the longest `sp_field` 3,421 cycles, with `kp_forget` (the particles'
kept pixels in the cells a step takes).  docs/playfield.md gives the tail's worst case as about 10,600 of the 12,400 cycles
there; `sp_field`'s share is not in that budget.  In this test's runs: 34 fields of the hour's 2,968,921 checked (about one in 87,000), late by 1, 2 or 3 lines (palette line 30-32, exit 159-161); 192 of 139,024 in t-h5, where particles are asked for twelve times as often (about one in 720); 7 in t-h2, 2 in t-h1, none in t-h3 and t-h4; none in the control.  In the 34 late fields the window's pixels differed from the ring in 110,205 pixels; the displayed frame of one (`png/N1.png`, t-h5 field 385: the frames before, at and after it) shows the whole picture broken for that field: the window's rows displaced across and three lines down, light all over the margins.
**Fix**: something else: the interrupt's work after the window must fit before display end in the worst case (the tail's
vertical step with a column step, the copy, two squares, and `sp_field` with a full particle list to forget); e.g. a cap on the
tail's work when `sp_field` will be long, or `kp_forget`'s work moved.  Not a clip question.

## 6. By design: what IDEAL finds and DESIGN accepts

Over the hour, 1,023,429 of the 2,968,921 checked fields had bytes wrong against IDEAL only (52,650,554 byte-fields): 25,229,362
in an object whose plot was under way at the snapshot (half drawn: the plot runs in the foreground, beside the window's display),
the rest (27,421,192) an object's image missing where the playfield redrew a column or row since its last plot (a column that has
just entered: the plot clipped to the view at its start, section 12's rule) until its next plot puts it there.  The hand-made cases
show the shape: an unchanged sprite straddling an edge, the window stepping three columns once: the entered columns show the map
for 3 fields, until the object's next plot (its uncovered strip).  None of these is wrong against DESIGN, and none is in a margin.


## 7. Interrupts in plots, the rewind, particles, the unchanged-object skip (hole 5)

| | the hour (4 runs) | control | t-h5 (particles 50%) |
|---|---|---|---|
| interrupts during a plot | 1,387,933 | 280,671 | 60,818 |
| ... with the sprite bank paged | 1,283,849 | 246,700 | |
| ... in the line loops' page (&84xx: the read-modify-writes) | 493,855 | 115,597 | 18,624 |
| rewinds (`lw_bk`: a line loop's byte worked again) | 57,814 | 12,700 | 2,185 |
| particle requests (`pq_push`) / particle screen stores that changed a byte | 195,973 / 1,629,045 | | 92,493 / 183,447 |
| wrong bytes caused by a rewind or a particle | **0** | **0** | **0** |

- **The rewind** (`lw_iq`): every interrupt that landed between a line loop's screen read and its store was sent back
  (`lw_bk`) and the byte worked again; no wrong byte anywhere had a rewound byte as its cause (the oracle checks every byte; the classes above all have a playfield rewrite between the plot's view and its store, or between two plots).
- **Particles near moving edges**: particles were asked for at objects against the edges in every run, and twelve times as often in t-h5; three wrong bytes in all the runs had a particle as their last writer, and each was a particle drawing and erasing a pixel (or two stores leaving it as it was) over a byte already wrong for another reason (traced: main-s102 field 120,418, an H2m).  What particles did cause is time: `sp_field`'s `kp_forget` is part of the N1 overrun, and late fields were about 120 times as frequent (one field in 720 against one in 87,000) with particles asked for twelve times as often.
- **The unchanged-object skip and the strip** (`p_es_*`, `P_SX`, `P_SY`): the game's skip (a plot not called for an unchanged
  object in an unchanged view) was taken 885,209 times; no wrong byte was traced to a skip itself.  The plotter's rule for an
  unchanged object (only the uncovered strip when the rows are the same, `P_SY` 0; unplot and plot whole when they are not) is
  the mechanism of H2m (the strip trusts columns that left and came back) and, through the whole redraw's two exclusive-ors, of
  H2's hole variant.
- **The 16-row view** (a step that has just changed the half row: `SP_VF` bit 6): 16-row views were in force in 1-13% of each class's events (most in H4b and H4d, 13% and 11%); no class needs them, and no wrong byte was traced to the 16/18-row change itself.  The gap cells the vertical steps make due (g) held strays in 5,229 bytes of first sighting (H1 1,795, H3 3,418, H4d 16): all strays of the column classes found when the window's rows reached them.


## 8. Replaying

A run is its `args.json` (`build/min/edgetest/runs/NAME/`); `ettrace.py` and `etpic.py` replay it store for store (the scenario
and the emulator are deterministic; checked by replaying each traced event: the same bytes go wrong at the same field).  The
smallest replays, one per class (the run's options are in its `args.json`; `dbg-move2` is `--seed 1 --fields 8000`):

| class | replay (trace) | field |
|---|---|---|
| H1 | `python3 min/edgetest/ettrace.py build/min/edgetest/runs/dbg-move2 60fd 2336 2342 2` | 2,340 |
| H3 | `python3 min/edgetest/ettrace.py build/min/edgetest/runs/dbg-move2 67f8 1744 1757 2` | 1,749 |
| H2 | `python3 min/edgetest/ettrace.py build/min/edgetest/runs/dbg-move2 794f,7b89 334 352 1` | 351 |
| H2m | `python3 min/edgetest/ettrace.py build/min/edgetest/runs/dbg-move2 3d58,3d60 2385 2401 1` | 2,399 |
| H4b | `python3 min/edgetest/ettrace.py build/min/edgetest/runs/main-s102 4d77 9405 9433 5` | 9,431 |
| H4d | `python3 min/edgetest/ettrace.py build/min/edgetest/runs/main-s104 7a44 6570 6584 2` | 6,582 |
| H4m | `python3 min/edgetest/etpic.py build/min/edgetest/runs/t-h3 6152 6062,6063,6064,6065 out.png` | 6,152 |
| N1 | `python3 min/edgetest/n1pic.py build/min/edgetest/runs/t-h5 385 out.png` (and `etrun.py --seed 102 --fields 7600`: field 7,335) | 385 |
| P5 candidate (an H2m) | `python3 min/edgetest/ettrace.py build/min/edgetest/runs/main-s102 3277 120410 120420` | 120,418 |

Every class's earliest event over the hour, with its addresses and both commands, is in
`build/min/edgetest/runs/main-s101/exemplars.json` (`exemplars.py`).

## 9. Not tested, or uncertain

- **Teleporting objects** were not placed (their shrinking rectangle is modelled by elkrun.mjs but was not brought into this
  oracle); **palettes with a top-bit colour** (high nibble 8-15: 5 of the 949 (sprite, palette) combinations in build/sprite-combos.json) were
  left out: their image bytes interact with the background test in an order-dependent way the oracle does not model.  Sprites the
  game never draws were left out (the sprite bank has no images of them).
- **The game's own logic time** is stood in for by delay loops; the object count, sizes and placement are deliberately harsher
  than the recorded game (many large sheet images at the edges at once).  The classes are mechanisms the game can meet; their
  rates here say nothing about the rates in play.
- **The redraw** (`narrow_clear_screen`) was not driven.  Jumps were (their restarts are not checked: the picture is rebuilt).
- **Particles' own pictures** are checked only through the sprite bank's record of them (`kp_c`, taken off before comparing,
  as elkrun does): a particle drawn where its record says is not checked against the particle's motion.
- The DESIGN reference takes a byte the playfield rewrote after a plot read its view as not that plot's to have drawn, even
  when the rewrite left the byte as it was (a re-render of the same map byte): such a byte is still required to hold the map,
  which is what a correct plotter leaves there, so no false report can come of it; but it means DESIGN accepts an object's
  image missing there until its next plot (counted as by design).
- The step counts in a class's context (steps shown during a plot) are counted from the playfield's window places at each
  snapshot (a step is timed at the snapshot of the window that shows it): good to a field.
- Real hardware: everything here is the emulator's.

