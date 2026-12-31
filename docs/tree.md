# A guide to the tree

## The top level

| Path | What |
|---|---|
| `exile-electron.ssd` | The game's disc, made by `make` (byte for byte: the build's output is checked against it). |
| `Makefile`, `build.sh` | The entry point (`make`, `make check`) and the game's build. |
| `game/` | Exile itself: the original source plus the patch series ([README](../game/README.md)). |
| `tile/`, `hot/`, `spr/`, `main/`, `common/` | The engine and the four banks, and main memory: see below. |
| `tools/` | The build's shared tools ([README](../tools/README.md)). |
| `third_party/` | The pinned tools, as git submodules: BeebAsm, cc65, Clock Signal ([README](../third_party/README.md)). |
| `emu/` | The harness emulator, elkx, and its JavaScript driver ([README](../emu/README.md)). |
| `check/` | The checks: `make check` (minutes) and `make check-full` (hours), and the gates' reference data in `check/data/` ([README](../check/README.md)). |
| `gate/` | The port's gates, run by the full tier ([README](../gate/README.md)). |
| `bench/` | The measurement benches and the saved positions they run ([README](../bench/README.md)). |
| `playthrough/` | The recorded playthrough: its key log, its record, its provenance ([README](../playthrough/README.md)). |
| `web/` | The browser player, and in `web/playback/` the reader that replays the playthrough in it ([README](../web/README.md)). |
| `video/` | Rendering the playthrough to a video, stills and GIFs ([README](../video/README.md)). |
| `docs/` | The documentation ([index](README.md)); `docs/history/` is the record of how the port was made. |
| `build/` | Everything the build and the checks write (not in git). |

## The banks

| Bank | Directory | Role |
|---|---|---|
| game | `game/` (placed by `main/layout.6502`) | the original game's hot code and data |
| playfield | `tile/` | the scrolling tiled background: elkgame, the playfield, the map, the tiles, the water |
| sprites | `hot/` | the display interrupt's fixed-time slots, the render queue, the blitter and the hot sprite images |
| support (AUX) | `spr/` | slow paths: the sprite sheet, the particles, the plot logic, the map lookup, the Supervisor's helpers |
| main memory (1 MHz) | `main/` | the interrupt's stub, the inter-bank calls, the keyboard scan, the redraw, the sound driver, the game's cold code, the loader |

`common/ipc.6502` is the inter-bank area at the top of every bank: the thunks by which one bank calls another.
[`memory-map.md`](memory-map.md) and [the memory map page](explainer-memory/index.html) show where everything is.

## The build

`build.sh` runs, in order:

1. `hot/build.sh`: the sprite and support banks (`build/sp`). It first assembles the original from `game/orig.6502`
   (`hot/sprites/mkorig.py`, into `build/orig`) to take its sprites.
2. `tile/build.sh`: elkgame (cc65) and the playfield bank (`build/pf`).
3. `main/build.sh`: the game source emitted per area (`game/streams.py`), main memory and the game bank (`main/layout.6502`),
   the loader, the Supervisor, and the disc (`build/min/e/exile-min.ssd`).

`make` copies the disc to `build/exile-electron.ssd`. `make web-disc` adds the playthrough's reader to make the browser
player's playback image (`web/playback/mkimage.sh`, `build/web/playback.ssd`).

The placement of each block of the game, in the game bank or in main memory, is in the source as `; Area:` tags, chosen
by measurement (`tools/climb.py`); `docs/history/byte-budget.md` explains it.
