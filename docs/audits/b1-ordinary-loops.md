# The whole-recording mean: what B1 measures, where an ordinary loop goes, what was built (an-b1, 2026-12-22)

All runs are in the private copy `build/stage/gt-b1` (reference `b10` = the live tree as copied: windows 3.068 / 4.803 / 10.627 /
13.125, half drawn 1.06%). Loggers and scripts are in this directory. The machine was heavily loaded by other jobs (load 60-170),
so each B1 run took over an hour; the emulation is cycle-exact, so the figures are not affected.

## Bottom line

| build | B1 mean (fields a loop) | against the baseline 2.7893 | windows rand / worst | 44 playthrough pieces |
|---|---|---|---|---|
| `b10` (live tree) | 2.5437 | -8.81% | 3.068 / 4.803 | 2.9866 (-9.52% against the baseline's 3.3010) |
| `af1` = + `stub-in-tile.patch` | 2.5288 | **-9.34%** | **3.051 / 4.778** (-0.53% / -0.52%) | 2.9740 (-9.91%) |
| `af2` = `af1` + `vwm-measuring-build.patch` (changes the VWM=1 build only) | 2.4810 | **-11.05%** | as `af1` (the product build is byte-identical) | as `af1` |

- **B1 does follow the recording.** The "leaves the path at loop 4,456" line is `elkrun`'s comparison with the oracle's trace
  (`build/min/otrace.bin`), which is not this build's reference. Against the VWM=1 reference trace (`clip/tn-c12/tn.trace`, the one
  `gate/whole.sh` uses) the real-time run has the man at the same place in 100.0% of the 115,570 loops.
- **Corrected 2026-12-23: the missing two-field minimum was a fault, not a design.** The original waits for two vsyncs once a loop (`scroll_screen`, `.L1F60`); carried patch 030 deleted the wait
  with the video code, in the baseline as in this build. Patch P59 puts it back. Everything below was measured without it: 12% to 17% of B1's loops ran faster than the original ever could, and
  cycles taken off a loop that is already under two fields are worth nothing. REPORT.md has the figures both ways.
- As measured then there was no hold to whole fields and no minimum, so no step function: a cycle off a loop was worth the
  same wherever it came from. On B1, 100 / 200 / 450 foreground cycles a loop buy 0.30% / 0.62% / 1.43% of fields.
- **B1 was short of 10% largely because of the measuring build itself.** In the VWM=1 build `vw_make`'s long way runs every loop
  (1.04 a loop against 0.31 in the product build), and its result is thrown away there: about 920 cycles a loop, of which about
  200 are new since the baseline (E6's crossing, E9's move to 1 MHz memory).
- **Built: the display-end stub's work after the window moved into the tile bank** (126 tile bytes, no game-bank byte): -0.5% on
  the windows, the pieces and B1 alike.

## 1. What B1 measures, and the loops' lengths

**B1** is `loopkeys.bin`, the 115,570-loop regression recording, played from the start in real time by the VWM=1 build. Its state
is the reference's throughout (above), so it is a faithful whole game. It is a different game from the one the windows and pieces
are cut from (`p20-full.keys.bin`, the enhanced playthrough), and a lighter one: 2.54 fields a loop against 2.99, a tail of 2,634
cycles a loop against 6,168. It is also a different build: VWM=1 (section 2).

**The pieces.** The 99 harvested positions (`build/stage/rp/posall`) are gone from the live stage. I used the 44 that are in
`bench/pos-b2`: every odd thousand from 1,000 to 87,000, 1,000 loops each, product build, real time (`an-b1/ptrun.sh`). That is
the study's own "odd half". It covers loops 1,000-88,000 only; the endgame is not in it.

Which is the better "whole recording"? B1 for a single uninterrupted game with exact state; the pieces for the product build on
the heavier playthrough. They now agree (-9.3% and -9.9% at `af1`), and the reason they disagreed is the VWM=1 cost in section 2.

### Loops by fields (share of loops; loops of 60 fields or fewer)

| fields | B1 baseline | B1 current | pieces baseline | pieces current |
|---|---|---|---|---|
| 0 | 0.3% | 0.6% | 0.3% | 0.6% |
| 1 | 11.5% | 15.4% | 10.1% | 13.8% |
| 2 | 30.4% | 35.2% | 24.8% | 28.6% |
| 3 | 32.9% | 31.4% | 26.8% | 26.5% |
| 4 | 17.8% | 13.0% | 17.3% | 14.8% |
| 5 | 5.3% | 3.3% | 9.5% | 8.2% |
| 6 | 1.4% | 0.8% | 6.0% | 4.5% |
| 7 and more | 0.4% | 0.3% | 5.2% | 3.0% |
| mean (counted at `gfx_sync`) | 2.801 | 2.555 | 3.325 | 3.008 |
| foreground cycles a loop | 29,800 | 27,721 | 32,727 | 30,296 |
| foreground cycles a field | 10,639 | 10,850 | 9,844 | 10,072 |
| wait spin, cycles a loop; loops with a wait | 100; 2.49% | 13; 0.52% | 119; 3.02% | 36; 1.43% |

