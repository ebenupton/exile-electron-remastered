# game: Exile itself, as the original plus a patch series

| Path | What |
|---|---|
| `orig.6502` | Tom Seddon's disassembly of the original BBC Micro game, untouched. Assembled on its own (`hot/sprites/mkorig.py`), it is the original's main image; the build takes the original's sprites from it. |
| `patches/` | The series: `series.json` (each patch's id, title, description and measured worth) and one unified diff per patch, applied in order. [`docs/patches.md`](../docs/patches.md) lists them. |
| `exile.6502` | The result: the original with every patch applied. This is what the build assembles. `python3 tools/series.py check` proves it equals `orig.6502` plus the series. |
| `series0/` | The inputs from which the first 64 patches were carried over from the previous build (`tools/series.py carry`). |
| `streams.py` | Emits the source once per area (`; Area:` tags: the game bank or main memory) for one beebasm pass. |
| `gfx.6502`, `part.6502`, `sndg.6502` | The port's own game-side code: the hand-off to the engine's sprite queue, the particle requests, the sound driver's tick. |

`orig.6502`, `exile.6502` and `series0/` are the original game's material (see [`NOTICE.md`](../NOTICE.md)).
