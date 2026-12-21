# The sprite test bed (world/bed)

The port's real sprite drawing over a scrolling world, with a picture oracle that is exact for every displayed frame.
It is the regression environment for moving all sprite drawing into the interrupt: the same bed runs today's
foreground drawing (`fg`) and the coming interrupt-context drawing (`irq`), switched by a build flag.

## Base: the product's banks, not the world scroller's engine fork

The bed runs the min port's own playfield bank (`pf/PF.bin`), sprite bank (`sp/SP.bin`), interrupt stub and thunks
(`LOWIMG`, `LOADER.bin`) and the game bank's plotting entry points (`GAME.rom`: `gfx_sync`, `plot_object`, `pq_push`,
`pq_tick`), with a synthetic object driver in place of the game's main loop and logic.  Not `world/wengs.6502`: that
fork has its own decoder, slot, strip feed (its own `HOSTBUF` columns) and step timing, and the sprite bank is built to
link with the playfield bank only (its gates, `sp_field` in the playfield's tail, the published views `SP_V*`, the
rewind in the stub).  The scroll/sprite races are between those two banks' code, so the bed must run that code; on the
fork they would be different races.  This is the edge-thrash test's machine (`min/edgetest/`, `docs/edge-thrash-report.md`),
extended; its pieces are copied here (nothing under `min/` is modified) and its DESIGN oracle is kept for the classes.

## What it does