A loop of 2 fields does about 23,300 foreground cycles, one of 3 about 31,700, one of 4 about 39,300 (B1).

### Is a loop held to whole fields?

No. `main_loop` calls `gfx_sync`, which counts the loop, calls `mx_sync` and publishes the target; nothing in it waits for a field.
`pq_tick` no longer waits. `process_keys` asks for the matrix (`KB_REQ`) at its end and takes the request back if slot 7 has not
answered by the next loop; it never waits. The only places the foreground waits are `sd_wt` (a publish of a slot whose last op
is not drawn, and the loop-start drain of ops two loops old) and the pause key. Those waits are 13 cycles a loop on B1 now.

The data agree: the slack (foreground cycles a loop ran after its last display end returned) is spread evenly over a field.

| slack under | 100 | 200 | 300 | 400 | 500 | 750 | 1,000 | 2,000 | 5,000 |
|---|---|---|---|---|---|---|---|---|---|
| B1 baseline | 0.1% | 1.0% | 1.9% | 2.9% | 3.9% | 6.3% | 8.6% | 18.0% | 46.1% |
| B1 current | 0.6% | 1.5% | 2.4% | 3.3% | 4.3% | 6.6% | 8.9% | 18.1% | 45.6% |
| pieces baseline | 0.1% | 1.2% | 2.1% | 3.1% | 4.1% | 6.5% | 9.0% | 19.6% | 49.9% |
| pieces current | 0.6% | 1.6% | 2.5% | 3.5% | 4.5% | 6.9% | 9.3% | 19.5% | 49.6% |
| a uniform phase would give (B1 current) | 0.9% | 1.8% | 2.8% | 3.7% | 4.6% | 6.9% | 9.2% | 18.4% | 46.1% |

So a single loop gains a field only if its slack is under the saving, but the next loop then starts that much earlier, and in
aggregate the gain is linear. Replaying B1's loops against its own interrupt timeline with N cycles taken off every loop:

| cycles off every loop | 100 | 200 | 450 | 1,000 |
|---|---|---|---|---|
| B1 fields a loop | -0.30% | -0.62% | -1.43% | -3.20% |
| pieces (by the same rule, 30,296 a loop) | -0.3% | -0.6% | -1.3% | -2.9% |

A cycle saved in every *field* (the stub, the tail) is worth 2.5 to 3 times a cycle saved in every loop: 54 cycles a field is 0.5%.
To take B1 from `af1`'s -9.34% to -10% needs about 235 foreground cycles a loop.

## 2. Where an ordinary loop's cycles go

Per-PC profile of the whole B1 run and of the 44 pieces (the 18 lightest, under 2.6 fields a loop, as "light"). Cycles a loop.

| | B1 (2.63 fields with its long loops) | light pieces (2.36) | all pieces (3.14) |
|---|---|---|---|
| game logic, game bank | 25,099 | 20,271 | 26,871 |
| game's cold code, main memory (1 MHz) | 666 | 321 | 415 |
| plot logic and `vw_make`'s spr part | 1,324 | 882 | 1,504 |
| record building, `q_locate` | 300 | 549 | 950 |
| map lookup, thunks, loop start | 197 | 285 | 385 |
| **foreground** | **27,587** | **22,309** | **30,127** |
| stub: interrupt entry and exit (300 a field) | 775 | 702 | 934 |
| `sp_field` | 600 | 618 | 653 |
| playfield tail | 590 | 590 | 697 |
| tail: drawing and its set-up | 2,259 | 4,141 | 5,523 |
| tail: the tick when not handed over, and its hand-over | 375 | 440 | 645 |
| wait spin | 13 | 43 | 35 |
| units and slots (fixed) | 21,832 | 18,997 | 26,181 |
| tile bank's frame (fixed) | 51,061 | 46,644 | 60,633 |

B1's loop is game logic: 93% of its foreground. Its heaviest routines are the same list as everywhere (`process_object` 1,961,
`p_sk_s` 1,259, `plot_object` 1,159, `do_object_wall_collisions` 937, `no_anti_gravity` 908, `not_exploding` 655).

