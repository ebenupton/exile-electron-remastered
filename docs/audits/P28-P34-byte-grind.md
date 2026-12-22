# BY: byte grind of the game bank (private copy `build/stage/gt-by`, 2026-12-22)

## Result

- **Game bank: 21 bytes free -> 830 free (809 freed).** The VWM=1 / SUBSQ=1 builds still use 12 more.
- **Main memory's cold area: 375 free -> 43 free (332 used net):** 413 dead bytes were found there and 745 were spent. Step 6 alone
  takes 255 of them (it is last-but-one and separable: without steps 6 and 7 the bank has 572 free and the cold area 297).
- No spr, tile or hot bank byte used. No engine file touched but `game/gfx.6502` / `main/gfxc.6502` (19 bytes of `gs_far` moved).
- Every step state-identical on the 112 positions (posab: 0 not identical); the final build passes `gate/whole.sh 3000`, `gate/pfid.sh`
  and the whole-recording timing-neutral compare (results below).
- Logic cycles, like for like (same game, per-PC profile of the game bank and the cold area): **-29 a loop (-0.08%) on B2's positions,
  -40 (-0.14%) on the random windows' positions.** `bench/wm.sh` reads +0.12% random / -0.01% worst windows: see "Cost in cycles".

## Steps

Each step is one patch (`BY.patch-NN-*.diff`, in order, each applying on the one before; the source after each is
`build/stage-src/NN.6502`, the pristine source `game/exile.6502.orig0` = `build/stage-src/00.6502`; `min/gfx.6502.orig0`,
`min/gfxc.6502.orig0` for the two glue files of step 5).

