# port4: the tidy rebuild of Electron Exile: survey and plan

2026-12-21. Baseline: `port` @ `5968c52` (plan section 93), imported here as commit 1 and rebuilt byte for byte.
The user's directive is quoted in `NOTES.md`. This file is the survey (what is where today, what it weighs), the
decisions (the bank split, the source's form), and the worklist. `docs/history/perf-inventory.md` is the full list of
performance suggestions found in the record (memos, stage studies, v2/v3, memories), with status and worth.

## 1. What is where today (baseline)

Cycles are 2 MHz cycles a game loop over the 108 playthrough windows (40 random / 68 worst), from the per-(bank, PC)
profile `bench/prof.sh` + `bench/profan.py` (real time; a loop is 3.61 / 5.60 fields of 40,000 there).

| bank (today's name) | bytes used / free | what | cycles a loop, random / worst |
|---|---|---|---|
| game (4) | 16,333 / 19 | Exile's hot code and its tables and state; `gfx.6502` (gfx_sync, vw_make: 510 B), `part.6502` (pq_push), `sndg.6502` (the sound tick) | 30,700 / 48,400 |
| PF (6) | 15,500 / 839 + 21 | elkgame's engine (&8000-&8CAC), the playfield code, map and tiles, the water's split, the line tails | 70,200 / 106,600, of which the engine's frame and window (fixed) about 62,000 / 96,000 |
| SP (5) | 16,260 / 69 + 51 | entries, arrays (1.3K); hot images 8,108 B; sprite tables 950 B; **Exile's plot logic** (sp_po, plot_sprite, e_view, sp_eb: about 660 B + 250 B of tables); record building (dw_show ..: 910 B); the executor (2,680 B); sp_field (570 B); the timed units (573 B: line-loop jobs, the keyboard's way) | 18,100 / 24,700 (jobs and units about 6,500; plot logic and record building about 2,500; executor about 4,500) |
| AUX (7) | about 13,900 / 1,672 + 149 (reload area) + 832 (kept area, in pieces) | the map lookup (2,662 B); the sheet, its loop, colour tables (3.5K); the particles (4.5K); the UI's share (control, way out, two positions: 3.8K); thunks | 22,800 / 40,100, of which idle particle units' pads 13,500 / 22,800 |
| main memory | cold area &0518-&2F00 full (3 free), 127 below the stub | low (thunk variables, keyboard read), the game's cold blocks (10.7K: 288 blocks), SPLOW (sp_init), the stub, the square memo's tables (1,152 B), the sound driver's main-memory pieces | 2,700 / 4,000 |

The variable time a field is about 12,400 cycles (the rest is the engine's frame, the window and the fixed slots).
A loop on the random windows needs about 44,000 of them: logic about 30,000, the tail's drawing 6,600, sp_po 3,000,
the sound tick 1,700, the waits of "every update drawn" 1,500, the playfield's tail the rest. **10% is about 4,300
cycles a loop on the random windows.** Idle particle units burn about 3,700 cycles a field: work moved from the tail
or the foreground into them is won one for one.

## 2. The bank split (decisions)

| bank | role (the user's) | contents after | changes from today |
|---|---|---|---|
| **game** | hot code and data of the original game | the source's hot pass: Exile's hot blocks, its tables and state; the small hot glue the game calls every loop (gfx_sync, vw_make, pq_push, the sound tick) | none in content; placement re-picked |
| **tile** | the scrolling tiled background only | the playfield bank as it is: elkgame, the playfield, map, tiles, the water's raster split, the slot schedule it owns | none in content. The map lookup stays in spr (2,662 B: it does not fit beside the engine): the one tile function outside the bank; stated in the memory map |
| **spr** | slow-path sheet ops and other support | the sheet, its loop, colour tables; the particles; the map lookup (and now the game's one copy of the map's bytes: E1); **the plot logic** (Exile's plot_sprite cut to what the logic reads: E2); the UI's share | the plot logic arrives from the hot bank; the game reads the map here |
| **hot** | the hot blitter and its data only | hot images and the man's block, the records and their building (the blitter's front door: show / ensure / loop start), the executor, sp_field, the timed units' jobs | the plot logic (660 B + views and scratch) left; the room holds five more hot images |
| **main** | cold code and data of the whole system | the source's cold pass; low; the stub; cold engine pieces (sp_init, the sound driver's rare pieces); loader survivors | the map's 1,024 bytes left (E1): 966 bytes free for tables that buy cycles (WST, gravity) |

Decision changed on measurement (2026-12-21 23:10): the plot logic went to **spr**, not to the game bank. The profile
shows the game's own plot_object already filters: only 2.9 plots a loop reach the plot logic (not 7.6) and 2.35 end
in an act, so the game bank would save almost no thunks, while it would take 900 bytes of main memory (for the
displaced cold code) that the wall-start tables can use for 190-340 cycles a loop. In spr the cost is one hop to
the hot bank for an act (22 cycles x 2.35): measured +0.24% for E2 before the loop-start call was sent to the hot bank directly.

What the split costs, honestly:
- E2 (the plot logic in spr): +0.24% mean random measured (an act's hop into the hot bank, the loop start's hop;
  the hot set's five more images did not show on the windows). P02 sends the loop start straight to the hot bank.
- E1 (the map read from spr): +0.10% (0.48 reads a loop at about 55 cycles); it frees 1,024 bytes of main memory.
- Record building stays in the hot bank although it is not a blit loop: it writes the records the executor reads at
  2 MHz. Records in main memory would let it leave, at 1 MHz reads in every op. Not planned.
- The keyboard's dispatch stays in the hot bank's timed code (it is part of the slot schedule; the read itself is in
  main memory because the keyboard hides every bank).
- No stubs: the cold pass is in main memory, visible with any bank paged, so (unlike Solid Elite's cold bank) a call
  between the passes is a plain JSR. The cost of cold is speed alone (1 MHz).

## 3. The source's form

- `game/orig.6502`: the original, untouched. `game/patches/NNN-name.diff` + `series.json`: the series.
  `game/exile.6502`: the result, which the build assembles. `tools/series.py check` proves orig + series = result.
- The previous build's changes are carried as 64 patches classified by idea (base and removals; the platform; fidelity;
  logic speed-ups; placement). Their intermediate states are not guaranteed to assemble; every patch made here is a
  real commit, built, gated and measured.
- Placement is in the source: sticky `; Area:` tags (hot / cold / low / common). `game/streams.py` emits the source
  once for each area; the layout places the hot pass in the game bank and the cold pass in main memory.
  A re-pick rewrites the tags (`tools/retag.py`) and is a patch like any other.
- The oracle (the BBC build the port is proved against) is the previous build's (`gate/oracle/exile.6502`, `ORACLE=1`),
  frozen: its binaries' sums are checked by the gate.
- The engine (tile, spr, hot, main, loader) is not a patch series on anything: it gets `docs/engine-api.md` and
  `docs/memory-map.md`, and each change made here is listed in `docs/engine-patches.md`.

## 4. Order of work and status

1. Survey and plan: this file. DONE.
2. Structure:
   - 2a tagged Electron-only source, images identical. DONE.
   - 2b the series from the original. DONE (64 patches, check passes).
   - 2c benches and gates run from port4 (108 windows, B2, B4, TN, whole-recording gate DONE; tools gate, edge sweep,
     fxt, eqstick, posab, uiflow, proofs: to port).
   - 2d role moves, each measured: the plot logic to the game bank; main-memory room (map from spr); the hot bank's
     freed room to hot images.
   - 2e the tree laid out by bank (game/ tile/ spr/ hot/ main/), one build script; docs. (Last: it renames every path
     the tools use.)
3. Perf patches, in rough order of expected gain per effort (details and sources in `perf-inventory.md`):
   | # | patch | expected | needs |
   |---|---|---|---|
   | P1 | sound tick out of the tail (units or idle long slot) | 2-3% (v2 measured -2.1 / -3.1 / -3.1%) | timed-code bytes |
   | P2 | the plot logic in the game bank (no thunk per plot) | 1-1.5% | 900 game-bank bytes, main room |
   | P3 | sp_po / record-building fast path for whole unclipped hot images | 1-2%, more at the worst | hot-bank bytes |
   | P4 | "every update drawn" waits (1,500 cycles a loop) cut | up to 3% | a design that keeps the rule |
   | P5 | sheet jobs back (units page spr exactly, as the particles do) | 0.7% mean, 2.3% worst 1% | timed bytes in spr |
   | P6 | WST wall-start tables, gravity tables, support search from Y = 0, water level once a loop, pq_push at 2 MHz, leftover inlines and flips | 1.5-2% together | bytes (map from spr frees main) |
   | P7 | particle staging in registers / on change | 0.3% | none |
   | P8 | kp_forget, the tail's map squares, snd_w2 into slot time | 0.5-1% | tile-bank bytes (839 free) |
   | P9 | hot set growth from the freed hot-bank bytes; page-aware placement; remaining handlers into the bank | 1% | bytes |
4. Re-pick hot code (tags) and hot sprites from the playthrough on the final code, weighted to the heaviest loops.
5. Finish: all gates, disc, docs, REPORT.

## 5. Measurement

As `port/build/min/stage/delta/REPORT.md`: the 108 windows (mean random, mean worst, own worst 1% and 0.1%, like for
like where the man is at the same place), B2 (112 underground positions), B4 (30 endgame positions), B1 (whole
recording, VWM=1), timing-neutral free cycles; positions never shown must stay 0 and ops half drawn at or under
1.38%. Baseline reproduced from this tree: 3.426 / 5.387 / 11.957 / 14.562; B2 4.098 / 10.976 / 13.676; B4 6.248 /
13.568 / 16.000. Scripts: `bench/` (see NOTES.md).
