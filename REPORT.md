# Report: the tidy build (port4) against the baseline (`port` @ `5968c52`)

Date: 2026-12-22 (third round). Disc image: `dist/exile-electron.ssd`, from the gated build (commit c899165).

## The short of it

- **Speed: past the 10% target on every benchmark set.** Windows -12.41% mean random, -13.47% worst windows, -16.94% own worst 1%,
  -16.31% own worst 0.1%. The whole recording in real time (B1), the one that missed before: -10.63% mean, -10.38% own worst 1%, -11.44% own worst 0.1%.
- **The heaviest loops gained most**, as asked: the ten worst loops go from 113 fields at the baseline to 93 (-17.8% in cycles).
- **Every gate passes on the exact final build**, whose image is byte for byte the one in `dist/`.
- **One fault of mine was caught by the new check and fixed** (P53 dropped a store that is read; P57): see "Faults".

## Measurement against the baseline (fields a loop)

| | baseline 5968c52 | fin7 (last report) | port4 now | change from the baseline |
|---|---|---|---|---|
| 108 windows, mean random | 3.426 | 3.068 | 3.001 | -12.41% |
| 108 windows, mean worst windows | 5.387 | 4.803 | 4.661 | -13.47% |
| windows, own worst 1% | 11.957 | 10.627 | 9.932 | -16.94% |
| windows, own worst 0.1% | 14.562 | 13.125 | 12.188 | -16.31% |
| windows, most fields in a loop | 16 | 14 | 14 |  |
| B2 (112 underground positions) mean / own 1% / 0.1% | 4.098 / 10.976 / 13.676 | 3.689 / 9.821 / 12.265 | 3.593 / 9.315 / 11.618 | -12.32% / -15.14% / -15.05% |
| B4 (30 endgame positions) mean / own 1% / 0.1% | 6.248 / 13.568 / 16.000 | 5.442 / 12.000 / 14.750 | 5.256 / 11.227 / 13.750 | -15.89% / -17.25% / -14.06% |
| B1 (whole recording, real time) mean / own 1% / 0.1% | 2.789 / 6.515 / 8.287 | 2.544 / 6.198 / 7.678 | 2.493 / 5.839 / 7.339 | -10.63% / -10.38% / -11.44% |
| timing-neutral free cycles, whole recording | 3,199,657,853 | 2,905,273,249 | 2,861,950,565 | -10.55% |
| positions never shown | 0 | 0 | 0 |  |
| most loops late, all updates / the man's | 1 / 1 | 1 / 1 | 1 / 1 |  |
| ops half drawn (the baseline's figure is the coordinator's bar) | 1.38% | 1.06% | 0.83% (the man's 0.09%) |  |

B1 is like for like: both sides are the VWM=1 measuring build. E32 took a bank crossing out of `vw_make`'s long way, which that build runs every loop and
the product in a third of them, so part of B1's gain is probably the measuring build's own (inferred; not measured apart). A patch that would speed up only the measuring build was again not applied.

## The ten worst loops, before and after

Fields each loop takes (its cycles / 40,000 in brackets). Field counts are whole and flip on small timing changes: the last column, the foreground logic timing-neutral, is exact.

| loop | scene | baseline | E28 (start of this round) | now | logic, cycles: baseline -> now |
|---|---|---|---|---|---|
| 01 | quake-vscroll | 14 (13.85) | 11 (11.16) | 11 (10.97) | 86,617 -> 81,805 (-5.6%) |
| 02 | hscroll-crowd | 13 (13.09) | 11 (11.02) | 11 (10.92) | 99,430 -> 89,708 (-9.8%) |
| 03 | still-crowd | 12 (12.02) | 11 (10.91) | 9 (9.07) | 110,249 -> 94,757 (-14.1%) |
| 04 | vscroll-draw | 10 (9.85) | 8 (8.06) | 8 (8.07) | 62,223 -> 58,068 (-6.7%) |
| 05 | quake-hscroll | 10 (10.07) | 9 (9.13) | 9 (9.07) | 78,214 -> 73,292 (-6.3%) |
| 06 | quake-diag | 10 (10.11) | 9 (9.14) | 9 (9.03) | 80,917 -> 75,936 (-6.2%) |
| 07 | vscroll-ai | 11 (10.97) | 9 (9.07) | 9 (8.91) | 87,544 -> 77,854 (-11.1%) |
| 08 | logic-wall-ai | 12 (12.00) | 10 (10.25) | 9 (9.01) | 103,338 -> 80,637 (-22.0%) |
| 09 | sheet-draw | 10 (10.03) | 9 (8.96) | 9 (8.87) | 74,705 -> 68,805 (-7.9%) |
| 10 | quake-flood | 11 (11.02) | 10 (9.80) | 9 (8.94) | 83,420 -> 76,607 (-8.2%) |
| **sum** | | **113** (113.0) | 97 (97.5) | **93** (92.9) | 866,657 -> 777,469 (-10.3%) |

## What was kept in this round

Each committed on its own, state-identical on the 112 positions (P52 and P53: but for dead scratch), measured in order; windows' mean random / mean worst / own worst 1%.

| step | what | after it |
|---|---|---|
| start (E28) | | 3.043 / 4.765 / 10.460 |
| P42-P44 | 215 game-bank bytes freed (the key stubs, a memo table and a helper to main memory) | 3.050 / 4.773 / 10.466 |
| P45-P47 | far objects rejected before the angle and distance; the line of sight's water test skipped when it cannot matter | 3.047 / 4.762 / 10.342 |
| E29 | the dry plot's fast accept, one axis at a time | 3.039 / 4.741 / 10.236 |
| P48, E30, E31, P49 | small ones; the earthquake's rectangle; the redraw's row test | 3.038 / 4.739 / 10.236 |
| P50, E32, E33 | `vw_make`'s long way whole in the game bank; the sheet loop rewritten | 3.029 / 4.721 / 10.193 |
| E34 | small ones in the hot bank and the sheet span's set-up | 3.026 / 4.715 / 10.180 |
| E35-E37, P51, P52 | the palette copy initialised; particle requests refused earlier; **a suck's cheap tests before its line of sight (dead scratch)** | 3.020 / 4.699 / 10.112 |
| P53 | thirteen stores nothing reads (dead scratch; twelve since P57) | 3.006 / 4.675 / 10.068 |
| P54 + E38 | the fire key keeps the few-keys way | 3.006 / 4.673 / 10.031 |
| P55 + E39 | the placement climb; the palette turn out of the hot bank, four more hot images | 3.003 / 4.665 / 10.031 |
| P56 | the line of sight's start square kept | 2.999 / 4.658 / 9.882 |
| P57 | P53's fault put right | the table above |

## Dropped, with the numbers

| what | why |
|---|---|
| random wind's early exit (finding 25, approved as dead scratch) | not dead: it would leave `angle` stale, and a bullet's trail and some particle kinds read it. No proof, so no patch; 2,775 cycles forgone in W01 |
| the sheet's cost model (gt-ws 06) | own worst 1% +0.31%, 0.1% +0.50% |
| the window's catch-up at 12 lines, not 8 (gt-wk 04) | the ten loops 93 -> 95 fields, own worst 0.1% +1.01%, and more scroll lag (mean -0.12%) |
| gt-h2's step 04 (five handler groups back in the bank) | superseded by the climb: the bytes earn more elsewhere |

## The byte trade and the climb (`docs/byte-budget.md`)

Game bank against main memory is a knapsack (game code sees both, so calls cost nothing extra), solved exactly on per-window profiles. The model gives the
bank's measured cycles within 0.8%. **Placement was already within about 0.1% of its optimum**: the best move gained 39 cycles a loop of some 40,000 (33 on held-out
windows), and a second round gains nothing held out. All the game code in main memory costs 162 cycles a loop in the heavy scenes.
**45 handler entries (1,771 bytes) are in main memory**, listed with calls a loop and cost a call; the dearest adds 158 cycles a call.