- **Driver** (`driver.6502`, from the edge test's): each game loop a record from a mailbox (the camera, then per object
  slot its state, logic-time delay, particles and a request sequence number); `gfx_sync` with the camera (a move of 9
  columns or 33 lines is the game's jump), then for each slot `process_object`'s tail as the game has it and
  `JSR plot_object` (the game bank's: off-screen test and dry plot, the skip of unchanged objects, `TH_SPDRAW` into the
  sprite bank), particles by `pq_push`, `pq_tick`.  The real interrupt (the playfield's frame and slots, the sprite
  bank's slots and `sp_field`, the rewind).
- **Scenario** (`bedscen.py`, from the edge test's): seeded, deterministic.  Camera modes still, out and back, walk,
  diagonal, fast vertical, fast horizontal, jump, and **follow** (object 0 a player - the player's images, sprites 0-7
  in palette 62, or the largest sheet images - flying with momentum and now and then teleporting, the camera keeping it
  in the window's middle box); four **regions** of the world (`REGIONS`: cave walls, open space, water), jumping between
  them now and then.  6-16 objects: against the window's edges and corners (straddling, just in, just out), static where
  an edge was, movers, blinkers, **teleporters** (to another place in or around the window, or off the screen and back);
  hot and sheet images, both flips, all sizes (the largest, 16 x 24 and 16 x 32, often); sprite, palette and flip changes;
  particles.  `--load max`: no logic time and every object changing every loop (throughput).
- **Emulator** (`elkx-bed`, `bed_block.cpp` + `mkelkx-bed.sh`: the edge test's instrumentation plus two things): each
  field's record at the window's exit (the ring's changes, every screen store with its writer, the plots and steps, the
  request contract's `bd_done`), and after each frame a PICTURE record: the window's 56 x 128 bytes **as the frame
  shows them** (the emulator's own picture, physical colours), and the frame's palette and exit lines.
- **Map** (`bedharvest.py`): the exact bytes of each region, flown with no objects (0 conflicts between sightings, 0 off
  world.bin's colours; 100% of each region's windows and held rows).  `build/min/stage/w1/bed/mapcache.npz`.

## The frame oracle (`bedoracle.py`)

For every displayed frame: the map's exact bytes with every object's image at the state its drawing system reports
**wholly on the screen**, put on as the plotter does (exclusive-or, not over a background byte, bit 7), the particles'
kept pixels on; compared pixel for pixel, in physical colour, with the PICTURE record.  **A frame is wrong if any byte
differs**, if light shows outside the window, or if the window was displayed late.  Each wrong byte gets a class:

| class | what |
|---|---|
| N1 | the frame was displayed late (palette and exit lines not 29 and 158): the whole frame |
| BG | no sprite involved: the playfield wrote the byte last, no object's image is due there, no plot is under way over it |
| D | wrong against the edge test's DESIGN rules: the holes H1-H4 (`bedclass.py` classes the episodes as the edge test does) |
| T | a plot under way at the frame: its old or new image half drawn (DESIGN accepts it; the frame shows it) |
| L | lag: a column or row the playfield redrew since the object's last plot, showing the map until its next plot (DESIGN accepts it) |
| S | (`irq` builds) any sprite-related wrong byte: there is no DESIGN for the new drawing, so every one is a fault |
| lit | light outside the window (margin bytes: the H1/H3 strays) |

For each class: frames, bytes, per 100,000 frames, and how long wrong bytes live (episodes per ring byte: median, 90th
percentile, longest, in fields).  **Throughput**: requests (state changes) made and completed per field, and each
request's latency from its `plot_object` call to the first frame showing it; requests overtaken by a later one before
being shown are counted as superseded.

**Validation** (runs of this bed, `build/min/stage/w1/bed/runs/ctl-*`): no objects, the camera in every mode and jumping
between regions (`ctl-noobj`, 3,625 frames): 0 wrong frames.  The camera still, objects as usual (`ctl-still`, 3,950
frames): only T (plots under way: 786 frames), no D, L, BG or lit, and the edge test's DESIGN oracle 0 bad bytes.  400
screen bytes exclusive-ored by the emulator at random fields (`ctl-poke`, `--pokes 400`): 122 of them showed in a frame
where no sprite was involved, each reported BG; no BG byte was not a poke.  The `irq` build on today's banks
(`irq-today-s101`: nothing reports `bd_done`, so the oracle expects no sprite on the screen): every frame with an object
in view wrong, class S (2,601 of 2,924), 0 requests completed: the contract's negative control.

## The request contract (what an interrupt-context drawing must do)

The driver puts each request's sequence number (1-255, a new one whenever the slot's state changes) in `bd_cur` before
`JSR plot_object` (the slot is `current_object`).  A drawing system reports a request whose image is wholly on the
screen by storing its sequence number in `bd_done + slot`.  `bd_cur` = `cold_end - 17`, `bd_done` = `cold_end - 16`
(the last 17 bytes of the square memo's tables: &2EEF and &2EF0 in the installed build; `mkbed.py` prints them).
- `fg` (today): `plot_object` has drawn it when it returns, so the driver stores it then (and the oracle takes the
  plot's return as the time, exactly).
- `irq`: the driver stores nothing.  The drawing system must carry (slot, `bd_cur`) with the request and store
  `bd_done + slot` when that object's new image is complete (old image off, new on).  An object made invisible, or
  drawn dry (off the screen), is complete when its old image is off.

## Build and run

    sh world/bed/mkelkx-bed.sh                                    # the emulator (once)
    python3 world/bed/mkbed.py --draw fg                          # driver + private image copies: build/min/stage/w1/bed/fg
    python3 world/bed/mkbed.py --draw irq --img DIR --spsym DIR/sp-symbols.txt --tag irq   # another image set, BEDDRAW=1
    python3 world/bed/bedharvest.py                               # the regions' exact map (once; about 2 minutes)
    BED_TAG=fg python3 world/bed/bedrun.py --seed 101 --fields 100000 --tag base-s101
    python3 world/bed/bedclass.py build/min/stage/w1/bed/runs/base-s101   # the D bytes' classes (H1-H4 ...)
    python3 world/bed/bedreport.py build/min/stage/w1/bed/runs/base-s10*  # the table: classes per 100,000 frames, throughput

`bedrun.py` takes the edge test's scenario options (`--modes`, `--objmodes`, `--nobj`, `--delay`, `--bigdelay`,
`--particles`, `--pool bigsheet`, `--edges`, `--still`, `--minutes`) and `--regions 0,1,2,3`, `--regjump P`, `--load max`,
`--pokes N`.  A run writes `build/min/stage/w1/bed/runs/TAG/`: `summary.json` (`frame`: the frame oracle's tallies and the
throughput), `frames.csv` (every wrong frame, by class), `episodes.jsonl` (DESIGN episodes), `dumps/`, `args.json`
(with the images' md5s), `pokes.json`.  Runs replay exactly from their seed and options.

## Files

| file | what |
|---|---|
| `bed_block.cpp`, `mkelkx-bed.sh` | the emulator's instrumentation (min/edgetest/et_block.cpp + the PICTURE record, `bd_done`), its build |
| `driver.6502`, `mkbed.py` | the synthetic foreground (min/edgetest/driver.6502 + the request contract), its build against an image set |
| `bedlib.py` | the emulator's set-up, the record readers, the sprite images, the regions' map cache |
| `bedscen.py` | the scenario (min/edgetest/etscen.py + regions, follow, teleports, sequence numbers, load) |
| `bedoracle.py` | the oracles: the edge test's IDEAL/DESIGN on the ring (kept for the classes) and the frame oracle |
| `bedharvest.py` | the regions' exact map |
| `bedrun.py`, `bedclass.py`, `bedreport.py` | run; the D episodes' classes; the report over several runs |

## Baseline: today's drawing (`fg`, the installed banks), 2026-12-04

Runs `build/min/stage/w1/bed/runs/base-s101..104` (the full mix, 50,000 fields each) and `fg-*` (targeted, `baseline.sh`);
reports `runs/report-base.txt`, `runs/fg-report-*.txt`.  Per 100,000 checked frames:

| | main mix (197,414 frames) | osc (side edges, out and back) | hfast (largest sheet images) | vert | particles 50% | follow | still |
|---|---|---|---|---|---|---|---|
| wrong frames (any byte) | 30,568 | 64,392 | 56,847 | 39,818 | 21,873 | 24,309 | 16,297 |
| BG (no sprite involved) | **0** | 0 | 0 | 0 | 0 | 0 | 0 |
| N1 (late frames) | **0** | 0 | 0 | 0 | 0 | 0 | 0 |
| D frames (holes H1-H4) | 4,737 | 42,995 | 14,317 | 4,076 | 6,052 | 0 | 0 |
| T frames (plot under way) | 12,370 | 14,659 | 26,614 | 19,297 | 7,695 | 20,748 | 16,282 |
| L frames (lag after a step) | 17,116 | 42,145 | 30,368 | 25,388 | 9,920 | 5,095 | 15 (start-up) |
| lit frames (margins) | 3,025 | 1,993 | 21,669 | 323 | 2,285 | 250 | 0 |

The D bytes' classes (events per 100,000 frames; the edge test's hour, per 100,000 fields, in brackets): main mix H1 106
(85), H2 40 (97), H2m 31 (55), H3 173 (162), H4b 39 (40), H4d 6 (8), H4m 6 (5), M 0.5; osc H1 181, H2 141, H2m 101, H3 176;
hfast H1 417, H3 809, H2 161, H4b 91; vert H4b 126, H4d 86, H4m 40.  How long wrong bytes live (main mix, fields): D median
51, 90th percentile 366, longest 717; T 1 / 3; L 5 / 12, longest 4,430.

Throughput (requests made are state changes; fg completes each when `plot_object` returns): main mix 0.767 completed a
field (the scenario's rate), latency from request to first frame showing it median 0, p90 1, p99 4, max 8 fields; with no
logic time (`--load max`) 1.449 a field with 16 objects (p90 1, max 7) and 1.312 with 8 (p90 2, max 7).

The target for interrupt-context drawing: every class 0 (no T, L, D, lit or S; no N1), at a throughput no lower and a
latency no longer than these, on the same seeds.

## Section 57 (2026-12-06): the whole-window BG frames were the driver's; late screen starts counted as N1

The rare single frames in which the whole window was wrong, classed BG with lit margins (plan sections 44.4, 50, 53, 55), were made
by this driver: its `--mm` settle (`dm_n`) ran `SEI ... CLI` in main memory at 1 MHz, which held display end's interrupt off for up
to 29 us.  Past about 27.5 us after display end the frame's &FE03 write (line 311, h 712 when on time) misses the ULA's load of its
address counter (h 1016 of the field's last line), and when the screen start's high bits changed that field the whole window is
read from the wrong start (64 or 512 bytes out).  The settle now has no `SEI`: it stores `bd_r` and looks at `bd_q` again (the
executor's report is atomic to the foreground).  Measured on the installed images (`pan-p2`, 50,000 fields a main seed, all nine
runs): BG 4 frames and lit 4 before, 0 and 0 with the new driver (`wf-p2`); throughput unchanged or up.
- `bed_block.cpp` adds `sslate` to the PICTURE record (a screen-start write with a new value in the field's first lines) and
  `bedoracle.py` counts such a frame as **N1** (`sslate_frames`), not BG: the frame's set-up was late, nothing on the screen was.
  On the old driver the same runs give N1 1 (`sslate` 1) and BG 0 where BG 1 was.
- A display-timing check for any build: `build/min/stage/wf/emu/` (`bed_block_wf.cpp`: `BEDLATE`, the interrupt's entry and the
  instructions before it when later than N units after display end; `BEDMS`, the stub's milestones; `BEDDUMP`, each bad frame's
  fetch addresses, modes and ULA accesses).
