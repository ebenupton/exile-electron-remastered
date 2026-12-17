# The Electron port's engine API: layers, entry points, the changes to Exile, and clipping

Reference for the "min" port as installed by section 43 of `docs/minimal-port-plan.md` (interrupt-context sprite drawing,
design D1, `tree-22`; installed 2026-12-05 by `build/min/stage/s47/install-22.sh`), with the sprite bank's byte grind of
sections 44-45 (s48 batches 1 and 2, installed 2026-12-05 by `build/min/stage/s48/install.sh w5f 1`, `w6f 2`), and the sound
effects' driver of section 47 (sfx, installed 2026-12-05 by `build/min/stage/sfx/install.sh s8`; section 2.10 here), and the background flash, the earthquake's shudder and the game clock of plan section 51 (fx, installed 2026-12-06 by
`build/min/stage/fx/install.sh f5`; section 2.12 here).
**Clipping (plan section 53, "clip", installed 2026-12-06 by `build/min/stage/clip/install.sh c12`)**: the logic clips against Exile's own
view, the engine alone clips for drawing, records hold whole images; sections 0, 1, 2.1, 2.4, 2.6, 2.7, 3, 4.0-4.2 and 5 are updated for
it (the earlier text: `build/min/stage/clip/install-before/docs/engine-api.md`).
**The retained scene (plan section 59, "ret", installed 2026-12-06 by `build/min/stage/ret/install.sh`)**: the sprite and scroll API is
the retained model of section 2.0: the game describes each slot (a descriptor, written by three acts: show, hide, ensure) and never
draws; each field the engine makes the screen match, oldest dirty slot first (the player's slot first since section 60, below); the scroll side is published state.  Sections 0, 1.1,
1.2, 1.3, 2.1, 2.4-2.7, 3.1 and 5.2 use its terms; the design and the prototypes measured: `docs/retained-api.md`; the earlier text:
`build/min/stage/ret/install-before/docs/engine-api.md`.  Images after it: `sp/SP.bin` `5a3c0e58f0326b04714031b596b42b66`, `LOWIMG`
`15e44528edcbe724799a42b681640e51`, `exile-min.ssd` `40f0aced3f1d792ca0a98710fb823719`, `SPLOW.bin` `9774bb0da651da4671795d8df95e4186`,
`SPLOW2.bin` `df9634640a51f3e08b7d3c9df577bd60`; `GAME.rom`, the playfield bank, AUX, `LOADER.bin` and `SUPER.bin` byte for byte as before.
**The player first (plan section 60, installed 2026-12-06 by `build/min/stage/ret/install2.sh p1 mp`)**: the dirty set's order is the
player's slot (0) first, then the other dirty slots oldest first; slot 0 is dirty by `D_c,0` alone and never enters the ring
(2.0.1, 2.4, 2.6, 2.7).  The earlier text: `build/min/stage/ret/install-before-p1/docs/engine-api.md`.  Images after it:
`sp/SP.bin` `763216fafe20649baa4751d833fed401`, `LOWIMG` `892c33de04ef1a88b1cd8b4ef296e309`, `exile-min.ssd` `75d54a52106d5da4035040e4797723c2`, `SPLOW.bin` `7e6fc046b0733437996f8bd4f5cb6c28`, `SPLOW2.bin`
`71f254f0a513efab3ea37aa17b466d8f`; `GAME.rom`, the playfield bank, AUX, `LOADER.bin` and `SUPER.bin` byte for byte as before.
**The real ULA only (plan section 69, installed 2026-12-07)**: the engine, the playfield bank, the harnesses and the emulators model
the real (Ferranti) ULA alone; the FPGA ULA's lead-in schedule (u = t, `ENG_SCHED` = 0, elkx `realula 0`) is gone.  The lead-in is
u = t + 1 us, 0 when t = 0, so u is never 1; the blip is MODE 5 at u = 0 only.  Every timed path is as long as before; the lock is
158/8, the slots' lengths are as installed (2.9, 2.11, plan section 69).  Images after it: `pf/PF.bin` `481b8f8c20be7386e404085fc64370d9`,
`build/min/e/PF.bin` `4eab6fa2c0c6674a6e86b024d1b88fbb`, `LOWIMG` `c481d4b222d0b206d6530ffa737cade7`, `exile-min.ssd` `68ee45e59c60920863400f0ca9c259e4`; the rest as before.
**The surface's cyan at every lead-in (plan section 62, "cy", installed 2026-12-07 by `build/min/stage/cy/install.sh m3`)**: the blip is
needed only at the end of a row's last line, so at u = 0 only a line-7 tail keeps it, its tag choosing one of three palette writes in
the u = 0 variant (cyan, blue, or &FE09's red off for the flash) by a branch offset the playfield bank writes each field: the surface
is cyan at every u, on window line 0 too, and the flash shows at u = 0 with the surface in the window (2.9, 2.11, 2.12).  No cycle of the window moved; the slots' lengths are as
before.  The earlier text: `build/min/stage/cy/install-before/docs/engine-api.md`.  Images after it: `pf/PF.bin` `42b32513a48eb7aa9483c486d3c04f8e`,
`build/min/e/PF.bin` `0a86b11d52bf732613086f19d8f93ad8`, `exile-min.ssd` `d162d79402e961f2ed613f046f7c528d`; the sprite bank, `GAME.rom`, `LOWIMG`, AUX, `LOADER.bin` and `SUPER.bin` byte for byte
as before.
**The earthquake as the engine's shake (plan section 63, "eq", installed 2026-12-07 by `build/min/stage/eq/install.sh f1`)**: the game
only says "earthquake: shudder now" (`QK_EQ`, a flag; the original's CRTC R2 value and its RNG call are gone, in the oracle variant too:
the new comparison reference is `build/min/stage/eq/otrace-eq.bin`, see 2.14); the engine shakes the window a column or two lines, by
its own generator, in long slots it would otherwise idle, and settles exactly on the game's target when the flag clears (2.14;
1.1, 1.2, 1.3, 2.0.2, 2.0.3, 2.2, 2.12, 3.1, 4.1, 4.6 updated).  The earlier text: `build/min/stage/eq/install-before/docs/engine-api.md`.
Images after it: `pf/PF.bin` `18cd84d16fe188d9d90cce50775079d9`, `build/min/e/PF.bin` `db620157b496d9fbe8422b704352e8b5`, `GAME.rom`
`6fd38817b51ac97bb5382a7ce5d262d9`, `LOWIMG` `751fc9cb5f8aa9574b35fa70eb047aa9`, `LOADER.bin` `746bc96b871874acba9409417f256591`, `AUXUI.bin`
`68d77bbdc7cb20c1c724727cd8fc5667`, `exile-min.ssd` `9e1368e96f01259c1abc2a38034adc5e`; the sprite bank, AUX and `SUPER.bin` byte for byte as before.

**The player never shown half drawn; the tail's budget charged (plan section 65, "pm", installed 2026-12-07 by `build/min/stage/pm/install.sh`)**:
the tail's time `xb` (zero page &FB since this section) is charged for the sound tick after it has run (by the channels it ticked), for
the L job (a bound a record it drew), and is zeroed by a display end that finds the tail drawing; the class constants are bounds again;
the player's op (slot 0) starts only when its cost with a measured margin fits the time left, else it waits for the next tail and the
other slots go on; the other slots' rule is as before with the corrected charges (2.0.1, 2.4, 2.4.1, 1.1).  The earlier text:
`build/min/stage/pm/install-before/docs/engine-api.md`.  Images after it: `sp/SP.bin` `455c096b2a7bacc11eb8694a73eb783d`, `LOWIMG` `71730083d5e2b250f3ee218ec3c5d2bf`, `LOADER.bin` `5c24c70fa5cd95961063b26556ca907c`,
`exile-min.ssd` `58be1f1043946eae1fb97a7c505ba07b`, `SPLOW.bin` `dbf7a7772b58c109c3773842041148df`, `SPLOW2.bin` `2042a54a7d0dbfb54c90fba021aeee7d`; `GAME.rom`, the playfield
bank, AUX, `SUPER.bin` byte for byte as before.

**The window as the logic's visibility view (plan section 67, "win", installed 2026-12-07 by `build/min/stage/win/install.sh d6`)**:
the playfield publishes the window it showed (`WP_X`, `WP_Y`, `WP_SEQ`, main memory &2F30-&2F34) whenever it moved; at every refocus the
game's `vw_make` makes the visibility view V (zero page &57-&5A): Exile's own view E while the window is within the margin of it (5
columns, 20 lines), else the window moved the margin toward E; the plotter's views, the off-screen reject and the particles' cull use V;
the scroll state, the target, the handlers, stack membership and sound use E (2.0.2, 2.0.4 new, 2.1, 2.2, 2.6, 4.2, 5.1, 5.7).
**References since this section** (plan 67.10): the timing-neutral reference is the installed build's own trace,
`build/min/stage/win/ref/tn.trace` (`game_time`: `ref/gt.bin`); the equivalence with the original is checked on the `VWM=1` build (V
forced to E), whose timing-neutral trace must be identical to `clip/tn-c12/tn.trace` and the oracle variants; the real-time game is no
longer the timing-neutral one, and a restored game is no longer the game never saved (the proof is restore = save-and-continue).  The
earlier text: `build/min/stage/win/install-before/docs/engine-api.md`.  Images after it: `sp/SP.bin` `50ad8cb6268cdca762628bad98382356`, `pf/PF.bin` `2dc4bc0fc72f2f9bad1e5b09b6128dc6`, `build/min/e/PF.bin` `ae22bfd3cb9590127658e134c3de8104`, `GAME.rom` `c47d1ada6e0d2ac1057880d309141a68`, `LOWIMG` `234262f01959099243518aee0b198817`, `LOADER.bin` `ec41304ecffdacb4bcbed2c3a244c2e6`, `exile-min.ssd` `328839993d51d736de7e7754caaed1ea`, `SPLOW.bin` `bca70a768c10cc8408ae547a95352d4b`, `AUXUI.bin` `64556cd72f44e62bc75e330e9dff4c0b` (the low addresses it holds); AUX, `SUPER.bin`, `SPLOW2.bin` byte for byte as before.

**Sheet jobs (plan section 75, installed 2026-12-08 by `build/min/stage/fpl/install-c.sh`)**: a one-read byte column of a sheet image's
cell row is queued as a unit's job (`qs_q`, `ks_go`; 2.4, 2.8); hot rows queued from 6 lines; the hot set refitted (3,020 bytes).
The playthrough 3.725 -> 3.701 fields a loop.  The earlier text: `build/min/stage/fpl/install-before-c/docs/engine-api.md`.
Images after it: `SP.bin` `467342eec86f5a5d98f24e74908c9aa4`, `LOWIMG` `83da36bc88ee32bcdca8a973a1d5fd34` (the sprite bank's low parts), `exile-min.ssd` `a9966d0891d22f7a927956a5a9392061`; `GAME.rom` and the rest as section 74's.

**The camera publishes the target; the true screen drives (plan section 76, "cam", installed 2026-12-08 by `build/min/stage/cam/install.sh`)**:
the game keeps the camera maths (the scroll decision, `refocus_on_player`, the pan, `L158E`) and its state, renamed `target_square_*`
(the original's `screen_start_square_*`, which the Electron build no longer defines), read only by the scroll maths, `gfx_sync` (the
target T it publishes), `gs_jump` and `vw_make`.  Everything else reads the screen: at every refocus `vw_make` makes, from the window the
playfield published (W) and T, two views of 7 x 4 squares, each W moved toward T by at most a lead: the visibility view S_v (`VW_XL` ..
`VW_Y`, lead 5 columns / 20 lines: the plotter's views, the off-screen reject, the particles' cull) and the spawning view S_s
(`screen_offset_*`, lead 8 columns / 32 lines: `redraw_screen`'s entering squares and their handlers, `is_object_offscreen`, sound distance
and eviction, the redraw's water); their motion (`VW_DV`, `vm_ds`) gives the plotter's old view and the redraw's squares (2.0.2, 2.0.4,
2.1, gfx_sync, 5.1, 5.7, 5.8).  **References since this section**: the timing-neutral reference is `build/min/stage/cam/ref/tn.trace`
(`ref/gt.bin`); the equivalence with the original is the `VWM=1` build's (both views forced to T), identical to `clip/tn-c12/tn.trace`.
Images after it: `GAME.rom` `0f9a37d011e1c585f80970b90c5485d6`, `sp/SP.bin` `043b4bfa2605473067a267f515f2b110`, `LOWIMG` `1c64065fb5b77a26ff4c09d4f89a0421`,
`exile-min.ssd` `3a4345c5f39ee3218bf8012ff84302f6`; the playfield bank and AUX as before.

**The removal test in whole squares; code placement for the playthrough (plan sections 77, 78, "place", installed 2026-12-08 by
`build/min/stage/place/install.sh`)**: `is_object_offscreen` compares whole squares, as the 1988 Electron original does: no carry from the
view's sub-square place (the radii as before: 1, 12, 4); kept region 2R + 7 squares across, 2R + 8 down (4.7).  The game changes
from loop 128 of the recording.  `SUBSQ=1` (`min/build.sh`) keeps the term, the original's code byte for byte: **the measuring build**,
section 76's game; `VWM=1` implies it, so the equivalence with the original stays the `VWM=1` build's.  The game bank and the cold area
picked again from the playthrough's profile (`min/grind/repick.py`, `min/cold.txt`, and new `min/banked.txt`: blocks the source tags
`lowhot` that go to the bank); six hot JSR sites in line (3.2, 4.5).  **References since these sections**: the timing-neutral reference
is `build/min/stage/place/ref/tn.trace` (`ref/gt.bin`); section 76's game is the `SUBSQ=1` build's; `min/grind/gate.sh`'s particle check
runs on a `SUBSQ=1` build.  Images after it: `GAME.rom` `976ec87b8a40bf315a7990c5dd933c3e`, `LOWIMG` `ad0354a4b3b014c6c54d9f09a6be1420`,
`exile-min.ssd` `73d0ba2b1c6e263be239815469517b7a`; the sprite and playfield banks and AUX as section 76's.

**No op waits for the jobs' room (plan section 80, "v5", installed 2026-12-14 by `build/min/stage/v5/install.sh`)**: the tail no longer
holds an op back for want of room in the line-loop and sheet jobs (section 72's `xr_jc`, `jd_op`, `JW_MAX`, `jw_n` gone); a row that does
not fit the room is drawn by the tail as it always was (2.4).  The jobs themselves are unchanged.  Images after it: `sp/SP.bin`
`88b95a714891ef671ce15160076d5e44`, `LOWIMG` `359531d09a3e9bf96032b7506fa02f45`, `exile-min.ssd` `84b6dada168ed9a060a52901f4a477a9`, `SPLOW.bin`
`53208a006a2ee899c63fcd996aae0a2a`; `GAME.rom`, the playfield bank, AUX, `LOADER.bin` and `SUPER.bin` as section 78's.

**The byte grind's round 1; tables to main memory and the placement picked again (plan sections 81, 82, "g82", installed 2026-12-14 by
`build/min/stage/g82/install.sh`)**: 105 byte-saving edits to the game's code (`min/exile.6502` on its `MIN` side only, `min/gfx.6502`,
`min/part.6502`, `min/sndg.6502`, `min/redraw.6502`: 119 bytes of bank code, 65 of cold; the oracle byte for byte), then the bank and the
cold area picked again with the game bank's rarely read tables movable (section 81's lever 1): `map_data`, the original's object and
background tables (`particle_tables` .. `object_handler_table_h`, `background_sprite_lookup` .. `background_objects_x_lookup_low`, each
moved as one run), `sound_data_big_lookup_table`, `switch_effects_table` and three dead tables (2,628 bytes) are in the cold area now, and
39 groups of warm code (2,743 bytes, 25 of the 82 object handlers' entries) in the bank.  `min/streams.py` `FLAT=1` (the Electron build
only: low and common code may refer to the cold area's data); `min/layout.6502` asserts only the state block's shape.  **Zero page &A5**
(`map_address`'s page) now holds a main-memory page; harnesses comparing with a port's trace take that trace's own symbols
(`min/h/elkrun.mjs` `TRACESYM`, `min/grind/gate.sh`).  The state block, the save format and the loader are unchanged.  Images after it:
`GAME.rom` `55509fb756ea0b4a6168008bd1848f74`, `LOWIMG` `f5e66d255cd603a2ae595df0317e0f59`, `LOADER.bin` `f44a218b8bf28df79dfc3b3264fb8c0e`,
`AUXUI.bin` `01963433630a79db825b79da616761bf`, `exile-min.ssd` `f48001d4903f092de45ba1aae0503ce8`; the sprite and playfield banks, AUX,
`SUPER.bin` as section 80's.

**The byte grind's round 2 and the placement picked again (plan section 83, "g83", installed 2026-12-15 by
`build/min/stage/g83/install.sh`)**: 29 byte-saving edits to the game's code (`min/exile.6502` on its `MIN` side only, `min/part.6502`,
`min/redraw.6502`: 47 bytes of bank code, 4 of cold; the oracle byte for byte; `process_keys`' held-key tests among them), then the bank
and the cold area picked again (section 81.8's recipe): `handle_nest_dweller`'s group (with `handle_explosion`'s entry, 197 bytes) comes
into the bank, `suck_or_blow_all_objects` (119) and `set_object_x_y_tx_ty_to_square_x_y` (17) go out, `energy_by_range` (10) joins the
tables in the cold area; 27 of the 82 object handlers' entries are in the bank.  No interface changes: the state block, the save format,
the loader, the engine's entry points are as section 82's.  Images after it: `GAME.rom` `c0329564a3c4624fe835c20a20820ad1`, `LOWIMG`
`dd4215737b49e398e350f81e7cbb6dda`, `LOADER.bin` `793a891cd7aa92b9ca72a0dfda1e97f9`, `AUXUI.bin` `3b0f8922a80c2669a62e47f204f73a87`,
`exile-min.ssd` `e8392245056de01e67428524d2b3bb57`; the sprite and playfield banks, AUX, `SUPER.bin` as section 82's (and 80's).

**Structural size cuts and the placement picked again (plan section 84, "g84", installed 2026-12-15 by
`build/min/stage/g84/install.sh`)**: `min/exile.6502` on its `MIN` side only (the oracle byte for byte): `process_keys`' every-key
way keeps its unrolled tests but works out a column key's "held" in one shared routine (`pk_col`/`pk_col1`, from `pk_kc`, a table of the
keys' columns in the cold area: 141 bank bytes); `function_table` names `move_left`, `move_right`, `move_down` themselves (no `p_kf_`
stub: `min/layout.6502` asserts they are in the bank); 39 runs of rare code (on every profile) outlined into blocks of their own
(`o_*`: `JMP` in place, the run with its labels renamed `p_o*`, trampolines for its branches out; 23 from the bank's code, 16 from the
cold handlers'), which the placement puts in the cold area.  Then the bank and the cold area picked again (`min/grind/repick3.py`, two
accounting fixes): `handle_big_fish`'s group (8 handler entries), `suck_or_blow_all_objects`, `take_damage`, `handle_switch`,
`handle_flask`, `handle_explosion_type_00` and smaller groups come into the bank; 38 of the 82 object handlers' entries are in the bank
(section 83: 27).  No interface changes: the state block, the save format, the loader, the engine's entry points are as section 83's.
Images after it: `GAME.rom` `3a57b62cda5b6eb4239a4067899f3de4`, `LOWIMG` `02819d3a89c425f5fa766b3192f65711`, `LOADER.bin`
`035ac1305bd1afe572058a78ec270714`, `AUXUI.bin` `44b279a415fd9e401d3c8cd6b7e7b9fd`, `exile-min.ssd` `1c81ae9786813b0187fee45222a890e8`;
the sprite and playfield banks, AUX, `SUPER.bin` as section 83's.

**`process_keys`' every-key way rolled up, the placement picked again (plan section 85, "g85", installed 2026-12-15 by
`build/min/stage/g85/install.sh`)**: `min/exile.6502` on its `MIN` side only (the oracle byte for byte): the every-key way (`pk_all`) is
one loop over the 38 keys from two bank tables (`pk_dc`, each key's down byte as an offset from `KB_PREV`; `pk_m`, its bit) and one in
the cold area (`pk_hc`, its held byte; replaces `pk_kc`); `pk_col`/`pk_col1` and the way's per-key labels are gone (one call, `pk_call`;
`min/h/kbtest.mjs` counts a rolled build's calls in `pk_down`).  Key 13's history byte is copied to `PK_F`/`PK_FH` (&2F6C-&2F6D, new in
`pf/ipc.6502`: the game's own scratch, written and read only inside `pk_all`).  311 bank bytes; `handle_plasma_ball` and three small
groups come into the bank (39 handler entries).  The state block, the save format, the loader and the engine's entry points are as
section 84's.  Images after it: `GAME.rom` `8d5811fa9251890fe064bf734d3c8e9b`, `LOWIMG` `2201f9444ca2cee5c0127070159f144b`, `LOADER.bin`
`edf4f2252b3be4177c680204d765fb54`, `AUXUI.bin` `d0f144f2dfc9de8055dd50d1f0f3bd77`, `exile-min.ssd` `ffa6f1406d7e717f31941effbf13b324`;
the sprite and playfield banks, AUX, `SUPER.bin` as section 84's.

**The earthquake's stale rectangle of squares mended (plan section 86, "g86", installed 2026-12-15 by `build/min/stage/g86/install.sh`)**: found by the Electron playthrough (pin3, `docs/playthrough-plan.md` 68.3) and present in section 85's build: with the shake's offset out, a step of the game's could take the unshaken window across a square's edge unseen by `pt_bnd` (its test is on the window itself), the rectangle of squares wanted went stale, and at the next edge the window waited for ever for squares the grid would never make: the true screen stopped following the camera's target.  The earthquake's tail (`pt_qe`) now enters `pf_tail` through `pq_t` (`PF_G1`, 14 bytes), which works the rectangle out again (`pf_want`, `pf_trim`) first whenever `eq_m` is not 0 (2.14).  No cost outside an earthquake.  Regression test `min/h/eqstick.sh` (new).  The earlier text: `build/min/stage/g86/install-before/docs/engine-api.md`.  Images after it: `pf/PF.bin` `7cce104217af1dc0df37b64efdde0da3`, `build/min/e/PF.bin` `dc9479829d85e9061ab52a5552f136e7`, `exile-min.ssd` `921601c684567526ee635287d65462c9`; `GAME.rom`, `LOWIMG`, `LOADER.bin`, `AUXUI.bin`, the sprite bank, AUX, `SUPER.bin` as section 85's.

**Two fidelity fixes in the game's logic (plan section 87, "g87", installed 2026-12-15 by `build/min/stage/g87/install.sh`)**: found by v2's M2 (`port2/docs/m2-report.md` 3.1, 3.2).  The bullet colour fix (type &44) no longer clears the carry (`TXA : AND #$40 : BNE` in place of `LDA #$40 : CPX #$44 : BEQ`): the port's `add_particle` (the oracle's RTS, the Electron's `pq_push`) hands the caller's carry back, and `target_processing` reads it.  L3A8F stores `npc_speed` = &1F first as the original does.  Both in `min/exile.6502` outside `IF MIN` (the Electron build and the oracle) and the strict tool's source; the regression recording is unchanged in every compared byte; the references were regenerated (plan 87.4).  No engine or API change.  The earlier text: `build/min/stage/g87/install-before/docs/engine-api.md`.  Images after it: `GAME.rom` `dfbd68e872aa17a37e36a24a1eeda3d1`, `LOWIMG` `4b4b510f53df81c3749963c00c70ccfa`, `exile-min.ssd` `87629760c938590afd4b2efd22db5816`; the banks, AUX, `LOADER.bin`, `SUPER.bin`, `AUXUI.bin` as section 86's.

**The v3 logic track's patches ported (plan section 88, "g88", installed 2026-12-16 by `build/min/stage/g88/install.sh`)**: of v3's `logic` series (WST..GOV, and elk's LOT/NFZ) most repeat work this build had already done; taken, in forms fitted to this build's code: `calculate_object_centre_deltas` written out (ANG's part), nine more leaf inlines (INL) and two in `get_object_distance_from_screen_centre`, the line-of-sight loop with an open-square test made from `get_wall_start`'s own result (LOS; no table), `collision_width_loop` skipped when both squares are open (CWO), the memo's place worked out once on `get_wall_start`'s slow paths and the probe's compares handed on in the carry (GWM, GWMB), the sound tick's dead `STA snd_used`.  All on the MIN side (the oracle's images as section 87's); the bank and the cold area picked again (298 bytes out).  The game's state identical at every loop (whole recording, 112 positions).  No interface changes: the state block, zero page, the save format, the loader's protocol and the engine's entry points are as section 87's (LOADER.bin and AUXUI.bin change only by the game's addresses they carry).  Still open (plan 88.4): this build's reads past the gargoyle and sucker tables see code whose bytes move with every pick, and `port_orig_3962_code` holds ExileMC's bytes, not the standard Model B's.  Images after it: `GAME.rom` `aceba591677910d35459b318fa177371`, `LOWIMG` `c23f02ec69473473b5715de8972e2f2b`, `LOADER.bin` `9dafe83737837c62d58b392dd6bb5291`, `AUXUI.bin` `cc2d796c9e42f28017862c73bdc1b515`, `exile-min.ssd` `e5741981689f74a32f6e78bab627f668`; the sprite and playfield banks, AUX, `SUPER.bin` as section 87's.

**The square memo kept for more squares (plan section 89, "g89", installed 2026-12-17 by `build/min/stage/g89/install.sh`)**: `get_wall_start`'s memo also keeps a background object's square with no hash entry (`mm_wv` the final square byte, `mm_d` the final `zp_various_9d`), and the kept hash index (`mm_h`) no longer fetches, sets or undoes the search's sentinel.  MIN side only (the oracle's images as section 88's); the game's state identical at every loop.  No interface changes.  Images after it: `GAME.rom` `ced0c1bb8dd667be5e91da82e9956514`, `LOWIMG` `8e498aca5bfb3217f39c9b29df53becf`, `LOADER.bin` `5c74165a5c0944ec360d4a84baee54dd`, `AUXUI.bin` `0b228ef526317b1b156289cd167ed8b5`, `exile-min.ssd` `3f437fc0a482b13f3d2c486165dddcca`; the sprite and playfield banks, AUX, `SUPER.bin` as section 88's.

**The sprite bank's hot set picked again (plan section 90, "g89" step 2, installed 2026-12-17 by `build/min/stage/g89/install2.sh`)**: `sp/hotuse.json` is now the p20 playthrough's use weighted by fields a loop (the 108 measuring windows left out), `HOTBYTES` 2,975 refitted after `place.py`; 25 images, the man's commonest in both colours (&3E and &33).  `sp/plot.6502` gains the `q_all` label (elkrun's `PLOG`; no bytes).  No interface changes.  Images after it: `SP.bin` `c4e195465b09c043b4cfb2996398b6dd`, `LOWIMG` `91aabf51eaf3fb6c1ae1b5ccbade6d5b`, `exile-min.ssd` `44cf292df9a3b9143e9684fa517268ed`, `SPLOW.bin` `2b617adf...`, `SPLOW2.bin` `0b1021bf...`; `GAME.rom` and the rest as section 89's.

**Every update drawn, at most a loop late, and the man's hot block (plan section 91, "g91", installed 2026-12-17 by `build/min/stage/g91/install.sh`)**: study 4's d6: a publish waits for its slot's undrawn op (`dw_bw`), the loop start drains the ops published two loops ago (`sp_dr`: `gfx_sync` calls `TH_SPDRAW` with X = &80 through `mx_sync`, Y bit 7 = the man's steady palette &33), the tail draws an awaited op at once, and a man's op that fits no tail at the first tail.  The man's sixteen images are one hot block (`MX_LO`-`MX_HI`) kept in the palette he wears, &3E or &33; `sp_dr`'s `mx_go` turns it over through `mx_t` when that changes and no record or job holds it (2.4, 2.6).  Interface change: `TH_SPDRAW` with X = &80 is the loop start; every timing-neutral run needs the stall mark `sd_w:SPB:1`.  Images after it: `SP.bin` `f7c877dfb0e14cb5e6b94879d438d354`, `GAME.rom` `4dd65a681e644d52b0785b66d29d044b`, `LOWIMG` `7114ea68eae5d5b71b3b297e9bb20407`, `exile-min.ssd` `c478ce5a46ce20c76e4d5b625496e2fc`.

**The original's bytes where code is read as data, and every handler index dispatched as the original (plan section 92, "g92", installed 2026-12-17 by `build/min/stage/g92/install.sh`)**: Exile-side only, both builds (the oracle's images change: `min/grind/oracle.md5`): `port_orig_3962_code` holds the standard Model B's bytes; `object_handler_table`/`_h` the original's bytes (data only); the sucker's tables follow the gargoyle's, then the original's bytes at +129..+174 (`p_nfz_lit`); `ogf_hot`, `gravity_flags_hi`, `gravity_flags_18` gone (computed from `object_gravity_flags`); `object_handler_lo/_hi` are 256 entries by type (a stray type goes to the port's copy of the original's target, `p_sx_XXXX`, or `p_stray_rts`).  No engine interface changed.  Game bank 19 bytes free, cold area 3.

**The sheet, its drawing and the particles in AUX; the OS's memory no longer kept (plan section 93, "o5", study 5, installed 2026-12-17 by `build/min/stage/o5-aux/install.sh`)**: the sprite bank keeps only hot images (8,122 bytes of rectangles, 92 images; the man's block of section 91 kept), its plotter, executor, the line-loop jobs and the keyboard's way.  The sheet's images, its loop and the sixteen colour tables are AUX's (`sp/ax.6502`): the executor's `x_span` reaches the loop through `TH_SPAN` (cur_bank AUX first), the foreground's `ct_get` makes a table through `TH_CT`; `lw_iq` hands a display end that found cur_bank AUX to `ax_iq` (the sheet loop's read-modify-write rewound as before).  The sheet jobs are gone (`qs_q`, `ks_go`; `kj_go`'s dispatch, `KJ_P` 33).  The particles' unit, table, kept pixels and their code are AUX's (`sp/pa.6502`): `kj_first` pages AUX by a plain write at a fixed time when no job is queued; every unit is still 506 cycles.  `AUX_OS` is gone: SHIFT+f9 keeps the position in `AUX_P` as before, wipes main memory, sets the page-2 bytes a soft BREAK keeps, points the BREAK intercept at a stub and enters the MOS's reset; at the intercept the stub selects the filing system (OSBYTE &8F, no boot), MODE 6 and `*RUN SUPER`.  The disc has a new file `AUXC` (AUX &8A00-&AFFF), which `ld_run` loads when SV has written over it (`CT_COLD`, AUX_CTL + 5).  Main memory: &0118-&012E (shared state), `AX_BANK` &2F00.  The earlier text: `build/min/stage/o5-aux/install-before/docs/engine-api.md`.

**The particles' reserve dropped from the jobs' room (plan section 74, installed 2026-12-08 by `build/min/stage/fpl/install-r.sh`)**: `xe_run`
(`sp/dx.6502`) no longer takes the particles' due work out of `jq_g` (2.4); the hot set refitted.  The wind's particles 0.90 steps a loop
(gate 0.85); the playthrough 3.762 -> 3.725 fields a loop.  The earlier text: `build/min/stage/fpl/install-before-r/docs/engine-api.md`.
Images after it: `SP.bin` `da4538b8a8b24b72ebb7296c430b5fe3`, `LOWIMG` `5256e4fd089757245df0cafaf8eb69fb` (the sprite bank's low parts `SPLOW.bin`, `SPLOW2.bin`), `exile-min.ssd` `4dd7bc3e1eec877d2fbf1abbe1a73a33`; `GAME.rom` and the rest as section 73's.

**The sound tick's last 1 MHz code into the game bank (plan section 73, installed 2026-12-08 by `build/min/stage/fpl/install-s.sh`)**: `st_div`
and `snd_out` moved from page 1 into `min/sndg.6502` after the scan (2 MHz); the room from two of the bank's coolest groups moved to the cold
area (`handle_switch`, `compare_wall_collision_angle_with_3962`: `min/cold.txt`); `snd_rx` pages the game bank and enters `snd_tick_g` itself
(`snd_run` is the stub's); and a stepped long slot's burn runs particles' units (2.8: the wind's particles a step a loop 0.86 -> 0.96).  The tick's results are as before (the timing-neutral traces identical); the playthrough 3.784 -> 3.762 fields a
loop.  The earlier text: `build/min/stage/fpl/install-before-s/docs/engine-api.md`.  Images after it: `GAME.rom` `0599f1f526b1f7c4ca913c3857d1cccf`, `LOWIMG` `45a20a85055370252ced44584ebe2b74`, `LOADER.bin` `0e6fcc3cfa537f79340139794d3db69a`, `exile-min.ssd` `225125e698fd2f9154cdf6723987a306`; `SP.bin` `56d6ed2d9f7c15d5532995c18eca1ef1`; the playfield bank, AUX, `SUPER.bin`, `AUXUI.bin`, `SPLOW*.bin` byte for byte as section 72's.

**The sound tick at 2 MHz (plan section 71, "fpl", installed 2026-12-08 by `build/min/stage/fpl/install.sh s3`)**: the tick's channel
scan and `process_sound` (`snd_proc`) run from the game bank (`min/sndg.6502`: `snd_tick_g`), not main memory's page 2 and the stack
page's foot (1 MHz); `snd_run`/`snd_tick` in page 2 is its trampoline (pages the game bank, `JMP snd_tick_g`); the divider and the tick's
end (`st_div`, `snd_out`) stay in page 1; the room in the bank comes from `min_start`, `gs_jump` and the dead particle wrappers' save
area `p_pt_*`, moved to page 2 (run only at a start, a restore or a jump).  The tick's results and the clock are as before (the
timing-neutral traces identical); it takes ~27% less of the tail's time (2.10, 1.1, 3.1).  The earlier text:
`build/min/stage/fpl/install-before/docs/engine-api.md`.  Images after it: `GAME.rom` `60c738cc597e0deb6c670436a69db9f7`, `LOWIMG` `0a0b92f1a800b3f444b5013489058fee`, `LOADER.bin` `4330a33a6d8ddbbe4a1dd2700a864b34`, `exile-min.ssd` `75132047822767f3d47c69f53f42e7e1`; the banks, AUX, `SUPER.bin`, `AUXUI.bin`, `SPLOW*.bin` byte for byte as section 70's.

**Section 50 (BG8, installed 2026-12-05 by `build/min/stage/sw/install.sh g3`): the window's background is logical colour 8, colour 0
is black always.**  The colour convention and the clears are in section 1.4; the water's side in 2.11.  Where this document gives
the water's or a clear's older form, 1.4 and 2.11 rule.

**Section 52 (ui, installed 2026-12-06 by `build/min/stage/ui/install.sh`)**: the disc is the product: a filing system in elkx, the
loader's two stages, the title and the Supervisor, SHIFT+f9's save and the restore (section 2.12).  The game bank is unchanged
by it (GAME.rom byte for byte); images after it:

| image | md5 |
|---|---|
| `build/min/e/GAME.rom` | `d0b6f7a7331aed9212ea490cf8f7c535` |
| `build/min/e/LOWIMG` | `ba92a38b20e95b438c929a129635c5b4` |
| `build/min/e/LOADER.bin` | `bdf96fe33d9a8d500f6e7bd2b290257c` |
| `build/min/e/BOOT.bin` | `015af2f2be7712e28a92fa34be11b738` |
| `build/min/e/SUPER.bin` | `549e5083766b298e855b15d22416a470` |
| `build/min/e/AUXD.bin` | `cfb4b09b0a0ecd8fca9c69a165cebe84` |
| `build/min/e/exile-min.ssd` | `60b2aa8f1e1ee164377b2b95a7afe627` |

**Section 53 (clip, installed 2026-12-06)**: images after it: `sp/SP.bin` `8a829e4dbe7ce4a7f1d63522509d0e55`, `GAME.rom`
`1a7dc6779a220f19002abcfb8bc72f00`, `LOWIMG` `46f039f2bce700238e92417b748025e5`, `LOADER.bin` `5233d86f617e5083bfc99f8b113288dd`,
`SPLOW.bin` `26fdc8bf836fffc906147a2597a9d2a2`, `SPLOW2.bin` `ef8c4e29ac96163eeae64dffd9d40f9b`, `AUXD.bin` `bc870d960c07cfc8af5a1a3c35c7ddae`, `exile-min.ssd` `9d365ab927d313e110fdf218a2bdabb7`; the
playfield and AUX banks unchanged.

**Section 54 (font, installed 2026-12-06)**: the Supervisor's text in the original's own font (2.12); `SUPER.bin` `8f9a643c8a000aad5f46f780f9eafeeb`, `exile-min.ssd` `1a94a1831f913a43aca4cd5d9d665700`; every game image unchanged (GAME.rom, LOWIMG, LOADER.bin, PF, SP, AUX, SPLOW, SPLOW2, SND byte for byte).

**Section 56 (sv, installed 2026-12-06 by `build/min/stage/sv/install.sh`)**: the Supervisor's F1 Status, F2 See position and F6 Score Breakdown, the original's own code in an overlay loaded from the disc (section 2.13); `SUPER.bin` `45c99f8b5f2ca8488bdee8c097d365df`, `exile-min.ssd` `68d16480786a784b9621aeda69e8b718`, new `SV.bin`, `SVA.bin`; every game image unchanged.

**Version documented.**  Sources snapshotted to `build/min/stage/api/snap-s48b2/` after s48's batch 2 (the first version's
snapshot is `build/min/stage/api/snap/`; batch 1's `snap-s48b1/`); every `file:line` below is a line in the newer snapshot (the citations were carried over
by `build/min/stage/s48/api/remap.py`, label by label, and the facts that batch 1 changed rewritten).  Installed images:

