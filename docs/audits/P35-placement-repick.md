# A: the placement re-pick (prof-by on tree-by; source copy src0.6502)

## Bottom line
- The game's own cold code runs **483 / 755 cycles a loop** in main memory (random / worst); moving every byte of it that runs (5,177 bytes) would save only about **154 / 235**. Of that, mx_sync's call (32) and rd_map (19 / 20) page banks and must stay.
- With the bank's 745 spendable bytes shared with part B, the pick is **341 bytes of game code (`A-placement.diff`, tags only) + `main/vwe.6502` (151 bytes, `A-glue-vwe.diff`)**: about **108 / 139 cycles a loop** less. Part B's 05 takes mx_sync's test into the bank as well (23 / 23, 24 bytes).
- The other direction is finished: only 37 bytes of whole blocks in the bank run at most 0.03 times a loop in all five grind profiles and prof-by (`hotrare.py`): scream (20), plot_sprite_resize_if_teleporting (5), convert_to_coronium_boulder (5), handle_explosion_type_80 (3), no_imp_gift (3), scroll_screen (1). Not worth a tag.
- "Handlers hot unless proven dead" cannot be met in full: 27 cold handler groups run somewhere (1,957 bytes; moving all saves 45 / 67). Four are picked (105 bytes); the table lists the rest with their executions in every profile. Dead in all seven columns: handle_chatter_active's group (61 bytes) and handle_green_slime / handle_mysterious_weapon / handle_yellow_ball's (114).

