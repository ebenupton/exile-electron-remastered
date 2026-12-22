# The byte budget: what a byte is worth, and the placement climb

The user's rulings (2026-12-22): "You should be able to run the trade autonomously. Bytes for cycles, cycles for bytes, focus on the heavy scenes."
and "Relax all code placement constraints and hill climb". This is the ranking, what moved each way, and what each move measured.

## The model (`tools/climb.py`, fed by `bench/prof.sh` and `tools/climb_prof.py`)
- Units: the blocks of `game/streams.py`; blocks tied by a branch or a fall-through move together (346 clusters, 221 free to move).
- Cost of a block in main memory: over its instructions, executions x (cycles all at 1 MHz - cycles in the bank), from bus cycles and slow accesses.
  Checked against the measured cycles of the bank's code: **0.992** of them.
- Calls between the game bank and main memory cost nothing beyond the clock: game code sees both. So the problem is a knapsack, and dynamic
  programming gives its exact optimum: no annealing, no restarts.
- Objective: worst windows 0.6, the heaviest quarter of the windows 0.3, random windows 0.1. **Held out**: picked on every other window and
  scored on the rest.

## What a byte is worth (cycles a loop, heavy scenes), and so where the ceiling is
| budget | at the margin | the most that is left in it |
|---|---|---|
| game bank / main memory | 0.1 to 0.2 a byte | everything in main memory costs 191 cycles a loop; the exact optimum gains **39** (33 on the held-out windows); with every block cut free of its neighbours 99, with every instruction 173: 0.1% to 0.4% of a loop |
| hot bank's images | 1.6 a byte for the first 100 (own worst 1%), then none | the pick stops at the table's 127 images 200 bytes on; what stays on the sheet is one 12 x 19 sprite in 14 palettes and ways (247 bytes each) and images over a page |
| bank crossings | - | 5.2 plots a loop in the worst windows x 44 cycles = 230 (0.5%), nearly all of which must reach the hot bank anyway |

So placement is near its optimum, and the climb stopped after one round: re-profiled on the code after P56, a second one gains 3.4 cycles a loop on
the windows it is picked on and **-0.9 on the held-out ones**. What pays now
is code that does less, not code that sits elsewhere.

## Round 1 (P55, E39): what moved
- **Into the game bank** (275 bytes): `pull_objects_in_from_tertiary_stack` and its other entry (81; P50 had moved it out), the suck's far-object
  reject and its set-up (175: P45, P52), `set_object_x_y_tx_ty_to_square_x_y` (19).
- **Out to main memory** (260): `move_object` and its siblings (80), the coronium crystal's and boulder's handlers (51), `teleport_object_near_player`,
  `chatter_subroutine`, `handle_chatter_inactive` (43), `handle_explosion_type_00` (23), `does_it_collide_with_bullets` (18), `do_we_have_a_target` (16),
  `handle_worm` (12), six of 1 to 5 bytes.
- **Out of the hot bank** (100): `mx_go`'s turn of the man's block between his palettes, which runs twice in 101,301 loops of the playthrough, to main
  memory, and its 64-byte table replaced by arithmetic (`hot/pot.6502`; `hot/mxtest.py`: 0 wrong). **Into it**: 7 images for 3 (121 -> 125).
- Measured on P54 + E38: windows 3.006 / 4.673 -> 3.003 / 4.665 (-0.08% / -0.17%), own worst 1% +0.00%, 0.1% -1.01%; ten loops 93 -> 92 fields, logic
  -0.24%; posab 0 of 112.

## Earlier trades, by the same rule
P42-P44 (215 bytes out for 0.01% of the ten loops' logic) and P50 (150 out) paid for P45-P47 (43 bytes: -1.35%), E32 (250: with E33 -0.28% / -0.39%) and E37
(30: -0.14%); P53 gave 34 bytes back and cycles with them.
Dropped: the plot logic's teleport shrink to main memory (80 spr bytes that nothing needs); PF_TV = 12 (the window's catch-up left later: -0.12% mean, but
the ten loops 93 -> 95 fields, 0.1% +1.01%, and more scroll lag).

