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
| &13 `this_object_timer_old` | `process_object` | **nothing** |
| &A0 `zp_various_a0` | `L2FC1` (the compare's operand has the value) | `in_enemy_fire`, `do_momentum_exchange` and what it calls, the suck, `in_find_nearest_object`: each after its own store in the same routine |
| &AB | `p_lg_cwo_next`, `collision_width_loop_done` | `p_ob2_L15B8` and the supporting-object scan: each after its own store |
| &98 | `p_lb3`, `sup_j0` | `L2A8C` / `sup_b2` after `L2A8C`'s store; `play_sound_out2` after `play_sound`'s |
| &A2 `zp_various_a2` | `csl1_nd7`, `csr_sub` | the right-hand side, after its own store at its start; every other user after its own |
| &BD `new_object_data_pointer` | the three quick ways of the wall lookup | the handlers and the slow way, after `determine_background`'s or `gw_slow`'s store; an emerging object writes it first |
| &26 `copy_of_stack_pointer` | `no_background_object` (`TSX`, `STX`) | `restore_stack_pointer`, reached only inside a handler, after `handle_background_object`'s own store, or after `store_stack_pointer_and_pull_in_tertiary_object`'s (the byte was already left out: a stack pointer) |

Taint: 0 faults for all of these together on the 142 positions (38,860 samples); the whole recording: with the gate's run on the final build.

## Dropped
- **Finding 25** (random wind leaves before its division): `angle` (&B5) would be left stale, and it is live: `create_bullet_particle_trail` reads and turns it,
  and the particle kinds that take the caller's angle get it from the request. No static argument, so no patch (W01 forgoes 2,775 cycles).
- `square_orientation` in the wall lookups' quick ways, `wall_collision_angle` in `process_object`: live, as above.
