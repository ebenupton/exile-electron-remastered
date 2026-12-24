# Dead scratch: bytes the state gates leave out, and the proof for each

The user's ruling (2026-12-22), on patches that leave scratch zero-page bytes different from the reference: "yes do that please; and look for
other opportunities to do the same sort of thing". The rules it is done under: a proof per byte (a read-before-write run over the whole
recording, B2 and B4, and a static argument); an explicit minimal list; the check rides on the whole-recording gate; each patch its own,
marked "state identical but for dead scratch".

## The check
- `gate/dead-scratch.txt`: the list. `gate/h/tracecmp.mjs` (posab, tn, proofs) and `gate/h/elkrun.mjs` (whole) leave out these bytes and no others.
- `gate/taint/mktaint.sh`: the timing-neutral emulator with a taint on main-memory bytes: at EVERY sample of the trace (process_keys) every
  listed byte is tainted, whether it differs or not; a write clears it; a read before the next write is a FAULT. Reads are the ones an
  instruction means (effective addresses from the registers), not the 6502's dummy bus reads. Any read of a listed byte with I set is a
  fault, tainted or not, so an interrupt between a fetch and its write cannot hide one.
- `bench/tn.sh NAME v` runs it over the 115,570 loops (the same run that makes the gated trace); `gate/taint/taint.sh NAME pos` over the 112
  underground and 30 endgame positions. Both check the number of samples, so a run that stops short fails.
- Why it is enough: at each sample every byte but the listed ones equals the reference's; no listed byte is read before it is written; so the
  next loop runs as the reference's, and so on by induction, for every run checked. The static argument covers what was not run.
- **The check checked** (2026-12-22): a build with `BIT map_address` and `LDX map_address_high-&1F,Y` put at process_keys: caught at both addresses in 142 of
  142 positions. It had already caught a real one: P52's first form left `angle` (&B5) stale, which the particles' requests, the next suck and
  `create_bullet_particle_trail` read: that byte is now kept exact, and is not on the list.

## The search for more (`tools/deadstores.py`)
The same emulator's `dead` command follows every store to the next read or write of its byte. Stores overwritten unread at least 98% of the
time are listed by cost. It only says where to look: two that read "100.0% dead" were live by the static check and were left alone:
`square_orientation` in the wall lookups' quick way (an object emerging from the map reads the last one), `wall_collision_angle`
(read when the man has hit nothing).

## P52 `suck-tests-before-los` (worst-ten finding 1)
In a suck or a blow, the angle, the weight and "fixed and not to be damaged" are tested before the line of sight is walked; the line is walked
only for an object they accept. All are functions of values known before it. `angle` is kept exact: the suck's last live slot has its
line walked even if rejected (unless `sucking_angle_modifier` is 0, when it cannot matter), and a blocked line gives `angle` back as it was.

| byte | why it differs | who reads it, and the write before |
|---|---|---|
| &24 `object_static` | the last object's test now runs for objects the line of sight used to reject | only the suck's two `BIT`s, each after the `STA` of the same turn (P52 made the `ROR` an `STA`: nothing is read of the old value) |
| &0F `f3_xy`, &10 `f2_xy` | squares not looked up | `calculate_background` alone, after its own stores, in line |
| &A4, &A5 `map_address` | the same | `rd_map` alone, reached only by the `JMP` after both stores |
| &BE `new_object_type_pointer` | the same | the handlers of background types 0-8 and `o_y04`; types below 9 always go through `bg_have`, which writes it (`lookup_for_unmatched_hash` gives only sprites &13 and up, which run no handler); an emerging object writes it first (`p_ob1_L269F`) |

## P53 `unread-stores`
Stores no path reads before the next write, found by `tools/deadstores.py`, each checked by hand; 34 game-bank bytes.

