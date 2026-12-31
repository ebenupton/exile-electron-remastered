# Exile for the Acorn Electron: the tidy build (port4)

BBC Micro Exile on an Electron with 64K of sideways RAM: the original game's logic, a hardware-scrolled playfield
(elkgame), sprites drawn in interrupt context. This tree is the previous build (`../port` @ `5968c52`) rebuilt as
a set of changes a person can read, with four banks by role, and then made faster.

## How to read it

- **The tree is the machine.** `game/`, `tile/`, `spr/`, `hot/`: the sources assembled into each of the four banks,
  with each bank's own generators and checks; `main/`: main memory's sources and the last link step
  (`main/layout.6502` places main memory and the game bank; `main/build.sh` makes the images and the disc);
  `common/`: the two files every bank includes (`ipc.6502`, the inter-bank area; `espad.6502`, exact delays).
  `tools/`: the shared build tools. `gate/`: the gates and their harnesses (`gate/h/`), the edge test, the oracle
  (`gate/oracle/`: the BBC Micro reference build and the gate against it). `bench/`: measurement. `build/`: outputs.
- **The game** is the original source plus a numbered series of patches:
  `game/orig.6502` (Tom Seddon's disassembly, untouched), `game/patches/` (the series: `series.json` and one diff a
  patch), `game/exile.6502` (the result, which is what the build assembles). `python3 tools/series.py check` proves
  the original plus the series is the result. `docs/patches.md` lists every patch with a sentence or two: 64 carried
  over from the previous build, classified by idea, then P01-P57 made here, each measured.
- **Placement** (chosen by measurement, `tools/climb.py`, `docs/history/byte-budget.md`) is in the source: `; Area:` tags (hot = the game bank, cold = main memory). The source is emitted
  once for each area (`game/streams.py`). See `docs/memory-map.md`.
- **The engine** (tile, spr and hot banks, main memory's stubs, the loader): `docs/engine-api.md` for its
  interface, `docs/memory-map.md` for what is in which bank, `docs/engine-patches.md` for each change made here.
- `docs/history/plan.md`: the survey, the decisions, the worklist. `docs/history/perf-inventory.md`: every performance suggestion
  that was on record, with its status. `REPORT.md`: what was reached against the baseline. `NOTES.md`: the
  working log.

## Banks

| bank | role |
|---|---|
| game | hot code and data of the original game |
| tile | the scrolling tiled background (elkgame, playfield, map, tiles) |
| spr | slow-path sheet ops and other support (sheet, particles, plot logic, map lookup, UI) |
| hot | the hot blitter and its data |
| main memory (1 MHz) | cold code and data of the whole system |

## Build, gate, measure

    ./build.sh                       # everything -> build/min/e/exile-min.ssd (the disc; the last gated one: dist/exile-electron.ssd)
    python3 tools/series.py check    # orig + series == game/exile.6502
    gate/whole.sh [N]                # oracle binaries and trace, keyboard, state against the reference, pictures
    bench/snap.sh NAME; gate/all.sh NAME      # every other gate, on a snapshot (see gate/all.sh)
    gate/pfid.sh                     # the particle fidelity check alone (rerun after any speed-up)
    bench/measure.sh NAME [PREV]     # the 108 windows, B2, B4: the table against the baseline

The tools need the previous build's instruments (emulators, reference traces, positions) under `../port/build`;
nothing there is written. Requires the assembler (the submodule `third_party/beebasm`, built into `build/tools/beebasm`
by the build; see the README), python3 with numpy and py65, node.