## Banks: bytes free (`python3 tools/mapreport.py`, which now reckons its own totals)

| bank | free | where |
|---|---|---|
| game | 37 | 37 at &BFB6 (before the thunks) |
| tile | 88 | 24 at &8BDF (before pf_target), 64 at &BA40 (before the stub's half page) |
| spr | 282 | 43 at &8BD5 (before the colour tables), 4 at &97FC (before the particles), 163 at &AF5D (before the UI), 8 at &B1F8 (before the way out's copier), 40 at &B3D8 (before the saved position), 10 at &B9F6 (before the default position), 6 at &BF1A (before TH_MAP), 8 at &BFD3 (before the thunks) |
| hot | 0 | none (2 bytes before the timed code, 2 in the thunks page) |
| main memory | 68 | 35 at &04B9 (before snd_w1), 29 at &27E3 (before the hot bank's start-up code), 4 at &29C2 (before the stub) |

The game bank must keep 24 free: the gates' SUBSQ=1 build uses them.

## Gates on the final build (`tree-fin9`)

| gate | result |
|---|---|
| state against the reference and the oracle, all 115,570 loops, timing-neutral | IDENTICAL at every loop, but for the twelve dead-scratch bytes |
| dead scratch, all 115,570 loops / the 142 positions | 0 faults / 0 faults |
| 112 positions, timing-neutral | 0 not identical |
| `gate/whole.sh` (oracle binaries and trace, keyboard, state in real time, pictures, particle fidelity) | GATE PASS over the whole recording; 4,014 pictures, 0 wrong; particle steps thrust 0.97, wind 0.79 (floors 0.90 / 0.70) |
| lateness, windows / B2 / B4 (new) | at most 1 loop, every update drawn |
| edge sweep 301-360 | 0 not clean |
| eqstick, forced effects A / B / C, uiflow on four models | PASS / 0 wrong / 28 ok, 0 FAIL each |
| the banks' tools and unit timing | 0 wrong |
| sound: forty effects' write sequences | identical |
| save and restore proofs at 3,000 / 20,000 / 60,000 / 100,000 | PROOF PASS at all four |

The timing-neutral gate now leaves out twelve zero-page bytes, each with a static argument and a run-time proof (`docs/audits/dead-scratch.md`): the user's ruling. At
every loop of every run all twelve are tainted, and a read before the next write fails the gate. The checker was itself checked: two seeded reads, caught in 142 of 142 runs.

## Faults found and fixed in this round

- **P53 dropped a store that is read** (`this_object_timer_old`, by the teleport shrink, through an index). The 112 positions could not see it; the whole recording's taint
  run did. Put right by P57, and `gate/taint/indexed.py` now lists the indexed reads a search by name misses.
- **`MX_ST` was never initialised** (E35): the hot bank was entered at the start of most loops for nothing, or, the other way round, the man's hot images would never be
  swapped to the palette he wears. In fin5, fin7 and the image in `dist/` until now.
- **"Updates two loops late" was the measuring tool, not the engine.** `bench/o4an.py` took the loop's boundary at one place for the baseline and another for port4. By one yardstick
  the baseline and every kept port4 build, fin5 and fin7 included, have no update more than one loop late. (Measured from the loop's start for all, the baseline has 25 and port4 6 to 10.)
  `gate/late.sh` now checks it on the windows, B2 and B4.

## Not done, and not verified

- **The sound tick in stepping fields** (worst-ten 6): the largest item left, a ceiling of about 3% on the worst loops. A design is in `docs/audits/tick-in-stepping-fields.md`; not built:
  it changes raster-timed code with 0 to 4 cycles to spare and takes units from the particles.
- The climb re-picked the game bank and the hot images' room. The hot images' ranking itself is still E22's measurement; it was not re-measured on this code, and the
  tile and spr banks were not searched: they hold no game code, and all the crossings together are 0.5% of a heavy loop.
- The windows are the scenes the work was aimed at. The climb was checked on held-out windows; the logic patches were not held out, though B2, B4 and B1 are sets they were not picked on.
- No test on real hardware.
