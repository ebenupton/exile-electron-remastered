# Round four: the placement re-pick (A) and logic on the heaviest windows (B)

Source copy: `src0.6502` (the current game/exile.6502 when I began; unchanged when I finished). Profile prof-by on tree-by. Nothing was run on the emulator: counts are the profile's, cycle differences are `ticksim.py`'s on py65.

## Bottom line
- **A:** about **108 / 139 cycles a loop** (random / worst) for 492 bank bytes: `A-placement.diff` (341 bytes, tags only) and `A-glue-vwe.diff` (151). See `A-placement.md`.
- **B:** six diffs, about **224 / 398** for 244 bank bytes. Short of the 400-800 asked: the bytes ran out, not the ideas (list at the end).
- Everything together (`all-new.6502` with `layout-new.6502`) assembles: bank 69 bytes free, cold area 627 free, VWM=1 107 free, streams without complaint; and passes all the tests again as one build (`test_all.py`).

## B, ranked by the worst windows
| # | Diff | What | Cycles a loop (random / worst) | Bank | Cold | Confidence | Tested (built whole, old against new on py65) |
|---|---|---|---|---|---|---|---|
| 02 | `02-wall-slow-inline.diff` | do_object_wall_collisions: gw_slow in line for the first square | 68 / 131 | +72 | 0 | high | `test_b.py` 02: hit, slow, spanning, with p_gwb_e a trap |
| 01 | `01-dws-width-late.diff` | support scan's body: the other's width loaded at its one use | 36 / 109 | -1 | 0 | medium-high | `test_b.py` 01: 1,500 dense scans, zero page less &9B |
| 06 | `06-second-square-inline.diff` (on top of 03) | get_wall_start_80_83's memo hit in line at L2F19 | 33 / 45 | +81 | 0 | high | `test_b.py` 06 (03 + 06 against the base) |
| 04 | `04-offscreen-inline.diff` | is_object_offscreen in line in process_object | 31 / 46 | +57 | 0 | high | `test_b.py` 04 |
| 03 | `03-memo-hit-second-square.diff` | the memo hit makes L2F2D's three copies itself | 33 / 44 (27 / 36 with 06) | +11 | 0 | high | `test_b.py` 03 |
| 05 | `05-mx-sync-test-hot.diff` | mx_sync's test in the bank; only the call (mx_go) stays cold | 23 / 23 | +24 | -21 | high | `test_b.py` 05, SP_DRAW_E a trap |

**Order and conflicts.** 06 is a diff against 03's result (they edit neighbouring lines at L2F19, and 06 moves p_wl_ldx and turns 03's branch into a JMP to keep reach): apply 03, then 06. All the others are against `src0.6502` and independent; all six apply cleanly on top of `A-placement.diff` (that is how `all-new.6502` was made: A, then 01, 02, 03, 06, 04, 05). 05 adds two `; Area:` lines at mx_sync; if A is re-made with tools/retag.py after 05, the tags come out the same.

### 02 gw_slow in line at p_wl_slow
The first square's slow way is called 2.46 / 4.39 times a loop with X = 0 always. The copy has no JSR / RTS (19), no `STX L248F+1`, no patched X (it reloads `LDX #0` after p_gwb_e, which does not keep X), and plain zero-page stores in place of four `zp,X` (8). The memo's store (27 bytes) becomes a subroutine, p_gw_keep, shared with gw_slow.
- Identity: the same instructions on the same bytes; A = the table's page and X = 0 at p_wl_got as gw_slow returned them; Y and the flags are dead there. `L248F+1` is no longer written on this way: every user (get_wall_start_7c_7f / 80_83's entry, 06's slow way) writes it before gw_slow reads it.
- Arithmetic: measured 26.3 less a call with the store taken in 42% of the test's calls; the store costs 19 more as a call. At the profile's 24% / 15%: 29.7 x 2.464 = 73 and 31.4 x 4.391 = 138; gw_slow's other callers pay the 19 on their stores: -5 / -7: **68 / 131**.

### 01 The support scan's body
`LDA sprite_width_lookup,X : STA zp_various_9b` ran for every slot in y range (4.68 / 13.99 times a loop); the width is read once, after the y overlap and the first x test pass (1.56 / 4.12). It is loaded there (`LDX object_stack_sprite,Y : LDA sprite_width_lookup,X`), and &9B is not written.
- Identity: X is free at the use (its last reader is the CPX above; the next is a load on every way). &9B is not in the trace. Its other readers store it first (play_sound, is_object_offscreen), except find_nearest_object's `ROR zp_various_9b`, which shifts the old bit 7 into bit 6: the `BIT` after it then sets V from it, and V is set again before any BVC / BVS (increment_timers' ADC; is_object_close_enough's SBC).
- Arithmetic: 9 less a call in range, 4 more at the use: 42.1 - 6.3 = **36**; 125.9 - 16.5 = **109**.
- Doubt: the V argument above is by reading, and the sprite bank does not read &9B (grep); if either worries, add `STA zp_various_9b` after the new load: exact for every reader, 6 / 16 less saved, 2 bytes.

