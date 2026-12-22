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

So placement is near its optimum, and the climb stops after one round: a second would gain less than the measurement's noise. What pays now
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
