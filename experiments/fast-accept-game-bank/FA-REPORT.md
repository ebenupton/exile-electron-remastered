# FA: the plot logic's short ways in the game bank (gt-fa, 2026-12-22)

**It works and is state-identical, but it barely pays: 55 cycles a loop (0.14%) for 355 game-bank bytes, 0.15 cycles a byte.**
The real-time windows cannot see it: the build with both ways measures -0.09% / -0.14%, each way alone measures +0.07% / +0.05%
and +0.09% / +0.07%, so the windows' noise is about 0.1% and the only trustworthy figure is the timing-neutral one.

## The ways through the plot logic (profile `bench/prof-by`, executions a loop, random / worst windows)

| way | a loop | crossings before | after |
|---|---|---|---|
| plots that reach the thunk (`TH_SPDRAW` less `vw_make`'s 0.33 / 0.35) | 2.88 / 5.16 | | |
| skip flags &A0, far along one axis, not teleporting: the dry plot (`sp_eb` -> `eb_go`), no act | 0.53 / 0.98 | 1 (game -> spr -> game) | **0** |
| skip flags &A0, neither axis far: on to the plotter's loop | 0.43 / 1.10 | 1 or 2 | the same, entered at `ps_slow` |
| skip flags 0, fast accept taken (`ps_fast`), then `consider_whether_object_has_changed` and an act | 1.09 / 1.47 | 2 (game -> spr -> hot -> game) | **1** (game -> hot -> game) |
| skip flags 0, fast accept refused: the plotter's loop | 0.82 / 1.56 | 2 | the same, entered at `ps_slow` |
| other skip flags: the plotter's loop | 0.01 / 0.05 | 2 | the same |
| acts in the hot bank (`sp_act`): show / ensure | 2.02 + 0.33 / 3.66 + 0.52 | | |
| views worked out again (`e_view`) | 0.33 / 0.35 | | + 6 stores |

A crossing by `TH_SPDRAW` is about 49 cycles and `TH_ACT` about 19 (counted from the code). The fast accept in the game bank
saves about 38 cycles a plot, the dry plot about 64. That is about 75 / 115 cycles a loop by count; measured, 55.

## What was built

- `min/fa.6502` (new, game bank, glue): `p_fa`, the plot's front door. `plot_object`'s two `JSR TH_SPDRAW` (`p_po_no`,
  `p_po_first` in `game/exile.6502`) are `JSR p_fa`.
  - Views stale (`ev_g` <> `E_GEN`): `TH_SPDRAW` as before.
  - Skip flags 0: the fast accept's tests, the sizes and the way round (into `SH_FLIP` directly), then
    `consider_whether_object_has_changed`, copied instruction for instruction; the act by `TH_SPDRAW + 2` with A = the hot bank.
  - Skip flags &A0, not teleporting: `sp_eb`'s far tests and the other axis (`eb_c`), on the game's own `VW_XL..VW_Y`; no crossing.
  - Anything else with the views current: `TH_SPDRAW` with X = &82, which the spr bank's `spr_po` sends straight to `ps_slow`
    (where its own tests would have sent it), so a refused plot does not repeat the tests.
- `sp/pl.6502`: `spr_po` takes &82; `ev_m` copies the old view's first squares and the four limits to main memory
  (`FA_OX`, `FA_OY`, `FA_L`: &2F14-&2F19, `pf/ipc.6502`).
- `sp/sp.6502`: the hot bank's copy of `TH_SPDRAW` has `JSR SP_DRAW_E` at + 8 (those bytes were never run in that bank), so the
  game bank reaches an act through the existing thunk's `STA TH_CUR`, `STA &FE05` and return. `min/mkbanks.py` and `min/mkgame.py`
  check for exactly that difference, and the spr bank's copy is taken from the playfield bank's.
- `min/layout.6502`, `min/build.sh`: the new file included and named to `streams.py`.
- The game's size tables are used directly; the spr bank keeps its own copies and all its code (the slow way still needs them).

## Bytes

| bank | before | after | spent |
|---|---|---|---|
| game | 805 free | 450 free | 355 (fast accept and `consider` about 220, dry plot about 135) |
| spr | 264 free | 243 free | 21 |
| hot | 2 + 51 free | 2 + 51 free | 0 (three bytes changed) |
| main memory | 114 free (cold area) | 114 free | 0 of the cold area; six shared bytes at &2F14 |

## Measurements

| | reference `fa0` | `fa1` (both ways) | `fa2` (fast accept only, 222 bytes) | `fa3` (dry plot only, 168 bytes) |
|---|---|---|---|---|
| windows mean random | 3.095 | 3.092 (-0.09%) | 3.097 (+0.07%) | 3.097 (+0.09%) |
| windows mean worst | 4.848 | 4.842 (-0.14%) | 4.851 (+0.05%) | 4.852 (+0.07%) |
| own worst 1% / 0.1% | 10.665 / 13.062 | 10.683 / 13.188 | 10.733 / 13.188 | 10.720 / 13.000 |
| ops half drawn / never shown | 1.08% / 0 | 1.06% / 0 | 1.06% / 0 | 1.06% / 0 |
| **timing-neutral, 112 positions (34,382 loops), free cycles a loop** | **39,527.0** | **39,472.1 (-54.9, -0.14%)** | not run | not run |

The `wm` lines:
- `fa0`: `rand 3.095 | worst 4.848 | 1% 10.665 | 0.1% 13.062 | torn (1.08%), never 0`
- `fa1`: `vs fa0: rand (-0.09%) 3.092 | worst (-0.14%) 4.842 | 1% (+0.17%) 10.683 | 0.1% (+0.96%) 13.188 | torn (1.06%), never 0`
- `fa2`: `vs fa0: rand (+0.07%) 3.097 | worst (+0.05%) 4.851 | 1% (+0.64%) 10.733 | 0.1% (+0.96%) 13.188 | torn (1.06%), never 0`
- `fa3`: `vs fa0: rand (+0.09%) 3.097 | worst (+0.07%) 4.852 | 1% (+0.52%) 10.720 | 0.1% (-0.48%) 13.000 | torn (1.06%), never 0`

## Tests on `fa1` (the state the copy is left in)

- `gate/posab.sh fa1 fa0`: `112 positions, 34382 loops; 0 not identical`.
- `python3 sp/ebtest.py`: 20,000 plots, 20,000 dry, zero page as the real plotter leaves it (the tool's default count).
- `python3 sp/fatest.py`: 20,000 plots, 1,427 by the fast accept, 0 wrong (the tool's default count, not 40,000).
  Both test the spr bank's code, which still holds every way; the game bank's copies are covered by posab and the pictures.
- `gate/edge.sh fa 301 312 4`: 12 seeds, 0 not clean.
- `gate/whole.sh 3000`: `GATE PASS 3000 loops; 3.01 fields a loop; bank free 450 bytes`; pictures 0 wrong; `pfid: PASS` (thrust 0.97, wind 0.78).
- `tcheck` 0 wrong; `patcheck` 0 wrong (the spr bank's timed code &A267-&A978 did not move); `lwtest` 0 wrong;
  `pslot_t` 1,040 slots, 0 not of their length; `pstep_t` 2,000 steps, 0 wrong.
- Not run: `gate/all.sh`, the whole-recording gate, `python3 tools/series.py check` (the game-source change is two lines and
  needs a patch added to the series), the save proofs, uiflow.

## Does it pay

| | cycles a loop | game bytes | cycles a byte |
|---|---|---|---|
| built: both ways (timing-neutral) | 55 | 355 | 0.15 |
| by count: fast accept alone | about 40 / 55 | about 220 | 0.2 |
| by count: dry plot alone | about 34 / 63 | about 135 | 0.25-0.45 |

Plainly: no better than the 0.10-0.15 cycles a byte the project has had from other uses of game-bank bytes, and 0.14% in all.
If the bytes are contested, the dry plot is the better half by count (it removes a whole crossing), but neither half alone
showed in the windows.

Not built, for the record: the plotter's loop itself in the game bank (the 1.26 / 2.71 plots a loop that still cross twice).
Its views would have to be read from main memory at 1 MHz (about 24 cycles a plot of the 49 saved) unless `e_view` moved too,
which makes it the whole plot logic: about 650-700 bytes for perhaps a further 60-130 cycles.

## Files (in `build/stage/gt-fa`)

`FA.patch` (`diff -u` of each changed file against its `.orig0`, and `min/fa.6502` whole), `FA-REPORT.md`, `fa/` (`ref.txt`,
`t1-fa1.txt`, `split.txt`, `gates.txt`, the scripts).