| image | md5 |
|---|---|
| `sp/SP.bin` | `e34321d671bdae985e877e79e60b2762` |
| `pf/PF.bin` | `04e564e9ea89ff0698659f00f91ef9b3` (sfx: the engine's mode values with SNDBIT; s48: `163c324a...`) |
| `build/min/e/GAME.rom` | `ea86f1a2e91da6cecd28ae2dfeaaf150` |
| `build/min/e/LOWIMG` | `968f52eb77590fab1b3b79ca7bb206e4` (sfx: the driver at its tail; s48: `515e2b89...`) |
| `build/min/e/PF.bin` (the game's copy of the playfield image) | `86217a02303ecde25d8c1c4eae3c503c` (s48: `0be786d7...`) |
| `build/min/e/LOADER.bin` | `b1ae7a6bf2d795f26e72eac93f1565cb` (sfx) |
| `build/sp/SPLOW.bin` (inside LOWIMG at &2800) | `0fdfcfa9b9dede381a6dfc29dbc42b5c` |
| `build/sp/SPLOW2.bin` (inside LOWIMG at &04AD) | `ef8c4e29ac96163eeae64dffd9d40f9b` (clip; before: `228f30d3...`) |

The engine is `~/exile/elkgame`, branch `pf-lock1` at `1d6995b`, with uncommitted `src/raster.s` and, since sfx, `tools/gen.py` and
`Makefile` (SNDBIT: section 2.9).  The sound driver's citations (`min/snd.6502`, `min/low2.6502`'s two JSRs, the loader's copy) are to
the installed sources, not the snapshot.

Conventions.  Cycles are 2 MHz cycles.  "A loop" is `process_keys` to `process_keys`.  "TN" is the timing-neutral
emulator's `free_cycles` over the whole 115,570-loop recording, per loop (tree-22: 28,013.2; s48 batch 1: 27,860.9; batch 2: 27,828.6).  "8k" is loops 0-7,999 in real
time.  Per-loop costs marked **[P22]** come from the per-PC profile of the installed tree over 8k
(`build/min/stage/s47/prof-22/pcprof.bin`, attributed to labels by `build/min/stage/s45/pcattr.py`; the label list is
`build/min/stage/api/p22.txt` and the group sums `build/min/stage/api/grp.py`; the profile counts every cycle, foreground and
interrupt).  [M] is measured, [E] an
estimate with its basis given.

---

## 0. Summary for the user

### The layers in one picture

```
 FOREGROUND (interrupts on)                         INTERRUPT (display end, once a field)
 ─────────────────────────                          ─────────────────────────────────────
 GAME BANK (16K SWRAM, bank 4)                      low2 stub (main memory &29C6)
   Exile's logic, unchanged in what it computes       lw_irq ─► PF_FIRQ (engine frame) ─► PF_TAIL ─► PF_FREND
   plot_object: off-screen reject, unchanged skip      │          │                                  │
   gfx_sync: window target, jumps                      │          ▼                                  ▼
   process_keys: reads KB_* bytes                      │   PLAYFIELD BANK (bank 6)            sp_field (sprite bank,
   add_particles → pq_push (request ring)              │   = elkgame engine &8000-&8CAC        via IPC thunk, I set)
        │ thunks at &BFDB.. (same bytes in all banks)  │     raster lock, slots, window          │
        ▼                                              │   + pf code: map → ring, steps,         ▼
 SPRITE BANK (bank 5), foreground half                 │     grid of squares, pf_tail       lw_dr (every field with
   sp_po: Exile's plot_sprite against its own view E  │     slots handed to the sprite        │ a tail): pf_hold=&FF, CLI
   → logic outputs in game zero page                   │     bank through gates GATE*          ▼
   → the slot's descriptor (world terms): dirty       │                                  sp_exec (sprite bank,
                                                       │   SPRITE BANK, interrupt half      interrupts ON): dirty →
 main memory shared bytes (&2F00-&2F7F, &0400-&040F)   │     ss_6/7/8: particle units,        erase drawn record,
   E_GEN, PQ_* ring, KB_*, LW_*                        │       keyboard (lw_kbd)              draw wanted, cut to 
                                                       │     ss_lq/lf/mv: long-slot burn      the ring; L job
                                                       │                                     ─► lw_ep (pf_hold=0, RTI)
```

### Do we clip twice?  No: once each, by one owner (plan section 53).

- **The logic** clips each image once, in the foreground, against Exile's own view E (`screen_start_square_*`, 7 × 4 squares) and
  the original's old view (E less the scroll's velocity), for the outputs the game reads only: the on-screen flag, the skip flags,
  `this_sprite_width`, `plotter_x`, the teleport shrink.  No screen place is made (`sp/po.6502`, `sp/plot.6502`).
- **The engine** clips each record once, at draw time, to the columns the window holds and the rows each class holds
  (`sp/dx.6502`).  A record holds the object's whole image in world terms; it lives while the object's last plot had it on E.
- **Nothing passes from the drawing to the logic.**  The published view (`SP_GEN`, `SP_V*`, `sf_pub`) and the per-slot old views
  are gone.  The game's logic is the original's in everything sprites touch: the timing-neutral trace is identical to the BBC
  oracle with the port's two known departures neutralised (the pan; the plotter's zero-page by-products), at all 115,570 loops, and
  the real-time game is the timing-neutral game.
- **Cost**: timing-neutral, the whole recording: 26,186.9 (3,026,419,883) cycles a loop against the installed build's 27,829.9 (another game); on
  section 50's sources, the same game with the installed drawing (`clip/tree-e2`) 26,221.6 against clip's 26,184.8.  8,000 loops in real time: 24,447
  fields against the installed build's 24,981.

### Recommendation (from before; done)

The clean division of section 5.5 is built (plan section 53), with the logic against Exile's own view (the further option of
5.7) and the record-lifetime rule of 5.5.  What is left for the user is in plan section 53.9.

---

## 1. Layers and ownership

### 1.1 Memory map