| byte | store removed | who reads it, and the write before |
|---|---|---|
| &3F `this_object_target_old` | `process_object` | **nothing**: no instruction in any bank names it |
| &A0 `zp_various_a0` | `L2FC1` (the compare's operand has the value) | `in_enemy_fire`, `do_momentum_exchange` and what it calls, the suck, `in_find_nearest_object`: each after its own store in the same routine |
| &AB | `p_lg_cwo_next`, `collision_width_loop_done` | `p_ob2_L15B8` and the supporting-object scan: each after its own store |
| &98 | `p_lb3`, `sup_j0` | `L2A8C` / `sup_b2` after `L2A8C`'s store; `play_sound_out2` after `play_sound`'s |
| &A2 `zp_various_a2` | `csl1_nd7`, `csr_sub` | the right-hand side, after its own store at its start; every other user after its own |
| &BD `new_object_data_pointer` | the three quick ways of the wall lookup | the handlers and the slow way, after `determine_background`'s or `gw_slow`'s store; an emerging object writes it first |
| &26 `copy_of_stack_pointer` | `no_background_object` (`TSX`, `STX`) | `restore_stack_pointer`, reached only inside a handler, after `handle_background_object`'s own store, or after `store_stack_pointer_and_pull_in_tertiary_object`'s (the byte was already left out: a stack pointer) |

**One was wrong.** P53 also dropped the store of &13 `this_object_timer_old`, on the ground that no instruction names it, and the 142 positions agreed (0 faults
in 38,860 samples, the trace identical). The whole recording's run did not: 664 faults, the first after sample 2: `spr/pl.6502` `tpr_loop`, the teleport
shrink, reads it for an object's old image as `this_object_timer,Y` with Y = 1. P57 stores it again, and it is off the list. The lesson is in the
method now: a search by name is not a static argument. `gate/taint/indexed.py` lists every indexed read, in any bank, whose base is 1 to 8 below a
listed byte. The 20 there are, and why none reaches one:

| read | index | reaches |
|---|---|---|
| `L1CAB`: `&0A,X`, `&0B,X` | X = 2, 0 (two `DEX` a turn) | &0A-&0D |
| `process_collision_velocities`, `L2BE0`, `L2BE5`: `&A0,X`, `&A2,X` | X = 0, 1 (set by `LDX #1`, `BEQ` on the `DEX`) | &A0-&A3: after `do_momentum_exchange`'s own stores of &A0 and &A2 |
| `L400F` and `add_to_mushroom_daze`: `&BA,X` and below | X = the mushroom's flavour, 0 or 1 | &BA, &BB |
| `L42DB`: `&37,X` | X = `timer_2` AND 2 | &37, &39 |
| `los_dir`, `p_ob8b_L1C20`: `&3A,X` | X = 2, 0 | &3A, &3C |
| `o_y03`: `&95,X` | X = 0, 2 (`ASL` of 0 or 1) | &95, &97 |

## Dropped
- **Finding 25** (random wind leaves before its division): `angle` (&B5) would be left stale, and it is live: `create_bullet_particle_trail` reads and turns it,
  and the particle kinds that take the caller's angle get it from the request. No static argument, so no patch (W01 forgoes 2,775 cycles).
- **Finding 25, guarded** (round four; the coordinator's reading, checked: the test needs only the larger of the two speeds, and only `angle` goes stale; a bullet
  that explodes before `move_bullet`'s calculation, and a suck, read it). Counted at `do_wind_motion` over the 108 windows: 5,686 calls, 2,127 rejected by the test: 0.13 a
  loop; the division is about 90 cycles (`velocity_signs` is real state and must be made either way): **12 cycles a loop at most, 0.03%**, in 24 windows of 108. By type:
  &35 (engine fire) 3,801 calls, 1,493 rejected; hover ball 699 / 189; the man 541 / 193; the rest under 160 each. A guard for &35 alone nets about 6 cycles a loop and
  needs 30 to 50 game-bank bytes, which are worth 5 to 9 at the margin. Dropped: it does not pay for itself.
- `square_orientation` in the wall lookups' quick ways, `wall_collision_angle` in `process_object`: live, as above.

## Round eight's (2026-12-24)
Found by the window grind's readers, each with its search of all five banks (build/stage/night/out/, the report named); every one is in the taint run, whole recording and positions. The state compare at once refused one claim (P61's first form took
&7B to &7E for unread: L2B51's loop runs X = 6, 4, 2 AND 0) and one byte never listed.

| byte | patch | why it differs | who reads it, and the write before |
|---|---|---|---|
| &7B `support_delta_x_low` | P61 (g1d) | made only for a pair that collides | L2B51's loop, after p_dws_dl's store just before it; the angle's halving, after its own |
| &9A `zp_various_9a` | P63 (g1d) | the height's quarter only in water | the water's loop, after its store; `play_sound_out2` and the switches after their own |
| &9D `zp_various_9d` | P67 (g1b) | the object's speed worked out for one in four | everyone after a store of his own; the wall routine writes it on every way |
| &9F | P67 | the gravity flags fetched once | each reader after its own store |
| &2C `object_affected_by_gravity` | P67 | gone: the type's weight is tested | nothing |
| &44, &46 the old velocities | P67 | read from the object's slot instead | nothing (their two readers take the slot's) |
| &13 the old timer | P67 | stored only for a teleporting object | the teleport shrink (Y = 1), for such an object alone: P57 |
| &72 the old flipping flags | P67 | stored only for an object that may be plotted | the plot logic, after p_po_sp's store |
| &00 `square_is_mapped_data` | P68 (g1a) | the wall lookups do not store it | the stars and dbg_post, after determine_background's store |
| &AF `strip_length` | P70 (g1a) | gone | nothing |
| **&31 bits 0-6** `player_crawling` | P67 | they held other objects' collisions, shifted down | shifted and OR-ed, never tested: every test is of bit 7 (BIT / BMI, BPL). Listed as `31:7f`: **bit 7 is still compared.** Proof run: a build that puts random bits there (timer EOR loop) differs from the reference in &31 alone, 112 positions |
