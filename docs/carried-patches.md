# The 64 carried patches: verdict of the byte grind (2026-12-22)

The carried patches (ids 000-990 in `game/patches/series.json`, listed in `docs/patches.md`) are the previous build's
changes to the original, classified by idea. They are a series by classification, not by history: **none of them is
individually buildable** (the intermediate states were never built; only the whole carried set, which is the baseline,
and every state from P01 on, are). The byte grind read each one again; what it shrank went into P28-P34.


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