| step | what | bank free after | bank bytes freed | cold free after | cold bytes | posab (112 positions) |
|---|---|---|---|---|---|---|
| (start) | | 21 | | 375 | | |
| 01 dead-cold-data | Data nothing reads, out of the cold area: the "low" copies of the background-object tables that 198 kept "so that the layout does not move" (283), `keys_to_check` (39), `pixel_table`, `palette_value_to_pixel_lookup`, `wall_palette_zero/four_lookup` (48), 37 of `background_palette_lookup`'s 64 | 21 | 0 | 782 | +407 | 0 not identical |
| 02 dead-bank-data | Data nothing reads, out of the bank's low area: `keys_pressed` (39) and `keys_processed`, `palette_register_data` (16) with its flag and the two stores that wrote them, the plotter's `plot_sprite_screen_*` offsets, `used_in_redraw_0ba1`, `plot_sprite_when_to_flags_and`, `wall_palette_three_lookup`, `M1191`, the sound chip's command tables, `x_ranges`, three water/redraw bytes, `number_of_particles(_x8)`, `always_zero` and its store | 137 | 116 | 782 | 0 | 0 not identical |
| 03 rare-code-outlined | Twelve rare runs to the cold area, as 550 did (a `JMP o_yNN`, the block, a `JMP` back): NPC target search (once in 64 loops an NPC), `dws_wrap` (P11's fallback for x = 0, 1, &FE, &FF), the hash-miss sprite sum in calculate_background, the tertiary-stack pull-ins, the flash, the teleport's square change, the door's remote-control test, `avoiding_target`, chatter's wake; `handle_chatter_active` whole (never run in any profile) | 467 | 330 | 395 | -387 | 0 not identical |
| 04 dead-code | Unreachable code: the four `shift_right_*_while_keeping_sign` entries (442 inlined every call; `object_times_17` takes their place before the sprite tables' pad, 5 -> 2 bytes, so nothing else moves), `scroll_screen`'s test, `retrieve_object_if_marked`'s entry (cold) | 491 | 24 | 400 | +5 | 0 not identical |
| 05 rare-code-outlined-2 | Six more: `narrow_clear_screen`, the sucker's damage, the bullet's hit, the discharge device, `pk_age` (process_keys' own copy of the columns), and `gs_far` (the glue: `game/gfx.6502` -> `main/gfxc.6502`) | 572 | 81 | 297 | -103 | 0 not identical |
| 06 handler-table-cold | `background_objects_handler_lookup` (255 bytes, constant, read once for a square with a hash entry: 1.0 to 4.7 times a loop) to the cold area, beside the two tables the same code already reads there; one of `background_strip_cache_orientation`'s nine dead bytes goes with it, so the state block is exactly a page lower and no table's page alignment changes | 828 | 256 | 42 | -255 | 0 not identical |
| 07 remnants-and-table-pages | The two 255-byte cold tables each within a page (`o_y30` moved across them, 4 pad bytes): no indexed read of either crosses a page edge now (in the baseline `background_objects_x_lookup` crossed above index &C2 and the handler table above &80); `scroll_screen_address_offsets`, `allow_screen_redrawing` (cold, dead); two `JMP`s with known flags to branches | 830 | 2 | 43 | +1 | 0 not identical |
| **total** | | **830** | **809** | **43** | **-332** | |

Timing-neutral cycle totals of the 112 positions (the emulator's `free_cycles`, which include the engine's own work and so wander
by about +-0.05% between logic-identical builds): baseline 1,398,254,278; after step 01 1,398,140,678; 02 1,397,558,982;
03 1,398,165,734; 04 1,398,604,742; 05 1,399,257,286; 06 1,397,928,998; 07 **1,397,837,318 (-0.030%)**.

## Cost in cycles

**The logic's own cycles** (`build/stage/an/lcyc.sh`: 38 of the 112 positions, 11,729 loops, real time, the VWM=1 builds, which play
the same game; the per-PC profile summed over the game bank and the cold area only):

| | baseline | final |
|---|---|---|
| game bank, cycles a loop | 32,763.8 | 32,742.3 |
| cold area, cycles a loop | 1,886.5 | 1,878.9 |
| together | 34,650.4 | **34,621.2 (-29.2, -0.084%)** |

The same count on the 39 random windows' positions (`build/stage/an/lcycw.sh`, 5,880 loops): 29,576.1 -> **29,535.6 cycles a loop
(-40.5, -0.14%)**; game bank 27,814.7 -> 27,791.4, cold area 1,761.4 -> 1,744.2.

What moved costs little: the outlined blocks of steps 03 and 05 are entered 0.09 times a loop altogether and run about 4 cycles a
loop at 1 MHz (about +3 over the bank); the handler table's read is +1 cycle, 3 times a loop. What pays for it: the two tables in
their own pages (the search's `CMP abs,X` no longer crosses a page), the dead stores, and placement (below).

**Placement matters more than anything moved.** Every byte taken out shifts the code after it, and taken branches and indexed reads
that cross a page change by a cycle each. `build/stage/an/pagex.py` estimates that from the profile; between steps it swings by
+-20 to 40 cycles a loop (+-0.05 to 0.1%). The final layout is estimated at -6 cycles a loop against the baseline. Anyone adding a
patch on top will move it again: `python3 build/stage/an/pagex.py` (after a build) lists the branches and tables that now cross.
The cold tables `object_handler_lo/_hi` want their low byte in &14..&9B (they are at &0D33, &0E33).

**The windows (`bench/wm.sh`, real time, against the untouched copy `by0` = 3.149 / 4.958):**

| build | mean random | mean worst windows | own worst 1% | own worst 0.1% |
|---|---|---|---|---|
| by0 (reference) | 3.149 | 4.958 | 10.975 | 13.438 |
| after step 03 (first form) | 3.158 (+0.28%) | 4.965 (+0.14%) | 11.031 | 13.438 |
| after step 06 (first form) | 3.151 (+0.05%) | 4.960 (+0.03%) | 11.006 | 13.500 |
| **final (step 07)** | **3.153 (+0.12%)** | **4.958 (-0.01%)** | 10.969 (-0.06%) | 13.250 (-1.40%) |
| control: by0 with one `NOP` at `gfx_sync` | 3.150 (+0.02%) | 4.957 (-0.02%) | 10.925 (-0.45%) | 13.438 |

The real-time means do not follow the logic: on the very positions of the random windows the final build's logic is 0.14% lighter
(above), yet `wm.sh` reads +0.12% there (and -0.01% on the worst windows, -1.4% on its own worst 0.1%). The product build's game
is not the same game from build to build in real time (the view follows the window), so the loops compared differ, and a loop's
end against the field, the particles' wait and the publish waits all move. The control row is the reference build with a single
`NOP` (2 cycles a loop, 0.005%): it moved the means by 0.02% and the own worst 1% by 0.45%. **Doubtful: the random windows' mean
is over the brief's +0.03% bar on `wm.sh` (+0.12%), while every like-for-like count says the series is free or better. I could
not resolve that with `wm.sh`; `bench/measure.sh` / B1 on the merge should.** The first form of step 03 read +0.28% and that
build's placement was estimated at +20 cycles a loop: placement, not the moved code, is what `wm.sh` saw then.

## Gates on the final build

- `gate/posab.sh` (step 07's VWM build): `posab c07 base: 112 positions, 34382 loops; 0 not identical (or of another length)`
- `gate/whole.sh 3000`: `GATE PASS 3000 loops; 3.01 fields a loop; bank free 830 bytes (ends &BCA2); cold &0500-&2F00 (256 free below &3000); low 173 bytes`
  (oracle trace md5 right; kbtest 80 tests, 0 wrong: PASS, including the seven tests in which process_keys ages the columns
  itself, which run the outlined `pk_age`; pictures 0 wrong)
- `gate/pfid.sh`: `pfid: PASS` (thrust 0.98, wind 0.90 steps a loop)
- whole recording, timing-neutral (`bench/tn.sh f7 v`): `tracecmp: 115570 loops compared (115570 and 115570 in the files): IDENTICAL at every loop`
  against the reference and against the oracle's variant; `free_cycles 2954114495` (the report's figure for the build before: 2,954,587,967;
  -0.016%).  Its `game_time` line differs from loop 0, as REPORT.md says it has since E16 (reported, not a gate)

Not run: `gate/all.sh` (edge sweep, uiflow, save proofs, sound sequences, unit timing). Nothing here touches the engine's timed
code, but the state block moved a page (step 06) and the loader, `mkgame.py`, `mkpos.py` and the save all find it by symbol: the
save proofs and uiflow should be run on the merge.

## A fault found on the way (not in the final series)

Step 07 first removed `particle_tables`' last row (the "unused" kind at + &79, 11 bytes) and, later, the store of the icer's colour
into that table. posab passed (the game's state is identical). The logic-cycle count did not: `mx_sync`'s `BMI p_mx_go` went from
never taken to taken in half the loops. A stray object type reaches `JMP add_particle` with any Y (`p_sx_46E9`, section 92), and
`pq_push` hands the engine `particle_tables+6,Y`: bytes of that row and of the tables after it, up to + 261. So **`particle_tables`
and the 255 bytes after it are read by stray kinds, and the engine sees the difference though the state trace does not.** Both
changes were taken out. The same reasoning put 27 bytes of `background_palette_lookup` back in step 01: `p_explode`'s
`object_handler_table_h+20,Y` reaches them for a stray type of &E5 or more, as in the original. All seven steps were then rebuilt
from step 01 and gated again (the table above is of that second run).

Rule for anyone repeating this: a table that an object type, sprite number or particle kind indexes must keep the bytes that follow
it, up to index &FF, as the original has them. I checked each removed table's predecessors for that (below, "what I checked").

## Evidence used for "rare"

Five per-PC profiles, mapped by label (not address) onto the current build (`build/stage/an/comb.py`, `rare.py`, `src.py`):
the whole 115,570-loop recording (timing-neutral, made here: `build/stage/bench/tnp-by0/prof.bin`), the 108 windows (prof-e17b:
random and worst), and, made here, the 30 endgame positions (B4) and the 112 underground positions (B2) in real time
(`build/stage/an/profpos.sh`). **The whole recording and the windows are of different playthroughs and neither is enough**: the
recording never meets an imp (526 bytes of `handle_imp` "never run"), and neither it nor the windows is ever in the endgame, where
`no_maggot_machine` / `p_quake` (44 bytes, never run in those three profiles) run in 84% of loops. B4 showed that; the block stays.
A run was outlined only if it runs at most 0.03 times a loop in all five profiles, and is by its nature an event (a key, a
collection, a collision, once in 64 loops), not something a phase of the game runs every loop.

## The 64 carried patches

Judged from the assembled build (unreferenced data, reachability, write-only variables, the five profiles), not by rebuilding each:
they are not individually buildable.

| patch | verdict | why |
|---|---|---|
| 000 standard-model-b | keep | the base |
| 010 remove-loader-intro | keep | left only labels (`intro2`, `unused_stack`) and 2 dead cold bytes (`zero_memory_and_loop_endlessly`): not worth a patch |
| 020 remove-irq-and-sound-chip | **shrink (done: 01, 02)** | left `keys_pressed`, `keys_processed`, `keys_to_check`, the sound chip's command tables: 87 bytes nothing reads |
| 030 remove-video-hardware | **shrink (done: 01, 02, 04, 07)** | left `palette_register_data` and its flag with the stores that wrote them, `pixel_table`, `palette_value_to_pixel_lookup`, `scroll_screen`'s test, `scroll_screen_address_offsets`, `allow_screen_redrawing`: 70 bytes. `screen_offset_*_old` (4 bytes) are still there: the live bytes between them are indexed by 0 and 2 |
| 040 remove-plotter-and-sheet | **shrink (done: 01, 02)** | left the plotter's offset tables, `used_in_redraw_0ba1`, `plot_sprite_when_to_flags_and`, the three `wall_palette_*` tables, `background_palette_lookup` (27 of 64 kept: read by a stray type): 98 bytes |
| 050 remove-particle-system | keep (2 bytes done: 02) | `number_of_particles(_x8)` went. `particle_tables` (132 bytes for eleven flags) must stay whole: stray kinds read all of it |
| 060 remove-scroll-redraw | keep | |
| 100 view-7x4 | keep | |
| 110 plot-object-engine | keep | the `p_es_*` tables (192 bank bytes) are read for every object |
| 120 background-dry | shrink (9 bytes, 1 done: 06) | `background_strip_cache_orientation` is no longer read; 8 of its 9 bytes kept only so the state block sits on a page |
| 125 gfx-sync-hook | keep | |
| 130 camera-target | keep | `gs_far` outlined (05) |
| 140 keyboard-columns | keep | `pk_age` outlined (05); the tables `pk_dc`/`pk_m` are read 3.5 times a loop each in the worst windows |
| 150 key-function-stubs | shrink possible, not done | 23 three-byte stubs (69 bytes) exist only because `function_table_h` drops the address's top bit; and the two tables (78 bytes) are read once a key. Both could leave the bank, but `gate/h/kbtest.mjs` reads `function_table_h` with `romm` (a bank read) and pokes `pk_down`: the keyboard gate would need changing first |
| 160 particle-requests | keep | |
| 180 water-levels-published | keep | |
| 185 flash-and-earthquake-flags | keep | the flash's body outlined (03); the earthquake's must stay (endgame: 84% of loops) |
| 190 save-hook | keep | |
| 198 bank-layout-fixups | **shrink (done: 01)** | the "low copies of the background-object tables kept so the layout does not move" were 283 dead bytes of main memory; nothing depends on that layout any more |
| 310 handler-index-as-original | keep | fidelity (strays seen in the positions); costs 270 cold bytes of dispatch table |
| 320 code-read-as-data | keep | fidelity; `sprite_offset_a_lookup` (131 bank bytes kept after `sprite_height_lookup`) is the dearest: only a stray sprite number reads it, but it must follow a table read for every object |
| 330 small-fidelity-fixes | keep | |
| 350 removal-test-whole-squares | keep | the SUBSQ way is the gates' |
| 400 handler-dispatch-absolute | keep | |
| 410 slot-scans-unrolled | keep | |
| 420 main-loop-unrolled | keep | |
| 430 single-caller-returns | keep | |
| 440 increment-timers-inline | keep; first to shrink if bytes run out | six in-line copies of 18 bytes; the three least run (get_random_square_near_player 1.0, L3E48 1.1, L3AFC 1.3 times a loop in the worst windows) would give 15 bytes each for about 13 cycles a loop each |
| 442 sign-helpers-inline | **shrink (done: 04)** | left the four `shift_right_*` routines with no caller (13 bytes) |
| 444 process-object-leaves-inline | keep | |
| 446 accelerate-object-unrolled | keep | |
| 448 inl-inlx | keep | |
| 450 get-biggest-velocity-inline | keep | |
| 452 small-routines-inline | **shrink (done: 04)** | left `retrieve_object_if_marked`'s entry with no caller (5 cold bytes) |
| 454 speed-limit-seven-eights | keep | |
| 456 specialised-call-sites | keep | `npc_fast_absorb` is what makes the slow search rare enough to outline (03) |
| 460 is-object-offscreen-unrolled | keep | |
| 462 refocus-unrolled | keep | |
| 464 axis-loops-unrolled | keep | `ROR object_spans_two_squares_x` looks dead (nothing loads the byte) but is not: its carry out reaches `dws_ret`'s `SBC player_angle` for the man |
| 466 angle-maths-unrolled | keep | |
| 468 ang-centre-deltas | keep | |
| 470 square-memo | keep | `mm_h` (128 bank bytes, 3 to 8 accesses a loop) is the next table to move if main memory allows |
| 472 hash-memo | keep | |
| 474 wall-memo-inline | keep | |
| 476 gwm-gwmb | keep | |
| 480 calculate-background-fast-paths | keep | one rare arm outlined (03) |
| 485 rare-paths-out-of-line | keep | this is what made the rare arms contiguous enough to outline |
| 490 wind-fast-path | keep | |
| 492 water-level-fast-path | keep | made `x_ranges` dead (4 bytes: 02) |
| 494 process-events-tightened | keep | |
| 500 support-scan-unrolled | keep | superseded in part by P11 / P17 / P26, which rewrote the scan; nothing of 500's is left over |
| 510 side-collisions-inline | keep | |
| 512 collision-width-loop | keep | |
| 514 cwo | keep | one `JMP` to a branch (07) |
| 516 wall-collision-details | keep | |
| 520 los | keep | `p_lg_los_wet` (20 bytes, 0.017 a loop) could be outlined but its branch is self-modified: left |
| 540 stack-free-temporaries | keep | |
| 545 handle-door-reworked | keep | the remote-control test outlined (03) |
| 550 rare-code-outlined | keep; extended (03, 05) | several `o_*` blocks are now reached from cold code by `JMP o_x` ... `JMP p_ox_r` pairs that could be closed up (6 cold bytes and 6 cycles each: `o_c36b`, `o_c14b`, `o_c14c` in chatter's handler, `o_b8b`) |
| 560 find-object-loop-in-x | keep | |
| 570 byte-grind-dead-code | keep | |
| 572 register-and-flag-reuse | keep | |
| 900 miscellaneous | keep | comments |
| 990 areas | keep | the tags of steps 03 and 05 follow its form. Note for `game/streams.py`: a tag takes effect only for a block that starts with a *named* label after it (not `p_*`, `Lxxxx`); hence the `r_yNN` labels |

P01-P27: all keep. P11's fallback loop `dws_wrap` is outlined (03); P20's fixed sound tables are why `o_y30` lies where it does;
P27's five pad bytes are two now (04) with the same alignment.

## What I checked for each removed table

No absolute operand anywhere in the game bank, main memory or the other banks' main-memory reads lies in it (`build/stage/an/dref.py`
on the listing); the table before it, in the area's order, is indexed within its own length (`background_objects_data_offset,Y`
Y < 9; `lookup_for_unmatched_hash,X` X < 9; `water_orientation_lookup,X` X < 4; `function_table_h,X` X < 39;
`sound_data_11a0,Y` Y < 4; `sound_channel_data_ls,X` X < 4; the secondary stack's tables X < 32); and no tool reads its symbol
(`build/stage/an/symcheck.py`). Write-only variables were taken only where the writer is a plain store (`STA`): a shift or an
increment of a byte nothing loads can still feed a carry or a flag (the `object_spans_two_squares_x` case above).

## Looked at and rejected

- `no_maggot_machine` / `p_quake` (44 bytes): every loop in the endgame.
- `handle_imp` (526), `chatter_subroutine`, `handle_plasma_ball`, `handle_sucker_deadly` and the other handlers the whole recording
  never runs: the windows or B2/B4 run them.
- `particle_tables`' unused row, the icer's colour store, `background_palette_lookup` whole: read by strays (above).
- The dead-looking `BIT` skip in `pull_objects_in_from_tertiary_stack` (`LDY #0 : equb &2C : LDY #8`): the `BIT &08A0` sets V.
- `function_table` / `_h` to the cold area and the `p_kf_*` stubs: the keyboard gate reads them in the bank.
- Un-inlining (increment_timers, make_positive, the sign shifts): 12 cycles a call at 1 to 10 calls a loop.
- Duplicate tails in the bank (`build/stage/an/dups.py`): the long ones are the hot in-line copies; the cold ones save under 10 bytes.
- `JSR x : RTS` -> `JMP x`: every such `RTS` in the bank is a branch target (no byte saved) or follows play_sound's in-line data.
- Absolute operands in zero page: none. `JMP`s in branch range with known flags: two (done).
- `mm_h` (128) to main memory: 3 to 8 accesses a loop (about +5 cycles); no room left there after step 06.
- Page 3 (&0300-&03FF): nothing in the sources uses it, but the MOS does when the Supervisor prints; not mine to try.

## What is left

- Bank: 830 free. Further candidates, in order of value: `mm_h` 128 (needs main memory); the key tables and stubs 147 (needs the
  keyboard gate changed); about 300 bytes of rare runs in pieces of 8 to 20 bytes (`python3 build/stage/an/rare.py 0.03 4` lists
  them: each gives its length less 3 and costs its length plus 3 to 6 of main memory); the three coldest increment_timers copies 45.
- Main memory: 43 free, which is thin. Dropping step 06 gives 255 back for 256 bank bytes; dropping the rare-code steps gives
  back about 1.2 bytes for each bank byte. The wall-sums table (822 bytes) fits in neither state; with the dead-data and dead-code steps alone
  (01, 02, 04: 04 would need re-cutting to apply without 03) the bank would have 161 free and the cold area 787.
- Tools made here (all in `build/stage/an/`): `comb.py` (listing with five profiles), `src.py` (source with executions),
  `rare.py`, `dref.py` (data references), `reach.py` (unreachable code), `pagex.py` (page crossings against the baseline),
  `outline.py` (the outlining edit), `lcyc.sh` (the logic's own cycles), `step.sh` / `chain.sh` (a step's gate).