### 03 and 06 The second square
- 03: at the first square's memo hit, also store the three bytes to &82, &83, &80 and test object_spans_two_squares_y there: one square (four hits in five) skips L2F2D's six instructions. 15 less on a one-square hit, 12 more when the object spans two: 3.474 x (0.8 x 15 - 0.2 x 12) = 33; 4.418 x (0.81 x 15 - 0.19 x 12) = 44. When the object spans two squares the second square's lookup writes the three bytes, as before (L2F2D did not run on that way): the same final bytes.
- 06: the second square's `JSR get_wall_start_80_83` becomes the routine's probe and hit in line (stores to &80-&83 by name, X untouched: the routine saved and restored it), with its slow way `STX L248F+1 : LDX #4 : JSR gw_slow`. 44 less when it hits (two thirds), 6 less when not; 2 more on 03's one-square hit: 1.188 x (0.69 x 44 + 0.31 x 6) - 5.6 = **33**; 1.653 x (0.67 x 44 + 0.33 x 6) - 7.2 = **45**.

### 04 is_object_offscreen in line
Its text copied into L1BDB's call (1.47 / 2.12 a loop), the two returns becoming the two ways on; the routine stays for its other caller. `BEQ L1BF9` from static_object goes by a JMP (out of reach). 22.8 less a call, 2 more on the X = 0 way: 1.465 x 22.8 - 1.097 x 2 = **31**; 2.121 x 22.8 - 1.446 x 2 = **46**. The copy carries the routine's `IF SUBSQ` both ways.

### 05 mx_sync's test in the bank
The ten instructions that decide whether the hot bank is entered ran at 1 MHz every loop; the call was needed in 30% of loops. `.mx_sync` is tagged hot and ends `JMP mx_go`; mx_go (the paging and the call) stays cold. 24 less when not entered, 17 when entered: 1.038 x (0.70 x 24 + 0.30 x 17) = **23**. The comment that said "never tag it hot" now sits on mx_go.

## Not built, with what each would give (bytes are the limit: 69 left)
- **object_gravity_flags in the bank** with its read-past tail copied (255 bytes): 32 / 47. The best next use of bytes (`A-placement.md`).
- **The support scan's chain with the common exit not taken** (out-of-line second compares, +48 bytes): about 30 / 45.
- **get_wall_start_80_83's hit in line at p_lg_cwo_next too** (+80): about 23 / 32.
- **main/redraw.6502 to the bank** (280 bytes): 35 / 34.
- **Page pads**: placement and these diffs move every branch after them; `pad.py` needs a profile of the merged build to say where 4-10 bytes would buy the 10-20 cycles.
- **The body's y test in the chain** (the worst windows make 21.6 body calls a loop, 7.6 of them failing y at once, 34 cycles each): needs the two y bounds as immediates in sixteen places (64 cycles a scan to patch) or as zero-page compares (slower than the call it saves on the passing slots): no.
- **move_object's y branches turned** (6 bytes): about 10 / 3 since round three's 01 took the x half away.
- **A write-back or load per slot** (absolute stores: 24 cycles an object): about 1,000 bytes.

## Doubts
- Every figure is profile counts times modelled cycles; A's code moves and B's inserts shift the rest of the bank, so page-crossing branches (61 / 93 cycles a loop at round three) will move either way: measure the merged build.
- A's "a move saves" assumes 0.45 of a cycle of phase wait per main-memory access in the bank; it is the least certain number here (within about a quarter).
- 01: see its doubt.
- `A-glue-vwe.diff`: nothing I ran exercises vw_make's long way.
- 06 was built and tested only on top of 03.

## Files (/Users/ebenupton/exile/port4/build/stage/an-logic4/)
- `A-placement.md`, `A-placement.diff`, `A-glue-vwe.diff`; `pick.txt` (the blocks moved), `coldlist-new.txt` (retag.py's list).
- `01-dws-width-late.diff` .. `06-second-square-inline.diff`; `NN-*-new.6502` beside each; `all-new.6502` + `layout-new.6502` (everything).
- Tests: `test_b.py` (each diff's build against `r00-*`), `test_all.py` (the merged build).
- Tools: `cold.py`, `place.py`, `dataplace.py`, `hotrare.py` (A's tables); `apply_b.py`, `apply_6.py`; `bld.sh` + `tree/` (mirror build; `LAYOUT=` for the glue move); the earlier rounds' `dis.py`, `ticksim.py`, `ylive.py`, `rd.py`, `sw.py`, `pad.py`.
