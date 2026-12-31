# Edge-thrash test (gate/edgetest)

A synthetic stress test of the minimal port's drawing at and near the window's edges while the window moves, with a
Python oracle of what the screen should hold at every field.  It changes nothing installed: it reads the installed
images (`build/min/e/GAME.rom`, `PF.bin`, `SP.bin`, `LOWIMG`, `LOADER.bin`) and writes only under
`build/min/edgetest/`.  The report is `docs/edge-thrash-report.md`.

## What runs

- **The machine**: a private copy of the harness emulator, `build/min/edgetest/elkx-et` (`mkelkx-et.sh`: gate/h/mkelkx.sh's
  emulator plus `et_block.cpp`), with the installed playfield and sprite banks, `low` (the interrupt stub with its rewind,
  the thunks) and the cold area, loaded as the disc's loader does.
- **The foreground** (`driver.6502`, in main memory where the game keeps its square memo's tables, which the test never uses; `mkdrv.py` writes it into the test's own `LOWIMG-et`): the game bank's own `gfx_sync` (the target, the jump),
  `plot_object` (its off-screen test and dry plot, its skip of unchanged objects, then the sprite bank's `sp_po` by
  `TH_SPDRAW`: the views and Exile's `plot_sprite`), `pq_push` and `pq_tick` (particles), called as the game's loop calls
  them, with the game's logic replaced by a scenario record a loop.  The private game bank copy (`GAME-et.rom`) differs
  from the installed one only in `game_entry`'s jump (to the driver).
- **The scenario** (`etscen.py`): seeded and deterministic; camera modes (still, out-and-back, walk, diagonal, fast
  vertical, fast horizontal, jumps) and 6-16 objects against the target's edges and corners, static, moving, blinking,
  with particles.  The same seed and options replay the same run store for store.
- **The instrumentation** (`et_block.cpp`): one record a field, made at the first instruction of line 158 (the window's
  exit: the foreground cannot run during the window, so the ring then is exactly what was displayed; checked against the
  emulator's own picture every field), holding the ring's changes, every screen store since the last record (the
  playfield's with their PC; the plotter's and the particles'), the plots (driver's `dr_pre`/`dr_post`, `sp_po`,
  `plot_sprite` with its views `P_V*`, `q_all`), `sp_field`'s moves (prepared, and the tail's), interrupts with the address
  they interrupted, rewinds (`lw_bk`), jumps (`pf_start`); and the displayed frame's lit pixels outside the window.
- **The oracle** (`etoracle.py`): IDEAL and DESIGN pictures (definitions at the top of the file and in the report), checked
  at every field from 3 fields after the start or a jump: the displayed window (W), the window columns' held hidden rows
  (H), the gap cells of the displayed rows (G, the margins) and of the row above and the rows due (g).  The map is exact
  bytes (`mapcache.npz`, from `harvest.py`).  Wrong bytes are tracked as episodes per ring byte (`episodes.jsonl`, with
  what last wrote the byte, the plot and the steps around it); `etclass.py` classes them.

## Rerunning

    sh gate/edgetest/mkelkx-et.sh                       # the emulator (needs ~/elkgame's emulator library, read only)
    python3 gate/edgetest/mkdrv.py                      # driver, private game bank copy, symbols (after any rebuild of build/min/e)
    python3 gate/edgetest/harvest.py                    # the exact map of the test region (once; ~1 minute)
    python3 gate/edgetest/imgcheck.py                   # oracle validation 1: sprite images against the plotter
    python3 gate/edgetest/mutcheck.py                   # oracle validation 3: injected faults are found (needs ELKXET with POKE)
    python3 gate/edgetest/etrun.py --seed 1 --fields 20000 --tag mine      # a run: build/min/edgetest/runs/mine/
    python3 gate/edgetest/etrun.py --seed 201 --still --fields 20000 --tag ctl  # the control (oracle validation 2)
    python3 gate/edgetest/etclass.py build/min/edgetest/runs/mine          # the classes, counts, persistence
    python3 gate/edgetest/ettrace.py build/min/edgetest/runs/mine ADDR FROM TO [SLOT]   # replay: every store to ADDR (hex), the plots, steps
    python3 gate/edgetest/etpic.py build/min/edgetest/runs/mine FIELD ADDR,ADDR... out.png   # replay: before / wrong / after pictures
    python3 gate/edgetest/n1pic.py build/min/edgetest/runs/mine FIELD out.png    # a late field: the displayed frames
    sh gate/edgetest/targeted.sh 12                                                # the targeted runs (12 minutes each, in parallel)

`etrun.py` options: `--minutes M` (stop on wall-clock time), `--still`, `--modes osc,walk,diag,vfast,hfast,jump,still`,
`--objmodes edge,static,mover,blink`, `--edges L,R,T,B,TL,TR,BL,BR`, `--pool all|bigsheet`, `--nobj LO,HI`,
`--delay LO,HI` (the stand-in for the game's logic time before each object's plot, delay-loop units of about 5 us),
`--bigdelay P`, `--particles P`.  A run's `args.json` is what `ettrace.py` replays.

Runs of the report: `runs/main-s101..104` (the hour), `runs/control-s201`, `runs/t-*` (targeted); the commands are in the report.

## Files

| file | what |
|---|---|
| `et_block.cpp`, `mkelkx-et.sh` | the emulator's instrumentation, and its build |
| `driver.6502`, `mkdrv.py` | the synthetic foreground, its build, the private game bank copy |
| `etlib.py` | the emulator's set-up, the record reader, the sprite images (gate/h/elkrun.mjs's model), the map cache |
| `etscen.py` | the scenario |
| `etoracle.py` | the oracle (IDEAL, DESIGN, episodes) |
| `etrun.py`, `etclass.py`, `ettrace.py` | run, classify, replay a byte |
| `etpic.py`, `n1pic.py`, `mkpng.py` | pictures: a replayed event's before / wrong / after (from the ring); a late field's displayed frames (the emulator's own picture); from the oracle's dumps |
| `summarize.py`, `classdetail.py`, `exemplars.py` | the runs' totals; per class: views, steps, loops, persistence; each class's earliest event with its replay commands |
| `targeted.sh` | the five targeted runs |
| `harvest.py`, `imgcheck.py`, `handcase.py`, `mutcheck.py` | the map cache; the oracle's validations (images; hand-made cases; injected faults) |

The emulator `build/min/edgetest/elkx-et` is the second build of `mkelkx-et.sh` (record format 2: each frame's palette and exit
lines, and `et POKE=FIELD_ADDR_XOR` for mutcheck); the hour's runs were made with the first (format 1: the same but those two),
kept as `elkx-et-v1`; `etlib.py` reads both.  `ELKXET=path` picks another emulator.