| range | owner | contents | cite |
|---|---|---|---|
| zero page &00-&DF | game | Exile's zero page; the sprite bank's foreground reads and writes the plotter's part by the game's own names | `sp/build.sh:8`, `sp/plot.6502:21` |
| &57-&66 (formerly zero page) | sprite bank | the plotter's sixteen scratch bytes now live in the bank (`pz`, in its first page since s48) | `sp/sp.6502:78`, `sp/plot.6502:22-39` |
| zero page &FB | sprite bank (tail) / stub | (plan section 65) `xb`, the tail's time left in 64-cycle units: set by `sp_field` (the class) and at each tail's end (`XB_NT`), charged by `sp_exec` (the tick), the L job and each op, zeroed by `pm_nst` | `sp/sp.6502`, `min/snd.6502` |
| zero page &E2 | sound driver / sprite bank | (plan section 65) `snd_n`: the tick's charge, `SND_C0` + `SND_CC` (or one more) each channel ticked (`st_go`); `sp_exec` takes it from `xb` and begins it again | `min/sndz.6502`, `min/snd.6502` |
| zero page &E0-&E1, &E3-&E7, &E9-&F3, &F5-&F8 | sound driver | `snd_susp` (&E0, the sample player's), `snd_sync`, `snd_rnd`, `snd_used`, `snd_bv`, `snd_bx`, `snd_s2`; the noise bands `snd_nm`/`snd_nl` (&E9-&F0); (plan section 58) `snd_s1` &F1, `snd_wx` &F2, `snd_q` &F3, `snd_ls` &F5-&F8 (`snd_last` = &F7); set by `ld_go` (&E2 free since section 58; &E8 is the game's `strip_axis`; &F4 the MOS's) | `min/sndz.6502`, `min/loader.6502` |
| &0100-&0117 | sound driver | (plan section 73: `st_div` and `snd_out` are in the game bank now, `min/sndg.6502`) `snd_w2`, `pm_nst` (plan section 65: a frame-only field's count and zeroing of `xb`) (the stack page's foot: the deepest stack over the whole recording is &01D8) | `min/snd.6502` |
| &0100-&01FF | shared | stack; the interrupt's frames nest on the foreground's; (plan section 93) &0118-&012E the sprite bank's state shared with AUX (the sheet span's `x_*`, the particles' staged clip and step) | — |
| &0204-&0205 | game (written once) | IRQ1V → `lw_irq` | `min/gfx.6502:30-33` |
| &0236-&02EF | sound driver; start-up | (plan section 71) `snd_run`/`snd_tick`: the trampoline into the game bank's `snd_tick_g` (`min/sndg.6502`; plan section 73: the stub's, for a field that is only its frame; `snd_rx` enters the tick itself); `min_start`, `gs_jump` and the dead `p_pt_*` save area, moved from the game bank (the OS's workspace, unused once loaded); copied down by `ld_go` from LOWIMG's tail | `min/snd.6502`, `min/layout.6502` |
| &0400-&040B | low (game's main memory) | `lw_gm` (TH_HOME), `cur_bank` (TH_CUR), `lw_pf` (TH_PFB), `lw_sp` (TH_SPB), `lw_b30`, `lw_fld`, `lw_arr`, `lw_tg` (TH_TG, 4), `lw_nq` | `min/low.6502:18-27`, `pf/ipc.6502:47-51` |
| &040C-&04AC | low | `lw_kbd` (fixed-length keyboard read), `pf_start` | `min/low.6502:36-112` |
| &04AD-&0517 | sprite bank's code in main memory (`SPLOW2`, s48) | `ct_used` (clip: `xi_pm` is in the bank again; SPLOW2 &04AD-&04CD); &04CE-&04D8 SHIFT+f9's `f9_arm` (ui, 2.12, `min/uilow2.6502`); (plan section 58) the sound driver's `snd_w1` at `SND_W1` &04DC and `snd_rx` at `SND_RX` &04F8 (to &050B; `min/sndl.6502`); 15 bytes free | `sp/sp.6502:682-739`, `min/layout.6502:13-16`, `pf/ipc.6502:85` |
| &0518-&27FF | game (cold area) | rarely run game code and data, 1 MHz; (plan section 82) also the game bank's rarely read tables (`map_data`, the original's object and background tables, `sound_data_big_lookup_table`, `switch_effects_table`, (section 83) `energy_by_range` (section 84: back in the bank); (section 84) the outlined rare runs `o_*`, (section 85) `pk_hc`: `min/cold.txt`); (plan section 85) 342 bytes free; (plan section 58) its last free bytes &27F1-&27FE the sound driver's `snd_nr` (`min/sndc.6502`) | `min/layout.6502:9-21` |
| &2800-&29C5 | sprite bank's code in main memory (`SPLOW`) | `sp_init` (with `po_init`, `kp_init` in line), and since s48 `xl_run`, `dl_rm` (rare executor code; clip: `on_st` gone); (section 51's `lw_fx` gone since section 54); &29AF-&29BC SHIFT+f9's `f9_save` (ui, 2.12); &29BD-&29C5 free; (plan section 70) `lw_clr` at &293B (`min/lowsd.6502`: the display end and RTC cleared after the window, apart from the playfield's paging: the ElkSD128 pages only on a write to &FE05 with bits 4-7 clear, so `lw_de` pages by a plain write) | `sp/sp.6502:484-681`, `min/layout.6502:24-25`, `min/lowfx.6502`, `min/uilow.6502` |
| &29C6-&2A7F | low2 | the interrupt stub (from &29C6 since s48: `lw_hold`, unused, gone) | `min/low2.6502`, `pf/ipc.6502:80-83` |
| &2A80-&2EFF | game | square memo tables | `min/memo.6502`, `min/layout.6502:29-32` |
| &2F00-&2F04 | stub / sprite bank | (plan section 93) &2F00 `AX_BANK`, AUX's number (`ld_go`); `LW_PRE`, `LW_XD` | `pf/ipc.6502:77-79` |
| &2F08-&2F10 | game (writer) / playfield bank (reader) | `WL_L` (4), `WL_H` (4), `WL_SEQ`: the four x ranges' water levels, kept by the game for the water split (wa) | `pf/ipc.6502:78-80`, `min/exile.6502` `wl_pubh` |
| &2F11-&2F12 | game (writer) / stub (reader; it clears `FL_W`) | `FL_W` (the flash for a window: 16 or 0), `QK_EQ` (the earthquake flag: &80 "shudder now", taken by the tail: &40; &10 or 0 no shudder) (eq, plan section 63) | `pf/ipc.6502`, section 2.12 |
| &2F20-&2F2E | sprite bank (writer) / game (reader, and writer when it ages keys itself) | `KB_PREV` (14), `KB_PKH` | `pf/ipc.6502:89-93` |
| &2F30-&2F3F | free (clip: `P_RJ` gone) | | |
| &2F50-&2F6B | low/sprite bank (writer) / game | `KB_BUF` (14), `KB_SO`, `KB_PK`, `SP_P`, `KB_REQ` | `pf/ipc.6502:86-94` |
| &2F6C-&2F6D | game only | (plan section 85) `PK_F`, `PK_FH`: `process_keys`' every-key way's copy of `kb_fire` and of it shifted left, in reach of `KB_PREV,X`; written and read inside `pk_all` (&2F6E-&2F6F free) | `pf/ipc.6502`, `min/exile.6502` `pk_all` |
| &2F30-&2F34 | playfield (writer: the stub's `lw_pp`, the playfield paged) / game (reader) | (plan section 67) `WP_X` (2), `WP_Y` (2), `WP_SEQ`: the window as last shown, and its count | `pf/ipc.6502`, `min/wpub.6502` |
| zero page &57-&5A | game (`vw_make`) | (plan section 67) `VW_XL`, `VW_X`, `VW_YL`, `VW_Y`: the logic's visibility view V (the plotter's old scratch, still left out of the trace comparisons) | `min/gfx.6502` |
| &2F70-&2FFF | game / sprite bank, one writer a byte | `PQ_*` ring and control; `E_GEN` (&2F7A: the game's count of its view's changes; &2F7B-&2F7F free since clip) | `pf/ipc.6502:55-69` |
| &3000-&7FFF | playfield and sprite banks | the ring: 2,560 eight-byte cells, 72 a row (56 window + 16 gap) | `docs/playfield.md` "How the picture is kept" |
| &8000-&BFFF, bank 6 | playfield bank | elkgame's engine &8000-&8CAC with gaps PF_G1-G4 used; pf code from PF_ORG; the water's code and tables (`pf/water.6502`, to &BBE0 since BG8); the engine's sixteen line tails `pf_tails` &BC00-&BCBF and a dummy &BCC0-&BCCB (BG8: `PF_TAILB`, elkgame `WTAILB`); step page `WPAGE` &BD00-&BEFF (wa); (fx, plan section 55) `pf_fl` &BCCC-&BCD6 after the tails' page's dummy (the flash's pickup; section 51's `pf_qk` and its tables at &BF00 gone) | `pf/pf.6502:1-23,88-121,306` |
| &8000-&BFFF, bank 5 | sprite bank | entries, records, (plan section 72) the line-loop jobs' queue `jq_*` (16 entries, before the images; `jq_n`, `jq_rd`, `jq_wr`, `jq_g` after `D_lp`), images (each hot rectangle inside one page: `sp/mksp.py`, `DATA_AT`), plotter, executor (plan section 93: the sheet and the particles are AUX's), timed code at `KP_TB` (the units' line-loop jobs, the keyboard's way, the particles' entry; `sp/sp.6502`) | `sp/sp.6502:36-481` |
| &8000-&BFFF, bank 4 | game bank | common, low tables and state, hot code, `min/gfx.6502`, `min/part.6502`; (plan section 85) 20 bytes free (the build's count) | `min/layout.6502:35-49` |
| &8000-&BFFF, bank 7 | AUX bank (wa; plan section 93) | the map lookup `aux_map` (&8000-&8A66); (93) the sheet's loop `ax_span` &8A67-, the colour tables `a_ctp` &8C00-&8CFF, the sheet's 86 images &8D00-&976A; the particles &9800-&A977 (`kp_c` with the keys, `kp_s`, their tables, variables and clip copies, `pa_forget`, `pa_clpa`, `pa_init`, the timed unit &A276-&A977); &A978-&AFFF free; `ax_iq`, `ax_ct` and their tables &B900-&B9CD; the thunks `TH_AX` &BEE0-&BF0F and the particles' &BF35-&BF66 (the sprite bank's bytes).  &8A67-&AFFF is reloaded from the disc's `AUXC` by `ld_run` when the Supervisor's overlay has been there (`CT_COLD`) | `pf/aux.6502`, `sp/ax.6502`, `sp/pa.6502`, `sp/axth.6502`, `sp/path.6502` |
| &8A67-&AFFF, bank 7, while the Supervisor runs (sv, 2.13) | sv | `SVA`, the overlay's constant tables, map data, sprite sheet and pure code (over the cold path and the particles, which `ld_run` loads again: plan section 93), loaded when its checksum fails; SV sets `CT_COLD` | `min/sv.6502` |
| &B000-&BEDF, bank 7 (the disc's AUX only) | ui (2.12) | (plan section 93: no `AUX_OS`: the OS is re-initialised on the way out), `AUX_CTL` &B000-&B01F (the position's kind and state, the game bank dirty, entered from the game, the file's name), `AUX_F9` &B040- (the way out of the game) and its copier at &B200, `AUX_P` &B400-&B8DF (the position: the block, zero page at +&400), `AUX_D` &BA00-&BEDF (the default position) | `min/ui.6502`, `min/uiaux.6502`, `min/mkgame.py` |
| before the game (OS) | ui (2.12) | the loader's first stage `EXILE` and second `GO` at &5D00 (MODE 6); the Supervisor `SUPER` &1D00-&2EFA (18 sectors; MODE 2's screen above it; its file buffer `sv_buf`, which holds the font in the file; s54: the font copied to &0400-&0705 and its line of characters at &0740-&077F, the language's workspace, LOW loaded over them; zero page &50-&6B its text plotter's); the title &5800 (MODE 5); zero page &70-&73 the banks found, &74 the title shown, &75-&7E the loader's and the Supervisor's scratch, &80-&8F the Supervisor's; all reclaimed by the game; (sv, 2.13) while F1, F2 or F6 is shown, the overlay `SV` over SUPER at &1D00-&2FBF, the position's copy at &0400-&077D, zero page &00-&8F (&70-&74 kept) | `min/boot.6502`, `min/loader.6502`, `min/super.6502` |
| &BF20-&BF34, playfield and AUX banks | map thunk `TH_MAP` (wa) | page AUX, `JSR AUX_MAP`, page the playfield bank, `JMP pf_plot`: the same 21 bytes in both (immediates at +1, +10 patched by the loader) | `pf/ipc.6502` `TH_MAPX` |
| &BF8C-&BFFF, every bank | inter-bank area | gates, IPC, foreground thunks (same bytes in the game, sprite and playfield banks) | `pf/ipc.6502:36-46,102-122` |

Bank numbers are the loader's choice (defaults 6, 5, 4 and, since wa, 7 for AUX: `ld_bank`, `min/loader.6502`).  **The product
needs four sideways RAM banks (64K) since the water (plan section 48).**

### 1.2 Each layer: what it owns, what it may touch

**(a) The engine (elkgame, in the playfield bank).**
- *Memory*: its variables (`src/pfvars.s`), the tails and line code in the bank.  The only main memory it reads is the lock
  byte &3000 (`src/hw.inc:33`, `SYNCB = $3000`).  It writes the screen only through the window's strip: the entering column's
  byte from the host's buffer and the leaving column's zero, on each window line.
- *Time*: from `frame_irq` (`src/frame.s:32-38`) to the window's exit: the long slot's call (`pfslot_j`), `setup_frame`,
  `ula_apply`, `frame_tail`, the lock (line 0), three slot calls above the window (`pfha_j`, `pfhb_j`, `pfhc_j`,
  `src/raster.s:104-129`), the palette line (29) and the window (lines 30-157).
- *Reads of others*: `wx`, `wy`, `pa0`, `cin0`, `cout0`, `hrow` and the strip buffer, all written by the playfield bank
  (`src/pfvars.s`, comment "(host)").
- *Writes of others*: none.

**(b) The playfield bank (`pf/pf.6502`).**
- *Memory*: its variables `pf_x` .. `pf_py` (`pf/pf.6502:91-121`), `pf_hold` (`:100`), the map, tiles and grid.  The ring
  &3000-&7FFF: it renders map cells, zeroes gap cells and leaving columns.
- *Time*:
  - the long slot below the window: `pf_slot` (`:511-524`) does the step the last tail chose, then hands the rest to the
    sprite bank through `GATE_LQ`, `GATE_LF` or `GATE_MV`;
  - the three slots above the window, which it passes to the sprite bank through gates when linked (`pf_lnk`, `:1935-1972`);
  - the tail `pf_tail` (`:1264-1417`), with interrupts off, called by the stub.
- *Reads of others*: `TH_TG` (&0407, four bytes) in `pf_target` (`:266-270`); (plan section 63) `QK_EQ` (&2F12) in the tail's entry `pt_qe`: read, and taken (&80 -> &40, `LSR`); `pf_init` clears it.
- *Writes of others*: none in main memory.  It calls the sprite bank's `sp_field` through `IPC` (`:248-251`) and its slot code
  through the gates.

**(c) The sprite bank (`sp/`).**
- *Memory*: everything in bank 5: the descriptor table (records, the dirty set, `W_own`, `W_w`: section 2.0), drawn list, colour tables, particles, views.  `SPLOW` code in main memory.
- *Shared memory, by role*:
  - writes `KB_PREV`, `KB_SO`, `KB_PK`, `KB_PKH`, `KB_REQ` (clears it), `PQ_TAIL`, `LW_XD`;
  - reads `PQ_*`, `E_GEN`, `LW_PRE`, `TH_CUR`, `LW_RXI`/`LW_RYI`; the game's zero page (its view and velocities among it).
- *The ring*: it writes sprite bytes (exclusive-or) and particle pixels into cells the ring holds, never gap cells.
- *The game's zero page*: the foreground half reads and writes the plotter's zero page by the game's names (`sp/build.sh:8`).
- *Time*:
  - foreground: `sp_po` (by `TH_SPDRAW`);
  - fixed-time slots: `ss_6`, `ss_7`/`ss_7s`, `ss_8` (particle units, keyboard), and `ss_lq`/`ss_lf`/`ss_mv` (the long slot's
    burn, `sp/part.6502:786-838`);
  - the interrupt with I set: `sp_field` (`sp/sp.6502:221-439`);
  - the tail with interrupts on: `sp_exec` (`sp/dx.6502:59-74`).

**(d) The low stubs (`min/low.6502`, `min/low2.6502`).**
- *Memory*: &0400-&04AC, &29C6-.  They own `cur_bank`, `lw_nq` and the self-modified X/Y immediates `lw_rx+1`/`lw_ry+1`
  (`min/low2.6502:6-12`, `LW_RXI`/`LW_RYI`).
- *Time*: the interrupt's entry and exit, the keyboard read (called from slot 7), the jump start `pf_start`.
- *Writes of others*:
  - `pf_hold` (the playfield bank's variable, through `PF_HOLD`, an address `min/mkbanks.py:57` reads from the symbols);
  - `LW_PRE`, `LW_XD`;
  - the paging register.
- *Reads of others*: `PF_NF`, `PF_JOB`, `PF_BUSY`, `PF_TV`, `PF_REQ` (playfield variables, addresses taken from the image:
  `min/mkbanks.py:27-40,57`).

**(f) The sound driver (`min/snd.6502`, `min/sndl.6502`, `min/sndc.6502`, `min/sndz.6502`; main memory: pages 1, 2 and 4, the cold area's
end, zero page &E0-&F8).**
- *Memory*: its code and bytes (1.1); in the game bank the original's sound tables, which it shares with `play_sound` (the
  original's protocol: section 2.10).
- *Time* (plan section 58): `snd_w1` (90 cycles, fixed) in the frame, at slot 7's start when the window moved this field, else at
  the end of the slot below the window; `snd_tick` (by `snd_run`) from `sp_exec` after the interrupts-off span, interrupts on, in
  every field with a tail, or from the stub with I set in a field that is only its frame; `snd_w2` at `lw_dr` (I set).
- *Writes of others*: `&FE06` (unless `snd_susp`: only `snd_w1` and `snd_w2`); the paging register and `cur_bank` (the game bank for
  the tick; `snd_rx` puts the sprite bank back).
- *Reads of others*: the game bank's sound tables, `sound_data_big_lookup_table`, `volume`; `lw_gm`, `lw_pf`.

**(e) The game bank's thunks and glue.**
- *Memory*: `min/gfx.6502` (`gf_*`, `gs_raw`), `min/part.6502` (`pq_*`).  The `p_es_*` arrays of the unchanged-object skip
  (`min/exile.6502:2947-2959`).
- *Writes of others*: `TH_TG` (`lw_tg`), `E_GEN`, `KB_REQ`, `PQ_HEAD`/`PQ_LOOP`/`PQ_WSEL`/`PQ_WL`/`PQ_DROP`, the PQ ring bodies.
- *Reads of others*: `KB_*`.

### 1.3 One field, who runs when

A field is 312 or 313 lines of 128 cycles (39,936 or 40,064).  The window is lines 30-157; display end is at the end of line
255.

| when | context | who | length | cite |
|---|---|---|---|---|
| display end (line 256) | IRQ, I set | MOS entry, A to &FC, `JMP (&0204)` | fixed | `min/low.6502:73` |
| | IRQ | `lw_irq`: X, Y into immediates; `lw_de`: page the playfield (clears display end) | fixed | `min/low2.6502:34-40` |
| line 256 → line 0 | IRQ, exact time | engine `frame_irq`: parity, **long slot** `pf_slot` (step or idle job, then the sprite bank via `GATE_LQ`/`GATE_LF`/`GATE_MV`: (plan section 66) an idle slot runs eleven particle units (`KP_LN`), a stepped one burns what the step left; (plan section 58) an idle slot ends with `snd_w1`, the sound driver's divider, 90 cycles of `KP_LP`), `setup_frame`, `ula_apply`, `frame_tail` | slot 6,821 idle (6,815-6,823 after steps); stub entry to lock read 7,190 / 7,318 | `src/frame.s:32-38`, `pf/pf.6502:511-524`, `sp/part.6502:786-805`; plan 32-33 |
| line 0 | exact | the lock: one stalled read of &3000 | — | `src/raster.s` |
| lines 0-9 | exact | **slot 6** `GATE6` → `ss_6`: two particle units + pad | 1,171 | `sp/part.6502:822-825` |
| lines 9-19 | exact | **slot 7** `GATE7` (window moved: strip build first, then `ss_7`: (plan section 58) first `snd_w1`, the sound driver's divider, 90 cycles of its pads `KP_S7`/`KP_S7KE`) or `GATE7S` (still: `ss_7s`); the keyboard read here when `KB_REQ` | 1,273 | `sp/part.6502:185-196,826-834`; `src/raster.s:110-115` |
| lines 19-29 | exact | **slot 8** `GATE8` → `ss_8`: two units + pad | 1,235 | `sp/part.6502:835-838` |
| lines 29-157 | exact | palette line, the **window** (strip stores on each line) | 128 lines | `src/raster.s:137-151` |
| line 158 | IRQ, I set | return to `lw_de+9`.  (Plan section 58: `snd_tick` is no longer here; it runs in `sp_exec`, interrupts on, below) | — | `min/low2.6502` |
| | IRQ, I set | (fx, plan section 55) `JSR PF_FL`: `pw_fx` = `FL_W`, `FL_W` = 0 (the flash for the next window); the earthquake's shake is the tail's (`pt_qe`, 2.14) | 41 | `min/low2.6502`, `pf/pf.6502` |
| | IRQ, I set | `pf_hold` set → this field is frame only (`lw_nst`): (section 58) its sound tick here, `snd_run`, I set (owed to the tick under way if this display end came during it) | 0, or the tick's 300-1,950 | `min/low2.6502:41-42,61-62` |
| | IRQ, I set | `PF_TAIL` (skipped when `PF_NF OR lw_nq` = 0): target, squares, next move, maybe its own vertical step | 0 to ~10,600 | `min/low2.6502:43-51`, `pf/pf.6502:1264-1417` |
| | IRQ, I set | `PF_FREND` → `IPC` → `sp_field`: window, clip, L job planning, tail budget | ~150-500 | `min/low2.6502:52`, `sp/sp.6502:221-439` |
| | IRQ, I set | `lw_dr`: `snd_w2` (sfx): the second divider of a noise | 38 | `min/low2.6502`, `min/snd.6502` |
| | IRQ, I set → **I clear** | `lw_dr`: (section 58: in every field with a tail, drawing or not) raise `pf_hold`, page sprite bank, `sp_exec`: save context, `JSR SND_RX`: `cur_bank` the game's, **`CLI`**, the sound tick (`snd_run`: the clock, the envelopes, the choice: `snd_s1`, `snd_wx`, `snd_s2` for the next field's writes), the sprite bank current again; then `xe_run` (nothing queued: straight to `lw_ep`) | from `lw_dr` to the `CLI` 166; the tick 300 idle, 392 mean, 1,950 most (1 MHz, interrupts on); the drawing variable, budgeted to display end (`xb`) | `min/low2.6502:53-60`, `sp/dx.6502:59-217`, `min/sndl.6502` |
| | I clear | `lw_ep`: lower `pf_hold`, restore bank, Y, X, A; `RTI` | — | `min/low2.6502:17-31` |
| | I set | (a frame-only field) `lw_iq`: restore bank; rewind an interrupted screen RMW; `RTI` (section 58: a field with a tail and nothing to draw goes by `sp_exec` and `lw_ep` too) | — | `min/low2.6502:66-95` |
| rest of the field to line 255 | foreground | the game, its thunk calls into the sprite and playfield banks | ~12,544 less the tail | — |

A display end that comes while `sp_exec` is drawing nests:
- it runs the frame and its slots;
- its long slot makes no step (`pf/pf.6502:514-519`);
- it skips its tail (`min/low2.6502:41-42`), so `sp_field` is not called;
- it returns through `lw_iq`, whose rewind applies because `cur_bank` is the sprite bank (`sp/dx.6502:66-69`).

**How late display end's interrupt may be taken** (plan section 57, measured in elkx).  Everything from the interrupt to the lock is
fixed length, so the frame's writes move with the entry.  `ula_apply`'s screen-start writes (&FE02 at h 632, &FE03 at h 712 of line
311 for an entry about 130 units of 1/16 us after display end) must come before the ULA loads its address counter from the
register, at h 1016 of the field's last line (line 311 after a 312-line field, line 312 after a 313-line one).  An entry more than
about 440 units (27.5 us) after display end puts the &FE03 write past that point after a 312-line field: if the screen start's
high bits changed that field (a vertical step across a row, or a column step across a 64-byte boundary), the whole window is read
from the old high bits and the new low bits (64 or 512 bytes out): the window and its margins wrong for one field, palette and
exit lines still 29 and 158.  Later still (the lock read past its window) the palette line is late too.  This is the hardware's
behaviour (the ULA latches the start at the field's start; Clock Signal follows hoglet's reverse-engineered ULA here), not the
emulator's.  Measured: the whole recording in real time enters within 64-255 units of display end every field (elkx `irqpos`),
so 185 units in hand.  Anything that holds the interrupt off past display end eats into that: a foreground `SEI` window (none in
the game's play; the bed's driver had one, section 57) or the stub's own work with I set (`snd_tick`, `PF_TAIL`, `sp_field`,
`snd_w2`, up to `sp_exec`'s `CLI`), which must end before line 255: in the whole recording that span (from `lw_de+9` to `lw_dr`)
is at most 11,770 cycles, ending about line 251; the bed's heaviest field reached 12,340 and was late (section 57.5).
**Since plan section 58** the sound tick is not in that span: it runs after `sp_exec`'s `CLI` (its divider is written by the next
field's frame, in a slot's pad), and every field with a tail goes through `sp_exec`, so the span is `PF_FL`, the tail, `sp_field`,
`snd_w2` and `sp_exec`'s prologue, ending at the instruction after the `CLI` (`SND_RX` + 7).  Whole recording: at most 10,826 cycles
(before: 11,770 to `lw_dr` plus 159 to the `CLI`: 11,929); 12,416 cycles from the window's exit to display end, so 1,590 in hand
(before about 487); display end entered 64-255 units after it in every field, as before.

### 1.4 Colours, the background byte and the clears (BG8, plan section 50)

- **Colour 0 is black always and is what every zero byte shows**: the gap cells, the margins, the lead-in (a 1-bit mode).  No
  palette write ever changes it (the palette line &F7/&DF, VX &FF/&FF, `pf_palfix` for &FE0A-&FE0F: 8-15 as 0-7).
- **The window's background is colour 8**: a byte of two background pixels is **&C0** (`PF_BGB`).  Every window pixel's bit 3 is the
  old one flipped (colour c <-> c + 8, which look alike), so the tiles' front pixels (old 8-15) are 0-7 and old colour 8 (black in
  front) is colour 0.  The water changes colour 8 only, all in &FE08: blue &B7, cyan &B3.
- **What writes window cells** (so gives &C0 for background): the kernel through `es_pt` (`mkpf.py` EORs it), `cj_blank` (into the
  strip buffer), `vj_blank` (into the ring), the strip's entering byte, the copies of the strip buffer (`cz_a`-`cz_c`, `pf_cprows`).
  **What writes margins and gap cells** (zero): `vj_zs`, `cz_z`, the strip's leaving store (`gA`/`gB`: `lda #0`), the idle strip,
  `pf_init`'s clear of the ring.
- **The background tests are flipped**: the plotter's loops `EOR screen : BPL skip` (was BMI), the particles' `CMP #&C0 : BCS plain`
  (was `AND #&C0 : BEQ`).  Images and particle pixels (exclusive-or, no bit 3) are unchanged.
- `BG8=0` in `pf/build.sh`'s and `sp/build.sh`'s environment builds the images as before; checkers find the build's kind by the
  playfield's symbol `pf_bg8` (the sprite bank's `sp_bg8`; the bed's image set: `bg8`).
- (fx) **The flash** turns colour 8 white for one field (&FE08 = &B3, &FE09 = &DB, the palette line's two values) and leaves colour 0,
  so the margins, black (section 2.12).

---

## 2. The API, entry point by entry point

Binding kinds: **F** fixed address (jump table at &8000 of a bank); **T** thunk in the inter-bank area; **P** patched
immediate or operand; **G** gate (inter-bank area, entered by a JSR the engine owns); **A** address read from an image by a
build script.

### 2.0 The retained scene (ret, plan section 59, installed 2026-12-06)

**The model.**  The engine owns the scene; the game describes it and never draws or erases.  Each object slot has one
**descriptor**: what the slot should show.  The game writes it when the object changes and hides it explicitly when the object
goes; each field, within its time, the engine makes the screen match every descriptor.  Drawing is exclusive-or, so taking an
image off and putting one on are the same operation and their order cannot change the picture; only a slot's latest descriptor is
ever drawn (one rewritten before a tail took it was never shown; since plan section 91 a publish waits instead: every descriptor is shown, at most a loop late).  The scroll side is published state with the same kind of rules:
the camera target, the water levels, the flash and the shudder (the map's tiles are immutable).  The design, the alternatives
measured and their prices: `docs/retained-api.md`.

#### 2.0.1 The sprite descriptor table

| element | where | owner | what |
|---|---|---|---|
| **descriptor k** (k = 0-15, the game's object slot; 0 is the player) | the slot's **wanted record**: record entry `2k + 1 - D_b,k` while k is dirty, else `2k + D_b,k` | the game | the object's whole image in world terms: first byte column in the world (`R_cl`, low byte; bits 3-5 its class), first world line (`R_wl`, `R_wh`: 13 bits), lines (`R_hc`), the image's row for the first line (`R_r0`: 0, or the last row up-down), byte columns (`R_n`; **0 = hidden**), the image (`R_cpl`/`R_cph`: its first column's stored column; `R_h`: rows; `R_f`: &80 hot, &40 up-down, bit 0 the sheet's across; `R_k`, `R_ct`: the sheet's pair and colour table), `R_cs` the engine's cost cache (0: not worked out).  A teleporting object's descriptor is its shrunk rectangle |
| what the game gives for it | the game's zero page at the plot | the game | `this_object_sprite`, `_palette`, `_x`, `_x_low`, `_y`, `_y_low`, `_flags` (teleporting: bit 4), the plotter's `this_sprite_flipping_flags` and the resize's rectangle (`d_tw`, `d_th`, `d_ta`, `d_tb`); shown = the new image on the game's view E (skip flags bits 0 and 2 clear) |
| **the dirty set** | `D_c,k` (16 bytes) and its order: the player's slot first, then the ring `D_q` (32) from `q_rd` to `q_wr` | `D_c`, `D_q[q_wr]`, `q_wr`: the game; `q_rd`, the clearing of `D_c`: the engine | `D_c,k` not 0 ⇔ k is dirty; for k > 0, ⇔ k is in the ring once (the player's slot, 0, is never in the ring: dirty by `D_c,0` alone); the engine draws the player's slot first, then the ring's slots in the order they became dirty, the oldest first (plan section 60) |
| **the work flag `W_w`** | sprite bank | set by the game, cleared by the engine | not 0: a slot is dirty (the tail's one test for work, with the L job's `xl_f`) |
| **the write guard `W_own`** | sprite bank | the game | the slot whose descriptor the game is writing (&FF: none) |
| the drawn record | entry `2k + D_b,k` | the engine | what the ring holds of slot k (with the L job, exactly) |
| `D_b,k` | sprite bank | the engine | which of the slot's two entries is drawn |
| the drawn list `D_l`, `D_lp`, `D_ln`; the L job's `xl_*` | sprite bank | the engine | the slots with a drawn image; the cells a step brought in |

**The game's three acts** (the end of `sp_po`, the hosted plot logic, called by `plot_object` through `TH_SPDRAW`; the game
bank's `plot_object` is unchanged):

| act | when (the logic's outcome) | what | label |
|---|---|---|---|
| **show** | Exile's op (the object changed, or its clip by E did), or nothing to do because both images are off E, **and the new image is on E** | `W_own` = k; the descriptor := the image and place now (`dp_new` digests the game's fields into the wanted entry); mark | `dw_show` → `dp_new` → `dw_mark` |
| **hide** | as show, but the new image is off E (or the object invisible) | `W_own` = k; the wanted record hidden (`R_n` 0); mark if the slot is dirty or has an image drawn, else nothing | `dw_hide` |
| **ensure** | the object unchanged and on E (Exile has nothing to do; or makes a strip) | if the wanted record is hidden (only after `sp_init`: a start, a restore, a jump) → show; else nothing | `dw_ensure` |
| *(mark)* | the end of show and hide | if `D_c,k` = 0: `D_c,k` = 1 and, if k > 0, k appended at `q_wr`; `W_own` = &FF; `W_w` = &FF | `dw_mark`, `dw_rel` |

No other code writes a descriptor; the engine never writes one.  The game's own reject and its `&F0` path (`plot_object`) skip
only objects whose descriptor is already hidden, so a shown descriptor always reflects the object's last plot.

**The engine's reconciliation** (`sp_exec` → `xe_run`, the tail, interrupts on, every field with a tail): if `xl_f` and `W_w` are
both 0, nothing; else the L job first (every drawn record meeting the cells the steps since the last tail brought in, drawn there),
then the player's slot if it is dirty (`D_c,0`), then the ring's dirty slots oldest first: for each, stop if it is `W_own` (it and the
rest wait for the next tail); its op's cost (the drawn
record's and the wanted one's, `xr_ci`) against the time left (`xb`; an op of 150 units or more is drawn at once, it fits no tail;
**the player's op** (plan section 65) is always costed, with a margin, and starts only if that fits, else it waits for the next tail
whole while the ring goes on: 2.4's time rule);
the drawn record off and the wanted one on (exclusive-or, cut to the ring: `xe_img`), `D_b,k` flipped, the old drawn entry emptied,
the drawn list kept, `D_c,k` cleared, `q_rd` advanced (not for the player's slot, which is not in the ring).  When the ring is
empty and the player's slot drawn or not dirty, `W_w` = 0.  (An op of the ring alone in its tail is not costed when the time is
ample; the player's op is never taken so, since plan section 65.)

**Rules without SEI** (nesting is one-way: the tail runs inside the interrupt over a suspended foreground and is never interrupted
by it, so each side sees the other's writes at instruction boundaries):
1. The game stores k in `W_own` before it reads `D_b,k` or writes slot k's wanted record, and &FF only after `D_c,k`, `D_q`,
   `q_wr` (so a descriptor is never drawn half written: the tail stops at the owned slot).
2. The game writes only the wanted entry, which is not on the screen; the drawn entry and `D_b` are the engine's.  (Before plan
   section 91 an older wanted record not yet drawn was overwritten in place, never shown; since it, the publish waits for it: `dw_bw`.)
3. `D_c,k` is set before k is appended and cleared by the engine only after k is drawn, so a slot is in the ring at most once and
   the ring (32) cannot overflow with 16 slots; the player's slot (0) is never appended (dirty by `D_c,0` alone, taken first by
   every tail).
4. `W_w` is set by the game after the append and cleared by the engine only when the ring is empty and the player's slot is not
   dirty (the tail takes slot 0 before it looks at the ring); a game write after the clear sets it again.
5. Colour tables are made only by the game's digestion (`ct_get`) and replaced only when no non-empty record uses one (`ct_used`).

**What the screen holds.**  After a tail that empties the ring, every slot's drawn record equals its descriptor, and the window's
held cells hold the map exclusive-or every drawn record cut to them.  A descriptor written in a loop is drawn by the first tail
after it that has the time (an op waited for a later tail about 490 times in the first 8,000 loops of the recording, in 6,505 marks).

**Restore and jump.**  `sp_init` (a start, a restored position, a jump: through `pf_start`) empties every record and the dirty
set; the game's next loop works every object out afresh (`p_es_forget`, `E_GEN`) and shows or ensures each one on E, and the
engine draws them: the full redraw is from the table, refilled by one loop of the game's logic (the only source after a restore: the
saved position has no table).

**Objects leaving the view.**  The plot that takes an object off E, or makes it invisible, hides its descriptor; no drawn image
outlives its object's last plot (no stale-image hole).  What the window still shows of an object off E (the window lagging its
target) is not drawn, as on the BBC.

#### 2.0.2 The published scroll state

| state | layout, owner | writer, when | atomicity | reader, when |
|---|---|---|---|---|
| camera target | `TH_TG` &0407-&040A: byte column (0-2047), line (0-8191, even); the game | `gfx_sync`, at the main loop's top when the view moved, then `TH_PFTARGET` | `pf_target`: `LSR pf_nf`, the copy to `pf_ng`, `INC pf_nf`: the tail never takes a half copy; the latest wins | the playfield's tail: seeks it, a column or two lines a field |
| jump | a target >= 9 columns or 33 lines from the last | `gfx_sync`, the loop after: `SEI`, `pf_start`, `CLI` | the protocol's one SEI: both banks restarted | — |
| map tiles | AUX's `aux_map`, from `map_data`, `background_lookup` and the hash tables | none: nothing in the game writes them (the hash's only stores are its search's sentinel, put back) | — | the playfield's tail, when a square enters the ring |
| doors, switches, transporters, collected objects | background objects; their state the game's | the game's handlers (run by `redraw_screen` as squares enter its view) create the objects | as sprites, through the descriptor table | the engine |
| water levels | `WL_L`, `WL_H` (4 each), `WL_SEQ` &2F08-&2F10; the game | the water loop (the low byte each loop the original writes it); `wl_pubh` on a high byte's change | `INC WL_SEQ`, both bytes, `INC WL_SEQ`; a reader finding it odd keeps the last pair | `pf_water`, every field |
| flash | `FL_W` &2F11; the game | `process_screen_background_flash` (16 white, 0) | one byte; the stub takes and clears it in one go with I set | the stub (`pf_fl`), for the next window |
| earthquake | `QK_EQ` &2F12; the game (the tail takes it) | &80 each shuddering loop (with `lw_nq` set), &10 or 0 each other loop | one byte; the engine shakes the window while it is &80/&40 and settles on the target after (2.14) | the playfield's tail entry (`pt_qe`) |
| view count | `E_GEN` &2F7A; the game | `min_start`; (plan section 76) `vw_make` when the visibility view moves, moved at the last refocus, or is forced | foreground only | `sp_po`, `plot_object` |
| the visibility view's motion (plan section 76) | `VW_DV` &2F7C-&2F7F (x low, x, y low, y); the game | `vw_make` at every refocus; `p_es_forget` (a jump: the target's velocities) | foreground only | `e_view` (the old view) |
| window (plan section 67) | `WP_X`, `WP_Y`, `WP_SEQ` &2F30-&2F34; the playfield | the stub after the window: `pf_fl` returns Z clear when the field's slot moved the window or the last tail stepped it, then `lw_pp`; `pf_start` (`lw_plk`) | the four bytes, then `INC WP_SEQ`: written in the interrupt, so whole between two foreground instructions; the reader reads the count, the bytes and the count again, again if it moved | the game's `vw_make`, at every refocus |

#### 2.0.4 The screen's two views (plan sections 67, 76)

- **What they are.**  Per axis, with W the published window in the game's units (x = column / 8, x low = column x 32; y = line / 32,
  y low = line x 8) and d = T - W (T the target, `target_square_*`): a view is W + d with d limited to its lead: T itself while the window
  is within the lead of it.  Both 7 x 4 squares.  The window only ever moves toward T, so a view is where the screen will be when what the
  game does now is drawn, as far as the lead reaches.
  - **S_v, visibility**: `VW_XL` .. `VW_Y` (zero page &57-&5A), lead `VWMX` 5 columns, `VWMY` 20 lines; its motion `VW_DV` (2.0.2).
  - **S_s, spawning**: `screen_offset_x_low` .. `_y` (the original's copy of its view, game bank), lead `VWSX` 8 columns, `VWSY` 32 lines
    (one square: the smallest lead measured with no object spawned after its square was displayed, plan 76.3); its motion `vm_ds`.
- **Forced.**  `VW_F` (page 2) bit 7: both views are T, their motion the target's velocities, until S_v is within its lead on both axes.
  Set by `gs_jump` (every jump, the start, every restore: the window is put onto the target first), `gs_far` and `narrow_clear_screen`.
  `VWM=1` builds (measuring): always.
- **When.**  `vw_make` (`min/gfx.6502`), from `elk_soff_done` at every refocus; nothing worked out again unless the window was published
  since (`WP_SEQ`), the target moved (its velocities), a driver asked (`vm_ec`) or it is forced.
- **Who reads S_v.**  The plotter's views (`e_view`, its old view from `VW_DV`), the off-screen reject (`p_rj_*`), `sp_eb`, the
  particles' cull (`pq_push`); through the plots, the on-screen flag and so `reserve_objects`' choice of an off-screen slot.
- **Who reads S_s.**  `redraw_screen` (`rd_b`, `min/gfx.6502`; `rd_go`, `rd_gen`, `min/redraw.6502`): when S_s moved as T did (`vm_fz`: S_s
  was T at the last refocus and is now, or forced) the original's rule exactly (the leading strip of the axis that moved, its handlers if
  that axis's low byte was 0 before); else every square of S_s not in S_s less its motion, each with its handlers.  `is_object_offscreen`
  (promotion, demotion, the background object's mark), `get_object_distance_from_screen_centre` (`L355B`: sound distance, eviction), the
  redraw's water (`elk_soff_done`).
- **Who reads T.**  The scroll decision, `refocus_on_player`, the pan, `L158E`, `can_we_scroll_screen`, `gfx_sync`, `gs_jump`, `vw_make`.
  Nothing else: the sprite bank does not import it.

#### 2.0.3 How Exile's source uses it

- `main_loop` → `gfx_sync` (`min/gfx.6502`): the camera target, or the jump.
- `process_object` → `plot_object` (`min/exile.6502`): the off-screen reject and its dry plot, the skip of unchanged objects, else
  `JSR TH_SPDRAW` → `sp_po`: the logic outputs (skip flags, `this_sprite_width`, `plotter_x`, the teleport shrink, against S_v and
  its old view), then one act (show, hide, ensure) on the slot's descriptor; back in `plot_object`, the on-screen flag from the skip flags.
- The water loop: `WL_L`/`WL_H` and `wl_pubh`.  `process_screen_background_flash`: `FL_W`.  The earthquake: `QK_EQ` (2.14).
- `add_particles` → `pq_push` and `pq_tick`: the particles' request ring (2.8), not part of the descriptor table (particles are the
  engine's own, made from requests).
- Nothing in `min/exile.6502` changed for the retained API: the game bank is byte for byte as before; the acts are the sprite
  bank's write path (`sp/plot.6502` `dw_*`).

### 2.1 Foreground → sprite bank

#### `TH_SPDRAW` → `sp_po` (plot an object)

- **Binding**: T at &BFDB (`pf/ipc.6502:44,103-109`): `LDA #spb : STA TH_CUR : STA &FE05 : JSR &8003 : JMP TH_RET`.  The
  immediate is patched by the loader into all three banks (`min/loader.6502:137-150`).  `&8003` is `JMP sp_po`
  (`sp/sp.6502:41`).
- **Caller**: `plot_object`, game bank (`min/exile.6502:2889`, `2921`), foreground, interrupts on.
- **Inputs**:
  - X = the object's slot (= `current_object`);
  - the game's zero page for the object: `this_object_{x,y}{,_low}{,_old}`, `_sprite{,_old}`, `_palette{,_old}`,
    `_flipping_flags{,_old}`, `_flags{,_old}`, `_timer{,_old}`, `skip_sprite_calculation_flags` (bit 7: no old image; bit 5:
    off-screen at last plot; set by `process_object`);
  - (plan sections 67, 76) the visibility view S_v, `VW_XL` .. `VW_Y` (zero page &57-&5A: 2.0.4), and its motion `VW_DV` (&2F7C:
    the old view; it was the scroll's velocities); `E_GEN` (main memory): the views are worked
    out again when it has moved (`e_view`; `po_init` marks them stale by `E_GEN EOR &80`, since section 67: `EOR 1` left them stale
    when the count moved by exactly one before the next plot).
- **Outputs** (the logic outputs, in game zero page):
  - `skip_sprite_calculation_flags` (rotated: bits 0/2 new image off across/down, bits 1/3 old image off);
  - `this_sprite_width` (new image's clipped width, or the strip's width);
  - `this_sprite_height` (excepted from the trace);
  - `plotter_x` = &FF on Exile's op or strip, as the original's loop leaves it (`object_needs_redrawing`, `p_cw_sd`);
  - a teleporting object's `this_object_x_low`/`y_low` (and the carry into `_x`/`_y`) and `zp_various_9c` (`sp/plot.6502:45-97`);
  - `screen_address` (excepted; scratch of the clip arithmetic).
- **Registers**: A lost; X, Y returned undefined (the game reloads X: `min/exile.6502:2890`).
- **Side effects in the sprite bank**: the views `P_V*` when `E_GEN` moved; one act on the slot's descriptor (section 2.0.1): show,
  hide or ensure; a changed descriptor marks the slot dirty (`D_c,k`, the ring, `W_w`).
- **Path** (clip): `sp_po` → `sp_eb` (the one-axis dry plot) or (`e_view` if `E_GEN` moved) → `JMP plot_sprite`, whose RTS is the
  call's; then the act (`dw_show` → `dp_new`, `dw_hide`, `dw_ensure`) and the mark `dw_mark` (`sp/po.6502`, `sp/plot.6502`).
- **Pre**: the game's bank paged with `cur_bank` equal to it; interrupts enabled or disabled (either works).
- **Post**: the game's bank paged again (`TH_RET`); a marked slot is dirty (`D_c,k` = 1, in the ring once), `W_w` set, and `W_own` = &FF.
- **Cost**: [P-clip, 8k] 1.84 calls a loop; the "sprite" context 1,255 (1.84 calls) + 430 cycles a loop (installed: 1,760 + 434).  The views are worked out
  only when `E_GEN` moves; Exile's arithmetic makes the logic outputs only; the drawing's decision adds about 30 cycles a plot.
- **Re-entrancy**: foreground only; never from the interrupt.  The executor may run at any instruction boundary inside it;
  section 2.7 gives the rules that make that safe.

#### `TH_PFTARGET` → `pf_target` (the window's target)

- **Binding**: T at &BFEA (`pf/ipc.6502:45,110-114`) → `JSR PF_TARGET` (&8BF7, fixed, asserted by `pf/pf.6502:202,210`); runs
  into `TH_RET`.
- **Caller**: `gfx_sync` (`min/gfx.6502:218`, `258`), foreground.
- **Inputs**: `TH_TG` &0407-&040A: byte column (0-2047, 2 bytes), line (0-8191 even, 2 bytes).
- **Outputs**: Y = the target's epoch (&40/0).  The target is copied to `pf_ng` and taken whole by the next tail
  (`pf/pf.6502:211-213,266-277,1265-1274`).
- **Atomicity**: `LSR pf_nf` first (no target while being written), `INC pf_nf` last.
- **Cost**: [P22] 35 cycles a loop in `gfx_sync>pf_target`, about one call a loop or less.

#### `gfx_sync` (game glue) and the jump

- **Binding**: game-bank routine, `JSR gfx_sync` at the top of the main loop (`min/exile.6502:6140`).
- **What it does** (`min/gfx.6502:104-259`):
  - converts the target, `target_square_{x,y}{,_low}` (plan section 76), to a byte column and line in `lw_tg`;
  - gives the target if it moved less than 9 columns and 33 lines (`GF_FAR_X`, `GF_FAR_Y`);
  - otherwise waits a loop, then jumps: `SEI`, `pf_start` (`min/low.6502:91-112`: `sp_init`, `pf_init`, `pf_link`), display
    end enabled, `CLI`, `p_es_forget`.
- **Early out**: (plan section 76) when the last refocus's velocities are 0 and nothing is forced: the target has not moved.
- **Cost**: [P22] 207 cycles a loop exclusive, 1.03 calls a loop.  A jump costs about 27 fields of game time
  (`docs/playfield.md` "What the host supplies").

#### `pq_push` (particle request; `add_particles` jumps to it)

- **Binding**: game-bank routine (`min/exile.6502:8172-8174`, `min/part.6502:13-96`).
- **Inputs**: A = how many; Y = the kind; the object's zero page.
- **Effect**: culls by the logical view ±1 square (`min/part.6502:40-52`); writes a 16-byte request at `PQ_HEAD` and then
  advances `PQ_HEAD` (one store, so the request becomes visible whole).  (Plan section 66: the sixteenth byte, `PQ_Q+15`, is the
  kind's flags as the game's `particle_flags_table` has them at the call: the enhanced game rewrites the jetpack's, &ED or &EB, by
  the player's sprite; the sprite bank's copy of the table, `kp_tab`, cannot follow that.)
- **Preserves**: all registers and flags (`PHP` .. `PLP`); no game state changes.
- **Cost**: [P22] 325 cycles a loop exclusive, 1.39 calls a loop.

#### `pq_tick` (once a loop)

- **Binding**: `JSR pq_tick` (`min/exile.6502:7410`) → `min/gfx.6502`.
- **Effect**: increments `PQ_LOOP`.  (Since wa the waterline reaches the particles from the playfield bank's `pf_water` every
  field, `PQ_WL` with `PQ_WSEL` 0: section 2.11.)
- **Preserves**: everything but N, Z.
- **Cost**: about 18 a loop with its JSR (was [P22] 47).

### 2.2 Interrupt (stub) → engine and playfield bank

| entry | binding | context | in / out | cite |
|---|---|---|---|---|
| `PF_FIRQ` = the engine's `frame_irq` | A: the operand of `pf_frame`'s first JSR, read from the image | IRQ, I set, exact | in: bank paged by the `lw_b30` store; out: returns at the window's exit | `min/mkbanks.py:45-47`, `min/low2.6502:40`, `src/frame.s:32-38` |
| `PF_TAIL` = `pt_qe` (plan section 63: the earthquake's test, then `pf_tail`) | A (from `pf_frame`'s JSR; `min/mkbanks.py` reads `pf_nf` from `pf_tail`'s first instruction, through `pt_qe`'s `JMP pf_tail`) | IRQ, I set, any length | takes the target; fills squares; chooses `pf_job`; may make a vertical step itself (`pf_tv`) | `min/low2.6502:46`, `pf/pf.6502:1264-1417` |
| `PF_FREND` = `pf_fr_end` | A | IRQ, I set | X = `pf_job`, Y = `pf_tv OR pf_busy`; calls `sp_field` through `IPC`; the game's copy ends in RTS (`min/mkbanks.py:47`) | `pf/pf.6502:243-253` |
| `PF_HOLD` (variable) | A (symbols) | written by the stub | &FF while a tail draws | `pf/pf.6502:100`, `min/low2.6502:22,56-57` |
| `PF_NF`, `PF_JOB`, `PF_BUSY`, `PF_TV`, `PF_REQ` (variables) | A | read by the stub | whether the next tail has work (`lw_nq`) | `min/low2.6502:43-51` |
| `&8000` `pf_init` | F | foreground, I set | A = bank, X, Y = first square; returns at the first window's exit | `pf/pf.6502:9-11,1775` |
| `&800C` `pf_link` | F | foreground, I set | A = sprite bank (&FF none): writes the gates' bank operands and XORs 14 code bytes between the linked and unlinked forms | `pf/pf.6502:238-239,1935-1972` |
| `&8006`/`&8009` `pf_seekx`/`pf_seeky` | F | (not used by the min game) | — | `pf/pf.6502:223-236` |

### 2.3 Engine / playfield → sprite bank (interrupt)

| entry | binding | context | contract | cite |
|---|---|---|---|---|
| `GATE6` → `ss_6` | G at `IPC-67` | exact, 1,171 from the engine's JSR to its return | two particle units and pad; must leave by `JMP ipc_back` | `pf/ipc.6502:37`, `sp/sp.6502:457`, `sp/part.6502:822-825` |
| `GATE7` → `ss_7` | G at `IPC-59` | exact, 1,273 including the strip build (399) | window moved: the gate calls `ENG_BUILD` first; then a unit, or the keyboard read | `pf/ipc.6502:26-31,38`, `sp/part.6502:826-834` |
| `GATE7S` → `ss_7s` | G at `IPC-48` | exact, 1,273 | window still (build done in the long slot): two units, or a unit and the keyboard read | `sp/part.6502:181-196` |
| `GATE8` → `ss_8` | G at `IPC-40` | exact, 1,235 | two units and pad | `sp/part.6502:835-838` |
| `GATE_LQ` → `ss_lq` | G at `IPC-32` | exact | idle long slot: `KP_LQ`, then (plan section 66) `KP_LN` = 11 particle units (each `JSR kp_unit`, 512, and the count's `DEC sl_n`/`BNE`: 521 a time round), `snd_w1`, `KP_LP` 102 | `sp/part.6502:794-803` |
| `GATE_LF` → `ss_lf` | G at `IPC-16` | exact | idle, strip cells re-worked: 12 × `KP_LI` + `KP_LP` | `sp/part.6502:796-803` |
| `GATE_MV` → `ss_mv` | G at `IPC-8` | exact | after a step: X = units of 12 cycles left (at least 37 column / 31 vertical); (plan section 73) a particles' unit (`kp_unit`, no job) for each 45 of them (the first takes 46), each after a main-memory read that fixes the 1 MHz phase, then the burn (`build/min/stage/fpl/scal`: every way as long as the old burn) | `sp/part.6502:786-793` |
| `IPC` → `ss_f` → `sp_field` | T at &BFCF | IRQ, I set, variable | X = next slot's move (0 none, 1 right, 2 left, 3 down, 4 up); Y = the tail's own vertical step (3/4), bit 7 a square made; Y preserved (`ss_f`) | `pf/ipc.6502:16-19,36`, `sp/sp.6502:219-441,475-481` |
| `SP_EXEC` (&8006) → `sp_exec` | F | tail; entered with I set, runs with I clear | see 2.4 | `sp/sp.6502:42`, `pf/ipc.6502:84` |

Slot lengths are calibrated constants in `sp/costs.6502` (written by `min/h/pcal.mjs`, proved by `min/h/pslot_t.mjs`).  A
slot's every path is the same length by construction:
- balanced branches;
- no branch across a page (`sp/tcheck.py`; `sp/place.py` orders the blocks);
- 1 MHz accesses accounted by measurement.

### 2.4 `sp_field` and `sp_exec` in detail

**`sp_field`** (`sp/sp.6502:219-441`: entered at `ss_f`, which keeps Y in `ss_y`'s immediate; s48: `sf_step` and `xl_mk` are in
line in it), IRQ, I set.
1. Records the step the last `sp_field` prepared (`xl_px`) and the tail's work (`xm_y`).
2. Stores `LW_XD` = the lines of the step the next long slot makes (`m_dy,X`, `sp/sp.6502:226-227`).
3. `sf_step` (`sp/sp.6502:233-322`) advances `w_x`, `w_y`, `w_pa` by both moves and sets `cl_x`/`cl_w`: the columns both windows
   hold.  That is 55 while a column step is in hand, else 56 (`sp/sp.6502:308-320`).
4. `xl_mk` (`sp/sp.6502:323-416`) plans the L job and the tail's time budget `xb`.
5. (clip: `sf_pub`, which published the view the plots clipped to, is gone.)
6. Updates the particle clip (`cl_r`, `cl_n`, `kp_clpa`) and `fl_seq`.
- **Out**: Y preserved (`ss_f`, `ss_y`).
- **Cost**: [P22] about 1,008 cycles a loop for steps, `sf_pub`, `xl_mk` and `kp_clpa`, plus 141 for `kp_forget`, all interrupt
  time; less `sf_pub`'s 222 since clip.

**`sp_exec`** (`sp/dx.6502:59-72`).
- **Entered** from `lw_dr` (`min/low2.6502:53-60`) with:
  - I set;
  - the sprite bank paged, `cur_bank` still the foreground's;
  - `pf_hold` = &FF;
  - the foreground's A in &FC, X and Y in `LW_RXI`/`LW_RYI`.
- **Prologue**: pushes &FC, X, Y, `TH_CUR`; (plan section 58) `JSR SND_RX` (`min/sndl.6502`, main memory): `TH_CUR` =
  the game bank, `CLI`, the sound tick (`snd_run`), `TH_CUR` = the sprite bank and paged, back with interrupts on; (plan section 65) with
  I set for 25 cycles, `xb` less the tick's charge `snd_n` (at least 0) and `snd_n` begun again at `SND_C0`; falls into `xe_run`
  (s48: no JSR).  Entered in every field with a tail since section 58 (with no L job and `W_w` 0 no slot is dirty and `xe_run` leaves at once).
- **`xe_run`** (`sp/dx.6502:74-325`):
  1. builds the L-job hit list (`sp/dx.6502:74-113`); with no job and `W_w` 0 (no slot dirty) it leaves at once (`xr_q`);
  2. works out the bands, only after a new `sp_field` (`sp/dx.6502:122-201`);
  3. runs the L job (`sp/dx.6502:202-205`; `xl_run` is in main memory, `sp/sp.6502:593-655`);
  4. takes the player's slot if `D_c,0` is set (plan section 60), then the dirty slots oldest first (the ring from `q_rd` to
     `q_wr`), stopping at `W_own`.  For each it applies the time rule (the
     cost `xr_ci` of both records, in line), then `xe_slot`, in line: erase the drawn record, draw the wanted one, flip `D_b`, empty
     the old record, update the drawn list, clear `D_c`; with the ring empty it clears `W_w` (`xr_x`).
- **Exit**: `JMP LW_EP` from `xe_run` itself (`sp/dx.6502:121,217`), which lowers `pf_hold`, restores `cur_bank`, Y, X, A, and does
  `RTI` (`min/low2.6502:17-31`).
- **Time rule** (plan section 65 for the charges and the player).  `xb` (zero page &FB) is the time left to display end in 64-cycle
  units: `sp_field`'s class bound (`XB_ID` 168 no step, `XB_ST` 154 a step prepared, `XB_SQ` 124 a square made, `XB_TV` 24 the tail's
  own vertical step; `XB_NT` 189, set at every tail's end, for a field with no `sp_field`), less the sound tick's charge (`snd_n`:
  `SND_C0` 8 + `SND_CC` 11 (or 12) a channel the tick ticked, taken by `sp_exec` after the tick), less the L job's (`XB_LD` 8 + 8 a column
  + the record's `xr_ci`, a record it drew), less each op's cost; zeroed by a display end that finds the tail drawing (`pm_nst`), and an
  op that display end found under way sets it to the next field's less its cost when it ends (`XB_NT` - its cost: `xr_7`).
  - **The player's op** (slot 0, first): always costed; its cost with a margin, `XB_PM` 28 if both its images are drawn whole
    (`xe_img`'s fast path) or `XB_PMC` 66 if either is drawn column by column (a sheet image, or rows the bands cut: `pm_ct` makes
    `xe_img`'s own test), must be under `xb`, else it waits for the next tail (the slot stays dirty, `W_w` set) and the ring goes on with
    the time left.  The margins are the most the model under-estimated the player's op in the whole recording and the bed with the
    budget's error (plan 65).  An op whose cost with the margin is `XB_PMX` (182) or more fits no tail: it is drawn at the head of a tail
    with `xb` >= `XB_PMW` (181, the most a tail has).  The waits are bounded: after `XB_PWN` (6) tails the margin is `XB_PMR` (10) less,
    after `XB_PWX` (25) the op is drawn at the head of the tail whatever its time (`pm_n` counts them; `pm_dc`).
  - **The other slots** (the ring, oldest first): an op whose cost exceeds `xb` waits for the next tail with those after it, unless it
    is at least 150 units, in which case it is drawn now; an op alone in its tail is not costed when `xb` >= 150 (as before plan 65).
- **Cost**: [P22] tail drawing 4,927 cycles a loop over 8k (`prof-22`, ctx.py; s48 batch 1: 4,771, `s48/prof-w5f`; batch 2: 4,759, `s48/prof-w6f`); dispatch and queue 580, cut decisions about
  230, fast-path set-up 255, L job 33, line loops 3,692.  Display ends that found the tail drawing: 688 over the whole recording
  (`docs/irq-sprites-design.md` 28); 893 as installed in section 60, with 224 held steps (2.4.1).
- **Concurrency**: runs nested over the foreground (never the reverse); is never re-entered (`pf_hold` stops the nested field's
  tail).
- **The line-loop jobs** (plan section 72).  A hot image's cell row drawn upright with at least `JQ_M` + 1 (4) lines is not drawn by
  the tail when the next frame's units have room: `qg_u` (`sp/dx.6502`; reached from `qu_cell` and `qu_nx` where the line loop would
  start) copies the loop's operands into the queue (`jq_sl`/`jq_sh` the screen operand, `jq_il`/`jq_ih` the image's, `jq_m` the lines
  less one, `jq_h` the image's rows, `jq_c` the byte columns), counts it (`jq_n`, last) and goes on with the next cell row; each unit of
  the next frame draws one byte column of it (2.8).  The room, `jq_g` in byte columns: 16 when the next long slot does not step (its 11
  units, slots 6-8's 5 at least), 4 when it does (slots 6 and 8): set by `sp_field` from the move it prepared, and to 16 at every tail's
  end, all of it the tail's (plan section 74: section 72's install held back the particles' due work from it, `JQ_P`; no longer,
  since a stepped long slot's burn runs particles' units, plan section 73); so every job is drawn before the next window and before any step the tail did not prepare.  **No op
  waits for the room** (plan section 80): the tail takes each op as the time rule (`xb`, `pm_dc`) allows, queues what fits the room
  and draws the rest of its rows itself.  (Sections 72-78 held an op whose hot cell rows would not all fit, `jd_op`'s bound, for a later
  tail, `xr_jc`, at most `JW_MAX` (3) tails running; measured on the playthrough it cost the worst loops more than it saved and held the
  player's op before a step, section 80.)  Order does not matter: an image has no bits 6 or 7, so the background test is the
  screen byte's own and exclusive-or commutes; a unit's read-modify-write is inside the interrupt, the tail's loops are rewound by
  `lw_iq` as before.  `sp_init` empties the queue (`si_d` clears the four bytes after `D_lp`).  The picture checks
  (`min/h/elkrun.mjs`) count a queued job as drawing under way.
- **Sheet jobs** (plan section 75).  A byte column of a sheet (cold) image's cell row whose pair is inside one stored byte (pair 1-3:
  one read), drawn upright, of at least `JS_M` + 1 (4) lines, whose stored column's rows are in one page, is queued by `qs_q`
  (`sp/plot.6502`, from the sheet loop's head `qs_ph`) while the room has a column: one entry a column, `jq_m` the lines less one
  + &40 (bit 6: a sheet entry), `jq_il`/`jq_ih` the stored column at the cell's first line, `jq_sl`/`jq_sh` the screen operand,
  `jq_h` the colour table (`q_ct`'s operand), `jq_c` the pair's shift (`q_hf`'s opcode; the unit zeroes it when done).  The tail then
  goes on with the next column (`sp/loops.6502` `q_nx`).  Two-read columns (pair 0), up-down images and page-crossing columns are drawn
  as before.  Hot rows are queued from `JQ_M` + 1 = 6 lines now (was 4: the room is shared).  The foreground's `ct_get` does not
  remake a colour table that a live sheet entry names (`cq_1`: `jq_c` not 0, bit 6, `jq_h` the table), since the game may rewrite
  an erased record's entry before the units draw it.

#### 2.4.1 The tail's time, measured (plan section 61; installed in part by plan section 65)

- **The budget `xb`** is `sp_field`'s class constant (`XB_ID` 171, `XB_ST` 156, `XB_SQ` 134, `XB_TV` 42; `XB_NT` 179 for a field with
  no `sp_field`), 64-cycle units from `sp_exec`'s entry to display end, measured in s47.  **Nothing subtracts the sound tick** that
  section 58 put at `sp_exec`'s start (440-476 cycles idle, up to 1,156 / 1,526 / 1,992 / 2,292 with 1-4 channels ticked), nor the L job
  (`XB_LD` is defined and unused; up to 7,762 cycles).  The least time from `sp_exec` to display end (whole recording, 1 in 10,000 /
  the bed): `XB_TV` class 1,739 / 1,421 cycles (42 units = 2,688), `XB_SQ` 7,923 / 8,363 (8,576): those two are not bounds; `XB_ST`
  10,331, `XB_ID` 11,379, `XB_NT` 12,307 cover their constants.  The tail's own work before its first op: at most 298 cycles (1,986 with
  an L job's scan); `lw_ep` to its `PF_HOLD` store 17.
- **The op model** (`xr_ci`) against the op's time from its decision to its end, 136,271 uncut ops: median -74 cycles, 99th percentile
  +1,588, 99.9th +2,598, most +3,898; ratio 1.58 at the 99th percentile.  The per-byte terms are right (hot 25.9, sheet 51 a byte); it
  lacks the op's own ~400 cycles and cannot see the band cuts (`xe_rn`), which a cached cost cannot know.  A bound costs a margin of
  about 32 units a record for 99.9% (16/30 a hot/sheet image for 98.5%).
- **Held steps** (`pf_slot` finding `pf_hold` raised with a move to make; the move kept for the next field): **224 in 333,040 frames
  (0.067%) in the whole recording; 12.3% of frames in the bed** (12 runs).  Display ends that found the tail drawing: 893 in the
  recording (an op of 150 units or more, drawn at once or taken uncosted by the `XB_SAFE` shortcut: 70% of the ops caught; the model
  103; the tick 42; the L job 39); the bed 78,038 (ops of 150 or more 91%).  The lag they add (recovered only when horizontal motion
  stops, or vertically by 4-line fields when no column is wanted): recording, horizontal 84 moves, recovered in 1 field (median), 4
  (90%), 26 at most; vertical 147, in 4 / 8 / 24.
- **Since plan section 65** the tick, the L job and a frame-only field are charged, the constants are bounds and the player's op has a
  margin (2.4's time rule); the figures above are section 61's, of the build before.
- **Built and measured in section 61, not installed** (they cost the bed's throughput; plan 61.5, 61.6): the tick charged (`snd_rx` sets
  `xb = xb0 - snd_n` before its `CLI`, by the last tick's channels; no timing-neutral cost): the recording's held steps 224 -> 182, the
  bed's throughput -0.5 to -1.6%; ops of 150 units or more drawn in column pieces across tails (the drawn record shortened from its last
  column, then the wanted record drawn as the drawn one from its first, the other entry holding an engine mark that a game write ends):
  held steps -30 to -87% in the bed, but throughput -3 to -10%, half-drawn objects in two or three frames each instead of one torn frame,
  and ~300 bytes in the sprite bank (no room in main memory): timing-neutral +84 cycles a loop.

### 2.5 Sprite bank → low, and the stub's own entries

| entry | binding | context | contract | cite |
|---|---|---|---|---|
| `LW_KBD` (&040C) `lw_kbd` | fixed address, asserted | slot 7 (exact) | pages the keyboard (8); 14 column reads into `KB_BUF`; pages 12, then the sprite bank by an immediate the loader patches (`lw_ks+1`); fixed length; A lost | `min/low.6502:36-72`, `pf/ipc.6502:74`, `min/loader.6502:134` |
| `LW_EP` (`lw_ep`) | fixed address (`LOW2_ORG+7` = &29CD), asserted | tail, I clear | end of tail drawing (above) | `min/low2.6502:17-32`, `pf/ipc.6502:84` |
| `LW_RXI`/`LW_RYI` | fixed addresses | read by `sp_exec` | the foreground's X, Y | `min/low2.6502:6-12,32` |
| `pf_start` | low routine | foreground, I set | jump start of both banks | `min/low.6502:91-112` |
| `SP_INIT` (`sp_init`, &2800 in main memory) | fixed (`SPLOW_ORG`) | foreground, I set | A = sprite bank, X = playfield bank, `SP_P+1`/`+2` = first square; empties every record, the dirty set and the drawn list (`W_w` 0); the views to be worked out afresh (clip: no `sf_pub`); `po_init`'s and `kp_init`'s work (in line since s48) | `sp/sp.6502:484-571`, `min/low.6502:16,98` |

Note `min/low.6502:16` names `SP_INIT = &8000`.  The bank's `&8000` is `JMP sp_init` (`sp/sp.6502:40`) to &2800, so both work.

### 2.6 Data contracts

| datum | where | writer(s) | reader(s) | protocol | cite |
|---|---|---|---|---|---|
| records `R_*` (32: entry 2k+b; clip: the object's whole image) | sprite bank | fg writes the wanted entry `2k+1-D_b,k` (the descriptor: section 2.0.1); exec empties the drawn entry (`R_n`=0) | exec reads both; fg's `ct_used` scans all | world-fixed: first byte column (low byte; bits 3-5 = class), first world line (13 bits), lines, image row, byte columns, stored column, rows, kind (&80 hot, &40 up-down, bit 0 mirrored sheet), pair, colour table, cached cost `R_cs` | `sp/dx.6502:33-45` |
| `D_b,k` | sprite bank | exec only (flip after draw) | fg (to find the wanted entry) | read by fg only after it owns k | `sp/sp.6502:95`, `sp/dx.6502:273-275`, `sp/plot.6502:287-291` |
| `D_c,k` (the dirty set) | sprite bank | fg sets 1 when marking; exec clears after drawing | both | `D_c,k`≠0 ⇔ k dirty ⇔ k in the ring once | `sp/sp.6502:94`, `sp/dx.6502:305`, `sp/plot.6502:493-496` |
| the dirty set's order: the player's slot, then ring `D_q`, `q_wr`, `q_rd` | sprite bank | fg: `D_q[q_wr]`, `q_wr`; exec: `q_rd` | both | the player's slot (0) first, by `D_c,0` alone (never in the ring); then the other dirty slots in the order they became dirty; single producer, single consumer ring of 32; the slot is stored before `q_wr` moves | `sp/dx.6502:47-49,213-216,327-336`, `sp/plot.6502:502-515` |
| `W_own` (was `fg_busy`) | sprite bank | fg: k before an act's first write, &FF after its mark | exec | exec stops at the owned slot and leaves it and every slot dirty after it for the next tail: no descriptor is read half written | `sp/dx.6502:50,222-223`, `sp/plot.6502:286,512-513` |
| drawn list `D_l`, `D_lp`, `D_ln` | sprite bank | exec only | exec, `xl_mk` (I set) | non-empty drawn records | `sp/dx.6502:50-52,279-297`, `sp/sp.6502:656-672` |
| `W_w` (plan section 59; `LW_DQ` at &2F00 before, read by nothing since section 58) | sprite bank | fg (&FF at a mark, after the append); exec (0 when it finds the ring empty) | exec (`xr_q`, with `xl_f`) | set after the append, cleared only with the ring empty and the player's slot drawn or clean: a dirty slot always has it set once its mark is done | `pf/ipc.6502:77`, `sp/dx.6502:71,213`, `sp/sp.6502:412`, `sp/plot.6502:515` |
| `LW_PRE` | &2F02 | stub (`INC` on a nested display end in drawing) | exec | change detection | `min/low2.6502:62`, `sp/dx.6502:207-315` |
| `LW_XD` | &2F04 | `sp_field` (lines of the next long slot's step); stub's tail-less field writes 0 | exec (bands now and after) | valid from `sp_field` to the next long slot | `sp/sp.6502:226-227`, `min/low2.6502:96-98`, `sp/dx.6502:147-175` |
| `pf_hold` | playfield bank | stub (&FF before `sp_exec`, 0 in `lw_ep`) | `pf_slot` (no step while set), stub (no tail) | — | `pf/pf.6502:100,514-519`, `min/low2.6502:22,41,56-57` |
| `E_GEN` | &2F7A | game (`elk_soff_done`: `INC` at a refocus with a velocity, or the first after one) | sprite bank's `sp_po`/`sp_eb` (`ev_g`); the game's skip of unchanged objects (`p_es_g`) | both foreground: no sequence (clip) | `min/exile.6502` `elk_soff_done`, `sp/po.6502` |
| `P_V*` (`P_VL/VH/AL/AH/LL/LH`) | sprite bank | `e_view` (fg) from the game's zero page | Exile's plot_sprite (fg) | index 0 new across, 1 old across, 2 new down, 3 old down; the new sizes (7, 4) constants (clip) | `sp/po.6502` `e_view` |
| `WP_X`, `WP_Y`, `WP_SEQ` (plan section 67) | &2F30-&2F34 | stub (`lw_pp`, I set) | `vw_make` (fg) | the count after the bytes; the reader retries while the count moves across its reads | `min/wpub.6502`, `min/gfx.6502` |
| `VW_XL` .. `VW_Y`; `vm_ec`, `VW_F` (game bank) (plan section 67) | zero page &57-&5A | `vw_make` (fg); `vm_ec` by `elk_soff_done`, `VW_F` by `gs_jump`, `gs_far`, `narrow_clear_screen` | `plot_object`, `pq_push`, `e_view` (fg) | foreground only | `min/gfx.6502` |
| `KB_REQ` | &2F6B | game (1 at the end of `process_keys`; takes it back with `LSR` if no slot came) | slot 7 (clears it) | the game's `LSR` is one instruction, so the take-back is atomic | `min/exile.6502:296,746-747`, `sp/part.6502:186-191,827-828` |
| `KB_BUF` (14) | &2F50 | `lw_kbd` (slot 7) | game | written whole inside one slot | `min/low.6502:36-72` |
| `KB_PREV` (14), `KB_PKH` | &2F20, &2F2E | slot 7 (copy before read); game when it takes the request back | game | — | `sp/part.6502:192-195,217-218`, `min/exile.6502:298-305` |
| `KB_SO`, `KB_PK` | &2F5E-F | slot 7 (`kp_kbd`) | game | summary and packed movement keys | `sp/part.6502:197-243` |
| particle ring `PQ_Q` (8 × 16), `PQ_HEAD`, `PQ_TAIL` | &2F70-&2FFF | game: bodies and `PQ_HEAD`; sprite bank: `PQ_TAIL` | the other side | head moved only after the body is written; full when `head+16 = tail` | `min/part.6502:53-86`, `pf/ipc.6502:52-69` |
| `PQ_WSEL`/`PQ_WL` | &2F73-&2F77 | `pf_water` (interrupt, the slot below the window), `PQ_WL` and `PQ_WL+2`; `PQ_WSEL` stays 0 | particle units (interrupt, slots 6-8: after it in the field) | written whole before the readers run in the same field | `pf/water.6502`, `sp/part.6502:138-142` |
| `WL_L`, `WL_H` (4 each), `WL_SEQ` | &2F08-&2F10 | game (`wl_pubh`: the low byte every loop the original writes it; on a high byte's change `INC WL_SEQ`, both, `INC WL_SEQ`); the loader first | `pf_water` | `WL_SEQ` odd: a pair is half-written; the reader keeps the last pair it read (`pw_fl/pw_sl`, `pw_fh/pw_sh`) | `min/exile.6502` `wl_pubh`, `pf/water.6502` |
| `cur_bank` (TH_CUR) | &0401 | every foreground bank switch writes it before &FE05; `sp_exec` sets it to the sprite bank | stub (`lw_iq` restores the paging) | an interrupted switch is redone to the same bank | `min/low.6502:9-10`, `min/low2.6502:66-68` |
| `lw_nq` | &040B | stub | stub | the last tail did and wanted nothing: skip the next | `min/low.6502:26`, `min/low2.6502:43-51` |

### 2.7 Why the foreground/executor sharing is safe without SEI

- **Nesting is one-way.**  The executor runs only inside an interrupt, over a suspended foreground.  The foreground never
  interrupts the executor.  So the executor sees the foreground's memory as it was at one instruction boundary.  The foreground
  sees the executor's work as atomic.
- **The write guard `W_own`.**  The game stores k in `W_own` (`dw_show`, `dw_hide`, `dw_ensure`) before it reads `D_b,k` or writes
  the wanted record, and &FF (`dw_rel`) only after its mark.  The executor compares each dirty slot with `W_own` and stops there.  So
  a half-written descriptor, or a `D_b` about to be read, is never touched.
- **Every wanted record is shown (plan section 91, d6).**  A publish to a slot whose last op is not drawn yet waits (`dw_bw`, `sd_wt`: the
  tail draws the awaited op at once, whatever its time); `gfx_sync` drains the ops published two loops ago (`sp_dr`, X = &80 to
  `TH_SPDRAW`), so none is shown more than a loop late.  (Before it, a rewritten wanted record replaced the undrawn one, never shown.)  The drawn record is erased whole at the executor's next turn.
- **The dirty set's invariant.**  The game appends k only if `D_c,k` = 0.  The executor clears `D_c,k` after it has drawn k.  So
  each slot is in the ring at most once and the ring of 32 cannot overflow with 16 slots; the player's slot is never in it (plan
  section 60: dirty by `D_c,0` alone, taken first).  `W_w` is set after the append and cleared only when the ring is empty and
  the player's slot is not dirty.
- **Shared screen bytes.**  The executor's read-modify-write of a screen byte can be split by a nested display end whose
  particle units write the same byte.  `lw_iq` (`min/low2.6502:66-95`) rewinds the executor to the byte's load.  The hot and
  sheet loops' RMWs are in one page (`sp/loops.6502:1-11`, asserted by `min/mkbanks.py:49-56`).
- **The views.**  (clip) The game's view and `E_GEN` are written and read in the foreground only: no snapshot protocol.
- **No step under a half-drawn span.**  `pf_hold` makes a nested field's long slot do the idle job (`pf/pf.6502:514-519`).  The
  ring therefore cannot move while a span is half drawn.  The postponed move is the one `sp_field` already assumed "at the next
  long slot".
- **Colour tables.**  `ct_get` replaces a table only if `ct_used` finds no non-empty sheet record using it
  (`sp/plot.6502:805-819`, `sp/sp.6502:718-737`).  Only the foreground creates records, so a free table cannot become used
  while it is rewritten.  **Limitation**: after 16 tries it overwrites the next table regardless (`sp/plot.6502:814-815`).  If
  every table is in use, a queued or drawn sheet record could then erase or draw in the wrong colours.  **Measured (s48,
  `docs/minimal-port-plan.md` 45): over the whole recording 456 tables were made and every try reached `ct_used` (elkx XHITS on
  `cg_n` and `cg_j`, 456 each): the forced overwrite never happened.**  It is not impossible (32 records could be sheet images in
  more than sixteen palette-and-way kinds), so the code stays.
- (The `D_e` comment in `sp/dx.6502`'s header was corrected in s48: the drawn record is always erased, `docs/irq-sprites-design.md` 22.1.)

### 2.8 Particles and keyboard, as API

- Particles live wholly in the sprite bank's fixed-time units (`sp/part.6502:1-24`):
  - the game only appends requests (`pq_push`) and ticks (`pq_tick`);
  - the units open requests, make particles and step them.
- Each step clips the pixel to the clip:
  - columns: `cl_x` .. `cl_x+cl_w` (`sp/part.6502:329-338`);
  - rows: `cl_r` .. `cl_r+cl_n` (`:348-359`);
  - a particle that leaves is removed.
- `kp_forget` (`sp/partf.6502:42-120`) forgets kept pixels in cells a step takes, so a pixel is only ever erased where it still
  is.
- Particle state is fenced off from the game (PISO).  The oracle has none.
- (Plan section 66) **What they keep of the original**, and the check that holds them to it:
  - their own random numbers, `cr_rng`, start as "EXIL" (&45 &58 &49 &4C, given in the image at `kp_c`'s gap: `sp/sp.6502`); all 0,
    the sum `KRND` stays 0 and every particle had its kind's least life, its base speed and no spread (sections 10-65);
  - a request carries the kind's flags as the game has them (`PQ_Q+15`, above); the object's velocity is added to a particle's by
    the flags' bit 0 (the original's &01), in `kp_make`;
  - `kp_make` makes no move: the particle's life is one more (`SEC`) and its vertical velocity one gravity less (type bit 4), so
    its first step makes the original's move at the making and shows the original's first pixel (moved by the object's own velocity,
    which the object has also moved by the time the step comes: the same place against it);
  - a pass (one step of every particle) a game loop, as the original: the idle long slot runs eleven units as well as the five or
    six above the window (17 a still field, 5 a stepped one; plan section 73: a stepped long slot's burn runs a particles' unit for each
    540 cycles the step left, `ss_mv`/`sm_u`, `KMV_N` 45 units of 12 cycles: up to 5 more a stepped field, about 2 on average);
  - (plan section 72) every unit is entered at `kj_first`: a line-loop job queued by the tail (2.4) is done first (`kj_go`: one byte
    column of one cell row, its missing rows padded, the entry's next column; 506 cycles, `KJ_P`; plan section 75: a sheet entry,
    `jq_m` bit 6, is `ks_go`'s: each row the two pixels' colours from the colour table, whose no-pixel entry is 0, so no test, then
    as a hot row; 42 cycles a row, missing rows `KS_N` turns of 7; `KS_P`); else the particles' unit, six cycles
    shorter for the test (500: `pcal.mjs UNIT=500`), so every slot keeps its length.  `min/h/jcal.mjs` checks every way on elkx
    (sheet entries with random colour tables too; cells in the window's rows)
    (the unit's length, the slots', the screen bytes against a model);
  - not kept: a double-height particle (type bit 6) is drawn one pixel high; the clip is the Electron's window (7 x 4 squares), not
    the enhanced game's 8 x 8; the colour under water is by life and place, not random.
  - `min/h/pfid.mjs` (in `min/grind/gate.sh`, step 5): lifetimes, the life's spread, steps a loop, spawn places and spreads and the
    wind's speed in two scenes of the recording against the BBC original's (`min/h/pfid-ref.json`, made by `min/h/pfid-bbc.mjs` on
    beebjit), and no request dropped.
- **Keyboard**: one fixed-length read a loop on request, in slot 7 (`sp/part.6502:826-834`, `min/low.6502:36-72`).  The packed
  summary is made in the same slot (`kp_kbd`).  A loop shorter than a field reuses the previous read (`min/exile.6502:289-305`).

### 2.9 Engine-side changes in elkgame

- **Committed on `pf-lock1`** (`git diff 51d78c0 HEAD`, 18 files, +564/−31; the port's copy is `docs/elkgame-pf.diff`):
  - the options `HOSTED`, `RTCSTART`, `HSLOT`, `HOSTBUF`, `PF` (`src/hw.inc`; only `PF=1 HOSTED=1 HOSTBUF=1 HBUF_LIN=1 SCRMODE=2
    WINH=128 Y0=30 WIN_W=56`, `cfg/pf.cfg`, is calibrated and checked);
  - the engine's entry table becomes the bank's (`src/raster.s:19-27`);
  - the frame is entered from the host's display-end handler (`src/frame.s:24-38`, `frame_irq` calls `pfslot_j`);
  - the three slots above the window are JSRs the bank patches (`pfha_j`, `pfhb_j`, `pfhc_j`);
  - the strip's bytes come from the host's buffer (`HOSTBUF`: `src/strip.s:78`, `src/frame.s:126,171`);
  - the host keeps the ring addresses (`src/pfvars.s`);
  - the leak byte &7E07 is left alone (`src/strip.s:346`).
- **Uncommitted** (`src/raster.s`, the change in `build/min/stage/s32/elkgame-raster.diff`; the file before it in
  `build/min/stage/s32/elkgame-before/`):
  - in `PF` builds the engine no longer calls `build` after line 9's write;
  - the slot `pfhb_j` grows to `CAL_TB + CAL_PFB` + the build's 399 = 1,273 cycles, and the bank calls the build (within slot 7
    when the window moved, or in the long slot when it did not);
  - without `PF` the source assembles to the same bytes (plan section 33).
- **Uncommitted since sfx** (`tools/gen.py`, `Makefile`; the files before it in `build/min/stage/sfx/install-before/elkgame/`):
  `SNDBIT=1` ORs 2 into every mode value (M1-M7, and the tables gen.py makes from them), so that every `&FE07` write leaves
  comms mode 01, sound, on; `pf/build.sh` passes it.  Only immediates change: every path is as long as before.  Default 0: other
  builds (the world scroller) are byte for byte as before.
- **Uncommitted since wa** (`tools/gen.py`, `src/raster.s`, `src/cal.inc`, `Makefile`; the files before it in
  `build/min/stage/wa/install-before/elkgame/`): the option `WATER=1` with `WPAGE` (the step page's address), section 2.11.  Y holds
  `hrow` through the window (`backP: ldy hrow`); the tails load X; the window's variants do the water's palette work (`wvariant`,
  pads corrected by `CAL_W*`, `CAL_WN*`, `CAL_L*` in `src/cal.inc`); the palette line's variants sit in holes of the line blocks
  (`VSP_SLOT`); `config.inc` exports `T9X`, `T9X5`, `vw0b8`, `vw0c9`, `vw0n9` (and `vw1b8`, until plan section 69).  `pf/build.sh` passes `WATER=1 WPAGE=0xBD00`.
  Every path is as long as before.  Default 0: other builds (the world scroller, the mode 1/2 demos) are byte for byte as before.
- **Uncommitted since BG8** (`tools/gen.py`, `Makefile`, `src/raster.s`; the files before it in `build/min/stage/sw/install-before/elkgame/`):
  with `WATER=1`, the option `WBG8=1` and `WTAILB` (the tails' page): the window's variants read &FE09 instead of writing it (`bit`,
  as long); the u = 0 variant's tag writes colour 8 blue (`vw0b8` = &B7); each line block ends `DELAY BLK_LEN-c-3 : jmp
  TAILB+12 i` and the tails are the host's (`pf_tails`); `TAILL`/`TAILH` and `wtP` point there; `config.inc` gives `TAILB`; `gA`, `gB`,
  `vav` exported.  Every access where it was.  `pf/build.sh` passes `WBG8=$BG8 WTAILB=0xBC00`.
- **Uncommitted since cy** (plan section 62; `tools/gen.py`, `src/cal.inc`, `Makefile`; the files before it in
  `build/min/stage/cy/install-before/elkgame/`): with `WBG8=1`, the option `WCYAN=1`: the u = 0 variant's tag (X = M5+1) takes `beq` with an
  offset the host writes (`vw0br`) to one of three paths, each `lda # : sta : PADN CAL_WT0 : jmp (VRET)`: `vw0pc` &FE08 = &B3 (colour
  8 cyan), `vw0pb` &FE08 = &B7 (blue), `vw0pf` &FE09 = &DF (red off); the untagged path's every access where it was, the tagged write in
  the same 1 MHz slot as the single tagged path's before (`CAL_WT0` = 11, measured).  `config.inc` gives `WCYAN`; `vw0br`, `vw0pc`,
  `vw0pb`, `vw0pf` exported.  `pf/build.sh` passes `WCYAN=$BG8`.  Default 0: every other build byte for byte as before (the world
  scroller's binaries: checked).
- **The real ULA only** (plan section 69, commit on elkgame `pf-lock1`): the lead-in tables (`VSP_BY_X`, `VSPH_BY_X`, `VS2_BY_X`,
  `VA_BY_X`, `VC_BY_X`) have 8 entries, by `wx & 7` (they had 16, by `(wx & 7) | sched`); `sched`, the comma/full-stop keys and
  `SCHED` are gone, and with them `ENG_SCHED`; there is no variant 1 (`VS21`, `VSP1`, `vw1b8`, `CAL_W1`, `CAL_WN1`); `setup_frame`'s
  `ora sched` is a `bit tv` of the same length and time; `cfg/pf.cfg` places `HBUF` at &8C00, as before, so that `PF_ORG` is where it
  was (the gap below it, `PF_G1`, is 41 bytes longer and starts at &8AE4).
- **The contract a `HOSTBUF`/`PF` host must keep** (from `src/pfvars.s`, `src/raster.s:110-115`, `src/frame.s:24-30`,
  `src/strip.s:43-60`, `src/hw.inc`, `docs/playfield.md`):
  1. Enter `frame_irq` from the display-end interrupt within a fixed number of cycles; the slot burns are calibrated to the
     stub's length (`PF_U_LKC`, `PF_U_LKV`: `pf/pf.6502:36-37`).
  2. `pfslot_j`'s callee takes exactly the time from the interrupt to the lock.  Each of `pfha_j`/`pfhb_j`/`pfhc_j` takes exactly
     1,171 / 1,273 / 1,235 cycles from JSR to return.  No main-memory access may be left pending across the lock.
  3. Before the build runs, the host sets `wy`, `cin0`, `cout0` (the entering and leaving cells of the first window line's row;
     one gap cell in an idle field) and `pa0`, `wx`.  The host calls `build` once a field, any time after the long slot has set
     those and before the palette line.
  4. The host fills the strip buffer (`HB` = `ENG_HBUF0`; line L at `HB+8+L`) and sets `ENG_HROW` (8 when idle:
     `pf/pf.6502:512-513`).
  5. The ring's gap cells in displayed rows stay zero; only the host writes the ring outside the strip.
  6. The engine reads no main memory but &3000 (the lock) and touches none but the screen and stack.
  7. (`WATER`, before BG8) The host keeps Y's tails as built (`ldx vav : ... : stx &FE07`) but for at most one a field, which it may make
     `ldx STEP,y` with its store `&FE08` or `&FE07`, outside the window (slot 8), and puts back the next; it fills the step page
     (`WPAGE`: steps and `T9X`/`T9X5`) and the palette line's immediates (`ENG_PAL8V`, `ENG_PAL9V`) before the palette line.
  8. (`WBG8`) The host provides the sixteen tails at `WTAILB` + 12 i, each `ldx vav : lda HBUF0+o,y : stx &FE07 : jmp gA/gB` as the
     engine would have made it, and may patch two a field (`ldx STEP,y`, store &FE08 or &FE07) outside the window, putting back the
     last field's two.  (`WCYAN`) A tail may store &FE08 or &FE09 in place of the blip unless it is tail 7 or 15 (the right margin of
     a row's last line) and u = 0; such a tail's tag (M5+1) makes the u = 0 variant's write chosen by `vw0br`'s offset, which the host
     writes outside the window (slot 8).

### 2.10 Sound: the effects driver (sfx, installed 2026-12-05)

The Electron has one square-wave channel: `&FE06` holds the divider S (the ULA's flip-flop toggles every (S + 1) × 16 µs:
31,250 / (S + 1) Hz), and `&FE07` bits 1-2 = 01 turn it on.  There is no volume and no noise.  Exile's four SN76489
channels (0 noise, 1-3 tone) are rendered on it by `min/snd.6502`; the game's side is unchanged.

**The request is the original's own.**  `play_sound` / `play_sound2` (`min/exile.6502`, unchanged) pick a channel and write
the sound's two envelopes (amplitude, pitch: table index, start value, count) and its distance into the original's
tables in the game bank (`sound_channel_table_indexes`, `sound_duration`, `sound_duration_low`, `sound_channel_counters`,
`sound_data_11c4`, `sound_channel_distances`, `sound_channel_data_ls`).  Those tables are the queue: there is no other.
Since the driver now runs the envelopes down, `play_sound` finds free channels as the original did; its traced effects
(zero page) are the same on every path, so the timing-neutral trace is unchanged.

| entry | binding | context | contract | cite |
|---|---|---|---|---|
| `snd_w1` (`SND_W1` &04DC) | (plan section 58) `JSR` from the sprite bank's slot code in every frame: `ss_7`'s first instruction when the window moved this field, else the end of `ss_lq`/`ss_lf` (the slot below the window) | IRQ, exact time, I set, the sprite bank paged | fixed length (90 cycles with its `JSR`, no branch): X = 2 `snd_wx` + (`snd_susp` not 0); STA `&FE06` only for X = 2 (else BIT `&FE06`: the same cycles, no effect); `snd_s1` to `snd_ls`+X (`snd_last` only for X = 2); `snd_sync` = X.  A, X lost | `min/sndl.6502`, `sp/part.6502` |
| `snd_rx` (`SND_RX` &04F8) | (section 58) `JSR` from `sp_exec`'s prologue | IRQ, I set on entry, the foreground's context on the stack; returns with interrupts on, the sprite bank paged and current | (plan section 73: `snd_run`'s work in line) `cur_bank` = the game bank, paged, with I set; `INC snd_q`; `CLI`; unless a tick is under way (owed: `snd_q` not &FF before), `JSR snd_tick_g`; `cur_bank` = the sprite bank, paged | `min/sndl.6502`, `sp/dx.6502` |
| `snd_run` | (section 58) from the stub's `lw_nst` (a frame-only field, I set); (until plan section 73) from `snd_rx` | the game bank left paged | `INC snd_q`: if it was not &FF a tick is under way (a display end nested into it) and this one is owed: back at once; else the tick, then each owed one (`snd_out`: `DEC snd_q`, again unless &FF).  One tick a field always, the clock with them | `min/snd.6502` |
| `snd_tick` | (section 58) `snd_run`'s body; before, `JSR` from the stub just after `PF_FIRQ` returned (line 158, I set) | IRQ, interrupts on (or I set in a frame-only field); the game bank paged | pages the game bank (`lw_gm`); runs the original's tick on the tables (`snd_proc` = `process_sound`, verbatim, with its carries; the amplitude's fall by 2 when its envelope ends), then chooses one divider: (section 58) writes no hardware: `snd_s1`, `snd_wx` (it differs from `snd_last`, or `snd_sync` bit 0: a write is due) and `snd_s2` for the next field's `snd_w1` and `snd_w2`; A, X, Y lost; uses no game zero page | `min/snd.6502` |
| `snd_w2` | `JSR` from the stub at `lw_dr`, after the tail (not in a nested field) | IRQ, I set | the field's second divider (`snd_s2`), written if it differs from the last: a noise's second random value, else the same as the first (no write).  Not at `lw_ep`, which runs with I clear: an SEI there made a display end wait (plan 47.3) | `min/snd.6502` |
| `snd_susp` (&E0) | zero page | the sample player's | **suspend/resume**: below | `min/snd.6502` |

**The choice** (once a field, after the tick):
- a channel's level is the original's: amplitude less distance, clamped at 0, AND `volume` (0-255; a chip step is 16);
- a tone channel is heard at `SND_THR` = &60 and above (6 steps of 15, -18 dB); the noise channel at `SND_NTHR` = &10, with
  `SND_NB` = &40 added (a noise is not masked by a tone of its own level);
- the loudest wins; ties go to the higher channel number;
- tone: S + 1 = N / 4, rounded (N the SN's divider, 125,000 / N Hz, from the original's pitch map): the BBC's pitch within
  the rounding (a few cents to ~70 cents at the top, where S is small);
- noise (all of Exile's are white): two pseudo-random dividers a field (8-bit LFSR), in the band of the SN's noise rate (bits
  0-1 of its register): S 3-63, 7-127, 15-255 for shift rates 7,812, 3,906, 1,953 Hz (`snd_nm`, `snd_nl`, &E9-&F0);
- nothing heard: S = 0, a 31.25 kHz square wave, above hearing (the user's audio player uses it as its carrier);
- `&FE06` is written only when S changes.

**Suspend/resume contract (for the sample player).**
- `snd_susp` (zero page &E0) belongs to the sample player.  The driver never writes it (the loader sets it to 0).
- **Suspend**: the sample player stores a non-zero value in `snd_susp` *before* it first touches `&FE06` (or `&FE07`'s sound
  bits).  From the driver's next instruction boundary on, neither `snd_w1` nor `snd_w2` writes the hardware (since plan section 58
  they are the only writers; `snd_tick`, which runs with interrupts on, writes none): both test `snd_susp` (both run with I set)
  immediately before their write.  The envelopes go on being ticked, so sounds keep their timing
  and end when they would have ended; `play_sound` goes on taking requests.
- **Resume**: the sample player stores 0 when it has finished with the hardware.  At its next `snd_w1` (within one field) the
  driver writes its current divider whether or not it changed (`snd_sync`, &E1: `snd_w1` leaves its bit 0 set while suspended, and
  the next tick asks for the write).
- **What the sample player must leave**: `&FE07`'s sound bits as the engine's mode writes keep them (01, SNDBIT: every mode
  value the engine writes carries them, several times a line), or put them back before it clears `snd_susp`.  The driver
  never writes `&FE07`.
- **Channels**: the original's `sound_max_channels` (3; the BBC's enhanced version makes it 2 while a sample plays) is
  honoured by the tick, so a sample player may also take a channel's requests away as the BBC's did.
- **Timing** (plan section 58): `snd_w1` writes in the frame (slot 7's start or the end of the slot below the window: lines ~12 or
  ~304, fixed); `snd_tick` runs with interrupts on in `sp_exec` (about 300 cycles idle, more with sounds: below) and writes nothing;
  `snd_w2` at `lw_dr`.  A sample player in the frame's fixed slots is not disturbed by the tick; one in the tail must not assume
  the driver is absent unless `snd_susp` is set.
- **The beat** (section 58): the tick's inputs are what they were (nothing of the foreground runs between the window's exit and
  `sp_exec`), so the dividers are the same, field by field; each is written by the next field's frame, about 8.8 ms later than at
  line 158 in a still field (the same sequence of writes, the effects' WAVs the same but for that shift: plan 58.5).

**Data contracts** (additions to 2.6):

| datum | where | writer(s) | reader(s) | protocol |
|---|---|---|---|---|
| the original's sound tables (`sound_duration` .. `sound_channel_data_ls`) | game bank | `play_sound` (fg, a channel's entries, with interrupts on); `snd_tick` (IRQ: counters, durations, indexes) | both | the original's protocol, race included: a request interrupted half-written is ticked half-written for a field (as on the BBC) |
| `sound_data_big_lookup_table` | game bank | the game (byte 207, chatter's pitch) | `snd_proc` | as the original |
| `volume` | game bank | the game (the sound key) | `snd_tick` | as the original |
| `snd_susp` &E0 | zero page | the sample player | the driver | above |
| `snd_sync`, `snd_rnd`, `snd_used`, `snd_bv`, `snd_bx`, `snd_s2` &E1, &E3-&E7; `snd_nm`/`snd_nl` &E9-&F0; (section 58) `snd_s1`, `snd_wx`, `snd_q` &F1-&F3, `snd_ls` &F5-&F8 (`snd_last` &F7) | zero page | the driver (the loader sets &E0, &E1, &E3, &E9-&F3) | the driver | IRQ only: `snd_tick` writes `snd_s1`, `snd_wx`, `snd_s2` (interrupts on: a display end nested into it is a frame only, its tick owed through `snd_q`); `snd_w1`, `snd_w2` (I set) read them |

**Cost** [M]: foreground: the game's code is unchanged; the timing-neutral `free_cycles` moved by +3,556 cycles over the whole recording, +0.03 a loop, the trace identical (the path `play_sound` now takes).
Interrupt (real time, 1 MHz code; elkx lspan over 8,000 loops): `snd_tick` about 300 cycles a field idle, 392 on average, 1,950
at most (four channels busy); `snd_w2` 38.  (Plan section 58: the tick's time is out of the interrupts-off span, with interrupts on;
`snd_w1` 90 cycles in the frame's slots, from their pads; bytes: page 2 &0236-&02F4, page 1 &0100-&0176, page 4 &04DC-&050B, the
cold area's &27F1-&27FE, zero page 23.)  Before: page 2 &0236-&02F0 (187), page 1 &0100-&0176 (119), zero page 16, low2 6
(two JSRs), the loader 54; the banks none (the playfield bank's mode immediates change: SNDBIT).

**Emulator** (plan section 64): Clock Signal's Electron sound generator now toggles every (S + 1) x 16 us and its counter runs
through sound-mode changes (fork branch `electron-sound-period`, applied to `~/elkgame/emu/clk`).  elkx's own speaker output now
matches the ULA model (`sfx/tools/render_ula.py`) in pitch.  Sound has no effect on the timing-neutral trace.

---

### 2.11 The water: the palette split, and the AUX bank (wa, installed 2026-12-05; BG8 since plan section 50)

**Since cy** (plan section 62): the blip matters only where a row's last line ends.  (u is never 1: the lead-in is u = t + 1, 0 when
t = 0.)  At u = 0 tails A and B store &FE08 (or &FE09) as for u >= 2 unless one is a line-7 tail (7 or 15; at most one of the two
is): that one keeps &FE07 with the tag M5+1 on its line, and the variant writes cyan (tail A), &FE09 = &DF (tail A in a flash) or blue
(tail B), by `vw0br`.  `pf_water` keeps two class codes, `pw_c` (u >= 2: 2 x the class) and `pw_c + 1` (u = 0: 2 x cp, `pw_tcx` by
16 x the class + tail B's block: cp 4-6 the line-7 cases); `pf_haw` takes one by `pw_bbx` (1 for u = 0); the kind's tables are by cp
and the flash (32 bytes each; `pw_cb` indexed by `pw_b4` + the range); `pf_hcw` writes `vw0br` (its stores paired by X and Y to make
room).  Tail B's tag table (M5, M5+1, M5) replaces the flat M5 one.  The surface is cyan at every u, on window line 0 too.

**Since BG8** (plan 50.4): colour 8 is the water's, all in &FE08; **two tails a field** are patched (A: line n, normal / cyan /
blue below; B: line n + 1, normal / blue), both `stx &FE08` for u >= 2; for u = 0 A's tag M5+1 on line n (the variant writes colour 8
blue, no cyan) and B's table is M5 throughout.  The variants write no palette register.  `pf_water` (324 cycles) also works out tail
B's block, both tails' Y and their places in the tails' page (`pw_la`, `pw_lb`; the dummy &C0); `pf_haw` (96) the palette line's
&FE08 and both step tables' operands (`pw_oa`, `pw_ob`); `pf_hcw` (156) puts back the last two and patches two, all in the one page.
Step tables at 143/168, 142/169 (A) and 141/170, 139/171 (B); `T9X`/`T9X5` are read for their timing only.  The rest of this
section is the wa version.

The BBC shows the water by a palette change at the waterline (O:3913-3951): colour 0 blue under it, the surface line cyan.
The port does it in the engine's window code, once a line where needed, with nothing timed moved (plan section 48).

**The game's side.**  Unchanged in what it computes.  Its water loop (`min/exile.6502`, `IF MIN`) also stores each level it
writes into main memory: `WL_L,X` every loop the original writes the low byte; when a high byte changes, `wl_pubh` does
`INC WL_SEQ`, both bytes, `INC WL_SEQ`.  About 4 cycles a loop.  The loader writes the first levels (`ld_go`).

**The playfield bank's side** (`pf/water.6502`), three pieces of fixed length, each taken out of a burn or pad:

| piece | where | cycles | does |
|---|---|---|---|
| `pf_water` | the slot below the window, after `pf_slot` (`pf_slw` is the engine's `pfslot_j`) | 300 | the window's x range from `pf_x` (`pw_rt`); the level (the range's, or range 1's if higher, as `get_water_level_for_x`), fresh unless `WL_SEQ` is odd; the particles' copy (`PQ_WL`); D = level - (8 × `pf_y` + 1), unsigned; the waterline's window line n = D >> 3 and its class (0 the window under water, 1 the surface on line 0, 2 on lines 1-127, 3 below); the tail to patch and the hrow it will see |
| `pf_haw` | the start of slot 6 (`pfha_j`), then `pf_ha` or the sprite bank's gate | 48 | the tails' kind (u = 0: the blip is MODE 5; by `wx & 7`, `pw_bbx` 8 entries) and the palette line's two values (`ENG_PAL8V`, `ENG_PAL9V`: line 0 blue, cyan for class 1 when u ≥ 2) |
| `pf_hcw` | the start of slot 8 (`pfhc_j`), then `pf_hc` or the gate | 156 | puts back last field's tail (`ldx vav`, `stx &FE07`), patches this field's (`ldx STEP,y`, `stx &FE08` or `&FE07`); unless the class is 2 the patch goes to a 12-byte dummy |

The burns that pay: `PF_W_SLOT` (300) out of the long slot's leftover (`PF_U_COL`, `PF_U_V`, `PF_U_LKC`, `PF_U_LKV`,
`PF_GIVU_PAD`, `PF_BURN_IDLE`), `PF_W_S6` (48) out of `PF_US_A` and the sprite bank's `KP_S6`, `PF_W_S8` (156) out of `PF_US_C` and
`KP_S8`.  The slots' lengths, JSR to return, are unchanged (1,171 / 1,273 / 1,235; the long slot as before).

**The engine's side** (elkgame `WATER=1`, section 2.9): Y = `hrow` through the window; each tail is `ldx vav : lda HBUF0+off,y :
stx &FE07`; the window's variants (`VS2_u`) do the palette: u ≥ 2 stores `T9X[X]` to `&FE09` (X was stored to `&FE08` by the
tail), u = 0 tests X = M5+1 and writes blue and cyan.  The step page `WPAGE` (&BD00-&BEFF) holds two step tables for
each kind (values 143/168 for `&FE08`, 142/169 for the M5 tags), placed by Y's range, and `T9X`/`T9X5`.  A patched tail runs
eight times a field (once each sixteen lines); its other rows' Y read values that leave the palette as it is there.

**The AUX bank** (bank 7): the map lookup (`pf_sq`'s callee, 2,662 bytes) moved out of the playfield bank to make room.
`pf_sq` is `LDX square_x : LDY square_y : JMP TH_MAP`; `TH_MAP` (&BF20, the same 21 bytes in the playfield bank and AUX, the loader
patches the two bank numbers) pages AUX, calls `aux_map`, pages the playfield bank back and jumps to `pf_plot`, with the
orientation in X.  Only the interrupt uses it (the strip's steps, `pf_init`).  The rest of AUX, about 13.5K, is free (the
samples, plan section 49, would fit).

**Checks** (plan section 48.4): the whole recording (TN identical; real time 0 wrong pictures, every locked field 158/8, slots as
before; its water is never on screen), the forced-water run (`WATERAT`: 1,394 pictures with water, each line's background and the
margins checked, 0 wrong), pftb (fake levels: 20,000-field walks of every move and lead-in, every pixel's colour from the
previous field's levels, 0 wrong), the edge test, the bed, worldtb.


### 2.12 The background flash, the earthquake's shudder and the game clock (fx, installed 2026-12-06)

What the original does (plan section 51.1): the vsync interrupt pushes the palette when `palette_register_data_updated` is set, after
setting colour 0 black; `process_screen_background_flash` (ten loops after a coronium explosion or the maggot machine's destruction)
chooses colour 0 white or black at random each loop, so a white loop shows **one white field**.  An earthquake writes CRTC R2 = &5A or
&5B at random each shuddering loop: **the picture one character right, or not**.  The vsync interrupt advances **`game_time`** once a
field unless paused.  None of the three happens in the recording.

**The game's side** (`min/exile.6502`, `min/gfx.6502`): `process_screen_background_flash` also stores `FL_W` = 16 when it chose white,
else 0; the shudder stores its R2 value in `QK_R2` instead of the CRTC; `min_start` clears both.  No traced byte changes.

| entry | binding | context | contract | cite |
|---|---|---|---|---|
| the clock | `snd_tick`'s head (the game bank paged there) | IRQ, I set, every field (nested included) | `BIT game_paused : BPL : INC game_time : BNE : LDX #1 : JSR increment_game_time_X`: as the original's O:3206-3209 | `min/snd.6502` |
| `PF_FL` = `pf_fl` | `JSR` from the stub, after `PF_FIRQ` returns (A, symbols, `min/mkbanks.py`) | IRQ, I set, every field; the playfield paged | `pw_fx` = `FL_W`; `FL_W` = 0.  A lost.  (Plan section 55: section 51's main-memory `lw_fx` and its `pf_qk` are gone) | `min/low2.6502`, `pf/pf.6502` |
| the shudder | (plan section 63) the earthquake request and the engine's shake: 2.14 | | | |
| `PF_PWFX` = `pw_fx` | A (symbols) | written by `pf_fl` | 16: the next window flashes | `pf/water.6502` |

**The flash in the window.**  `pf_haw` (slot 6) folds `pw_fx` into the field's kind (`pw_b4` = 2 x (class + 4 x (u = 0) + 8 x flash));
the palette line's &FE08 and &FE09 and both patched tails' step tables and stores are looked up by it (`pw_p8`/`pw_p9`, `pw_cc`,
`pw_cb`, `pw_sva`/`pw_svb`, filled by `mkpf.py`).  In a flash, above the water: &FE08 = &B3 and &FE09 = &DB (white); with the surface
on window line n (class 2) and u >= 2, tail A (line n) stores **&FE09** from "&DB above, &DF from n" (cyan at the surface) and tail B
(line n + 1) &FE08 from "&B3 above, &B7 from n + 1" (blue).  Class 0 and 1 (the window's top under water) are unchanged; class 2 with u = 0 showed no flash before plan section 62; now (cy) at u = 0 a line-7 tail A's tag makes the variant write &FE09 = &DF (`vw0pf`), so the flash shows at every u.  `pf_hcw` (slot 8) writes `ENG_PAL9V` each field (8 cycles:
`PF_W_S8` 164, `KP_S8` 0).  The flash's step tables are at 136/163 (A) and 137/164 (B) in the water page; the older tables' upper steps
moved to 160-162 to free their residues (`mkpf.py` checks every Y every tail sees).

**The shudder in the window**: plan section 55's design (the column target one less while `QK_R2` = &5A) is replaced by the engine's shake of section 63: 2.14.

**Data contracts** (additions to 2.6):

| datum | where | writer(s) | reader(s) | protocol |
|---|---|---|---|---|
| `FL_W` &2F11 | main memory | the game (fg: 16 or 0); the stub (clears it after taking it) | the stub | the stub runs with I set: it reads and clears in one go; a write after it is the next window's |
| `QK_EQ` &2F12 | main memory | the game (fg: &80 with `lw_nq` set, or &10/0, once a loop); the tail (&80 -> &40); `pf_init` and `min_start` (0) | the tail's entry `pt_qe` (IRQ) | 2.14 |
| `pw_fx` | playfield bank | `pf_fl` (IRQ, after the window) | `pf_haw` | written and read in the interrupt only |
| `game_time` (4) | game bank | the stub's `snd_tick` (IRQ); `increment_game_time_X`'s carry | nothing in the logic (plan 51.2); a saved position | the original's |

**Checks** (plan section 51.6): the whole recording (TN identical to s43's trace with game_time masked, and to the corrected oracle with
it compared; real time 0 wrong pictures, every locked field 158/8, the slots as before); `FXFLASH`/`FXQUAKE` forced runs with and
without the water (`fxcheck`: every picture under its own field's register writes; the protocol's field sequences).

### 2.12 The disc, the Supervisor, save and restore (ui, section 52, installed 2026-12-06)

**The product disc** (`min/mkgame.py`): `!BOOT` → `EXILE` (`min/boot.6502`, &5D00: finds four sideways RAM banks with an alias test,
shows them, loads AUX, GAME, SP, PF) → `SUPER` (`min/super.6502`, &1D00: the original's title, MODE 5, then its options in MODE 2) →
F0 → `GO` (`min/loader.6502` = LOADER.bin, &5D00: `ld_run` then `ld_go`) → the game.  The machine: the Electron's OS and a DFS
(ACP's 1770 DFS on a Plus 3, or the ElkSD128's MMFS), four 16K banks of sideways RAM in any of slots 0-7, 12-15.

| entry | where | context | contract | cite |
|---|---|---|---|---|
| `bt_start` | &5D00, disc `EXILE` | OS, MODE 6 | the banks found (first four: playfield, sprites, game, AUX) in zero page &70-&73 (`UI_ZB`); &74 (`UI_ENTRY`) = 0; `*RUN SUPER` | `min/boot.6502` |
| `super_start` | &1D00, disc `SUPER` | OS | the font to &0400 (s54); the title if &74 = 0; the options (all text in the original's font, `sv_put`); F0: MODE 6, `*LOAD GO`, `JMP ld_run`; BRKV its own (an error's message, then the options) | `min/super.6502` |
| `ld_run` | LOADER.bin | OS, MODE 6 | banks from &70-&73; `GAME` again if `CT_DIRTY`; `LOW`; `AUX_P` into the block (kind 1: all &383 bytes and zero page &00-&DF; kind 2: +2..+&37F and &D9-&DF); (plan section 55, kind 1 only) `AUX_P` + &4F9-&4FE into the game bank's pan and four more; the OS's &0000-&1CFF into `AUX_OS`; `ld_go` | `min/loader.6502` |
| `ld_go` | LOADER.bin | from the harness or `ld_run` | as 3.2; also writes `f9_ax+1` (AUX's number) | `min/loader.6502` |
| `f9_arm` | &0509 (LOWIMG) | the game (process_keys: SHIFT+f9), the game bank paged | rewrites main_loop's `JSR gfx_sync` to `JSR f9_save`; RTS | `min/uilow2.6502` |
| `f9_save` | &29AF | main_loop's first instruction | SEI; pages AUX (`f9_ax`'s immediate); `JMP AUX_F9` | `min/uilow.6502` |
| `AUX_F9` | &B040, AUX | I set | the block out of the game bank (a copier at &7F00; plan section 55: and the pan and four more to `AUX_P` + &4F9), zero page; `AUX_P` = the position, "Unsaved", `CT_FROM`; the OS's memory back from `AUX_OS`; S = &FF; &F4 = AUX; &FE07 ← &0282, &FE00 ← &025B, pending interrupts cleared; CLI; MODE 6; `*RUN SUPER` | `min/uiaux.6502` |

**The position** (`AUX_P`, and the file): the state block (`background_strip_cache_sprite` .. `sprite_and`, &383 bytes) and zero
page &00-&DF, taken at a loop's boundary (main_loop's top, where `gfx_sync` would be called).  **The file**: OSFILE, load address
&2C00; &000-&3FF the original's format (its &37E bytes: zero page &D9-&DF, then the block from `game_time`; `timers_and_eor` as
SHIFT+f9 sets it; encrypted as SHIFT+f9 does it, the checksums worked in place), which a BBC Micro's Supervisor loads; &400-&4FF this
port's (zero page &00-&DF; the block's +0..+8, +&380..+&382; the in-memory +&37, +&35C, +&37F; "ELKEXILE", 2; since version 2 (plan
section 55) at &4F9-&4FE the game bank's `scroll_offset_x`, `scroll_offset_y` (the pan), `autofire_timeout`, `player_east_of_76`,
`door_data_pointer_store` and `retrieve_object_marker` EOR &FF, at `AUX_P` + &4F9 (`PX_OFF`) in the position, restored for kind 1
only; an XOR).  F4 loads &400
(a BBC Micro's file: restored as its intro restores it) or &500 bytes.

**The OS during the game.**  The game owns IRQ1V, zero page, pages 1 and 2 (the sound driver), and main memory from &0400; the OS
and the filing system are not called.  The state they need is kept whole in AUX at the game's start (`ld_run`: &0000-&1CFF, which
holds the OS's zero page, stack, vectors and variables, the VDU's workspace, the Plus 3's NMI code and the DFS's workspace) and put
back by `AUX_F9`; the playfield and sprite banks and the sound driver are then started again by F0 (`ld_go`, `min_start`'s jump:
`pf_init`, `sp_init`; the driver's copy and zero page).  The harness's start (`ld_go` direct) keeps no copy: SHIFT+f9 needs a boot
from the disc.

**Data contracts** (additions to 2.6):

| datum | where | writer(s) | reader(s) |
|---|---|---|---|
| `UI_ZB` &70-&73, `UI_ENTRY` &74 | zero page, before the game | `bt_start` | `SUPER`, `ld_run` (and, through `AUX_OS`, the Supervisor after SHIFT+f9) |
| `CT_KIND`, `CT_STATE`, `CT_DIRTY`, `CT_FROM`, `CT_NAME` | AUX &B001-&B01F | `SUPER` (F4, F5, F7), `ld_run` (dirty), `AUX_F9` | `SUPER`, `ld_run` |
| `AUX_P`, `AUX_D` | AUX &B400, &BA00 | `AUX_F9`, `SUPER` (F4, F7); `mkgame.py` (both: the default) | `ld_run`, `SUPER` (F5) |
| `AUX_OS` | AUX &8C00-&A8FF | `ld_run` | `AUX_F9` |
| `f9_ax+1` | &29B6 | `ld_go` | `f9_save`, `AUX_F9` |

**Cost**: none in the game's time (GAME.rom unchanged; the trace and the real-time run as before, section 52.6).  Bytes: main memory
25 (&0509-&0513 and &29AF-&29BC, free before); the game bank 0; AUX 13,498 free → 2,553 (in four pieces: &8A67-&8BFF, &A900-&AFFF, &B8E0-&B9FF, &BEE0-&BF1F;
the OS's copy 7,424 bytes, control and the way out 1,024, the position and the default 2 x 1,248).

### 2.13 The Supervisor's F1, F2 and F6: the overlay (sv, plan section 56, installed 2026-12-06)

The three screens are the original Supervisor's own code and data (its copy of the game's sprite plotter, tile plotter, map
generator, object updates and scoring, its text plotter, tables, map data and sprite sheet: 12,548 of its bytes), relocated by
`build/min/stage/sv/tools/conv.py` into `min/sv/gen_*.6502` (every line labelled `o_xxxx` by its original address), with the
Electron's changes in the screen address (the BBC's 512-byte rows at &5800 become MODE 2's 640-byte rows at (16, 56)), the screen
set-up, the position (copied from `AUX_P`), the keys and the way back.  They draw exactly the original's pixels (plan 56.4).

| entry | where | context | contract | cite |
|---|---|---|---|---|
| `sv_ov` | SUPER (F1, F2, F6) | OS, MODE 2 | the option's number to &75; `*RUN SV` | `min/super.6502` |
| `sv_start` | &1D00, disc `SV` (4,800 bytes) | OS | keeps &70-&74 and &F4; MODE 2, its colours black; AUX paged (&F4 too, so that the OS puts it back); `SVA` loaded to &3000 and copied to AUX &8A67-&AFFF unless its checksum (the last two bytes) matches; the screen wiped, the colours back; `calculate_score` for F1 and F6; the original's `status_screen`, `see_position_screen` or `score_breakdown_screen` | `min/sv.6502` |
| `ov_state` | SV | the original's code | `AUX_P`'s zero page &D9-&DF and block from +9 into the original's layout at &0400-&077D; Triax hidden in the default position (`CT_STATE` 0), as the original | `min/sv.6502` |
| `ov_menu` | &2F80, SV's tail | from ESCAPE, RETURN or SPACE, or an error (`ov_brk`) | &70-&74 and &F4 back; `*RUN SUPER` (straight to its options); the tail is above SUPER's end, so it survives the load | `min/sv.6502` |

**Memory while it runs**: main memory &1D00-&2C17 and &2F80-&2FBF (SV), &0400-&077D (the position's copy), &3000-&7FFF the screen;
AUX &8A67-&AFFF (`SVA`: over `AUX_OS`, which only holds the OS's memory while the game runs); zero page &00-&8F (&70-&74 kept).
Nothing of the game's: no game-bank byte, `AUX_P`, `AUX_D`, `AUX_CTL` and `AUX_F9` untouched.  The game images are byte for byte
as before; SUPER keeps its 4,601 bytes (18 sectors: the title's 400 fields); `SV` and `SVA` are at the disc's end.

### 2.14 The earthquake request and the engine's shake (eq, plan section 63, installed 2026-12-07)

**The request.**  The game tells the engine one thing: "earthquake: shudder now".  It is the byte **`QK_EQ`** (&2F12, main memory),
written once a game loop by the game's earthquake code (`min/exile.6502`, `p_quake` / `no_earthquake`):

| value | written by | meaning |
|---|---|---|
| &80 | the game, a loop in a shudder phase (and `lw_nq` set, so the tail runs in the next field) | shudder now: a fresh offset wanted |
| &40 | the playfield tail (`LSR QK_EQ`: &80 taken) | shudder on, the offset chosen for this loop kept |
| &10 | the game, a loop in a quiet phase of the earthquake | no shudder |
| 0 | the game, every other loop (outside an earthquake, after it); `min_start`; `pf_init` | no shudder |

When the game writes &10 or 0 after a loop that shuddered (&80 or &40), it also raises `lw_nq` (`INC`), so that the tail runs once
more and brings the window back.  The game's stores keep A, X, Y and its traced state: the original's R2 value
(`increment_timers AND 1 OR &5A`) and the R2 write are **gone** (the user's ruling of 2026-12-07: the RNG may diverge), on the oracle's
side of `IF MIN` too.  **The comparison reference is therefore the oracle variant with the same change**: `build/min/stage/eq/tree-oq`
(section 53's `clip/tree-op3` plus this change), its timing-neutral trace **`build/min/stage/eq/otrace-eq.bin`** (md5
`3ae92d3e905f4fab618b78ae883813f5`, 115,570 loops).  (Plan section 87: regenerated with that section's two logic fixes on the variant's side too, `eq/tree-oq` = `g87/tree-oq`: md5
`9c36d8952261935156cffb5341d2bc00`, identical to the old in every compared byte on the recording.)  It differs from `clip/otrace-p1b.bin` only in &9B, which tracecmp leaves out (a
return address's low byte that play_sound2 keeps: the oracle's code moved); the recording has no earthquake, so the game is the same
at every loop.  (Correction, 2026-12-07, `docs/recording-check.md`: the recording does **not** complete the game on the oracle or the port; the narrow-view oracle parts from the enhanced run the keys were recorded on by loop 250 and never delivers the destinator.  114,348 is the enhanced run's sample mark.)  Later agents (until plan section 67): compare the timing-neutral trace with `clip/tn-c12/tn.trace` (unchanged:
identical); **since section 67: the build's own `build/min/stage/win/ref/tn.trace` (and `ref/gt.bin`), and the `VWM=1` build's
trace with `clip/tn-c12/tn.trace` and the oracle variants (plan 67.10)** and the oracle variant with `eq/otrace-eq.bin` (`tn.sh`'s third comparison, `EXTRA=0f,10,a4,a5,93,94,b0,b1,b2,b3,71,72
BITS=31:80`, symbols `eq/tree-oq/build/min/o/symbols.txt`).

**The engine's shake** (`pf/pf.6502`; the stub calls `pt_qe`: `PF_TAIL`, read by `min/mkbanks.py` from `pf_frame`'s JSR):

| piece | where | what |
|---|---|---|
| `pt_qe` | the tails' page, &BCCC | `QK_EQ OR eq_m` = 0: `JMP pf_tail` (the tail as before: 13 cycles, less the 6 of section 55's `pt_re` test, gone).  Else: `eq_fresh`; the offset wanted; `JSR pf_tail` (toward the aim); `pq_d` |
| the aim | `pf_tgx`/`pf_tgy` | the game's target **plus the offset `eq_m`** (a move: 0, 1 right, 2 left, 3 down, 4 up).  `eq_fresh` adds `eq_m` to a target the game has given and the tail is about to take (`pf_ng`, `pf_nf` set); each shake move adds itself (`eq_add0`).  So the tail's own moves toward the aim are the game's, exactly as without an earthquake: the window's distance from the aim is the distance the unshaken window would have from the target |
| the offset wanted, `eq_o` | `pt_qe` | `QK_EQ` &80 (taken: &40): back to the target if the window is off it (`eq_m` not 0), else out a move at random one time in two (`eq_rnd`, the engine's own 8-bit LFSR `eq_r`; **never the game's RNG**); &40: kept; &10, 0: none |
| the decision, `pq_d`/`pq_g` | after the tail's own work | a shake move only when **no move is wanted toward the aim** (`pf_req` 0) **and the tail made no vertical step itself** (`pf_tv` 0), i.e. the long slot would otherwise idle, and `eq_m` is not `eq_o` already: the move (back: `eq_inv`, out: `eq_o`) is checked against the grid (`pf_try`) and made `pf_job`, the slot's; the aim moves with it; `eq_m` = `eq_o`.  Never a tail step (`vj_do`), never the double-rate step, never a diagonal |
| the grid | `pf_want` | the rectangle wanted is the unshaken window's (`pf_try`'s position, the window less `eq_m`), so a shake move across a square's edge makes no square again; and (plan section 86) since `pt_bnd`'s test is on the window itself, which with an offset out crosses a square's edge a column or two lines from where the unshaken window does, the earthquake's tail enters `pf_tail` by `pq_t`: with `eq_m` not 0 the rectangle is worked out again (`pf_want`, `pf_trim`: no change when it is right) before anything else, every tail.  The offset changes only at a tail's end (`eq_add0`), so every move made with it out is seen by the next tail's start; without this the window could wait for ever at a square's edge for squares the grid would never make |
| `pf_init` | | clears `eq_m` (its variables) and `QK_EQ` (whatever main memory held: a harness or the bed that starts the banks without `min_start`) |

**Rate and look.**  The game writes &80 once a shuddering loop (about every 2-3 fields), so the window goes out a column or two lines in
the first idle slot after one loop's request (one time in two) and back after the next: about 0.67 moves a loop while it shudders, the
window off the target a third of the time (the original's R2 was &5A half the time, changed at most once a loop).  It is a real step:
the content moves inside the window's fixed frame (the map's next column or two lines come in at one edge; objects wholly in them and
outside Exile's own view are not drawn, as on the BBC, which shows nothing there).  When the game stops shuddering (&10 or 0), the
window is back on the game's target in the first field whose long slot is idle; while the game scrolls, the offset rides on its
moves and returns at the first idle slot.

**Cost.**  No game-driven step is delayed and no tail vertical step is added (plan 63.4: the timing-neutral counts with and without the
shake are identical).  A shake move costs what any long-slot step costs: the slot itself (fixed length, the column step's hidden-row
copy `cz_` included: it is the slot's), the tail that schedules it and the one after (the step's `pt_bnd`, `sp_field`'s planning) and
the L job's sprite redraws in the entering cells: about 2,100 cycles of tail and 1,200 of redraws a move, 8% of the game's speed
while it shudders (plan 63.3).  Outside an earthquake: 7 cycles a tail (`pt_qe`'s test less `pt_re`'s), and the
game's flag, about 21 cycles a loop.  (Plan section 86) `pq_t`: 10 cycles a shuddering tail with no offset out, about 400 with one out (`pf_want`, `pf_trim`), none outside an earthquake.

## 3. Implementation map

### 3.1 Where each element lives

| API element | file : routine | bank |
|---|---|---|
| foreground thunks `TH_SPDRAW`, `TH_PFTARGET`, `TH_RET` | `pf/ipc.6502:102-122` (macro `TH_FG`) | top of all three |
| `IPC`, gates | `pf/ipc.6502:16-46`; sprite bank's copy `sp/sp.6502:457-481`; playfield's built by `pf_link` | top of pf and sp |
| `sp_po`, `e_view`, `sp_eb` (clip) | `sp/po.6502` | sprite |
| Exile's plot set-up `plot_sprite` .. `redraw_object_resized_sprite` | `sp/plot.6502:43-270` | sprite |
| new-image set-up `dp_new`, `q_locate`, `ct_get` | `sp/plot.6502:303-782` | sprite |
| the acts `dw_show`, `dw_hide`, `dw_ensure`, the mark `dw_mark` (was the commit), `ct_used` | `sp/plot.6502:284-516`, `sp/sp.6502:718-737` | sprite |
| `sp_exec`, `xe_run`, `xe_slot`, `xe_img`, `xe_cut`, L job, time rule | `sp/dx.6502:59-748` | sprite |
| line loops | `sp/loops.6502` (at &8400), `x_span`/`qu_nx`/`qs_*` in `sp/plot.6502:517-732` | sprite |
| (plan section 72) the line-loop jobs: queue `jq_*`, the producer `qg_u`/`qg_d`, (section 80: the room's wait `xr_jc`/`jd_op` gone); the units' `kj_first`, `kj_go`; (plan section 75) sheet jobs: producer `qs_q`, unit `ks_go`, `ct_get`'s `cq_1` | `sp/sp.6502`, `sp/dx.6502`, `sp/part.6502` (timed) | sprite |
| `sp_field` (with `sf_step`, `xl_mk`) | `sp/sp.6502:149-441` | sprite |
| particles, slots, keyboard summary | `sp/part.6502` (timed), `sp/partf.6502` | sprite |
| `sp_init`, `po_init`, `kp_init`; `xl_run`, `dl_rm` | `sp/sp.6502:484-681` (`SPLOW`) | main memory &2800 |
| `ct_used` (clip: `xi_pm` back in the bank, `xi_p`) | `sp/sp.6502:682-739` (`SPLOW2`) | main memory &04AD |
| stub, `lw_ep` | `min/low2.6502` | main memory &29C6 |
| sound driver `snd_run`/`snd_tick`; `snd_w2`; (section 58) `snd_w1`, `snd_rx`; `snd_nr`; (sections 71, 73) `snd_tick_g`, `snd_proc`, `st_div`, `snd_out` | `min/snd.6502`; `min/sndl.6502`; `min/sndc.6502`; `min/sndg.6502` (constants and zero page `min/sndz.6502`) | main memory &0236, &0100; &04DC; &27F1; the game bank |
| `lw_kbd`, `pf_start`, bank bytes | `min/low.6502` | main memory &0400 |
| `pf_frame`, `pf_tail`, `pf_slot`, `pf_target`, `pf_link`, steps | `pf/pf.6502` | playfield |
| the water: `pf_slw`, `pf_water`, `pf_haw`, `pf_hcw`, `pw_reset`, tables; step page `pf_wpage` | `pf/water.6502`, `pf/pf.6502` (`mkpf.py` fills the tables) | playfield |
| the map lookup `aux_map` (`pfmap`), its thunk `TH_MAP` | `pf/aux.6502`, `pf/ipc.6502` (`TH_MAPX`) | AUX (bank 7) |
| the levels kept for the split, `wl_pubh` | `min/exile.6502` (the water loop, `IF MIN`) | game |
| (fx) the flash's and the shudder's bytes, the clock | `min/exile.6502` (`process_screen_background_flash`, the shudder), `min/gfx.6502` (`min_start`), `min/snd.6502` (`snd_tick`), `min/low2.6502` (`JSR PF_FL`), `pf/eqw.6502` (`pf_fl`), `pf/pf.6502` (the earthquake's shake: `pt_qe`, 2.14), `pf/water.6502` (the kind), `pf/mkpf.py` (its tables) | game, main memory, playfield |
| raster, lock, window, strip | `~/exile/elkgame/src/{raster,frame,strip,display}.s` | playfield (&8000-&8CAC) |
| `gfx_sync`, `pq_tick`, `min_start`, `p_es_forget` | `min/gfx.6502` | game |
| `pq_push` | `min/part.6502` | game |
| `plot_object` (reject, skip, flag), `process_keys` | `min/exile.6502:2734-2945`, `283-750` | game |

### 3.2 Build path

1. **The engine**: `pf/build.sh:7` runs elkgame's make with `PF=1 HOSTED=1 HOSTBUF=1 ... SNDBIT=1 WATER=1 WPAGE=0xBD00`.  `pf/mkpf.py labels` exports
   `ENG_*` labels to `build/pf/engine.6502`.
2. **The playfield bank**: `pf/pf.6502` assembled with `INCLUDE "pf/ipc.6502"`.  `pf/mkpf.py image` merges the engine image and
   the bank code into `build/pf/PF.bin` and writes the bank's routines into the engine's entry jumps (`src/raster.s:20-25`);
   (wa) it also points `pfslot_j`, `pfha_j`, `pfhc_j` at `pf_slw`, `pf_haw`, `pf_hcw` and fills the water's tables and step page.
   `pf/aux.6502` is assembled twice: `build/pf/AUX.bin` (at &8000, the product's) and `AUXT.bin` (at &C000, for `sim.py`,
   `sqcheck.py`, `memcheck.py`, which run the lookup in the same address space).
3. **The sprite bank** (`sp/build.sh`):
   - `sp/mkvars.py` places single variables in the gaps of `kp_c` (`build/sp/vars.6502`);
   - the game's zero-page names are grepped from `min/exile.6502` (`:8`);
   - `sp/mksp.py prep` writes the image sizes;
   - beebasm `sp/sp.6502` produces `SP.bin`, `SPLOW.bin` and `SPLOW2.bin` (`sp/sp.6502:483,681,738`);
   - `mksp.py image` fills images and tables;
   - `sp/tcheck.py` proves no timed branch crosses a page.  `sp/place.py` (run by hand when tcheck fails) permutes the
     `#BLOCK`s of `sp/part.6502` and picks `KP_TB` (`sp/place.py:2-6,32-41`).
4. **The game bank** (`min/build.sh:23-34`):
   - `min/mkbanks.py PF.bin SP.bin OUT` checks the jump tables and the thunks' equality (`:13-22`); (wa) it copies `AUX.bin`
     and checks `TH_MAP`'s 14 fixed bytes equal in the playfield and AUX images;
   - it reads `PF_X`, `PF_TAIL`, `PF_NF`, `PF_JOB`, `PF_BUSY`, `PF_DONE`, `PF_REQ`, `PF_TV`, `PF_FREND`, `PF_FIRQ`, `PF_HOLD` and
     the sprite bank's `sp_rw` restart addresses (`SP_QK`, `SP_QD`, `SP_QE`, `SP_QS`, `SP_QC`) out of the images and symbols into
     `banks.6502` (`:57`);
   - it patches the game's copy of the playfield image (`pf_frame`'s closing JMP → RTS, `:47`);
   - `min/streams.py` splits `min/exile.6502` into common/low/hot (bank) and lowhot (cold area, by `min/cold.txt`, which since plan
     section 82 names data blocks too: `FLAT=1`, set for the Electron build, lets low and common code read the cold area's data); (plan section 78)
     `min/banked.txt` (`BANKED`) names blocks the source tags `lowhot` that go to the bank instead.  Both lists are chosen by
     `min/grind/repick.py TREE PCPROF[:WEIGHT[:LOOPS]],... OUT` from profiles of the build (the playthrough's p4 keys: plan 78.2);
   - (plan section 77) `SUBSQ` (default `VWM`'s value; the oracle 1): 1 keeps `is_object_offscreen`'s sub-square term (the measuring build);
   - beebasm `min/layout.6502` assembles low, `SPLOW2` (INCBIN), cold, `SPLOW` (INCBIN), low2, memo, then the bank and `TH_FG` at its top;
   - `min/mkgame.py` pads to 16K, checks the thunks equal the other banks' (`:12-13`), lays in the first game state, and writes
     `GAME.rom`, `LOWIMG`, the disc;
   - (sfx) `min/layout.6502` also assembles `min/snd.6502` at &0236 and &0100 (`SND.bin`, `SND1.bin`); `mkgame.py` appends them to
     LOWIMG after the zero page (a layout without them, `min/strict`'s, gets none).
5. **The loader** (section 52: the disc's `GO`; its first stage is `EXILE`, `min/boot.6502`, and `ld_run` its way in from the Supervisor: 2.12) (`min/loader.6502:109-155`):
   - finds four RAM banks (`ld_bank` 6, 5, 4, 7) and loads PF, SP, GAME, AUX, LOW; patches `TH_MAP+1` (the playfield bank's
     copy: AUX's number) and `TH_MAP+10` (AUX's copy: the playfield bank's);
   - copies low and cold to &0400, and zero page;
   - (sfx) copies the sound driver to &0236 and &0100 and sets its zero page (&E0-&E3, &E9-&F0; section 58: also `snd_wx`, `snd_s1`
     0 and `snd_q` &FF);
   - writes `lw_pf`/`lw_sp`/`lw_gm`, and `lw_ks+1` (the keyboard's return bank);
   - patches the three thunk immediates in each bank (`:137-150`);
   - (wa) copies the game's four water levels into `WL_L`/`WL_H` and clears `WL_SEQ` (`ld_go`);
   - enters `game_entry` → `min_start` (`min/gfx.6502:20-46`).
6. **Addresses patched at run time**:
   - `sp_init` writes `ipc_back+1` (the playfield bank number: `sp/sp.6502:487`);
   - `pf_link` writes the gates' `LDA #bank` operands and XORs the linked code forms (`pf/pf.6502:1935-1972`);
   - `pf_givu`/`pf_lf` write the engine's `pfhb_j` low byte each field (`GATE7` or `GATE7S`, `pf/pf.6502:325-327`).

---

## 4. How Exile's source was modified

### 4.0 Method and the standard of proof

**Sources compared.**
- **O** is the original disassembly, `/Users/ebenupton/exile/exile_disassembly/exile.6502`.
- **M** is the port's `min/exile.6502`.  It descends from `src/exile.6502`, the banked BBC build; its only remaining switch is
  `MIN`.  The `IF MIN=0` / `ELSE` copies are the BBC oracle's (`ORACLE=1 sh min/build.sh`).
- The flags `NARROW`, `NOSOUND`, `PISO` and so on were folded out when M was derived.

**How the comparison was made.**
- `build/min/stage/api/pp.py` resolves `MIN=1` in M (`SRAM=0` in O), strips comments and diffs.
- The result is 469 hunks in `build/min/stage/api/diff.txt`, one line each in `summ.txt`.

**Three proofs exist; they are not the same.**
1. **Against the original (the oracle)**: the state comparison at every `process_keys` (`min/h/elkrun.mjs:51-66` lists the
   exempt zero page).
   - It held for the whole recording up to section 11.
   - It is still kept, for the build before section 12, by `sh min/strict/gate.sh` (3,000 loops, plan section 12).
   - The inherited `src/` edits were gated this way when they were made (`docs/grind.md`).
2. **Deliberate divergence from section 12 to plan section 53.**  The plotter's logic outputs were clipped to the displayed
   window (`P_V*`), not to the game's view; since plan section 53 they are clipped to the game's own view again, and the
   timing-neutral trace is identical to the BBC oracle less the pan and the plotter's zero-page by-products (`clip/tree-op3`) at
   all 115,570 loops (section 5.7).  The text below was true before it.  So the Electron's state depends on where in a loop the window steps.  The first difference from the oracle
   is at loop 118, an on-screen flag; the player's place first differs at loop 4,456 (plan section 12, "Against the oracle").
3. **Every later change against its predecessor**: (since plan section 67: against `win/ref/tn.trace`, the build's own; the
   equivalence with the original on the `VWM=1` build, plan 67.10) the timing-neutral run (plan section 14, "How 'nothing the game does has
   changed' was shown").
   - The emulator makes foreground cycles free.  Fields fall only at stalls at `gfx_sync` (always), `p_found` and `L1DFA`.
   - The traces (zero page &00-&DF less the exempt bytes, and the state block from `game_time+1`) are compared by
     `min/h/tracecmp.mjs`.  The exempt list is at `min/h/tracecmp.mjs:10`.
   - Section 43's installed build is identical to the oracle-trace build (s43 `tn-i`) at all 115,570 loops
   - (fx, plan section 51.7) Since the clock counts, `game_time` is compared too: `GTOUT` (elkrun) writes its four bytes a loop and
     `GTA`/`GTB` (tracecmp) compare them, with `game_time+1..3` in the trace.  The corrected oracle is `build/min/stage/fx/tn-c1`
     (the build of section 50 with only the original interrupt's count); s43's trace stays the reference with game_time masked.
     (`docs/irq-sprites-design.md` 33).

So "traced state unchanged" below means proof 3 unless stated.

### 4.1 Rendering removed and replaced by API calls

| original path (O) | min path (M and the banks) | traced state |
|---|---|---|
| `plot_object` O:1782-1796: `sprite_and`, `JSR plot_sprite`, LSR/ROL of `object_stack_flags,X` bit 0 | M:2734-2945, in three parts: (1) the off-screen reject and dry plot against `SP_VX`/`SP_VY` (M:2754-2815); (2) the unchanged-object memo keyed on `SP_GEN` (M:2817-2881, arrays M:2947-2959); (3) otherwise `JSR TH_SPDRAW` (M:2889, M:2921).  Then the on-screen bit is set from skip bits 0 and 2 (M:2898-2906) | the outputs are equal to Exile's own plot against the same view (sections 14, 17, 20: proof 3) |
| `plot_sprite` .. `plotting_done`, the line loops (O:1852-2689) | kept only for the oracle (M:3025-3943 `IF MIN=0`).  Set-up in the sprite bank, `sp/plot.6502:43-270`; new-image record `dp_new` `:303-516`; the descriptor's acts and mark (plan section 59: `dw_show`, `dw_hide`, `dw_ensure`, `dw_mark`; the commit before) `sp/plot.6502:284-516`; drawing in the interrupt's tail (`sp_exec`).  The old image is not set up: the drawn record is erased | proof 3 at each stage (sections 13, 17, 26, 43) |
| `plot_background_strip_from_cache` O:2695-2709 | M:3954-3958: leaves only `strip_length` = &FF and X | the map is the playfield bank's; entering squares' handlers still run through `redraw_screen` → `determine_background` (M:12229-12436) |
| `change_display_mode`, `plot_background_square`, `setup_background_sprite_values` (O:2711-2734, O:5913-6075) | `IF MIN=0` (M:3994-4021, M:8540-8745) | — |
| `scroll_screen`'s wait for the field (O:5250-5255) | `IF MIN=0` M:7805-7812; the `can_we_scroll_screen` handshake kept (M:7798-7804) | — |
| `set_screen_start_address` (CRTC R12/R13) O:5257-5281 | `IF MIN=0` M:7818-7842 | the window target is `gfx_sync`'s (`min/gfx.6502:104-227`) |
| `refocus_on_player`'s screen-address sums, old-image offsets O:3831-3911 | `IF MIN=0` M:5386-5423, 5448-5555; `elk_soff_done` M:5426-5447 keeps `screen_offset_*` for `is_object_offscreen` | the bytes the oracle writes and min does not are exempt |
| waterline raster split O:3913-3951 | (wa) the playfield bank's `pf_water` from the levels the game keeps in `WL_L`/`WL_H` (`wl_pubh`, M: the water loop) and the window's place; the engine's patched tail and window variants (section 2.11) | the levels' copy is a store more; traced state unchanged (TN identical) |
| `redraw_screen` edge clears O:8788-8905 | `IF MIN=0` M:12246-12304, 12330-12394 | — |
| `narrow_clear_screen` | M:5204-5215: `p_es_forget`, then the registers' end state | — |
| `intro2` clear, CRTC R1 O:311-328 | `IF MIN=0` M:1116-1135; `min_start` instead | — |
| IRQ palette writes, flash, earthquake (CRTC R2) O:3146-3190, 6360-6363, 10129-10136 | the IRQ is gone (`IF MIN=0` M:4508-4772); (fx) `process_screen_background_flash` also stores `FL_W`, (eq, plan section 63) the shudder only the flag `QK_EQ` (its R2 value and RNG call gone, in the oracle variant too); the playfield bank shows them (2.12: `pf_fl`; 2.14: the shake) | `FL_W`, `QK_EQ` are not traced; the RNG call's removal changes the game only in an earthquake (none in the recording): the trace is the oracle variant's (`eq/otrace-eq.bin`) |
| particle plotting O:5335-5443 | assembled, unreachable (M:7916-8020) | — |
| sprite sheet O:13168-13249 | label only (M:16997); the images are the sprite bank's | `sprite_offset_a_lookup` and 6 bytes of `_b` kept for an out-of-table read (M:17119-17154; plan section 14) |

**What of the plotter's game-visible effects remains**, and who makes it:

| output | made by | read by |
|---|---|---|
| on-screen flag, `object_stack_flags,X` bit 0 | M:2898-2906; the dry plot M:2807-2814 | `process_object` at the object's next turn (M:7322-7329) |
| `skip_sprite_calculation_flags` &6E | `sp/plot.6502:136,179,326`, `sp/po.6502:128-131,325-333`, M:2760, 2798, 2878 | `plot_object` (M:2898), and it is traced |
| `this_sprite_width` &4B | `sp/plot.6502:116,209-220,314`, `sp/po.6502:313-319`, M:2802, 2880 | `recalc_called_from_bob_up_and_down` (M:12794) |
| teleport shrink: `x_low`/`y_low` (+carry), height, width, `zp_various_9c` | `tp_dry` M:2681-2729, `tpr_loop` `sp/plot.6502:45-97` | traced |
| `plotter_x` = &FF | `sp/plot.6502:514` | traced (later users write it before reading) |
| `this_object_screen_*`, `this_sprite_a/b`, `screen_address`, `this_sprite_height` | sprite bank | exempt (`min/h/tracecmp.mjs:10`) |
| pixel-colour slots, `lines_in_sprite`, `sprite_and`, `screen_offset`, `screen_address_two` | not written in MIN | exempt |

### 4.2 View and scroll handling

- **Geometry.**  `VW=7`, `VH=NVH=4` (M:24-27).  Every constant derived from the view uses them:
  - `plot_sprite_screen_address_offsets` (M:2421, 2423);
  - `something_scrolly_*` (M:4906, 4910);
  - `L158E` (M:5094-5109);
  - `scroll_square_offset_*` (M:12057, 12066);
  - the strip lengths (M:12307, 12399);
  - `is_object_offscreen` (M:4047, 4062).

  The original's view is 8 × 4 squares, so only the width changed.
- **The pan.**  `maximum_scroll_x_offset` = 1 under `MIN` (M:10148-10155), 2 in O.  The y limits are unchanged (plan
  section 16).  `docs/min-camera-scroll-limit.diff` is not in the source: section 16 reverted it.
- **The logic's view** is still `screen_start_square_*` (&C7-&CA).  It drives:
  - the scroll decision (M:5000-5121);
  - `refocus_on_player` (M:5330-5385);
  - `is_object_offscreen` (through `screen_offset_*`, M:5426-5447);
  - the entering squares' handlers;
  - `gfx_sync`'s target.
- **The plotter's view** (clip) is the game's own again: E and the original's old view, from zero page (section 5).  (Plan section
  67: the plotter's view, the off-screen reject and the particles' cull use the visibility view V: E while the window is within the
  margin of it, else the window moved the margin toward E; 2.0.4.)  Before
  clip it was the engine's, `SP_V*` from `sf_pub`.  So the game now uses two views: its own for
  scrolling, handlers, the secondary stack and sound; the window's for sprite visibility (section 5.2).
- **Target and jumps**: `gfx_sync` (section 2.1).  It runs first in `main_loop` (M:6140).

Traced state: the view change of section 12 is the deliberate divergence.  The pan change is a deliberate logic change (section
16).  Later edits here are proof 3.

### 4.3 Keyboard

| original | min |
|---|---|
| the IRQ scans 39 keys through the VIA into `keys_pressed` (O:3186-3205); `process_keys` O:281-310 with an RTS-trick `call_function` | no game scan (`scan_keys` `IF MIN=0` M:16936-16971).  `lw_kbd` reads 14 columns in slot 7 on `KB_REQ`; the sprite bank makes `KB_PREV`, `KB_SO`, `KB_PK`, `KB_PKH` (`sp/part.6502:189-243`).  `process_keys` M:283-750 reads the columns in the original's key order, takes the request back with `LSR KB_REQ` if no slot came (M:296-305), and asks again at `pk_exit` (M:746-747) |
| `call_function` PHA/RTS | `pk_down` M:1033-1053, an SMC `JMP` |
| the pause loop (O:8588-8592) | `p_kb_read` M:12034-12042 waits for a fresh read (it also makes the pause end, plan section 14 item 4) |

Behaviour: a key is acted on one loop sooner (plan section 14, "When a key is seen").  Traced state: proof 3 (section 14,
`&31` compared in bit 7 only).

### 4.4 Particles

- O: `add_particles` O:5596-5737 tests visibility, uses the game's RNG and zero page, and adds to the particle stack;
  `particle_evolution` runs each turn.
- Oracle (PISO reference): `add_particles` is `RTS` (M:8175-8177).
- MIN:
  - `add_particles` → `JMP pq_push` (M:8170-8174, `min/part.6502:13-96`), which keeps every register and flag and changes no
    game state;
  - `particle_evolution`'s call → `JSR pq_tick` (M:7410);
  - the sprite bank makes, moves and draws particles in its fixed-time units.

Traced state: equal to the oracle's in what the game holds (the requests are invisible to it).  The Electron's particles differ
by design (plan section 2).

### 4.5 Performance edits (sections 14-42; behaviour-preserving by proof 3)

| edit | location | plan |
|---|---|---|
| off-screen reject and dry plot | M:2754-2815 | 14 item 1; 17 |
| teleporting object's dry plot `tp_dry` | M:2681-2729, 2762, 2803-2806 | 36 (31a); 40 |
| one-axis dry plot in the sprite bank, `sp_eb` | `sp/po.6502:240-334` | 38 (31b), 40 |
| unchanged-object memo | M:2817-2894, 2916-2945 | 20 item 13 |
| low bytes compared through the plotter's masks | M:2831-2848 | 27 item 29 |
| `plot_object` and `determine_what_supporting` entered by JMP | M:7389-7393, 2814, 2884, 2908-2909; M:6743-6748 | 27 item 33 |
| no-wind fast path | M:6977-6993 | 27 item 28 |
| `zero_velocities` inline | M:6625-6631 | 27 |
| square memo (`determine_background`, `dbg_post`, `min/memo.6502`) | M:5724-5748, 5567-5584 | 14 item 2 |
| wall-data memo; wall lookup hit in line | M:8755-8865; M:10480-10535 | 14 item 2; 28 item 32 |
| background-object hash index kept (`mm_h`) | M:5601-5661 | 28 item 30 |
| keys by column | 4.3 | 14 item 4; 24; 39 |
| branch-sense flips and dead operations removed | M:9785-9790, 7266-7319, 10418-10669, 10783-10836; M:6816, 9856, 5379, 2770, 8780 | 20 |
| thunk bank numbers as immediates | `pf/ipc.6502:102-122`, `min/loader.6502:137-150` | 34 |
| `gfx_sync` early out; far target deferred a loop | `min/gfx.6502:109-125`, `228-237` | 28 item 38; 27 item 34 (picture side) |
| sprite-bank-only edits (the plotter's zero page in the bank, kept low byte, sheet kept once, set-up trims) | `sp/plot.6502:22-41`, `sp/mksp.py` | 26, 34, 35/38, 44 (s48: Exile's strip set up from the full clip with only its width summed; the view's constants; rare code to main memory) |
| (plan section 78) the bank and the cold area picked from the playthrough's profile (nine groups in, seven out); `get_opposite_velocities`, `plot_background_strip_from_cache`, `scroll_screen`, `make_positive` (two sites), `move_object_in_one_direction_with_given_velocity` in line at their hottest sites | `min/cold.txt`, `min/banked.txt`; `calculate_angle_from_velocities`, `p_plot_player`, `dws_ret`, `L3915`, `mn_j` | 78 |
| (plan sections 81, 82) the byte grind's round 1 (105 edits, 119 bank and 65 cold bytes, the `MIN` side only); the bank and the cold area picked again with the rarely read tables movable (`map_data`, the original's object and background tables, `sound_data_big_lookup_table`, `switch_effects_table` to the cold area; 39 groups, 25 handler entries, to the bank) | `min/exile.6502`, `min/gfx.6502`, `min/part.6502`, `min/sndg.6502`, `min/redraw.6502`, `min/cold.txt`, `min/banked.txt`, `min/streams.py` (`FLAT`), `min/layout.6502` | 82 |

Inherited from `src/exile.6502`: about 150 routines of inlining, unrolling, SMC and fast paths, shared with the oracle
(`build/min/stage/api/summ.txt`).  They were gated against the oracle by the grind (`docs/grind.md:16-19`).

### 4.6 Harness-only hooks

- TN stall points: `gfx_sync` (`min/gfx.6502:104`), `p_found` (M:6516), `L1DFA` (M:7389).
- Trace point: `process_keys`.  The recorded keys are injected into `KB_BUF`/`KB_PREV` (`min/h/keys.mjs`).
- Counters: `gf_loops`/`gf_jumps` (`min/gfx.6502:15-16`), `PQ_DROP`.  (`q_puts`, the sprite bank's count of images, is no
  longer counted since s48; the name is kept for the harnesses, `sp/mkvars.py`.)
- Store-watch boundary `lw_tail` (`min/low.6502:28`).
- Exit states kept for traced zero page: `key_number` = &FF, X = 0 (M:748-750); `current_object` at `po_end`.
- `SYNCKEYS` (the oracle only, M:1020).
- (wa) `WATERAT="FROM EVERY DY"` (`build/min/stage/wa/tools/elkrun.mjs`): from loop FROM, every EVERY loops, the harness writes
  the game's water tables so that the water stands DY lines below the window's top: the split checked on screen in a run whose own
  water never shows.  Harness only; off in the gate's whole-recording run.
- The bed's `BEDC` code in the sprite bank (`sp/dx.6502:299-304`, `sp/plot.6502:505-511`; off in the game build, `sp/sp.6502:27`).
- (fx) `FXFLASH`, `FXQUAKE`, `FXSHOTS` (`build/min/stage/fx/tools/elkrun.mjs`): forced flashes and earthquakes (the protocol written in
  `FL_W`, `QK_EQ` (plan section 63: the shake's protocol, `build/min/stage/eq/tools/elkrun.mjs`), and the game's own: &2A = &0B, `earthquake_triggered` = &80), each displayed picture checked under its own field's
  register writes (plan section 51.5).  `GTOUT` (elkrun) and `GTA`/`GTB` (tracecmp): the clock's trace.

### 4.7 Other differences

- **Sound**: the IRQ engine is out (`IF MIN=0` M:4508-4772); `play_sound` is unchanged (M:4774-4876) and its tables are the
  sound driver's requests (section 2.10).  The driver (`min/snd.6502`) carries the engine's `process_sound` and tick verbatim
  (on `snd_used` instead of the game's &23, which the trace compares) and replaces only the SN76489 writes.  Since the
  envelopes now run down, `play_sound` takes the original's free-channel path more often; its traced effects are the same on
  every path (proof 3: plan section 47).
- **The game's IRQ** replaced by `lw_irq`.  (fx) `game_time` is advanced again, by `snd_tick` once a field unless paused (since plan section 58 with interrupts on, from `sp_exec`; it was the
  IRQ's, O:3209); nothing in the logic reads it (plan section 51.2).
- **F9 save** (section 52): SHIFT+f9 (`f9_pressed`, cold) jumps to `f9_arm` (main memory, `min/uilow.6502`): the next loop's boundary leaves for
  the Supervisor with the position (2.12).  The trace is unchanged (GAME.rom byte for byte; the cold area's only change is the jump's operand).
- **Handler dispatch** by absolute tables and SMC (M:6223-6362).
- **Layout-independence fixes**: `port_orig_3962_code` (M:16972-16986); bullet colour (`create_bullet_particle_trail`: type &44
  reads &40; since plan section 87 by `TXA : AND #$40 : BNE`, which keeps the caller's carry as the original's `LDA` does: the
  port's `add_particle` hands it back to `target_processing`).
- **L3A8F** (the man's movement helper): a grind's rewrite of the original; since plan section 87 it stores `npc_speed` = &1F first,
  as the original does, so every way out but L3AC5's zero leaves &1F.
- **Layout**: the bank and cold area (`min/layout.6502`).
- **The removal test in whole squares** (plan section 77): `is_object_offscreen` drops the original's carry from the view's sub-square
  place (`screen_offset_x_low`), as the 1988 Electron original does (its `&11D6`); the radii as before.  A deliberate change to the
  game (from loop 128 of the recording); `SUBSQ=1` (and every `VWM=1` build) keeps the original's code.

---

## 5. Clipping

Rewritten for plan section 53 ("clip", installed 2026-12-06).  The earlier version (two clips, Exile's against a published snapshot
of the ring, `SP_V*`) is in the before-copy `build/min/stage/clip/install-before/docs/engine-api.md`.

### 5.1 The coordinate frames

| frame | definition | who sets it | cite |
|---|---|---|---|
| **W** world | byte column 0-2047 (8 a square), line 0-8191 (32 a square); Exile's units are square + 256ths | — | `pf/pf.6502` `pf_x`, `pf_y` |
| **T** the target (plan section 76; was Exile's view E) | `target_square_{x,y}{,_low}` (zero page &C7-&CA): 7 × 4 squares (56 columns × 128 lines) | the game's scroll logic (`refocus_on_player`) | `min/exile.6502` |
| **E_old** the old image's view, per axis | what E still has of the view before the last scroll: it began at E less the velocity (`scroll_square_*_velocity_*`, &CB-&CE); first `E + max(0, -v)`, size `E's - |v|` | the original's sums, made in the sprite bank (`e_view`) | `sp/po.6502` `e_view`; the original's copy M (after `L169F`) |
| **S_v** visibility view (plan sections 67, 76) | T while the window is within 5 columns / 20 lines of it, else the published window moved that far toward T; 7 x 4 squares | `vw_make` | `min/gfx.6502` |
| **S_s** spawning view (plan section 76) | the same with 8 columns / 32 lines: membership, spawning, sound | `vw_make` | `min/gfx.6502` |
| **T'** window target | T converted to byte column and line | `gfx_sync` | `min/gfx.6502` |
| **D** displayed window | `pf_x`, `pf_y`: 56 columns × 128 lines, lagging T by up to a step a field | playfield bank | `pf/pf.6502` |
| **R** ring held cells | every window column holds 20 cell rows, from row 2H if its class < k, else from 2H−2 (H = top line's half row, k = phase, class = square column & 7); gap cells zero | playfield bank | `docs/playfield.md` |
| **C** executor cut | columns `cl_x`..`cl_x+cl_w` (D and D after the prepared step: 56, or 55 with a column step in hand); rows per class, held both now and after the prepared vertical step | `sf_step`, `xe_run` | `sp/sp.6502` `sf_step`, `sp/dx.6502` `xe_run` |
| **K** particle clip | C's columns; cell rows `cl_r`..`cl_r+cl_n` | `sp_field`, `kp_clpa` | `sp/sp.6502` `fi_4` |

The logic sees E and E_old only, as the BBC original does.  The drawing sees C (and R through it) only.  Nothing passes from the
drawing to the logic: the published view (`SP_GEN`, `SP_V*`, `sf_pub`) and the per-slot old views (`s_v*`, `gfx_view`, `gfx_keep`,
`gv_fresh`, `P_RJ`) are gone.

### 5.2 Every visibility or clip test

Cost: [P-clip] = the 8,000-loop profile of the installed build (`build/min/stage/clip/prof-c8`), cycles a loop.

**Sprites: the logic (foreground, against E)**

| # | test | where | frame | decides | cost |
|---|---|---|---|---|---|
| S1 | the off-screen reject and dry plot: per axis, far (dx 8..&FE, dy 6..&FE) or clear inside (dx 1..4, dy 1..2) | M `plot_object` (`p_rj_a0`) | E's origin, whole squares, read from zero page | **logic**: skip flags, `this_sprite_width`, on-screen flag | in `plot_object` |
| S2 | unchanged-object memo | M `p_po_sp` | `E_GEN` (the game's count of its view's changes) | **logic**: replays the last plot's skip flags and width | in `plot_object` |
| S3 | one-axis dry plot `sp_eb` | `sp/po.6502` `sp_eb` | E | **logic** | — |
| S4 | (gone: the old view is the original's E_old, the same for every slot) | | | | |
| S5 | Exile's per-axis clip of the new and old images | `sp/plot.6502` `plot_sprite_continued` | E, E_old | **logic only**: skip flags (bits 0-3), clipped `this_sprite_width`, the heights the unchanged test compares; no place on the screen is made | — |
| S6 | what the original does next: nothing / op / unchanged test | `plot_sprite_after_calculations` | skip flags | **logic** (`plotter_x`) | — |
| S7 | the strips (across: the strip's width; down) | `p_cw_st`, `p_cw_sd` | E, E_old | **logic** only: skip flags &0A, width, `plotter_x` | — |
| S8 | executor across: record columns against `cl_x`/`cl_w`: wholly in, cut at the left (columns passed over), cut at the right, wholly out | `sp/dx.6502` `xe_img`, `xi_p` (in the bank again) | C | drawing | — |
| S9 | executor down: first line within 256 lines of the band origin | `xi_c` | C | drawing | — |
| S10 | fast path: hot, every row within `x_as`..`x_ae` (now also for an image cut at the left: its stored column moved on) | `xi_c` | C | drawing | — |
| S11 | the band test for the general path | `xi_k` | C | drawing | — |
| S12 | rows outside the all-class band: **a run of one class's columns at a time** (`xe_rn`: at most three spans an image), or column by column in the L job (`xe_cut`) | `xe_rn`, `xe_cut` | C by class | drawing | — |
| S13 | the L job: drawn records meeting the entered column or strips, drawn there (no record is dropped any more) | `xe_run` scan, `xl_run` | C, entered cells | drawing | — |

**Sprites: the drawing's own decision (foreground, no frame)**

| # | test | where | decides |
|---|---|---|---|
| D1 | Exile's op: the new image on E → the slot's record becomes the whole image; off → none (marked only if the slot has an image drawn or is dirty) | `object_needs_redrawing` → `dw_show`, `dp_new`, `dw_hide` | the record |
| D2 | Exile does nothing because both images are off E: an image the slot still has is taken off | `psf_rts` → `dw_show` → `dw_hide` | the record |
| D3 | Exile does nothing because the object is unchanged and on E (or makes a strip): the slot shows it already, unless a jump emptied the records (then drawn) | `dw_ensure` | the record |

**Particles** and **the map**: as before (P1-P4: the game's request cull against E; the engine's clip inside fixed-time units.
M1-M6: logic against E; the engine renders the map).

### 5.3 Do we clip twice?

**No longer for drawing.**  The logic clips each image once, against E and E_old, for its outputs only (S1-S7).  The engine clips
each record once, at draw time, against C (S8-S12).  A record holds the object's whole image in world terms; nothing of E is in
it.  So:
- the part of an object outside E that the window shows is drawn, and the cells a step brings in are drawn from the whole image
  by the L job: the edge lag of the old design (the bed's S class from Exile's clip) is gone by construction;
- the rows that only some classes hold are drawn where they are held;
- the logic no longer depends on where the window is, or on when in a loop it steps: the timing-neutral trace and the real-time
  trace are the same game (plan section 53).

### 5.4 What the logic needs and what is only drawing

Unchanged from before: the on-screen flag (skip bits 0, 2), `this_sprite_width` (read by `recalc_called_from_bob_up_and_down`),
the skip flags (traced), the teleport shrink (traced), `plotter_x` = &FF on an op or a strip (traced).  `this_sprite_a/b`, the
screen place and `screen_address` are no longer made at all (S5).

### 5.5 The division as built

- **Exile** (sprite bank, foreground): `sp_po` → (`e_view` when `E_GEN` moved) → `plot_sprite`, cut to the logic.  The game's
  view is in its zero page; the old view is the original's sum from the velocities.  `E_GEN` (&2F7A) is counted by the game at
  `elk_soff_done` (a refocus that scrolls, or the first after one that did); both readers are foreground.
- **The record** (`sp/dx.6502`'s `R_*`): the whole image: first byte column in the world (x, x low)/32, first line (y, y low)/8,
  all rows (`R_hc`), all byte columns (`R_n`), the image's first row (0, or rows−1 up-down), its first stored column; a
  teleporting object's is its shrunk rectangle (kept by the resize, `d_t*`).
- **Its life**: not empty exactly while the object's last plot had its new image on E (D1-D3).  Leaving E or becoming invisible
  takes it off at that plot (D1, D2); the game's own reject and its `&F0` path skip only objects whose record is already empty.
- **The engine**: `sp_exec` cuts every record (drawn and pending) to C at draw time, edge objects by `xi_p`, the fast path or
  runs of a class (`xe_rn`); the L job draws the cells each step brings in, from the whole image.

### 5.6 Cost, measured

**Whole recording, timing-neutral** (`free_cycles` a loop; `clip/tn-*`).  The installed build plays another game (its logic followed
the window), so its figure is not like for like; `e2` is: the installed drawing (Exile-clipped records, the views' sums, Exile's
full set-up) with the logic against E, the views cached by `E_GEN` (`clip/tree-e2`), playing exactly this build's game.

| [M] | installed (section 51's, `fx/tn-f5`) | `e2` (on section 50's sources): installed drawing, the logic against E | clip on section 50's sources (`tn-c7`) | **clip (`tn-c12`)** |
|---|---|---|---|---|
| trace | parts from the oracle at loop 118 | identical to the oracle variant | identical to the oracle variant | **identical to the oracle variant at all 115,570 loops** |
| `free_cycles` a loop | 27,829.9 (3,216,301,155) | 26,221.6 (3,030,426,289) | 26,184.8 (3,026,172,177) | **26,186.9 (3,026,419,883)** |

So on the same game the division costs nothing: `c7` is 36.8 cycles a loop under `e2`.  Against the installed build the whole recording
is 5.9% cheaper, most of it because the game is another (the original's), which this cannot separate.

**8,000 loops in real time** (`clip/p8k.sh`; s48's profile tool with the AUX bank; the real-time game is the timing-neutral one for
`e2` and clip, another for the installed build):

| [M] | installed (section 51's) | `e2` (section 50's) | clip (`c7`, section 50's) | **clip (`c9`)** |
|---|---|---|---|---|
| fields | 24,981 | 24,483 | 24,176 | **24,447** |
| foreground + tail a loop | 34,909 (30,126 + 4,783) | 34,558 (29,796 + 4,762) | 34,288 (29,489 + 4,798) | **34,307 (29,496 + 4,811)** |
| `sprite` context (`TH_SPDRAW`), a loop | 1,760 + 434 | 1,483 (1.84) + 431 | 1,255 + 430 | **1,255 (1.84 calls) + 430** |
| tail line loops (`irq>exec>xspan`) | 304 | 303 | 396 | **392** (whole images draw more bytes: the parts outside E the window shows) |
| game logic | 24,930 | 24,883 | 24,811 | **24,815** |

By label on the same game (`e2` → clip, `s45/pcattr.py`): Exile's clip arithmetic less its screen places and the strip's b sums
about −220, `sf_pub` −138 (interrupt time), the per-image prologue and the edge cut about −40; `dp_new`'s whole image about +20,
`on_draw`/`on_chk`/`on_nn` about +55, `e_view` once a view change about +50 (it was 575 of view bookkeeping in the installed build).

### 5.7 The logic against Exile's own view: what it matches

- **Before** (installed builds from section 12 on): the logic clipped to `SP_V*`, the ring's held region at the previous tail
  (56 or 55 columns of the displayed window, 144 lines from a half row), not to E.  The timing-neutral trace differed from the BBC
  oracle from loop 118 (an on-screen flag) in 113,550 of 115,570 loops.
- **Now**: against E and the original's old view.  The timing-neutral trace is **identical at all 115,570 loops** to the BBC oracle
  built with the port's two known departures: the pan of section 16 (`maximum_scroll_x_offset` 1) and none of the plotter's
  zero-page by-products (the background strip plots nothing, as the port's; `plot_sprite`'s scratch &00 &01 &02 &10 &11 &20 &22 &69
  &6C &99 &9D &A0 &A1 saved and restored round it).  Those by-products are read back by the original game in two places at least
  (`this_sprite_width` after a strip, by `recalc_called_from_bob_up_and_down`, first at loop 2,338; &99's bit 7 as a carry in
  `calculate_object_centre_deltas`, first at loop 6,537): a difference of section 12's, not of clipping.  Reference trace:
  `build/min/stage/clip/otrace-p1b.bin` (oracle tree `clip/tree-op3`); the build's own: `clip/tn-c12/tn.trace`.
- The game no longer reads anything that depends on the window's place or timing, so a real-time run plays the timing-neutral
  game (plan section 53.1).  **No longer since plan section 67**: the visibility view follows the window where it lags beyond the
  margin; the timing-neutral trace is the reference's only for the `VWM=1` build, the installed build's own is `win/ref/tn.trace`, and
  real time parts from timing-neutral (at loop 1,236 on the recording).
- **Since plan section 76** the logic has no view of its own: the visibility view S_v and the spawning view S_s are both the screen's
  (2.0.4); the target is read only by the camera's own maths.  When the window keeps within the leads both are T, and the game is the
  original's to the instruction (the `VWM=1` build, both forced to T, is identical to `clip/tn-c12`); the installed build's own
  timing-neutral reference is `build/min/stage/cam/ref/tn.trace`.

### 5.8 Answer in short

- **Sprites**: one clip each.  The logic's (foreground, the visibility view S_v: plan section 76) makes only the logic outputs; the engine's (tail, C) makes the picture
  from whole-image records.  No view is published.
- **Particles**: clipped once by the engine; the game pre-culls requests against S_v.
- **The map**: clipped once by the engine.
- **The game's logic is the original's** in what it sees of sprites: against E, independent of the window.