## The object handlers now in main memory (`python3 tools/coldhandlers.py PROFILED NOW`)
Placement no longer favours handlers (the ruling above); these are the ones left out of the bank, for the record. "Extra cycles a call" is what the 1 MHz
clock adds each time one runs: measured over the 108 windows, or, for one that never ran there, at most (every instruction of the group once).
A loop has about 40,000 cycles of the game's own work in the worst windows, so the dearest, 158, is 0.4% of one for each such object awake.

| handlers (one linked group a row) | bytes | calls a loop, worst / random windows | extra cycles a call |
|---|---|---|---|
| `handle_active_grenade`, `handle_fluffy` | 158 | 0.182 / 0.112 | 158 |
| `handle_bird`, `handle_bird_invisible`, `handle_bird_red`, `handle_mushroom_ball` | 149 | 0.627 / 0.335 | 158 |
| `handle_maggot` | 134 | 0.121 / 0.085 | 105 |
| `handle_green_slime`, `handle_mysterious_weapon`, `handle_yellow_ball` | 114 | 0.000 / 0.000 | at most 112 (never ran) |
| `handle_frogman_cyan`, `handle_frogman_green`, `handle_frogman_red` | 109 | 0.023 / 0.000 | 108 |
| `handle_engine_thruster` | 101 | 0.047 / 0.048 | 38 |
| `handle_nest` | 100 | 0.069 / 0.048 | 26 |
| `handle_maggot_machine` | 92 | 0.000 / 0.000 | at most 156 (never ran) |
| `handle_triax` | 91 | 0.000 / 0.000 | at most 92 (never ran) |
| `handle_destinator`, `handle_energy_capsule`, `handle_giant_wall`, `handle_remote_control` | 88 | 0.210 / 0.283 | 107 |
| `handle_crew_member` | 84 | 0.000 / 0.000 | at most 86 (never ran) |
| `handle_background_door`, `handle_background_stone_door` | 63 | 0.169 / 0.059 | 76 |
| `handle_red_slime` | 60 | 0.007 / 0.013 | 28 |
| `handle_hover_ball`, `handle_hover_ball_invisible` | 52 | 0.338 / 0.014 | 24 |
| `handle_coronium_boulder`, `handle_coronium_crystal` | 51 | 0.179 / 0.203 | 23 |
| `handle_chatter_active` | 49 | 0.000 / 0.000 | at most 46 (never ran) |
| `handle_explosion_type_40`, `handle_explosion_type_c0` | 47 | 0.003 / 0.000 | 67 |
| `handle_chatter_inactive` | 43 | 0.080 / 0.047 | 35 |
| `handle_switch` | 43 | 0.249 / 0.126 | 17 |
| `handle_flask`, `handle_flask_full` | 36 | 0.200 / 0.318 | 35 |
| `handle_gargoyle` | 27 | 0.025 / 0.000 | 13 |
| `handle_explosion_type_00` | 23 | 0.266 / 0.210 | 7 |
| `handle_background_object_from_data` | 16 | 0.035 / 0.009 | 9 |
| `handle_tracer_bullet` | 13 | 0.005 / 0.000 | 13 |
| `handle_worm` | 12 | 0.060 / 0.060 | 12 |
| `handle_red_bullet` | 7 | 0.030 / 0.000 | 7 |
| `handle_cannonball` | 3 | 0.000 / 0.000 | 3 |
| `handle_death_ball_blue` | 3 | 0.000 / 0.000 | 3 |
| `handle_explosion_type_80` | 3 | 0.007 / 0.001 | 3 |

45 handler entries in 29 groups, 1771 bytes.

P56 moved the doors' handlers out (9 cycles a loop in the worst windows) for the line of sight's kept start square (own worst 1% -1.49%).