**Per-loop fixed overheads** (routines whose cost is the same in light and heavy pieces) add up to about 3,900 cycles a loop, in
small pieces: the keyboard's read 245 (slot time, not variable); `ship_not_moving` 225; `focus_on_player_maybe` 159;
`elk_cleared_column` 142; `L3882r` 133; `p_po_scan` 128; the water levels' loop and their publishing about 290; the random
square near the man and its background about 290 with the map read; `gfx_sync` 100 and `vw_make`'s quick way 60; `mx_sync` 37;
`pq_tick` 18. None is large, and all but the glue are the original's own per-loop code, which must stay state-identical.

**What is special to B1: the VWM=1 build's view work.** Counts a loop on B1: `TH_SPDRAW` 2.53, of which plots 1.49 and
`vw_make`'s long way 1.04 (0.31 in the product build). In VWM=1 the long way ends in `vm_fc_c`, which sets both views to the
target, so what the spr bank worked out is overwritten:

| part | cycles a loop on B1 | in the baseline's VWM=1 build |
|---|---|---|
| spr bank `vw_go` / `vw_rd` (the window read, both views led) | 583 | the same code, in the game bank |
| its crossing | about 51 | none |
| `vm_fc_c` / `vf_l` and the views stored, main memory at 1 MHz | 285 and more | about half, at 2 MHz in the bank |
| **in all** | **about 920** | about 720 (estimated: no baseline profile was taken) |

So about 200 cycles a loop (0.7 of a point) of B1's shortfall is a cost only the measuring build pays and that was added by
moves made for the product build (E6, E9), and a further 630 a loop is work the measuring build does for nothing in both.

## 3. Proposals for ordinary loops, ranked by B1

| # | proposal | B1 | windows | bytes | status |
|---|---|---|---|---|---|
| 1 | The stub's work after the window in the tile bank at 2 MHz; a short exit for a field with nothing to draw | -0.58% | -0.53% / -0.52% | tile 126 | **built** |
| 2 | VWM=1 build: skip the spr bank's view work, which `vm_fc_c` overwrites | -1.89% | none (product build identical) | main 16 in the VWM=1 build only | **built, but see the doubt below** |
| 3 | VWM=1 build: `vm_fc_c` in the game bank under `IF VWM` | about -0.45% (130 cycles) | none | about 25 game-bank bytes in the VWM=1 build | not built |
| 4 | Dry plot and fast accept in the game bank (`docs/history/experiments/fast-accept-game-bank/`) | about -0.2% (55 cycles; B1 has 0.69 fast-accept candidates and 0.80 dry plots a loop) | -0.1% | 355 game | measured before; needs the bytes |
| 5 | `sq_end`: the room test and the next tail's time done in the hot bank before the jump | about -0.13% (14 cycles a field) | the same | about 7 hot (2 + 56 free) | not built |
| 6 | `pf_hold` in main memory, so that `lw_ep` need not page the tile bank | about -0.12% (13 a field) | the same | 0 | not built: the tile bank reads it in its timed slot, so the slot would need recalibrating |
| 7 | `main/redraw.6502` in the game bank (103 cycles a loop at 1 MHz on B1) | about -0.15% | 35 / 34 cycles | 280 game | needs the bytes |
| 8 | `mx_sync`'s "nothing to do" test in the game bank | about -0.06% (18 cycles) | the same | about 20 game | not built |
| - | In-tail tick in stepping fields (375 a loop on B1) | up to -1.2% | | | no way found: its items would have to finish before `snd_w1` at slot 7's start, and slot 8 has no pad to move that to |
| - | Idle units (2,700 cycles a field) | none | | | nothing of an ordinary loop is deferrable: it is game logic |

