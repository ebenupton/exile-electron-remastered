# Exile for the Electron: the game source as a patch series (draft)

594 hunks between `build/series/base.6502` (the original, SRAM=0) and `build/series/target.6502` (the port's source), classified into 62 patches. Lines are the diff's removed/added lines. Hunks that mix ideas are listed at the end.


## A. Base and removals

- **010 `remove-loader-intro`** (A) — The original's loader, intro and relocation removed. Everything after the game proper (intro1/intro, the zero-page restore, the CRTC table, the relocation and the SAVE lines), intro2's screen clear and zero_memory_and_loop_endlessly's wipe are deleted: the port is started by its own loader with the banks already in place.  
  Hunks: 3; lines -398 +0.
- **020 `remove-irq-and-sound-chip`** (A) — The BBC interrupt handler, keyboard scan and sound-chip writes removed. irq_routine with its VIA handling, palette push, key scan, process_sound and push_sound_to_chip is deleted, with the unused stack filler and the IRQ1V vector word, and sound_slot_found's SEI; the engine owns the interrupt and the sound driver.  
  Hunks: 3; lines -271 +1.
- **030 `remove-video-hardware`** (A) — CRTC, palette and screen-address code removed. refocus_on_player's screen-offset and waterline-raster arithmetic, scroll_screen's wait for the palette update, set_screen_start_address's CRTC R12/R13 writes and push_palette_register_data's video ULA loop are deleted; nothing in the game writes BBC video hardware.  
  Hunks: 5; lines -115 +4.
- **040 `remove-plotter-and-sheet`** (A) — The original's sprite plotter and sprite sheet removed. plot_sprite, plot_sprite_resize_if_teleporting, consider_whether_object_has_changed, the line plotter and the screen_size tables are deleted, and sprite_data's 82 rows of pixels go (the label stays for the dry plot); drawing is the engine's.  
  Hunks: 4; lines -966 +50. Plan sections: 14, 17.
- **050 `remove-particle-system`** (A) — The original's particle system removed. plot_pixel, plot_particle_in, particle_evolution, add_particle_to_stack, the body of add_particles and the particle_stack table are deleted; particles are made and moved by the engine from requests (patch 160).  
  Hunks: 9; lines -363 +11. Plan sections: 10.
- **060 `remove-scroll-redraw`** (A) — redraw_screen's scrolling and edge clearing removed. redraw_screen's two scrolling halves (the screen-memory edge clears and the strip set-up for x and for y) are deleted, leaving only the entry labels; the engine scrolls the window and the port's own redraw (rd_b/rd_go) runs the entering squares' handlers.  
  Hunks: 2; lines -129 +4. Plan sections: 14, 76.

## B. Platform changes

- **100 `view-7x4`** (B) — The 7 x 4 square view (VW, VH) and the pan limits. VW and VH are defined and replace the literal 8 and 4 in plot_sprite_screen_address_offsets, something_scrolly_x/y and scroll_square_offset_x/y, so the logic's view is the Electron window; maximum_scroll_x_offset drops from +2 to +1 so the man is never nearer the edge than on the Model B.  
  Hunks: 9; lines -11 +17. Plan sections: 15, 16.
- **110 `plot-object-engine`** (B) — plot_object calls the engine: off-screen reject, unchanged-object skip, thunk. plot_object no longer calls plot_sprite: an object known to be off the screen is rejected with the flags and width plot_sprite would have left (tp_dry makes a teleporting object's shrink), an object unchanged since its last plot in an unchanged view takes the kept result (the p_es_* tables), and anything else goes to the sprite bank through TH_SPDRAW.  
  Hunks: 4; lines -10 +252. Plan sections: 14, 17, 20, 27, 36, 40.
- **120 `background-dry`** (B) — Background squares dry: no drawing, side effects kept. plot_background_strip_from_cache only leaves the count and X it used to leave, setup_background_sprite_values and the strip cache stores are deleted, and the strip loop that runs the entering squares' handlers steps its axis through strip_axis (zero page) in place of code patched into the plotter.  
  Hunks: 9; lines -174 +12. Plan sections: 14.
- **125 `gfx-sync-hook`** (B) — The main loop brings the picture up to the logic (gfx_sync). main_loop calls gfx_sync at the top of every loop, and mx_sync (the call of the sprite bank's sp_dr, with the suit colour the man wears) is added for it.  
  Hunks: 2; lines -0 +9. Plan sections: 8, 91.
- **130 `camera-target`** (B) — The camera publishes a target; the views come from the true screen. screen_start_square_* becomes target_square_* (only the scroll maths writes it); refocus_on_player ends in vw_make, which makes the visibility view VW_* and the spawning view screen_offset_* from the window the engine published; the redraw calls go to rd_b, the strip and get_object_distance_from_screen_centre read the spawning view, and narrow_clear_screen forgets the kept plots on a re-centre.  
  Hunks: 9; lines -44 +43. Plan sections: 67, 76.
- **140 `keyboard-columns`** (B) — The keyboard by matrix columns (process_keys, KB_BUF). process_keys reads the fourteen columns the interrupt's slot left in KB_BUF/KB_PREV (a few-keys way for the movement keys, a table-driven loop over all 38 otherwise) and calls each key's function with X and C as the original; Shift, Ctrl, the booster key, fire (kb_fire) and pause's wait read the columns directly where the original read keys_pressed.  
  Hunks: 9; lines -19 +195. Plan sections: 12, 14, 24, 84, 85. Worth: the every-key way rolled into a loop: estimated about 480 bank bytes back for +290 cycles a pk_all, +26 (random) to +52 (worst) cycles a loop (section 84.1's estimate; built in section 85).
- **150 `key-function-stubs`** (B) — Key functions called by a patched JMP through in-bank stubs. call_function's push-and-RTS becomes a JMP whose operand is patched (cf_jmp), function_table/_h hold addresses (not address-1) with the bank's top bit dropped, and each function that may live outside the bank gets a three-byte p_kf_* stub.  
  Hunks: 5; lines -91 +137. Plan sections: 84.
- **160 `particle-requests`** (B) — Particles as requests to the engine (pq_push, pq_tick). add_particles becomes JMP pq_push (the request keeps every register and flag of the game's), the man's turn in process_objects calls pq_tick once a loop in place of particle_evolution, and the particles' own random numbers and wrappers are named where the sheet used to be.  
  Hunks: 2; lines -63 +5. Plan sections: 10, 66.
- **180 `water-levels-published`** (B) — Water levels copied to main memory for the engine's water split. process_events' water_level_loop writes each range's level to WL_L/WL_H (bracketed by WL_SEQ so an interrupt never reads a torn pair) whenever it changes it.  
  Hunks: 2; lines -4 +10. Plan sections: 48, 62.
- **185 `flash-and-earthquake-flags`** (B) — The background flash and the earthquake as flags for the engine. process_screen_background_flash sets FL_W for the window's white field, and the earthquake's CRTC R2 shudder (and the random number it drew) is replaced by the flag QK_EQ and a request for the playfield's tail (lw_nq).  
  Hunks: 4; lines -9 +15. Plan sections: 51, 61, 63.
- **190 `save-hook`** (B) — SHIFT+f9 arms the engine's save. f9_pressed tests Shift in its matrix column and jumps to f9_arm; the original's copy of the position to high memory and its wipe are deleted.  
  Hunks: 1; lines -44 +4. Plan sections: 52.
- **198 `bank-layout-fixups`** (B) — Fix-ups for code and tables living in banks. Consequences of the game being split between a sideways bank and main memory: the object stack's hole, the low copies of the background-object tables kept so the layout does not move, wall_base_y_lookup's page by name, restore_stack_pointer reached by JMP, branches turned round where their targets went out of reach (p_lb*, p_restore_sp), and the 'actually &08xx' comments dropped from lines whose tables moved.  
  Hunks: 19; lines -12 +55.

## C. Fidelity fixes

- **310 `handler-index-as-original`** (C) — Every handler index dispatched as the original would. object_handler_table and _h hold the original's bytes again (they are read as data past object_gravity_flags), and p_sx_* labels mark the places inside handlers where a stray object type's index landed in the original, so the 256-entry dispatch tables can name them.  
  Hunks: 28; lines -245 +50. Plan sections: 92.
- **320 `code-read-as-data`** (C) — Reads past table ends find the original's bytes. Where the game indexes past a table's end the bytes it finds no longer depend on the layout: sprite_offset_a_lookup and six bytes of _b stay after sprite_height_lookup, compare_wall_collision_angle_with_3962 reads a copy of the original's code (port_orig_3962_code), the sucker's tables follow the gargoyle's with the original's bytes after them (p_nfz_lit), and static_object indexes funny_table_19a7's bytes at stride 4 with no copies by type.  
  Hunks: 13; lines -27 +91. Plan sections: 14, 88, 92.
- **330 `small-fidelity-fixes`** (C) — Bullet colour past its table, npc_speed, and the PHP/PLP note. create_bullet_particle_trail makes the byte an exploded bullet (type &44) read past the four-byte colour table explicit (&40) without disturbing C and V; comments record that L3A8F leaves npc_speed = &1F on every way out and that give_minimum_energy_and_flash_if_damaged must keep the original's PHP/PLP round the palette flash.  
  Hunks: 3; lines -4 +8. Plan sections: 87.
- **350 `removal-test-whole-squares`** (C) — The off-screen removal test in whole squares (SUBSQ). is_object_offscreen's far-edge test drops the carry from the view's sub-square position, as the 1988 Electron original does; SUBSQ=1 keeps the BBC's term for the measuring build.  
  Hunks: 1; lines -0 +6. Plan sections: 77. Worth: 8 cycles and 6 bytes less an axis (section 77).

## D. Speed-ups (trace-identical)

- **400 `handler-dispatch-absolute`** (D) — Object handlers dispatched through absolute address tables. handle_current_object patches a JMP from object_handler_lo/_hi (256 entries by type) in place of adding handlers_start and returning through the stack, and process_object's own call is the same dispatch in line as a patched JSR.  
  Hunks: 5; lines -21 +538. Plan sections: 78, 92.
- **410 `slot-scans-unrolled`** (D) — The slot scans unrolled. process_objects' search for the next live object and reserve_objects' search for free slots test four slots a group, the secondary stack's free-slot search four at a time, and stop_supporting_objects two objects a pass with its invariant A kept in patched operands.  
  Hunks: 11; lines -21 +116.
- **420 `main-loop-unrolled`** (D) — main_loop's counters and timers written out. The six loop_counter_every_* stores are unrolled, process_objects chains to process_events by JMP, and the daze/door/explosion timers are skipped with one ORA when all are zero.  
  Hunks: 5; lines -17 +46.
- **430 `single-caller-returns`** (D) — Single-caller routines entered and left by JMP. plot_object and determine_what_supporting each have one caller, so they are entered by JMP and every return is a JMP back (pon_cpx, dws_ret); the man's once-a-loop tail (strip count, scroll guard, particles, secondary stack) is in line at p_plot_player with the player test's operand patched.  
  Hunks: 5; lines -12 +76. Plan sections: 27.
- **440 `increment-timers-inline`** (D) — increment_timers in line at its hot callers. The random-number step's eight instructions are written out at process_object, get_random_square_near_player, something_motion_related and handle_background_object_emerging.  
  Hunks: 4; lines -4 +36. Plan sections: 78.
- **442 `sign-helpers-inline`** (D) — make_positive, make_negative and the sign-keeping shifts in line. Calls of make_positive, make_positive_cmp_0, make_negative, prevent_overflow and shift_right_two/three_while_keeping_sign are replaced by their two to six instructions, with the CLC moved into the negating path or dropped where the carry is known.  
  Hunks: 14; lines -17 +81. Plan sections: 78.
- **444 `process-object-leaves-inline`** (D) — process_object's leaf calls in line. get_object_gravity_flags, zero_velocities, move_object, calculate_object_maxes (its rare carry out of line) and is_this_object_marked_for_removal are in line in process_object, current_object*17 comes from a table, and Y is kept as current_object across the block.  
  Hunks: 15; lines -27 +66. Plan sections: 27, 78.
- **446 `accelerate-object-unrolled`** (D) — accelerate_object unrolled per axis and in line in process_object. The two-pass loop becomes a y block and an x block on zero-page operands with prevent_overflow and make_positive in line and the no-decay case first; process_object has its own copy with the overflow off the hot path.  
  Hunks: 10; lines -20 +216. Plan sections: 78.
- **448 `inl-inlx`** (D) — INL and INLX: the v3 logic track's remaining inlines. make_positive in calculate_object_centre_deltas' tail and the overlap test, the two increment_timers in the support scan, three prevent_overflows in process_collision_velocities (INL), and the two make_positive calls in get_object_distance_from_screen_centre (INLX).  
  Hunks: 9; lines -12 +70. Plan sections: 88. Worth: INL +47 bytes at 9 sites, INLX +8 bytes; with ANG, LOS, CWO, GWM and GWMB the logic is 1,670 (worst windows) / 829 (random) cycles a loop shorter (section 88).
- **450 `get-biggest-velocity-inline`** (D) — get_biggest_velocity in line at its two hot callers. consider_objects_on_secondary_stack and static_object work the larger of |vel_x| and |vel_y| out in line (the second with the compare's operand patched), with the registers around them rearranged to suit.  
  Hunks: 6; lines -8 +52.
- **452 `small-routines-inline`** (D) — Small routines in line at their one or hot caller. get_object_centre, convert_object_to_range_a, compare_extra_with_a_and_f, double_acceleration, create_jetpack_thrust, or_extra_with_0f, L3B77, possibly_get_speed_to_y..., keep_object_floating_until_disturbed, has_object_been_fired, retrieve_object_if_marked, give_minimum_energy, flash_palette, change_object_size and copy_object_values_from_old are written out where they were called.  
  Hunks: 25; lines -31 +190. Plan sections: 78.
- **454 `speed-limit-seven-eights`** (D) — speed_limit, seven_eights and keep_within_range without their helper calls. speed_limit and seven_eights split into a positive and a negative path with prevent_overflow and make_positive in line (speed_up, do_wall_collision and the damping tail get specialised copies), keep_within_range's clamp is in line in process_gun_aim, and two unused damping entries go.  
  Hunks: 17; lines -26 +138.
- **456 `specialised-call-sites`** (D) — Call sites specialised for the arguments they pass. npc_targetting's common absorb path (npc_fast_absorb), handle_crew_member's change_palettes_for_player_like_objects for A=&C0, set_targetting_flags' once-in-sixteen test hoisted into target_processing, and change_palettes_for_player_like_objects without its PHP/PLP and with make_firing_erratic_at_low_energy in line.  
  Hunks: 12; lines -17 +70.
- **460 `is-object-offscreen-unrolled`** (D) — is_object_offscreen unrolled with immediate sizes. The y and x passes are written out on zero-page operands with VW/VH immediates in place of the screen_size tables and the radius adjusted once.  
  Hunks: 4; lines -16 +38. Plan sections: 77.
- **462 `refocus-unrolled`** (D) — refocus_on_player's two axes written out. The scroll velocity and new target position are computed for y then x without the X-indexed loop, and the pass that noted whether a new square is exposed is dropped (the engine's redraw decides).  
  Hunks: 5; lines -23 +22.
- **464 `axis-loops-unrolled`** (D) — Two-pass X=2,0 loops written out. move_object, calculate_object_maxes, add_wind_like_particles, do_player_stuff's velocity copy and get_sprite_from_velocity's shift loop are unrolled to plain zero-page operands, each leaving X, N and Z as the loop did.  
  Hunks: 10; lines -38 +68.
- **466 `angle-maths-unrolled`** (D) — calculate_angle and determine_velocities_from_angle unrolled. calculate_angle_from_velocities takes get_opposite_velocities in line and its five-step divide written out with the quotient in a bank byte (ca_tmp); determine_velocities_from_angle's multiply is five written-out steps on dva_tmp.  
  Hunks: 13; lines -38 +73. Plan sections: 77.
- **468 `ang-centre-deltas`** (D) — ANG: calculate_object_centre_deltas written out. The two passes are on zero-page operands with make_positive as EOR #$FF : ADC #$00 after the SEC, and the first pass's dead store is dropped.  
  Hunks: 4; lines -14 +23. Plan sections: 88. Worth: +12 bytes (section 88).
- **470 `square-memo`** (D) — The square memo (calculate_background and get_wall_start kept per square). determine_background looks the square up in a 128-place memo (mm_*) and every exit of calculate_background goes through dbg_post, which keeps the result; get_wall_start_7c_7f keeps its three wall bytes with the square too, also for a background object's square that has no hash entry.  
  Hunks: 13; lines -15 +141. Plan sections: 14, 89. Worth: the wider memo and the hash index off the sentinel left the game bank 25 -> 28 bytes free (section 89).
- **472 `hash-memo`** (D) — The background-object hash search's result kept with the square. determine_background's search of background_objects_x_lookup is unrolled four compares a pass, its saved byte is carried in a patched operand, and the index it ends on is kept in mm_h so a known square skips the search, the sentinel and its undo.  
  Hunks: 4; lines -7 +43. Plan sections: 28, 89.
- **474 `wall-memo-inline`** (D) — The wall lookup's memo hit in line in do_object_wall_collisions. The first get_wall_start_7c_7f call's memo hit is written out for X=0 (same stores, same order); a miss or a background object's square calls the routine's slow way.  
  Hunks: 3; lines -3 +52. Plan sections: 28. Worth: +76 bytes; the hit is 5.0 of this call's 5.4 a loop (section 28).
- **476 `gwm-gwmb`** (D) — GWM and GWMB: the memo's place and compares made once. get_wall_start's slow way enters determine_background past its place calculation (GWM) and hands it the probe's x/y result in the carry (GWMB, p_gwb_e), so neither is done twice.  
  Hunks: 1; lines -2 +3. Plan sections: 88. Worth: GWM +7 bytes, GWMB +4 bytes; GWMB about -170 (worst) / -84 (random) cycles a loop (section 88).
- **480 `calculate-background-fast-paths`** (D) — calculate_background's common cases fall through. The mapped-row and below-surface tests are turned so the common case takes no branch (cb_hi, cb_lo, p_bs_* out of line), a temporary rides in a patched operand, a PHA/PLA becomes a zero-page reload, and some_background_calc_thing's self-modified opcode is replaced by two straight paths.  
  Hunks: 25; lines -66 +65. Plan sections: 20.
- **485 `rare-paths-out-of-line`** (D) — Branch sense: rare paths out of line. Tests whose rare side used to be skipped by a taken branch are turned round so the common case falls through: the explosion block, the invisible test in is_player, do_player_stuff's daze tests and handle_collectable's collect block.  
  Hunks: 9; lines -25 +18. Plan sections: 20.
- **490 `wind-fast-path`** (D) — The wind: early outs and the angle code in line. process_object's wind block tests y then x with early exits for no wind, takes a constant result when both wind velocities are zero, has calculate_angle_from_velocities in line, and calls a copy of the particle part (do_wind_motion_hot); the teleporting block moves out of the way.  
  Hunks: 5; lines -13 +138. Plan sections: 78.
- **492 `water-level-fast-path`** (D) — get_water_level_for_x tests the commonest range first. The routine tries x in &74..&9F before the others, and process_object has the whole lookup in line with the whistle reset out of line.  
  Hunks: 6; lines -13 +56.
- **494 `process-events-tightened`** (D) — process_events' door and water-level arithmetic tightened. The desired water level by door state comes from a three-byte table, the store is skipped when nothing changed, and water_level_loop keeps its change in a patched operand with keep_within_range's clamp in line and no PHP/PLP.  
  Hunks: 11; lines -13 +34.
- **500 `support-scan-unrolled`** (D) — determine_what_supporting's overlap test unrolled. consider_next_support's y and x passes are written out with immediate granularities, the carries the original saved with PHP/PLP are kept in branches or re-made with CPX, the common 'self' case is one taken branch and the rare carry is out of line.  
  Hunks: 10; lines -39 +96. Plan sections: 20.
- **510 `side-collisions-inline`** (D) — consider_side_collisions in line at both calls. The routine's body is written out for the left-hand and right-hand calls (csl1_*, csr_*), each with the saturation out of line and the commoner arm falling through; the right-hand copy runs straight into the caller's tail.  
  Hunks: 3; lines -63 +150. Plan sections: 20, 27. Worth: about 325 cycles a loop less than the original on the Electron (section 88.1).
- **512 `collision-width-loop`** (D) — collision_width_loop: count in X, patched compares. The chunk loop counts in X (zero page &AB written only where a call can unwind), compares against patched immediates in place of two zero-page bytes, and has the wall-found cases out of line.  
  Hunks: 10; lines -9 +28. Worth: about 340 cycles a loop less than the original on the Electron (section 88.1).
- **514 `cwo`** (D) — CWO: both squares open runs only the loop's counting. A six-byte test at collision_width_loop's entry and an out-of-line check of both squares (p_lg_cwo_t): when both are open no chunk can find a wall, so only the loop's count and exits run.  
  Hunks: 3; lines -0 +36. Plan sections: 88. Worth: +56 bytes (section 88).
- **516 `wall-collision-details`** (D) — do_object_wall_collisions and do_wall_collision details. The three rare ways of do_object_wall_collisions are out of line (p_wl_dex, p_wl_dex2, p_wl_ldx), the underwater set-up is reordered to use X, and do_wall_collision takes its axis from a table with make_negative, the move and the sign-keeping shift in line.  
  Hunks: 13; lines -31 +47. Plan sections: 20, 28.
- **520 `los`** (D) — LOS: the line-of-sight loop. los_loop counts distance_left in X with the velocities as patched immediates, writes distance and distance_left only at its exits, and skips the wall test while the square is open (an opcode patched between JMP and BIT at p_lg_los_op); every exit leaves A, X, Y, C, V and the zero-page bytes as the original.  
  Hunks: 17; lines -21 +131. Plan sections: 88. Worth: +161 bytes (section 88).
- **540 `stack-free-temporaries`** (D) — Temporaries kept off the stack. PHA/PLA and PHP/PLP pairs become a register, a reload or a patched operand (the stack is main memory, which is slow on the Electron): move_secondary_object_into_primary_stack, ship_not_moving's borrow, is_this_object_damaged and something_from_player.  
  Hunks: 10; lines -12 +14.
- **545 `handle-door-reworked`** (D) — handle_door without the stack. The door's data byte rides in a patched operand (dd_data) instead of PHA/PLA, the bit-3 flag is kept in Y instead of PHP/PLP, the remote-control test is skipped when nothing was fired, and prevent_overflow is in line.  
  Hunks: 10; lines -13 +22.
- **550 `rare-code-outlined`** (D) — Rare code outlined (o_* blocks). Runs that execute at most 0.05 times a loop on every profile are moved out of warm routines into blocks of their own (o_b*, o_c*), each reached by a JMP and returning by JMP, so the placement can put them in the cold area.  
  Hunks: 67; lines -486 +565. Plan sections: 84.
- **560 `find-object-loop-in-x`** (D) — find_nearest_object's loop counter in X. The object loop counts in X and writes zp_various_9e only for slots that exist, restoring the original's exit values at the end.  
  Hunks: 5; lines -6 +10.
- **570 `byte-grind-dead-code`** (D) — Byte grind: dead instructions removed, JMPs shortened. Loads and flag settings nothing reads, an odd null_function call, unreachable RTSs and unused bytes are removed, and JMPs whose flags are known become two-byte branches.  
  Hunks: 20; lines -28 +15. Plan sections: 82, 83.
- **572 `register-and-flag-reuse`** (D) — Cycle grind: registers and flags reused. Small rewrites that reuse a value already in a register or a flag already set: the collision bytes combined without BIT, the offscreen bit set without ROR, stores made while A still holds the value, compares folded and loops entered at the right iteration.  
  Hunks: 26; lines -50 +60. Plan sections: 82, 83.

## E. Miscellaneous

- **900 `miscellaneous`** (E) — Lint annotations. Comment-only hunks: 'port: ok' marks the analyser asks for on lines it would otherwise flag.  
  Hunks: 3; lines -3 +3.

## Mixed hunks

- H3 (in 140): keyboard by columns (140) with section 85's table-driven every-key loop (pk_all) and section 84's shared held test in the same block
- H6 (in 150): call_function's patched JMP and the p_kf_* stubs (150); also holds pk_hc, the keyboard loop's held-byte table (140)
- H17 (in 450): get_biggest_velocity in line (450); its first three lines only turn a branch round for reach (198)
- H30 (in 110): plot_object's p_es_* tables (110); the first line is mm_h, the hash memo's table (472)
- H33 (in 040): removes plot_sprite (040); its added lines are the dry plot_background_strip_from_cache (120)
- H38 (in 460): is_object_offscreen unrolled (460) inside the IF SUBSQ that belongs to 350
- H40 (in 460): is_object_offscreen's x pass unrolled (460) with section 77's whole-square ELSE branch (350)
- H59 (in 540): the borrow kept in Y instead of PHP (540); its first line is the target_square rename (130)
- H63 (in 540): PLP replaced by CPY (540) and the target_square rename (130)
- H64 (in 130): narrow_clear_screen and the scroll labels (130); carries a 'port: ok' annotation and the kept-plot forget of 110
- H65 (in 462): refocus unrolled (462); also deletes the pass that set call_object_handlers_when_redrawing_screen (130's rd_flag replaces it)
- H66 (in 462): refocus unrolled (462) writing target_square_* (130's rename)
- H69 (in 462): refocus unrolled (462) and the target_square rename (130)
- H70 (in 130): vw_make and the water test for redraw (130) replacing the tail of the loop that 462 unrolled
- H71 (in 030): removes the screen-offset and waterline-raster code (030); the kept RTS label belongs to 130's water test
- H72 (in 470): dbg_post, the square memo's store (470); also clears mm_h for the hash memo (472) and carries the result in a patched operand
- H78 (in 470): determine_background's memo probe (470) with the GWM/GWMB entry points p_lg_gwm_k, p_gwb_h, p_gwb_e (476)
- H83 (in 480): cb_hi/cb_lo out of line (480); its first line is the memo's JMP dbg_post (470)
- H92 (in 480): p_bs_* out of line (480) with RTS -> JMP dbg_post for the memo (470)
- H102 (in 470): memo's JMP dbg_post (470) with background_is_114f_lookup_with_y's tail folded in
- H103 (in 470): as 102
- H117 (in 420): timers unrolled (420); its first line's comment is the process_objects -> process_events chain (430)
- H118 (in 490): do_wind_motion_hot (490); also holds object_times_17, the table 444 reads
- H121 (in 400): patched-JMP dispatch (400) reading the by-type tables of section 92 (310)
- H122 (in 400): the dispatch tables (400); their 256 entries by type with p_sx_*/p_stray_rts are section 92's (310)
- H149 (in 450): get_biggest_velocity in line (450) with section 92's X = 4 * index (320)
- H169 (in 446): accelerate_object in line (446); also holds the out-of-line stubs p_l1d26_flag (444), p_explode and p_inv_sec (485)
- H178 (in 430): the man's tail in line and the JMP process_events (430); holds the pq_tick call (160) and the outlined blocks o_b3, o_b8b, o_b11 (550), which are most of its lines
- H187 (in 550): o_b2 outlined (550), whose body carries the VH/VW constants (100), the target rename and rd_b (130); its last nine lines start accelerate_object's unrolling (446)
- H207 (in 160): JMP pq_push (160) replacing add_particles' head (050); its last three lines begin get_object_centre written out (452)
- H208 (in 050): removes add_particles' body (050); the added lines are get_object_centre's unrolled y and x passes (452)
- H209 (in 050): as 208
- H210 (in 050): as 208
- H230 (in 470): get_wall_start's memo hit (470) with section 89's kept background-object squares and the GWMB carry at p_gwb_m/gw_slow (476)
- H233 (in 470): the wall memo's store (470) in section 89's form; its last line is 198's table page by name
- H246 (in 494): the door table lookup (494) with the earthquake test's branch to p_quake (185)
- H254 (in 494): the clamp in line (494) with the branch to wl_pubh that publishes the high byte (180)
- H281 (in 500): support scan unrolled (500) with INL's p_lg_inl_cns branch target (448) and reach fix-ups (198)
- H309 (in 474): memo hit in line (474) with section 20's rare stubs (516) and the GWM/GWMB slow entry (476)
- H314 (in 510): consider_side_collisions in line (510) with section 20's branch sense
- H328 (in 510): consider_side_collisions in line (510) ending in item 33's JMP dws_ret (430)
- H368 (in 448): INLX make_positive in line (448); its first line reads the spawning view screen_offset_x (130)
- H370 (in 448): INLX make_positive in line (448); its first line reads screen_offset_y (130)
- H414 (in 452): create_jetpack_thrust in line (452) with the booster key read from KB_BUF (140)
- H444 (in 550): o_b20 outlined (550) with a branch turned round for reach (198)
- H447 (in 550): o_b9 outlined (550); also moves L3B77's shared copy, which 452 inlined at its hot caller
- H451 (in 320): make_positive in line (442) with the CPX #35 guard for the read past the tables (320), the dominant idea
- H494 (in 550): o_b17 outlined (550); its first line is restore_stack_pointer's RTS losing a shared label (198)
- H495 (in 550): o_c32 outlined (550) with L4095's RTS moved here (198)
- H499 (in 452): has_object_been_fired in line (452) with p_stray_rts, section 92's stray-handler RTS (310)
- H502 (in 320): the sucker's tables and the original's bytes after them (320); the gap between is filled with the outlined o_b14, o_c20a, o_c20b (550), which carry two p_sx labels (310)
- H559 (in 452): zero_velocities and copy_object_values_from_old in line (452); also holds o_c21 (550) and hc_collect (485)
- H590 (in 040): removes the sprite sheet (040); adds port_orig_3962_code, the original's bytes read past the 3962 tables (320), and the particle wrappers' labels (160)
