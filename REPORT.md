# Report: the tidy build (port4) against the baseline (`port` @ `5968c52`)

Date: 2026-12-22 (fourth round). Disc image: `dist/exile-electron.ssd`, from the gated build (commit 40eebed).

## The short of it

- **Speed: past the 10% target on every benchmark set.** Windows -12.47% mean random, -13.54% worst windows, -17.19% own worst 1%,
  -15.88% own worst 0.1%. The whole recording in real time (B1), the one that missed before: -10.65% mean, -10.30% own worst 1%, -11.44% own worst 0.1%.
- **The heaviest loops gained most**, as asked: the ten worst loops go from 113 fields at the baseline to 93 (-17.8% in cycles).
- **Every gate passes on the exact final build**, whose image is byte for byte the one in `dist/`.
- **The fourth round gained little: about 0.1%.** It set out to finish what was asked, and mostly shows, with numbers, that nothing much is left in placement, in the hot images or in the
  sound tick: see "The fourth round".

## Measurement against the baseline (fields a loop)

| | baseline 5968c52 | fin7 (last report) | port4 now | change from the baseline |
|---|---|---|---|---|
| 108 windows, mean random | 3.426 | 3.068 | 2.999 | -12.47% |
| 108 windows, mean worst windows | 5.387 | 4.803 | 4.658 | -13.54% |
| windows, own worst 1% | 11.957 | 10.627 | 9.901 | -17.19% |
| windows, own worst 0.1% | 14.562 | 13.125 | 12.250 | -15.88% |
| windows, most fields in a loop | 16 | 14 | 14 |  |
| B2 (112 underground positions) mean / own 1% / 0.1% | 4.098 / 10.976 / 13.676 | 3.689 / 9.821 / 12.265 | 3.590 / 9.288 / 11.618 | -12.40% / -15.38% / -15.05% |
| B4 (30 endgame positions) mean / own 1% / 0.1% | 6.248 / 13.568 / 16.000 | 5.442 / 12.000 / 14.750 | 5.249 / 11.273 / 13.500 | -15.99% / -16.92% / -15.62% |
| B1 (whole recording, real time) mean / own 1% / 0.1% | 2.789 / 6.515 / 8.287 | 2.544 / 6.198 / 7.678 | 2.492 / 5.844 / 7.339 | -10.65% / -10.30% / -11.44% |
| timing-neutral free cycles, whole recording | 3,199,657,853 | 2,905,273,249 | 2,861,934,835 | -10.55% |
| positions never shown | 0 | 0 | 0 |  |
| most loops late, all updates / the man's | 1 / 1 | 1 / 1 | 1 / 1 |  |
| ops half drawn (the baseline's figure is the coordinator's bar) | 1.38% | 1.06% | 0.82% (the man's 0.11%) |  |

**B1, like for like.** B1 is played by a measuring build that works the view out every loop, where the product does in a third of them. Profiled over the whole recording: that work costs
1,062 cycles a loop in the baseline's measuring build and 1,126 in this one (at fin9), against 376 and 398 in the two products (random windows). So the measuring build carries 686 extra
cycles in the baseline and 728 here: **none of the gain comes from it; it hides a little.** With the extra taken out of both (at 12,160 cycles of the game's time a field) B1's mean reads
2.789 -> 2.492 becomes 2.733 -> 2.432: **-11.0%**, against -10.65% as measured. The last report guessed the opposite; the guess was wrong. What is true is that about 0.6 points of the step from fin7's -8.81% were E32 giving back a handicap
of about 200 cycles a loop that E6 and E9 had put on this side's measuring build alone.

## The ten worst loops, before and after

Fields each loop takes (its cycles / 40,000 in brackets). Field counts are whole and flip on small timing changes: the last column, the foreground logic timing-neutral, is exact.

| loop | scene | baseline | E28 (start of this round) | now | logic, cycles: baseline -> now |
|---|---|---|---|---|---|
| 01 | quake-vscroll | 14 (13.85) | 11 (11.16) | 11 (10.97) | 86,617 -> 81,773 (-5.6%) |
| 02 | hscroll-crowd | 13 (13.09) | 11 (11.02) | 11 (10.92) | 99,430 -> 89,587 (-9.9%) |
| 03 | still-crowd | 12 (12.02) | 11 (10.91) | 10 (9.81) | 110,249 -> 94,788 (-14.0%) |
| 04 | vscroll-draw | 10 (9.85) | 8 (8.06) | 8 (8.06) | 62,223 -> 57,901 (-6.9%) |
| 05 | quake-hscroll | 10 (10.07) | 9 (9.13) | 9 (9.15) | 78,214 -> 73,137 (-6.5%) |
| 06 | quake-diag | 10 (10.11) | 9 (9.14) | 9 (9.03) | 80,917 -> 75,838 (-6.3%) |
| 07 | vscroll-ai | 11 (10.97) | 9 (9.07) | 9 (8.91) | 87,544 -> 77,826 (-11.1%) |
| 08 | logic-wall-ai | 12 (12.00) | 10 (10.25) | 9 (9.01) | 103,338 -> 80,509 (-22.1%) |
| 09 | sheet-draw | 10 (10.03) | 9 (8.96) | 8 (8.17) | 74,705 -> 68,747 (-8.0%) |
| 10 | quake-flood | 11 (11.02) | 10 (9.80) | 9 (8.92) | 83,420 -> 76,736 (-8.0%) |
| **sum** | | **113** (113.0) | 97 (97.5) | **93** (93.0) | 866,657 -> 776,842 (-10.4%) |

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
| P57 | P53's fault put right | 3.001 / 4.661 / 9.932 |
| **round four:** P58 + E40 | the glue's paged halves in the game bank | the table above |

## Dropped, with the numbers

| what | why |
|---|---|
| random wind's early exit (finding 25, approved as dead scratch) | not dead: it would leave `angle` stale, and a bullet's trail and some particle kinds read it. No proof, so no patch; 2,775 cycles forgone in W01 |
| the sheet's cost model (gt-ws 06) | own worst 1% +0.31%, 0.1% +0.50% |
| the window's catch-up at 12 lines, not 8 (gt-wk 04) | the ten loops 93 -> 95 fields, own worst 0.1% +1.01%, and more scroll lag (mean -0.12%) |
| gt-h2's step 04 (five handler groups back in the bank) | superseded by the climb: the bytes earn more elsewhere |

## The fourth round

| asked | outcome |
|---|---|
| **1. The climb over all four banks** | Finished, by arithmetic and one build. Ceilings: all the game's cold code costs 195 cycles a loop of some 57,000 in the worst windows, and only 13.5 of that is code that could run from another bank at all; every thunk instruction in the machine is 420, and removing a plot's crossing needs 1,450 to 1,500 bytes that cost 290 to 306. **One thing paid: E40**, the glue that pages the game's bank and then ran on in main memory: -0.07% / -0.08%, own worst 1% -0.31% |
| **2. Hot images re-ranked, held out** | **No change.** 205,965 draws logged on the final code. A free re-rank gains 37 cycles a field in sample (0.3%) and **loses 54 held out**; swaps that every training fold agrees on gain 14 and lose 34. The set in use had seen all these scenes, which favours it; but the in-sample figure is the most there is |
| **3. The sound tick in stepping fields** | **Dropped, not built.** The earlier estimate (2% to 3%) was wrong. Counted: only 0.60 of the 1.44 tail ticks a loop are before a stepping slot. The full form is worth at most 0.40% on the worst windows and must write inside the interrupts-off span at display end, so a margin shrinks; the form that touches no margin is worth at most 0.16%. The raster-timed code is unchanged, so its margins are too |
| **4. B1's fairness** | Measured: above |
| **5. Finding 25 with a guard** | **Dropped.** 0.13 rejected winds a loop at about 90 cycles: 12 cycles, 0.03%, at the very most; a guard for the one type that matters nets about 6 for 30 to 50 bytes worth 5 to 9 |

## The byte trade and the climb (`docs/byte-budget.md`)

Game bank against main memory is a knapsack (game code sees both, so calls cost nothing extra), solved exactly on per-window profiles; the model gives the
bank's measured cycles within 0.8%. The first round gained 39 cycles a loop, a re-solve afterwards 2 (-1.3 on the held-out windows). A byte is worth 0.1 to 0.2 cycles in the game bank,
and nothing in the tile and spr banks, which have room and nothing to put in it. **45 handler entries (1,834 bytes)** are in main memory, listed with calls a loop and cost a call; the dearest adds 105 cycles a call.

## Banks: bytes free (`python3 tools/mapreport.py`, which now reckons its own totals)

| bank | free | where |
|---|---|---|
| game | 29 | 29 at &BFBE (before the thunks) |
| tile | 88 | 24 at &8BDF (before pf_target), 64 at &BA40 (before the stub's half page) |
| spr | 282 | 43 at &8BD5 (before the colour tables), 4 at &97FC (before the particles), 163 at &AF5D (before the UI), 8 at &B1F8 (before the way out's copier), 40 at &B3D8 (before the saved position), 10 at &B9F6 (before the default position), 6 at &BF1A (before TH_MAP), 8 at &BFD3 (before the thunks) |
| hot | 0 | none (2 bytes before the timed code, 2 in the thunks page) |
| main memory | 67 | 35 at &04B9 (before snd_w1), 19 at &0505 (before the cold area), 13 at &27F3 (before the hot bank's start-up code) |

The game bank must keep 24 free: the gates' SUBSQ=1 build uses them.

## Gates on the final build (`tree-fin10`)

| gate | result |
|---|---|
| state against the reference and the oracle, all 115,570 loops, timing-neutral | IDENTICAL at every loop, but for the twelve dead-scratch bytes |
| dead scratch, all 115,570 loops / the 142 positions | 0 faults / 0 faults |
| 112 positions, timing-neutral | 0 not identical |
| `gate/whole.sh` (oracle binaries and trace, keyboard, state in real time, pictures, particle fidelity) | GATE PASS over the whole recording; 4,012 pictures, 0 wrong; particle steps thrust 0.97, wind 0.78 (floors 0.90 / 0.70) |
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

- Nothing worthwhile that was asked for is left undone that I know of. The logic is flat (no routine over 3.7% of the ten worst loops), placement is at its optimum, and the banks are full.
- The windows are the scenes the work was aimed at. The climb and the image re-rank were checked on held-out scenes; the logic patches were not, though B2, B4 and B1 were never picked on.
- B1's fair figure converts cycles to fields at one rate; it was not measured as a build of its own.
- No test on real hardware.
