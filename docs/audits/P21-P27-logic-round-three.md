# Logic analysis, round three: port4/game/exile.6502 against prof-e17b

## Bottom line
Seven proposals, each a unified diff against the current source: about **450 / 620 cycles a loop** (random / worst) for **+61 game-bank bytes** and about +180 cold bytes. All seven apply together (`patch` in any order: no two touch the same lines) and the result assembles in the product build (35 bytes free) and VWM=1 (23 free). Nothing was run on the emulator; six are tested old against new on py65, 06 on the two builds whole.

| # | Diff | What | Cycles a loop | Bank | Cold | Confidence | Tested |
|---|---|---|---|---|---|---|---|
| 06 | `06-dws-skip-empty.diff` | support scan: an empty slot's block is a JMP | 140 / 180-250 | +34 | +177 | medium | `test_6.py`: both builds whole, 10,000 scans among 6,000 removals / reservations / moves |
| 02 | `02-accx-zero.diff` | x acceleration: nothing to do when acceleration and velocity are 0 | 92 / 122 | +6 | 0 | high (code), medium (rate) | `test_abf.py` |
| 01 | `01-velx-zero-move.diff` | move_object's x half skipped when vel_x = 0 | 88 / 120 | +2 | 0 | high | `test_abf.py` |
| 03 | `03-gw-slow-x.diff` | gw_slow's X in a patched operand (round one's 10, now proven) | 36 / 67 | +1 | 0 | high | `test_abf.py`, `reach.py` |
| 05 | `05-no-object-collision.diff` | not_player2 when no object was hit | 33 / 47 | +11 | 0 | high | `test_45.py` |
| 04 | `04-gbi2-velx-zero.diff` | static_object's biggest velocity when vel_x = 0 | 32 / 46 | +2 | 0 | high | `test_45.py` |
| 07 | `07-sprite-tables-page.diff` | 5 pad bytes: sprite tables and object_stack_sprite off the page edges | 30 / 35 | +5 | 0 | medium (measure) | builds; arithmetic only |

