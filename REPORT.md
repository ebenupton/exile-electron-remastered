# Report: the tidy build (port4) against the baseline (`port` @ `5968c52`)

Date: 2026-12-22. Build: HEAD of this repository (P27 + E19). Disc image: `dist/exile-electron.ssd`
(= `build/min/e/exile-min.ssd`).

## The short of it

- **Structure: done.** Four banks by role, main memory for cold code and data, the game as the original source plus a
  numbered patch series, emitted once per area. Parity with the baseline was proved before any performance work
  (images byte-identical).
- **Speed: 8% faster, not the 10% aimed at.** Windows: -8.08% mean random, -7.96% worst windows, -8.21% own worst 1%,
  -7.73% own worst 0.1%. Whole recording in real time (B1): -7.01% mean.
- **Every gate passes** on the final build. Two faults were introduced on the way, caught by the gates and fixed
  (below): neither is in the final build.

## Banks

| bank | role | used / free |
|---|---|---|
| game | hot code and data of the original game (and the hot glue it calls every loop) | 16,331 of 16,352; 21 free (the gate's VWM=1 build uses 12 more) |
| tile | the scrolling tiled background: elkgame's engine, the playfield, its map and tiles | 839 + 21 free |
| spr | slow-path sheet ops and support: map lookup, sheet, particles, plot logic, vw_make's long way, the sound tick's items, UI | 264 free to &AFFF, small runs in the UI area |
| hot | the hot blitter and its data: hot images (95), records, executor, line loops, timed units' dispatch | 38 + 51 free |
| main memory (1 MHz) | cold code and data of the whole system; the sound driver's tables; shared bytes | cold area 375 free |

Not as pure as the roles say (see `docs/memory-map.md`): the map lookup lives in spr (it does not fit beside the
engine in tile); record building and the units' dispatch are in hot; the directories keep the previous build's names
(`min/`, `pf/`, `sp/`).

## The patch series

`game/orig.6502` + `game/patches/` (91 patches, `series.json`) = `game/exile.6502`; `python3 tools/series.py check`
proves it; `docs/patches.md` lists them. 64 are carried from the previous build (classified by idea; their
intermediate states are not individually buildable). 27 were made here, each measured against the commit before and
state-identical on the 112 positions:

| patches | what | windows mean random |
|---|---|---|
| P01-P02 | the map's bytes read from the spr bank; the loop's start pages the hot bank itself | structure (+0.1%, +0.2%) |
| P03-P09 | collision width loop, wall counts, load order, wall memo, wall probe, plot fallen into, side collisions | -1.2% together |
| P10 | play_sound tells the driver a channel was written (with E8) | -0.25% |
| P11 | the support search's x test unrolled over the sixteen slots | -1.08% |
| P12-P18 | round two: skip flags, memo hits, test orders, rotator, support body by slot, loop start only when needed | -0.5% together |
| P19 | five fields written back only when something wrote them | -0.60% |
| P20 | the sound driver's tables to main memory (for E16) | with E16 |
| P21-P27 | round three: x half of the move and x acceleration skipped at rest, gw_slow's X, biggest velocity, no object hit, support scan skips empty slots, tables off page edges | -1.07% together |

Engine changes E1-E19 are in `docs/engine-patches.md`, each with its measurement. The larger ones: E2 the plot logic
out of the hot bank into spr (structure); E3 tail-less fields skip the hot bank (-0.82%); E4 span variables at 2 MHz
(-0.56%); E5/E10 the plot logic's fast accept (-1.0%); E7/E8 the sound tick's channel step in line and skipped at
rest (-0.7%); E12-E14 queue and budget tuning; E16 the sound tick moved into the long slot's idle units (-1.64%);
E19 the loop waits for a particle pass that is far behind (+0.3%, bought back particle fidelity).

## Measurement against the baseline (fields a loop; lower is better)

| | baseline 5968c52 | port4 | change |
|---|---|---|---|
| 108 windows, mean random | 3.426 | 3.149 | -8.08% |
| 108 windows, mean worst windows | 5.387 | 4.958 | -7.96% |
| windows, own worst 1% | 11.957 | 10.975 | -8.21% |
| windows, own worst 0.1% | 14.562 | 13.438 | -7.73% |
| windows, most fields in a loop | 16 | 15 | |
| B2 (112 underground positions) mean / own 1% / 0.1% | 4.098 / 10.976 / 13.676 | 3.788 / 10.188 / 12.706 | -7.55% / -7.18% / -7.10% |
| B4 (30 endgame positions) mean / own 1% / 0.1% | 6.248 / 13.568 / 16.000 | 5.728 / 12.750 / 15.500 | -8.32% / -6.03% / -3.12% |
| B1 (whole recording, real time) mean / own 1% / 0.1% | 2.789 / 6.515 / 8.287 | 2.594 / 6.330 / 7.852 | -7.01% / -2.84% / -5.25% |
| B1 most fields in a loop | 11 | 11 | |
| TN free cycles, whole recording | 3,199,657,853 | 2,954,587,967 | -7.66% |
| positions never shown | 0 | 0 | |
| ops half drawn (limit 1.38%) | 1.38% | 1.26% (the man's 0.21%) | |
| publish waits a loop | 0.040 | 0.021 | |

The baseline's figures were reproduced from this tree before any change (identical images).

## Gates on the final build

| gate | result |
|---|---|
| state against the oracle, whole 115,570-loop recording, timing-neutral (`gate/all.sh`: tn) | IDENTICAL at every loop (reference and oracle variant) |
| 112 positions, timing-neutral (posab) | 0 not identical |
| `gate/whole.sh` (oracle binaries and trace, keyboard test, VWM=1 build against the reference, pictures, particle fidelity) | GATE PASS, 115,570 loops; pictures 0 wrong; pfid PASS (wind 0.89, thrust 0.98 steps a loop) |
| the banks' tools (pftb pictures, raster timing and lock, margins) | clean; lock 0 not on line 0 |
| edge sweep 301-360 | 60 seeds, 0 not clean |
| eqstick rt / tn | PASS |
| forced effects A / B / C | 0 wrong |
| uiflow on four machine models | 28 ok, 0 FAIL each |
| save and restore proofs at 3,000 / 20,000 / 60,000 / 100,000 | PROOF PASS |
| sound: forty effects' write sequences against the P19 build | register and value sequences identical |
| unit timing (tcheck, patcheck, tkpage, pcal, tkcal, jcal, pslot_t, pstep_t, pmake_t, lwtest) | 0 wrong |

`tn` also prints a `game_time` comparison against an old reference: it differs (as it did at the baseline from loop
93; from loop 0 since E16, which steps the clock where the tick is handed over). It is reported, not a gate; the
save proofs compare game_time and pass.

## What went wrong on the way (and is fixed)

1. **E16 + E17 failed particle fidelity** (found by `gate/whole.sh` on E17; I had measured and reported -7.7% on a
   build that did not pass): the sound tick's items took units the particles' pass needed.
2. **P21-P27 failed it again**, and showed the real cause: the game itself was now fast enough, in scrolling scenes,
   to start a new loop before the particles' pass of the last was done. E19 makes the new loop wait when ten or more
   particles are still to step. Cost about 0.3% on the mean. The check is noisy (about +-0.03) and its margin is thin
   (0.89 against 0.85): **any further speed-up must rerun `gate/pfid.sh`.**
3. **E19's first form held interrupts off while paging the spr bank**: pstep_t and pmake_t went wrong (4 of 2,000,
   16 of 1,800). It pages the foreground's way now. Rule recorded in `docs/engine-patches.md`.
4. **A merge clash**: E15's `MX_ST` and E16's `SQ_N` at &2F03 (33 of 112 positions differed); `MX_ST` moved to &2F05.

## Step 4: hot code and sprites re-picked

- Hot sprites: the ranking from the enhanced playthrough (fields-weighted, out-of-sample check) was kept; the hot
  set is 95 images in 8,620 bytes; the budget was retuned after the plot logic left the hot bank.
- Hot code: the area tags were checked against the profile of the 108 windows: cold code costs about 1,100 cycles a
  loop of 39,000, most of it the sound driver and redraw glue that must be in main memory. Moves the other way are
  blocked by block chaining (a branch or fall-through may not cross areas) and by the game bank's 21 free bytes.
  All object handlers stay hot.

## Tried and not kept

Settled-silence tick (-0.07%); waited-op-first ring rotation (+0.02%); `XB_SAFE` 165 (worse); warm cold routines to
the bank (blocked); sheet jobs (`experiments/sheet-jobs/`: -0.09%, uses nearly all spare hot and spr bytes); a
silent tick handed over with one free column (+0.03%); the tick round two's `sq_del` in the game bank (-0.16% for 39
game-bank bytes: the bytes went to P21-P27); partial hand-over by sounding channel (counted: about 0.1% to win).

## Open, for a next round

- The remaining 2%: the wait of E19 costs 0.3% and the particles' capacity in scrolling fields (five or six units a
  field) is what forces it: a pass started from the foreground (saves a unit a loop) or two particles a unit would
  buy it back. Publish waits are 883 cycles a loop still.
- Game-bank bytes are nearly gone (21; 9 in the gate's build). More logic patches need bytes freed first.
- The wall-sums table (`build/stage/an-wst`: 73 / 134 cycles a loop) wants 822 bytes of main memory; 375 are free.

## Decisions taken here, for review

1. The plot logic went to **spr**, not game (it is support for the blitter and the game bank had no room).
2. The map lookup stays in **spr** although it is the tile bank's function (2,662 bytes; tile has 839 free).
3. Directories were not renamed to the banks' names; `docs/memory-map.md` maps files to banks.
4. The carried 64 patches are a classified series, not individually buildable states.
5. The oracle is the previous build's, frozen (its binaries and trace are what the gates compare with).
6. `HOTBYTES` 9100; `XB_BIG` 165; `snd_act` flag at &F9; the sound tables in main memory; `PQ_WT` 10.
7. E19 trades speed for particle fidelity at the bar's level, not the original's (0.89 against the BBC's 0.98).