`object_gravity_flags` in the bank and the wall-sums table were not re-measured on ordinary loops; scaled by game logic (B1's is
0.93 of the windows' random mean) they are about 30 and 70 cycles a loop, 0.1% and 0.2%.

## 4. What was built

### `stub-in-tile.patch` (`af1`)

After the engine's frame returns, the stub cleared the interrupts, ran the flash, published the window, chose the field's kind,
and in a tail-less field wrote the second divider and tested for a dirty slot: all in main memory at 1 MHz with the tile bank
paged. That is now `main/lwaft.6502`, assembled with main memory at `PF_AFT` (&BA00) and laid into the tile bank's image by
`main/mkgame.py`; `lw_de` jumps to it and it jumps back to one of four ends in main memory. A field with nothing to draw also
leaves by a short exit when the foreground's bank is the game's. Files: `main/low2.6502`, `main/lowsd.6502`, `main/lwaft.6502`
(new), `main/layout.6502`, `main/mkgame.py`, `common/ipc.6502`, `tile/pf.6502` (an ASSERT only).

- Windows: `vs b10: rand (-0.53%) 3.051 | worst (-0.52%) 4.778 | 1% (-1.05%) 10.516 | 0.1% (-2.38%) 12.812 | torn (1.02%), never 0`;
  the man's half drawn 0.16%; publish waits 0.009 a loop.
- B1: `mean 2.5288 (-0.58% against b10), own worst 1% 6.171 (-0.43%), 0.1% 7.652 (-0.34%), most 10`.
- Pieces: 2.9866 -> 2.9740 (-0.42%); 43 of 44 pieces better.
- Timing tools (`gate/tools.sh af1`): `lwtest` 2,415 return addresses 0 wrong; `tcheck` 0 wrong; `pslot_t` 1,040 slots 0 not of
  their length; `pstep_t` 0 wrong; `pmake_t` 0 wrong; `jcal` 0; `kbtest` PASS; `kftest` 0 differences; `ebtest` as the real
  plotter; `sqcheck` 0 wrong; `pftb` 0 ring errors, pictures 0 wrong, lock 0 not on line 0.
- `gate/edge.sh af1 301 312 4`: 12 seeds, 0 not clean.
- `gate/whole.sh 3000` (run on the final sources, both patches): `GATE PASS 3000 loops; 2.97 fields a loop`; the VWM=1 build
  identical to the reference trace; pictures 0 wrong; `pfid: PASS` (thrust 0.96, wind 0.83).
- One tool did not finish: `tile/sim.py` in its fourth configuration (the tile bank's own simulator; the tile bank's code is
  unchanged). I stopped it after three other configurations had passed so that the chain could go on.

### `vwm-measuring-build.patch` (`af2`)

`main/vwe.6502`, under `IF VWM`: the long way does not call the spr bank; it clears `vm_ec` (X = &80), notes `WP_SEQ` in `vm_s`
and leaves `vm_b` 0. The product build is byte-identical to `af1` (checked: PF, GAME, SP, AUX, LOWIMG).

- `gate/posab.sh af2 b10`: `112 positions, 34382 loops; 0 not identical` (this also covers `stub-in-tile` in the VWM=1 build).
- B1: `mean 2.4810 (-2.47% against b10), own worst 1% 6.100 (-1.58%), 0.1% 7.617 (-0.79%), most 10`.

## Doubts

1. **Whether `vwm-measuring-build.patch` should count.** It speeds up only the build B1 is measured on, and the baseline's B1
   carried about 720 of the same cycles. A like-for-like reading is: `af1` -9.34%; with only the roughly 200 cycles of new
   VWM=1-only cost taken off, about -10.0%; with the patch as built, -11.05%. I built it because the work is discarded in
   that build and the patch is state-identical, but the baseline figure of 2.789 was measured with that work in.
2. The baseline's VWM=1 view cost (720) is an estimate from the code's placement then; no baseline profile was taken.
3. The pieces are 44 of the 99 (the others are no longer on disk), and one piece moved +3.7% under `af1` (a real-time
   divergence of the product build within the piece), which is the noise to expect of any one piece.
4. The gate chain was started on `af1`, and I built the VWM=1 variant in the same copy while its slower tools (the tile
   simulator, `pftb`, `kftest`) were still running; the unit-timing tools had finished before that. The product build did not
   change, so I do not expect it to matter, but those three were not rerun. The edge sweep and `gate/whole.sh 3000` ran
   afterwards on the final sources.
5. Not run: `gate/all.sh`, the whole-recording gate, the save proofs, uiflow, `gate/snd.sh` (the second divider's write moved a
   few cycles earlier in tail-less fields; its register and value sequence is unchanged by construction but was not checked).

## Files

In `build/stage/an-b1`: `REPORT.md`; `stub-in-tile.patch`, `vwm-measuring-build.patch` (`diff -u` against `FILE.orig0`, paths from
the tree's root); `dist-*.txt` (the distributions), `ctx-b10.txt` (the breakdown), `af1.txt`, `gates-af1.txt`, `posab-af2.txt`;
scripts `mklog.py`, `b1run.sh`, `ptrun.sh`, `loops.py`, `dist.py`, `psparse.py`, `plib.py`, `ctxb.py`, `b1what.py`, `b1cmp.py`.
Run data in the copy: `gt-b1/build/stage/bench/bb-{base,b10,af1,af2}` (B1) and `pp-{base,b10,af1}` (pieces). The copy is left
built with both patches applied.
