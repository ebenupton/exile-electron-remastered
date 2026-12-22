# Report: the tidy build (port4) against the baseline (`port` @ `5968c52`)

Date: 2026-12-22 (second round). Disc image: `dist/exile-electron.ssd` (= `build/min/e/exile-min.ssd`).

## The short of it

- **Speed: the 10% target is met on the benchmark windows**: -10.45% mean random, -10.85% worst windows, -11.12% own
  worst 1%, -9.87% own worst 0.1%. B2 -9.96%, B4 -12.89%. **Not on the whole recording's mean in real time (B1):
  -8.81%**, nor on the timing-neutral cycle count (-9.20%). The remaining gap there is about 1.2% (see "Open").
- **Structure**: four banks by role and main memory; the game is the original source plus 105 patches; the tree is
  laid out as the machine (`game/ tile/ spr/ hot/ main/`), every image byte-identical across the move.
- **Every gate passes** on the final tree. The particle fidelity bar was relaxed in the worst scene by the user's
  ruling (wind 0.70; thrust unchanged at 0.90); the build reads thrust 0.98, wind 0.84.

## Banks (free bytes as the memory-map audit counts them: every free row)

| bank | role | free |
|---|---|---|
| game | hot code and data of the original game, and the glue it runs every loop or field | 64 (the gate's VWM=1 build uses 12 more) |
| tile | the scrolling tiled background: elkgame's engine, the playfield and its tiles, the water's split | 887 (33 before the water was squeezed, E25) |
| spr | slow-path sheet ops and support: map lookup, sheet, particles, plot logic, the sound tick's items, UI | 486 (and 524 of pads inside structures) |
| hot | the hot blitter and its data: 121 hot images, records, executor, line loops, the units' dispatch | 2 + 56 |
| main memory (1 MHz) | cold code and data of the whole system; the sound tables; shared bytes | 688 in several runs |

Exceptions to the roles, each with its measured reason, are listed in `docs/memory-map.md`.

## The patch series

`game/orig.6502` + `game/patches/` (105 patches) = `game/exile.6502` (`python3 tools/series.py check`);
`docs/patches.md` lists them. 64 are carried from the previous build (`docs/carried-patches.md`: a verdict on each;
none is individually buildable: the carried set as a whole is the baseline). 41 were made here, each measured
against the commit before and state-identical on the 112 positions:

| patches | what | windows mean random |
|---|---|---|
| P01-P02 | the map's bytes read from the spr bank; the loop's start pages the hot bank itself | structure |
| P03-P11 | collision, wall and plot paths; the sound flag; the support search unrolled | -3.9% together |
| P12-P19 | logic round two; the write-back's five rare fields | -1.1% |
| P20 | the sound tables to main memory (for E16) | with E16 |
| P21-P27 | logic round three (motion at rest, support scan skips empty slots ...) | -1.07% |
| P28-P34 | the byte grind: 21 -> 844 game-bank bytes free, speed unchanged | 0 |
| P35 | the placement re-pick: eleven cold groups back in the bank | 0 (-0.05% worst) |
| P36-P41 | logic round four (wall lookup in line, loop-start test in the bank ...) | -0.9% |

Engine changes E1-E25 (`docs/engine-patches.md`, each with its measurement). Second round: E20 the fidelity bar
relaxed and E19's wait made a safety net (-0.54%); E21 the man's op waits one tail, the wait removed (-0.67%);
E22 the hot sprite set re-picked, 95 -> 121 images (-0.38% mean, -1.09% worst windows, -2.3% own worst 1%);
E23 the tick's hand-over in the game bank (-0.16%); E24 `vw_make`'s long way in the bank (-0.14%).

## Measurement against the baseline (fields a loop)

| | baseline 5968c52 | port4 | change |
|---|---|---|---|
| 108 windows, mean random | 3.426 | 3.068 | -10.45% |
| 108 windows, mean worst windows | 5.387 | 4.803 | -10.85% |
| windows, own worst 1% | 11.957 | 10.627 | -11.12% |
| windows, own worst 0.1% | 14.562 | 13.125 | -9.87% |
| windows, most fields in a loop | 16 | 14 | |
| B2 (112 underground positions) mean / own 1% / 0.1% | 4.098 / 10.976 / 13.676 | 3.689 / 9.821 / 12.265 | -9.96% / -10.53% / -10.32% |
| B4 (30 endgame positions) mean / own 1% / 0.1% | 6.248 / 13.568 / 16.000 | 5.442 / 12.000 / 14.750 | -12.89% / -11.56% / -7.81% |
| B1 (whole recording, real time) mean / own 1% / 0.1% | 2.789 / 6.515 / 8.287 | 2.544 / 6.198 / 7.678 | -8.81% / -4.86% / -7.35% |
| TN free cycles, whole recording | 3,199,657,853 | 2,905,273,249 | -9.20% |
| positions never shown | 0 | 0 | |
| ops half drawn (limit 1.38%) | 1.38% | 1.06% (the man's 0.14%) | |
| publish waits a loop | 0.040 | 0.009 | |

## Gates on the final tree (fin7: after the re-layout and the water's squeeze)

| gate | result |
|---|---|
| state against the oracle, whole 115,570-loop recording, timing-neutral | IDENTICAL at every loop (reference and oracle variant) |
| 112 positions, timing-neutral | 0 not identical |
| `gate/whole.sh` (oracle binaries and trace, keyboard, VWM=1 build, pictures, particle fidelity) | GATE PASS; pictures 0 wrong; pfid PASS (thrust 0.98, wind 0.84; bars 0.90 / 0.70) |
| the tile bank's tools (pictures, raster timing and lock) | clean |
| edge sweep 301-360 | 0 not clean |
| eqstick rt / tn, forced effects A / B / C, uiflow on four models | PASS / 0 wrong / 28 ok, 0 FAIL each |
| save and restore proofs at 3,000 / 20,000 / 60,000 / 100,000 | PROOF PASS |
| sound: forty effects' write sequences | identical |
| unit timing (pcal, tkcal, jcal, pslot_t, pstep_t, pmake_t, lwtest, tcheck, patcheck) | 0 wrong |
| the re-layout: every image and symbol table before and after | identical |

The `tn` step's `game_time` line differs from an old reference (it did at the baseline too); it is reported, not a
gate; the save proofs compare game_time and pass.

## The user's rulings of 2026-12-22 and what came of each (`docs/evals-1222.md`)

1. **Fidelity bar relaxed in the worst scenes**: the wind scene (light, scrolling loops with many particles) has a
   floor of 0.70 steps a loop; the thrust scene keeps 0.90. E19's wait is gone. Bought 0.8% in all.
2. **Twelve units in the long slot**: not built: a unit repeats every 532 cycles, the pads give 66; it would need the
   slot's dispatch rewritten with no margin, for fields that already have five units idle.
3. **Padding of other jobs**: 660 / 820 cycles a field are padding inside used units, but that is fixed time, which
   is not short (2,700 cycles a field of whole units are idle); not built.
4. **Cross-bank thunks**: all variable-time crossings are about 260 / 440 cycles a loop. The plot logic's common ways
   in the game bank were built: 55 cycles a loop for 355 bytes: not merged (`experiments/fast-accept-game-bank/`).
5. **Plot logic's place**: stays in spr, by those measurements.
6. **The audit's extra room** (section 6): candidates of 0.1-0.3% each, none built.

## The user's question: "water is big; can you squeeze it somehow to fit the map lookup in there"

The water was squeezed (E25): 620 tile-bank bytes freed at exactly the same cycle counts (two page tables turned into
balanced code, one table into a sum, pads removed), and 234 more found never used: the tile bank has 887 bytes free.
**The lookup still does not fit**: it needs 2,662 (961 code, 676 tables, 1,024 map); short by 1,745; with the water
deleted outright still 302 short. Nearest variant (code in tile, tables shared with the game's copy in main memory,
map bytes in spr): about 100 short and it needs new shared state between the game and the interrupt: not built. The
move would save 18 cycles a loop (0.014%). Budget table: `docs/audits/water-and-map-lookup.md`. Speed after the
squeeze: unchanged to the digit; the game's image byte-identical.

## The re-pick (`docs/repick.md`)

Sprites: measured on the whole playthrough in 99 pieces; cost per draw measured; benefit per byte weighted to the
heavy end; 47 images in, 21 out; data tightened.

**The sprite re-pick's figures are in-sample, and plainly so:** the installed set was picked with the benchmark
windows and every piece of the playthrough among its votes, and then measured on those windows (-0.38% mean, -1.09%
worst windows, -2.3% own worst 1%). The out-of-sample test (`docs/repick.md`, variant rp13): the same method given only
the 50 odd-thousand pieces and no windows, measured on what it never saw: on the 49 even-thousand pieces +0.02% mean
and -0.75% own worst 1% (-1.05% outside the windows); on the 108 windows -0.27% mean random, -0.57% worst windows,
-0.23% own worst 1%, -0.47% own worst 0.1%. So of the re-pick's share of the table above, expect roughly a quarter to
a half on play the pick has not seen: about 0.3% of the windows' means and well under 1% of the heavy end. Code: eleven groups back in the bank (four handler groups), `vw_make`'s long way;
the game's cold code costs 288 / 477 cycles a loop now (483 / 755 before). "Handlers hot unless proven dead" is not
met in full: 27 cold handler groups run somewhere (1,957 bytes for 45 / 67 cycles a loop); two groups are dead in
every profile.

## Faults made and fixed on the way

E16/E17 and then P21-P27 failed particle fidelity (found by `gate/whole.sh`; fixed by E19, then superseded by the
relaxed bar); E19's first form held interrupts off and upset the units (pstep_t, pmake_t; fixed; rule recorded); two
shared bytes clashed at &2F03 on a merge (33 positions differed; fixed); the byte grind's helper removed a table row
that stray object types read (seen in the cycle counts, not in state; restored before delivery).

## Tried and not kept

Sheet jobs (-0.09%); a silent tick handed over with one column (+0.03%); the tick's guard on the particles' pass
(redundant); partial hand-over by channel (0.1% to win); the fast accept and dry plot in the game bank (0.14% for
355 bytes); five queue-rule variants and eight publish-wait variants in the field study (no gain, or over the
half-drawn limit).

## Open

- **B1's mean (-8.81%)**: the whole recording has many light loops where the remaining costs are the frame and the
  game's fixed per-loop work; the windows were the target of the picks. Closing 1.2% there would take about 450
  cycles a loop of logic or glue on ordinary loops: the candidates are in `docs/evals-1222.md` section 6 (each
  0.1-0.3%, each wanting bytes freed first) and a fifth logic round.
- Game-bank bytes are spent again (64 free); the hot bank is full (2 free: `HOTCAP` in `hot/mksp.py` is the knob).
- Wind-scene particle steps move between 0.77 and 0.86 with layout; the floor is 0.70.
- Chatter's handler and one other handler group are cold (never run in any profile).

## Decisions taken here, for review

Plot logic in spr; map lookup in spr (it does not fit in tile even after the water's squeeze); the oracle frozen from
the previous build; output directories under `build/` keep their old names; `main/` holds the link step and
`layout.6502`; `min/stim/` (the previous build's stimulus workshop, 390 files) was removed from this tree with the
other leftovers (it is in `../port` and in this repository's history).
