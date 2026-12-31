# Documentation

## How it works

| Page | What it covers |
|---|---|
| [The memory map, drawn](explainer-memory/index.html) | Every byte of main memory and the four sideways banks, region by region, generated from the build (`make explainer`). Open the file in a browser. |
| [memory-map.md](memory-map.md) | The same map in prose: the four banks by role and main memory, with what is free. |
| [engine-api.md](engine-api.md) | The engine's interface: the tile bank (elkgame and the playfield), the hot bank (the blitter), the sprite bank, main memory's stubs and the loader, and what the game calls. |
| [render-queue.md](render-queue.md) | The fixed-time sprite render queue: how sprites are drawn in the display's interrupt without flicker. |
| [patches.md](patches.md) | The game source as the original plus a numbered series of patches, one line on each (`python3 tools/series.py check` proves it). |
| [engine-patches.md](engine-patches.md) | Every change made to the engine, with its reason and its measured cost. |
| [playback-plan.md](playback-plan.md) | The playthrough's replay (design history): why the keys go in through the keyboard's matrix, the reader that replays them in exactly the scan's time, and the proofs in emulation. |
| [tree.md](tree.md) | A guide to the source tree, bank by bank. |

The other READMEs: [`check/`](../check/README.md) (the checks and what each proves), [`emu/`](../emu/README.md) (the harness emulator), [`web/`](../web/README.md) (the browser player, and in `web/playback/` the reader that replays the playthrough in it),
[`video/`](../video/README.md) (rendering the playthrough), [`playthrough/`](../playthrough/README.md) (the recording),
[`third_party/`](../third_party/README.md) (the pinned tools).

## History

[`history/`](history/) keeps the record of how the port was made: the working log ([NOTES.md](history/NOTES.md)), the
measurements of each build ([REPORT.md](history/REPORT.md)), the plan, the performance inventory, the evaluations, the
audits of each optimisation round, and the experiments that were tried and not kept. They are kept as written at the
time; paths in them may name the build trees of the day.