Cycle differences are from `ticksim.py` (the bus model of round two: it reproduces the profile's per-instruction figures); counts from `prof-e17b`; rates of zero velocities, slot use and empties from the whole recording's state (`tr.py`: bench/tn-t23v/tn.trace cut to the profile's windows).

## What made this round
The recording's state block shows two strong skews the code did not use:
- **vel_x is 0 for 88% of live objects** (random windows; 86% worst), vel_y for only 9%. Three places work on x velocity for every object: 01, 02, 04.
- **8.55 of the 16 slots are empty with x = 0** (random; slots 1-3 are used 24%, 12%, 6% of the time), and the support scan's chain spends 7 cycles on each, 5.9 times a loop: about 350 of the chain's 980 cycles a loop. 06.

### 01 move_object's x half
`LDA this_object_vel_x : BEQ no_move_static`. With vel_x = 0 the add, the store and both carries change nothing. A, N, Z, C differ at no_move_static and are dead (TYA; the next carry user is after `CPY object_held`).
14 cycles less when 0, 2 more otherwise: (0.882 x 14 - 0.118 x 2) x 7.277 = 88; (0.857 x 14 - 0.143 x 2) x 10.292 = 120.

### 02 The x acceleration
At p_acx_posi (acceleration >= 0, A = it, Z set by its LDA): `BNE p_acx_pos2 : LDY this_object_vel_x : BEQ p_acx_endi`. With both 0 the original adds 0, compares, perhaps takes the decay way (which stores Y = 0), stores 0 and leaves Y = 0: so nothing but Y = 0, which the LDY gives. With acceleration 0 and a velocity, A = 0 and C = 0 still reach the ADC.
ticksim: both 0: 18 less; acceleration 0 only: 8 more; acceleration > 0: 2 more; < 0: no change. Rates: I have no direct measure of acceleration_x; vel_x is 0 for 88% of rows at the loop's end, which is after this code, so both are 0 for at most 88%. With 80%, 8% and 9%: (0.80 x 18 - 0.08 x 8 - 0.09 x 2) x 6.819 = 92; worst with 77%: 122. **Unsure of the 80%**: at 70% it is 78.

### 03 gw_slow
`TXA : PHA .. PLA : TAX` (16 cycles) becomes `STX p_gw_ox+1 .. LDX #` (6). Safe if nothing p_gwb_e runs comes back into gw_slow. It runs determine_background's tail and, for a background object's square, one of the sixteen background handlers. `reach.py` walks the listing from those handlers: the one path to get_wall_start_7c_7f is reserve_object_for_background -> count_objects_of_type_a_in_stack -> in_find_nearest_object -> o_b23 -> is_object_close_enough -> the line of sight. count_objects_of_type_a_in_stack enters with C = 1, so `ROR find_carry` sets bit 7 of zero page &A1, and the loop's `BIT find_carry : BMI find_object_next_object` is taken for every match: o_b23 and is_object_close_enough are not reached. Nothing in the counting loop writes &A1 (its one call, increment_timers, is before the loop). With that branch always taken, the walk reaches none of get_wall_start_7c_7f, get_wall_start_80_83, gw_slow, p_gwb_e, handle_background_object or the dispatch; and p_gwb_e's own code reaches gw_slow only through that dispatch. handle_background_object is called only with square_sprite < 16 (the CMP #&10 before it).
10 x 3.649 = 36.5; 10 x 6.681 = 67.

### 04 static_object's biggest velocity
`LDA this_object_vel_x : BEQ p_gbi2_z`, with p_gbi2_z at the existing `STA zp_various_9d`. With vel_x = 0 the smaller is 0 whichever way the patched compare goes, and the bigger is Y: the two tails differ only when Y = 0 too, where both store 0 and set X = 12 on the same condition. The patched operand is not written on this way and not read.
8.3 less when 0, 2 more otherwise: 4.543 x (0.88 x 8.3 - 0.12 x 2) = 32; 6.790 x (0.857 x 8.3 - 0.29) = 46.

### 05 not_player2 with no object collision
object_collision_with_other_object_top_bottom is 0 unless the scan's full collision ran (0.135 / 0.385 times a loop against 5.9 / 8.8 objects). Then `ASL : ORA &1A : STA &1A` changes nothing and `TXA : ORA &18` is `LDA &18`. The sums move out of line behind a BNE.
5.9 less, 6.5 more when not 0: 5.938 x (0.977 x 5.9 - 0.023 x 6.5) = 33; 8.809 x (0.956 x 5.9 - 0.044 x 6.5) = 47.

### 06 The support scan skips empty slots
A block of dws_chain is `CPX object_stack_x+k : BCS next : ...`. For an empty slot with x = 0 the BCS is always taken (7 cycles). `p_dws_set` (22 bytes, in the bank) rewrites a block's first three bytes: `JMP next block` (3 cycles) or the compare back, from four 32-byte tables in the cold area.
- **Skip installed** where a slot is emptied: L1D51 (the removal, before its write-back stores x = y = 0), and once after the bank is loaded for every slot with x = y = 0 (p_dws_sync, reached by a one-shot `JMP p_dws_first` in place of process_objects' first two instructions, which it then puts back).
- **Compare put back** in store_object_x_y_in_stack, which every reservation runs.
- **Invariant:** a JMP block's slot has x = 0 and y = 0, and stays so. Every store to object_stack_x or _y other than the write-back's (the listing, `sw.py`): store_object_x_y_in_stack; move_secondary_object_into_primary_stack, o_b12, create_child_object/L3429, set_object_x_y_tx_ty_to_square_x_y (both callers), setup_triax (both ways in): each after a reservation of the same Y; store_object_tx_ty_to_seventeenth_stack_slot (X = 16). The write-back runs only for a slot found live, which a JMP block's is not.
- With x = 0 the original's CPX leaves C = 1 and goes to the next block: the JMP does the same but for N, Z, C, which the next block's compare, or do_object_wall_collisions (LDA, LSR, SEC, SBC), sets before reading.
- dws_unp's own-slot patch is byte 5 of a block; this is bytes 0-2. The wrap scan does not use the chain.
- A start or restore: the bank as assembled has every block comparing (always right) and the JMP at process_objects, so the first loop syncs. If the bank's image is saved with the state, the two agree.
Arithmetic: 8.55 x 4 x 5.935 = 203; the removal's hook 68 x 0.498 and the reservation's 58 x 0.500 = 63: **140**. Worst: the profile runs 8.8 scans a loop; empties are 8.9 by the recording but the profile's 10.3 objects a loop there suggests fewer (5.7): 8.809 x 4 x (5.7 to 8.9) - 66 = **135 to 250**.
**Unsure of:** (1) Y at the removal's hook: it is clobbered; every way on from there loads Y before using it as far as `ylive.py` can follow (its two reads are after refocus_on_player's LDY and after a reservation's), and the sprite bank's entry (spr_po) starts TXA / LDA; if in doubt wrap the hook in `TYA : PHA .. PLA : TAY` (+4 bytes, 6 cycles a loop). (2) That no tool or restore puts a state block into a bank image that has already run (the JMP at process_objects gone) without the image's own state: then blocks could be stale. (3) The gate's 150-loop windows start from a fresh image, so they do see the sync.

### 07 Five pad bytes before the sprite tables
`sprite_width_lookup` at &8100, `sprite_height_lookup` &817D: no read of either crosses a page (13.1 crossing reads a loop now). The low area and the hot code move up 5: object_stack_sprite goes to &8402 (10.2 crossing reads a loop now, none after), object_stack_type to &83F2 (crosses for slots 14, 15) and data_pointer to &84F8 (slots 8-15). By slot use from the recording, crossing reads of the stack and the two tables go from 29.6 to 11.4 a loop (shift 5 is the best of 0..16); at about 1.5 cycles each, 27; taken branches across pages in the hot code go from 54.4 to 51.6 with 01-06 applied (`pad.py`): **30 / 35**.
**Unsure of:** anything that knows the state block's address (the save, tracecmp, the position files: by label, I believe); the branch part depends on which of 01-06 are applied. A further 4 bytes before play_middle_beep would save about 9 / 13 more with all applied; rerun pad.py's arithmetic on the final set.

## Looked at and not proposed
- **The load (question 1).** Every byte it writes is traced zero page; nothing can be lazy. The page crossing of its sprite read is 07.
- **The write-back's thirteen stores (2).** A second group needs marks at every writer of x, y, the low bytes and the velocities; common code writes them for every object that is not static, and static objects (1.34 a loop) have them written by handlers through indexed stores. Detecting "unchanged" by compare costs what the store costs.
- **Page-crossing taken branches (4).** 61 / 93 cycles a loop now (`pad.py` lists them; the biggest: &93F3 not_player 7.1 a loop, &96E9 L1D2B 6.2, &A1F7 dws_n12 4.5, &A5E7 3.1, &B146 2.8, &8DFA 2.1). Pads at flow breaks can remove about 18 for 9-11 bytes; most are inside process_object, which has no flow break to pad at.
- **Waits for the 1 MHz phase.** `waste.py`: the bank spends about 1,740 cycles a loop over its instructions' aligned costs (taken branches included). The write-back's twelve are unavoidable (round two). Elsewhere a wait goes only by pairing two odd-length runs; I found no reordering worth more than about 7 a loop each.
- **The water level** (38 cycles an object). Consecutive objects are in the same x range only 52% of the time (the play is astride x = &A0): a last-range memo nets about 30.
- **The chain's own-slot patch** (29 cycles a scan): testing the slot in the body instead costs more.
- **The count-only width loop:** 2.6 iterations an entry; a closed form saves 4.
- **Tables for the angle and velocity maths (5):** determine_velocities_from_angle is a 5-step multiply by a variable speed and calculate_angle a 5-step divide of two variables: bit-exact tables are two-dimensional. No.
- **Cold code every loop (6).** Of main<2800's 1,114 a loop the game's own is small: mx_sync / p_mx_go 105 (must be in main memory: it pages banks), get_biggest_velocity + get_biggest_of_a_and_y 34 / 87 (31 bytes: moving both to the bank saves about 17 / 43), compare_extra_with_a_and_f 13 / 32 (7 bytes: 6 / 16), the write-back marks 19 / 36. The rest (sd_1, sq_*, sv_*, lw_pp, vm_*) is the sound driver and the redraw. With 35 bytes left after these seven I would not spend them here.

## Files (/Users/ebenupton/exile/port4/build/stage/an-logic3/)
- Diffs: `01-velx-zero-move.diff` .. `07-sprite-tables-page.diff`; each `NN-*-new.6502` is the source with that one applied; `all-new.6502` has all seven. Made by `apply_abf.py`, `apply_45.py`, `apply_6.py`, `apply_7.py`.
- Tests: `test_abf.py` (01, 02, 03), `test_45.py` (04, 05), `test_6.py` (06, on `r00-*` and `r06-*`: the builds of the current source and of 06; `r00-GAME.bin` is byte for byte tree-e17b's).
- Tools: `dis.py`, `ticksim.py`, `zw.py`, `sw.py`, `rd.py`, `ylive.py` (as round two, on e17b); `tr.py` (the recording's state by label, cut to the windows); `reach.py` (03's walk); `pad.py` (page-crossing branches and pads); `waste.py` (cycles over nominal by instruction); `frag.py` (a fragment of a source assembled alone); `bld.sh` + `tree/` (the mirror build).