## Main memory's 1 MHz code, before and after (cycles a loop, random / worst)
| what | before | after the pick | bytes to the bank | note |
|---|---|---|---|---|
| game cold blocks picked | 133 / 216 | 0 (91 / 148 in the bank) | 341 | `A-placement.diff`: saves 42 / 68 |
| mx_sync's test | 62 / 62 | 0 | 24 | B 05: saves 23 / 23 |
| mx_go (was p_mx_go), rd_map | 78 / 77 | 78 / 77 | - | MUST stay: they page banks |
| the other game cold blocks | 210 / 400 | 210 / 400 | (4,700) | would save about 62 / 115 more |
| **game cold, total** | **483 / 755** | **288 / 477** | | |
| glue: main/vwe.6502 (vw_make's long way) | 189 / 201 | 0 (122 / 130 in the bank) | 151 | `A-glue-vwe.diff`: saves 67 / 71 |
| glue: main/redraw.6502 | 84 / 81 | 84 / 81 | (280) | pages nothing; would save 35 / 34: next in line if bytes appear |
| glue: main/wpub.6502 (lw_pp) | 53 / 59 | same | - | MUST stay: runs in the interrupt with the playfield bank paged |
| glue: sd_1, sq_del, sd_x (game/sndg.6502's main-memory part) | 179 / 325 | same | - | the sound queue; the live tree has already taken sq_del into the bank |
| glue: gfxc, sndc | 3 / 16 | same | | |
| **cold area &0518-&27FF, total** | **991 / 1,437** | **607 / 958** | **516** | |
| elsewhere in main memory: low &0400 (lw_kbd 248: the keyboard hides every bank), &2800+ (the interrupt's stub, the sound driver, lowsd) | 1,694 / 2,434 | same | - | MUST stay |

"A move saves" is each instruction's measured 1 MHz ticks less its cost in the bank (program cycles 1, main-memory data cycles 2, 0.45 allowed for the phase wait): about a third of the cycles, not half, because zero-page and stack cycles cost the same in both places (`cold.py`).

## What `A-placement.diff` moves (33 hunks, `; Area:` lines only: `diff` of the two files without their tag lines is empty)
compare_extra_with_a_and_f, get_biggest_velocity, get_biggest_of_a_and_y, return_sign_as_01_or_ff (75 bytes: 17 / 41); move_up, or_extra_with_0f, use_booster, double_acceleration, play_whistle_1/2, whistle_sound, play_whistle_sound (73: 9 / 9); handle_coronium_crystal, handle_coronium_boulder, no_explosion, coronium_on_player, no_damage_from_coronium (51: 4.5 / 2.9); handle_explosion_type_00 (23); handle_cannon (19: 3.1 / 1.6); set_object_x_y_tx_ty_to_square_x_y (19); does_it_collide_with_bullets(_2) (18); make_firing_erratic_at_low_energy (17); do_we_have_a_target (16); convert_object_to_range(_a) (12); handle_worm (12); compare_extra_with_1_and_f (6). Groups are closed under fall-through and relative branches (`place.py`), made with tools/retag.py from the mirror build's block list.

Verified by mirror build (`bld.sh`, as before): streams accepts it (no error line), bank 805 -> 464 free, cold 114 -> 455 free. With the glue move: 313 free. With all of part B as well (`all-new.6502`, `LAYOUT=layout-new.6502`): **69 free**, cold 627 free; VWM=1 assembles (107 free).

## `A-glue-vwe.diff` (against main/layout.6502: one INCLUDE moved)
main/vwe.6502 says its 150 bytes "are worth more to code that runs every object": true when the bank was full. It runs in a third of the loops at 1 MHz (189 / 201 cycles a loop), is entered from the bank (`JMP vm_ep` in game/gfx.6502, and `JMP vm_st` from main/redraw.6502) and pages nothing itself (its `JSR TH_SPDRAW` is the thunk plot_object uses). Not sure of: nothing I ran exercises it; the gate must.

## Data: what the bank would save on main-memory tables (`dataplace.py`, not in the diff)
| table | bytes | reads a loop | saves | why not |
|---|---|---|---|---|
| object_gravity_flags | 101 | 23 / 34 | 32 / 47 | a stray type reads 154 bytes past it, and object_palette_lookup's strays read into it: needs 255 bank bytes with a copy of the tail and a copy left in main memory, or the whole run object_sprite_lookup .. background_palette_lookup (700 bytes: 52 / 82) |
| object_handler_lo, _hi | 512 | 18 / 28 | 26 / 41 | 0.06 a byte |
| sound_channel_counters, sound_duration(_low), ... | 45 | 20 / 49 | 33 / 80 | P20 put them in main memory for the spr bank's units (`ASSERT sound_duration < &8000`) |
| background_sprite_lookup, _y_offset_lookup | 128 | 7 / 13 | 12 / 21 | inside the 276 bytes object_handler_table_h's strays read |
| background_wall_y_start_base_lookup | 64 | 3.7 / 6.7 | 3.7 / 6.7 | movable alone; small |
| background_wall_y_start_lookup, background_objects_data_offset, _type_offset | 61 | 8.7 / 16 | 12 / 22 | the first is read up to 23 bytes past its 40, into the next two: the three move together or not at all, and what follows them changes: not sure it is safe |
object_gravity_flags is the best use of the next 255 bytes, ahead of any more handler code.

## Every cold code group that runs (or holds a handler), by cycles saved a byte
| group (first labels) | bytes | run in main memory: cycles a loop | a move saves | most-run instruction, executions a loop: whole recording / e17b random / e17b worst / B4 / B2 / by random / by worst | handler | picked |
|---|---|---|---|---|---|---|
| mx_sync | 45 | 84.6 / 82.3 | 31.7 / 30.9 | 1.023 / 1.038 / 1.044 / 1.015 / 1.032 / 1.038 / 1.044 |  | MUST STAY (pages a bank) |
| rd_map | 42 | 55.0 / 57.1 | 19.2 / 19.9 | 0.354 / 0.462 / 0.479 / 0.953 / 0.425 / 0.462 / 0.479 |  | MUST STAY (pages a bank) |
| compare_extra_with_a_and_f, get_biggest_velocity, get_biggest_of_a_and_y, return_sign_as_01_or_ff | 75 | 53.4 / 129.1 | 16.9 / 40.9 | 0.494 / 0.607 / 1.563 / 0.879 / 0.862 / 0.607 / 1.563 |  | **yes** |
| convert_object_to_range, convert_object_to_range_a | 12 | 3.8 / 8.5 | 1.7 / 3.8 | 0.004 / 0.142 / 0.335 / 0.154 / 0.189 / 0.142 / 0.335 |  | **yes** |
| set_object_x_y_tx_ty_to_square_x_y | 19 | 6.0 / 7.3 | 2.2 / 2.6 | 0.113 / 0.120 / 0.146 / 0.117 / 0.129 / 0.120 / 0.146 |  | **yes** |
| move_up, or_extra_with_0f, use_booster, double_acceleration ... | 73 | 31.4 / 30.4 | 8.9 / 8.5 | 0.245 / 0.362 / 0.372 / 0.633 / 0.345 / 0.362 / 0.372 |  | **yes** |
| handle_cannon | 19 | 8.7 / 4.5 | 3.1 / 1.6 | 0.318 / 0.288 / 0.149 / 0.399 / 0.200 / 0.288 / 0.149 | handle_cannon | **yes** |
| do_we_have_a_target | 16 | 2.5 / 5.8 | 0.7 / 1.7 | 0.039 / 0.069 / 0.160 / 0.218 / 0.099 / 0.069 / 0.160 |  | **yes** |
| compare_extra_with_1_and_f | 6 | 0.8 / 3.3 | 0.2 / 0.7 | 0.005 / 0.031 / 0.123 / 0.059 / 0.052 / 0.031 / 0.123 |  | **yes** |
| does_it_collide_with_bullets_2, does_it_collide_with_bullets | 18 | 2.6 / 5.5 | 0.9 / 1.9 | 0.002 / 0.054 / 0.123 / 0.035 / 0.070 / 0.054 / 0.123 |  | **yes** |
| handle_flask, handle_flask_full, handle_hover_ball, handle_hover_ball_invisible ... | 88 | 17.1 / 33.9 | 4.2 / 8.9 | 0.452 / 0.759 / 0.644 / 0.332 / 0.692 / 0.759 / 0.644 | L43AD, handle_flask, handle_flask_full ... |  |
| make_firing_erratic_at_low_energy | 17 | 2.5 / 3.7 | 0.9 / 1.4 | 0.073 / 0.086 / 0.123 / 0.124 / 0.096 / 0.086 / 0.123 |  | **yes** |
| handle_coronium_crystal, handle_coronium_boulder, no_explosion, coronium_on_player ... | 51 | 14.8 / 9.6 | 4.5 / 2.9 | 0.000 / 0.203 / 0.131 / 0.000 / 0.162 / 0.203 / 0.131 | handle_coronium_boulder, handle_coronium_crystal | **yes** |
| o_c22, handle_bird_red, handle_bird_invisible, handle_bird ... | 192 | 24.9 / 57.9 | 6.6 / 15.4 | 0.292 / 0.329 / 0.658 / 0.477 / 0.422 / 0.329 / 0.658 | handle_bird, handle_bird_invisible, handle_bird_red ... |  |
| take_damage, no_daze, no_protection_suit, suit_working ... | 112 | 11.2 / 21.8 | 4.2 / 8.3 | 0.090 / 0.100 / 0.206 / 0.069 / 0.100 / 0.100 / 0.206 |  |  |
| handle_worm | 12 | 1.7 / 2.2 | 0.6 / 0.8 | 0.000 / 0.060 / 0.076 / 0.000 / 0.048 / 0.060 / 0.076 | handle_worm | **yes** |
| o_b24, door_palettes, o_b16, handle_maggot ... | 189 | 29.7 / 39.3 | 8.8 / 11.6 | 0.078 / 0.145 / 0.187 / 0.617 / 0.144 / 0.145 / 0.187 | handle_maggot |  |
| handle_explosion_type_00 | 23 | 4.6 / 5.9 | 1.1 / 1.4 | 0.003 / 0.210 / 0.267 / 0.519 / 0.179 / 0.210 / 0.267 | handle_explosion_type_00 | **yes** |
| count_objects_of_type_a_in_stack | 9 | 1.0 / 2.7 | 0.2 / 0.6 | 0.001 / 0.029 / 0.076 / 0.102 / 0.058 / 0.029 / 0.076 |  |  |
| mark_this_object_for_removal | 10 | 1.0 / 3.6 | 0.2 / 0.7 | 0.003 / 0.022 / 0.082 / 0.070 / 0.048 / 0.022 / 0.082 |  |  |
| store_velocities_in_stack | 11 | 0.5 / 2.6 | 0.2 / 0.8 | 0.004 / 0.013 / 0.065 / 0.044 / 0.036 / 0.013 / 0.065 |  |  |
| fire_weapon, fire_icer, fire_pistol, reduce_weapon_energy ... | 95 | 7.1 / 14.6 | 2.8 / 5.7 | 0.078 / 0.097 / 0.133 / 0.192 / 0.100 / 0.097 / 0.133 |  |  |
| can_we_pick_up_object | 12 | 1.9 / 2.1 | 0.5 / 0.6 | 0.020 / 0.068 / 0.076 / 0.004 / 0.049 / 0.068 / 0.076 |  |  |
| enemy_fire_velocity_calculation, create_child_object | 199 | 8.2 / 38.7 | 2.8 / 13.3 | 0.031 / 0.044 / 0.198 / 0.406 / 0.104 / 0.044 / 0.198 |  |  |
| change_angle_if_wall_collision | 11 | 0.5 / 2.5 | 0.1 / 0.6 | 0.000 / 0.017 / 0.087 / 0.000 / 0.033 / 0.017 / 0.087 |  |  |
| setup_bullet_velocities, setup_bullet_velocities_with_velocities | 39 | 2.2 / 9.3 | 0.5 / 2.1 | 0.018 / 0.017 / 0.073 / 0.064 / 0.040 / 0.017 / 0.073 |  |  |
| handle_fluffy, handle_active_grenade, grenade_still_active, grenade_still_ticking | 158 | 19.1 / 21.6 | 5.4 / 6.1 | 0.111 / 0.112 / 0.157 / 0.083 / 0.135 / 0.112 / 0.157 | handle_active_grenade, handle_fluffy |  |
| handle_frogman_red, handle_frogman_cyan, handle_frogman_green, not_touching_player ... | 109 | 5.8 / 12.6 | 2.2 / 4.4 | 0.078 / 0.145 / 0.217 / 0.617 / 0.153 / 0.145 / 0.217 | handle_frogman_cyan, handle_frogman_green, handle_frogman_red ... |  |
| get_object_x_y_to_tx_ty | 250 | 23.6 / 47.2 | 4.9 / 10.1 | 0.440 / 0.250 / 0.577 / 0.698 / 0.424 / 0.250 / 0.577 |  |  |
| zero_velocities | 7 | 0.5 / 1.1 | 0.1 / 0.3 | 0.014 / 0.018 / 0.041 / 0.029 / 0.026 / 0.018 / 0.041 |  |  |
| o_b8b | 23 | 1.9 / 1.9 | 0.6 / 0.6 | 0.027 / 0.029 / 0.030 / 0.011 / 0.029 / 0.029 / 0.030 |  |  |
| handle_remote_control, handle_energy_capsule, handle_destinator, handle_giant_wall | 88 | 8.0 / 8.1 | 2.3 / 2.3 | 0.224 / 0.282 / 0.280 / 1.123 / 0.255 / 0.282 / 0.280 | handle_destinator, handle_energy_capsule, handle_giant_wall ... |  |
| switch_effects_table, handle_switch, switch_not_pressed, can_object_trigger_switch ... | 195 | 11.5 / 16.7 | 3.6 / 5.2 | 0.387 / 0.126 / 0.204 / 0.387 / 0.226 / 0.126 / 0.204 | handle_switch |  |
| o_b7 | 37 | 2.7 / 2.5 | 0.9 / 0.8 | 0.016 / 0.047 / 0.044 / 0.070 / 0.045 / 0.047 / 0.044 |  |  |
| set_object_velocities | 11 | 0.7 / 0.8 | 0.2 / 0.2 | 0.013 / 0.017 / 0.022 / 0.046 / 0.019 / 0.017 / 0.022 |  |  |
| keep_within_range, keep_within_range_rts | 24 | 1.4 / 2.1 | 0.3 / 0.5 | 0.010 / 0.026 / 0.040 / 0.081 / 0.033 / 0.026 / 0.040 |  |  |
| o_y23 | 10 | 0.1 / 0.9 | 0.0 / 0.3 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.003 / 0.026 |  |  |
| o_b14 | 30 | 1.8 / 1.9 | 0.5 / 0.5 | 0.000 / 0.023 / 0.024 / 0.000 / 0.010 / 0.023 / 0.024 | p_sx_4E23 |  |
| o_y10 | 20 | 0.6 / 0.9 | 0.3 / 0.4 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.013 / 0.018 |  |  |
| handle_engine_thruster, turn_thruster_off | 101 | 2.3 / 6.1 | 0.7 / 2.0 | 0.308 / 0.048 / 0.037 / 0.084 / 0.039 / 0.048 / 0.037 | handle_engine_thruster, p_sx_4C1D |  |
| handle_red_bullet | 7 | 0.0 / 0.3 | 0.0 / 0.2 | 0.000 / 0.000 / 0.024 / 0.000 / 0.010 / 0.000 / 0.024 | handle_red_bullet |  |
| mark_stack_object_as_teleporting | 14 | 0.6 / 0.6 | 0.2 / 0.2 | 0.013 / 0.013 / 0.013 / 0.000 / 0.013 / 0.013 / 0.013 |  |  |
| handle_nest | 100 | 3.9 / 7.2 | 0.9 / 1.8 | 0.133 / 0.103 / 0.114 / 0.000 / 0.071 / 0.103 / 0.114 | handle_nest |  |
| enemy_fire, in_enemy_fire | 63 | 0.9 / 4.2 | 0.2 / 1.2 | 0.004 / 0.005 / 0.025 / 0.051 / 0.013 / 0.005 / 0.025 |  |  |
| handle_explosion_type_40, handle_explosion_type_c0, explode_object, explode_without_sound ... | 47 | 0.5 / 3.2 | 0.1 / 0.9 | 0.003 / 0.009 / 0.054 / 0.032 / 0.027 / 0.009 / 0.054 | handle_explosion_type_40, handle_explosion_type_c0 |  |
| o_b12 | 31 | 1.1 / 1.1 | 0.4 / 0.4 | 0.016 / 0.016 / 0.016 / 0.003 / 0.016 / 0.016 / 0.016 |  |  |
| o_b17 | 24 | 0.6 / 1.2 | 0.2 / 0.3 | 0.000 / 0.010 / 0.020 / 0.030 / 0.016 / 0.010 / 0.020 |  |  |
| o_b20 | 20 | 0.2 / 1.1 | 0.1 / 0.3 | 0.000 / 0.003 / 0.019 / 0.006 / 0.007 / 0.003 / 0.019 |  |  |
| handle_background_object_from_data | 16 | 0.2 / 0.7 | 0.1 / 0.2 | 0.000 / 0.009 / 0.032 / 0.003 / 0.016 / 0.009 / 0.032 | handle_background_object_from_data |  |
| o_y24, q_y24 | 17 | 0.0 / 1.1 | 0.0 / 0.3 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.021 |  |  |
| o_y04 | 41 | 0.7 / 1.8 | 0.2 / 0.6 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.006 / 0.020 |  |  |
| o_y05 | 12 | 0.2 / 0.5 | 0.1 / 0.2 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.008 / 0.018 |  |  |
| o_y03 | 19 | 0.5 / 1.0 | 0.1 / 0.3 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.007 / 0.014 |  |  |
| o_y07, no_target_27e7, no_second_find, no_absorb_find ... | 76 | 1.7 / 3.5 | 0.5 / 1.0 | 0.005 / 0.012 / 0.022 / 0.005 / 0.013 / 0.012 / 0.022 |  |  |
| reset_gun_aim, raise_gun_aim, lower_gun_aim, display_gun_particles ... | 46 | 0.8 / 2.7 | 0.2 / 0.6 | 0.012 / 0.017 / 0.056 / 0.075 / 0.028 / 0.017 / 0.056 |  |  |
| o_b11 | 31 | 0.2 / 1.3 | 0.1 / 0.4 | 0.002 / 0.004 / 0.023 / 0.017 / 0.009 / 0.004 / 0.023 |  |  |
| o_b5 | 38 | 1.2 / 0.4 | 0.6 / 0.2 | 0.015 / 0.033 / 0.010 / 0.005 / 0.006 / 0.033 / 0.010 |  |  |
| o_y09, not_player4 | 20 | 0.5 / 0.5 | 0.2 / 0.2 | 0.014 / 0.015 / 0.015 / 0.006 / 0.014 / 0.015 / 0.015 |  |  |
| o_b9 | 28 | 0.3 / 1.4 | 0.1 / 0.3 | 0.000 / 0.004 / 0.017 / 0.003 / 0.007 / 0.004 / 0.017 |  |  |
| handle_tracer_bullet | 13 | 0.0 / 0.6 | 0.0 / 0.2 | 0.000 / 0.000 / 0.029 / 0.000 / 0.016 / 0.000 / 0.029 | handle_tracer_bullet |  |
| pick_up_object, drop_object, throw_object | 82 | 2.1 / 2.3 | 0.5 / 0.6 | 0.021 / 0.066 / 0.072 / 0.004 / 0.047 / 0.066 / 0.072 |  |  |
| handle_red_slime, no_red_drop, no_red_drop2 | 60 | 0.9 / 1.0 | 0.4 / 0.4 | 0.000 / 0.013 / 0.014 / 0.000 / 0.005 / 0.013 / 0.014 | handle_red_slime |  |
| o_b2 | 69 | 1.4 / 1.7 | 0.4 / 0.4 | 0.012 / 0.019 / 0.022 / 0.007 / 0.016 / 0.019 / 0.022 |  |  |
| flash_palette, flash_palette_eor | 14 | 0.0 / 0.4 | 0.0 / 0.1 | 0.000 / 0.000 / 0.009 / 0.975 / 0.008 / 0.000 / 0.009 |  |  |
| o_y06, dws_wn, leave_supporting | 49 | 1.7 / 0.0 | 0.9 / 0.0 | 0.000 / 0.052 / 0.000 / 0.069 / 0.027 / 0.052 / 0.000 |  |  |
| o_b6a | 25 | 0.3 / 0.5 | 0.1 / 0.1 | 0.000 / 0.011 / 0.018 / 0.095 / 0.017 / 0.011 / 0.018 |  |  |
| o_b23 | 23 | 0.1 / 0.4 | 0.0 / 0.1 | 0.003 / 0.003 / 0.009 / 0.015 / 0.005 / 0.003 / 0.009 |  |  |
| o_b1 | 94 | 0.9 / 1.1 | 0.4 / 0.5 | 0.011 / 0.018 / 0.023 / 0.022 / 0.021 / 0.018 / 0.023 |  |  |
| handle_gargoyle | 27 | 0.0 / 0.5 | 0.0 / 0.2 | 0.000 / 0.000 / 0.014 / 0.032 / 0.019 / 0.000 / 0.014 | handle_gargoyle |  |
| o_b19 | 21 | 0.2 / 0.3 | 0.1 / 0.1 | 0.000 / 0.004 / 0.005 / 0.052 / 0.005 / 0.004 / 0.005 |  |  |
| o_c39 | 15 | 0.0 / 0.3 | 0.0 / 0.1 | 0.000 / 0.000 / 0.006 / 0.003 / 0.002 / 0.000 / 0.006 |  |  |
| swap_direction | 7 | 0.1 / 0.1 | 0.0 / 0.0 | 0.003 / 0.003 / 0.005 / 0.006 / 0.005 / 0.003 / 0.005 |  |  |
| do_wind_motion_hot | 23 | 0.6 / 0.0 | 0.2 / 0.0 | 0.192 / 0.011 / 0.000 / 0.059 / 0.000 / 0.011 / 0.000 |  |  |
| o_b3 | 37 | 1.0 / 0.0 | 0.3 / 0.0 | 0.250 / 0.013 / 0.000 / 0.064 / 0.001 / 0.013 / 0.000 |  |  |
| elk_ssk_blk | 16 | 0.1 / 0.2 | 0.0 / 0.0 | 0.001 / 0.002 / 0.003 / 0.001 / 0.002 / 0.002 / 0.003 |  |  |
| mark_stack_object_for_removal | 9 | 0.1 / 0.1 | 0.0 / 0.0 | 0.000 / 0.002 / 0.002 / 0.000 / 0.002 / 0.002 / 0.002 |  |  |
| o_c37 | 22 | 0.1 / 0.2 | 0.0 / 0.1 | 0.003 / 0.001 / 0.005 / 0.006 / 0.003 / 0.001 / 0.005 |  |  |
| o_y20, q_y20 | 29 | 0.1 / 0.3 | 0.0 / 0.1 | 0.000 / 0.001 / 0.003 / 0.001 / 0.002 / 0.001 / 0.003 | p_sx_3E33, p_sx_3E3E |  |
| o_b22 | 16 | 0.1 / 0.1 | 0.0 / 0.0 | 0.000 / 0.002 / 0.003 / 0.001 / 0.002 / 0.002 / 0.003 |  |  |
| o_c23, o_b15a | 66 | 0.0 / 0.4 | 0.0 / 0.1 | 0.000 / 0.001 / 0.004 / 0.000 / 0.001 / 0.001 / 0.004 |  |  |
| store_object, store_object_five_pockets, pocket_object, actually_retrieve_object | 113 | 0.5 / 0.4 | 0.2 / 0.2 | 0.003 / 0.006 / 0.004 / 0.001 / 0.007 / 0.006 / 0.004 |  |  |
| teleport_player, mark_this_object_as_teleporting | 50 | 0.2 / 0.2 | 0.1 / 0.1 | 0.001 / 0.002 / 0.003 / 0.007 / 0.002 / 0.002 / 0.003 |  |  |
| fireball_palettes, o_c21 | 47 | 0.0 / 0.3 | 0.0 / 0.1 | 0.000 / 0.000 / 0.003 / 0.000 / 0.001 / 0.000 / 0.003 |  |  |
| o_c30c | 16 | 0.0 / 0.1 | 0.0 / 0.0 | 0.000 / 0.000 / 0.002 / 0.004 / 0.003 / 0.000 / 0.002 |  |  |
| retrieve_object | 7 | 0.0 / 0.0 | 0.0 / 0.0 | 0.001 / 0.001 / 0.001 / 0.000 / 0.001 / 0.001 / 0.001 |  |  |
| o_c24 | 36 | 0.0 / 0.1 | 0.0 / 0.0 | 0.000 / 0.002 / 0.002 / 0.000 / 0.005 / 0.002 / 0.002 |  |  |
| scroll_viewpoint, store_teleport, fix_teleport_last | 77 | 0.2 / 0.2 | 0.1 / 0.1 | 0.001 / 0.002 / 0.002 / 0.003 / 0.002 / 0.002 / 0.002 |  |  |
| accelerate_object | 168 | 0.0 / 0.5 | 0.0 / 0.2 | 0.000 / 0.000 / 0.003 / 0.000 / 0.001 / 0.000 / 0.003 |  |  |
| o_y22 | 21 | 0.0 / 0.1 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.002 |  |  |
| store_stack_pointer_and_pull_in_tertiary_object | 8 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.001 / 0.001 / 0.003 / 0.000 / 0.001 / 0.001 |  |  |
| o_y08 | 21 | 0.0 / 0.1 | 0.0 / 0.0 | 0.000 / 0.000 / 0.001 / 0.002 / 0.001 / 0.000 / 0.001 |  |  |
| generate_lightning, add_weapon_discharge, add_weapon_discharge_y_velocity | 9 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.002 / 0.004 / 0.003 / 0.000 / 0.002 |  |  |
| o_c35 | 25 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.001 / 0.001 / 0.000 / 0.000 / 0.001 / 0.001 |  |  |
| o_b10 | 27 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.001 / 0.001 / 0.000 / 0.001 / 0.001 / 0.001 |  |  |
| clawed_robot_minimum_energy_lookup, o_c28a | 22 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.001 / 0.004 / 0.001 / 0.000 / 0.001 |  |  |
| o_c32 | 21 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| unused_object_handler | 87 | 0.0 / 0.1 | 0.0 / 0.0 | 0.000 / 0.000 / 0.003 / 0.000 / 0.004 / 0.000 / 0.003 | unused_object_handler |  |
| o_y01 | 21 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| handle_cannonball | 3 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 | handle_cannonball |  |
| handle_death_ball_blue | 3 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 | handle_death_ball_blue |  |
| o_b18, bullet_particle_colour_table, handle_crew_member, crew_pal_go ... | 200 | 0.1 / 0.1 | 0.0 / 0.0 | 0.000 / 0.001 / 0.002 / 0.000 / 0.001 / 0.001 / 0.002 | handle_crew_member, handle_triax |  |
| o_b4 | 38 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| flash_screen_background | 5 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| o_c20a | 18 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 | p_sx_4328 |  |
| change_to_weapon, transfer_energy | 70 | 0.0 / 0.0 | 0.0 / 0.0 | 0.001 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| toggle_door_locked_state | 44 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| o_b13 | 33 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| o_c20b, handle_maggot_machine | 92 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.012 / 0.000 / 0.000 / 0.000 | handle_maggot_machine |  |
| o_y30, pk_age | 20 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| reduce_weapon_energy_high | 12 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 |  |  |
| o_c12a | 38 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.012 / 0.000 / 0.000 / 0.000 |  |  |
| handle_mysterious_weapon, handle_green_slime, unfed_slime, handle_yellow_ball | 114 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 | handle_green_slime, handle_mysterious_weapon, handle_yellow_ball ... |  |
| handle_chatter_active, no_enemies_for_chatter, no_chatter_song, no_whistle2 | 61 | 0.0 / 0.0 | 0.0 / 0.0 | 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 / 0.000 | handle_chatter_active |  |
