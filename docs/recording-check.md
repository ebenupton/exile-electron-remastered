# Does the port complete Exile on the recording?  (2026-12-07)

## Verdict

**No.** The Electron port, playing `build/min/loopkeys.bin`, does not complete Exile, and it does not follow the
enhanced run at all.  The port really does match the oracle loop for loop: that much is proven.  But the oracle
(`SRAM=0 NARROW=1 PISO=1 NOSOUND=1`) plays a different game from the enhanced original the keys were recorded on.
The two runs:

- **already differ at loop 0**, before any key is pressed;
- **part visibly at loop 65**, when the player's position first differs;
- **part for good at the first manoeuvre** (loops 150-250), when the enhanced player drops through the Perseus floor
  doors and the oracle's player does not get through.

From then on the recording's keys steer the oracle's player around the surface above the two ships. It:

- never goes underground (its lowest point is y 2,679; the enhanced run reaches y 7,242);
- collects nothing: no key, weapon, booster or pocketed object, at any loop;
- dies 12 times;
- never sets the endgame flag;
- never delivers the destinator.

At the last loop it is standing in the Perseus with full energy, where the near-death teleports keep sending it.

The claim in `minimal-port-plan.md` section 63.1 ("it still completes, as before (the destinator delivered at loop
114,348)") and in `engine-api.md` (~line 1007) is wrong.

- **Where 114,348 comes from:** it is the *sample* number of the delivery in the enhanced run, a mark in
  `stimulus/run.keys.json`.
- **What the oracle's state shows:** it was never checked, and it shows no delivery.
- **The earthquake claim in the same section:** "the recording never triggers the earthquake" is true of the oracle
  and the port, but not of the enhanced run (see below).

## What was run (beebjit only)

| run | how | result |
|---|---|---|
| enhanced original, per 25 samples | `run.keys.json` replayed as `harness/bjreplay.mjs` does, dumping zp &00-&DF + &0800-&0B78 at each golden checkpoint | all 4,622 golden table hashes match: the enhanced run is reproduced exactly |
| enhanced original, per loop | `port/min/h/keysrec.mjs`'s stepping (`target("orig")`), the same two blocks dumped at each `process_keys` | loops 0-21,928 (stopped there: the loaded machine made it too slow to finish, and the per-25-sample run covers the rest).  Its `keys_pressed` equals `loopkeys.bin` at every loop, so this run is the one that made the recording |
| oracle | existing trace `build/min/stage/eq/otrace-eq.bin` (115,570 loops, the current reference) | |
| port | existing timing-neutral trace `build/min/stage/clip/tn-c12/tn.trace` | `tracecmp` against `otrace-eq.bin` (section 63's options and symbols): IDENTICAL at every loop; 0 table bytes differ beyond `game_time` |

The game tables &0800-&0B78 sit at the same addresses in the enhanced build and the oracle: all 67 symbols in that
range agree (`exile_disassembly/tmp/mc.syms` against `build/min/o/symbols.txt`).  So the records compare byte for byte.

## Where completion is recorded

- **The delivery:** the invisible switch at (&9b,&3b), triggered only by `OBJECT_DESTINATOR` (tertiary type at
  &0AC1 = &4A), clears **bit 0 of `tertiary_objects_data + &28` = &09AE** (the ship's `TILE_ENGINE`).
- **Who reads it:** `update_destinator` (&A011) reads that bit and sets `ship_moving` (&19CF bit 7); the
  Supervisor's score counts the same bit as "destinator returned" (plan 56.1).
- **What else changes it:** bit 7 of &09AE toggles with the engine's own state and is irrelevant here.

| | &09AE bit 0 |
|---|---|
| enhanced | 1 until sample 114,325; **0 from the checkpoint at sample 114,350** (&7D -> &7C), and it stays 0 to the end (&FC) |
| oracle / port | **1 at every one of the 115,570 loops** (&7D / &FD only) |

## End states compared

| | enhanced original (sample 115,548) | oracle = port (loop 115,569) |
|---|---|---|
| player | 2454,1930 (in the Perseus, after Triax's grenade and a near-death teleport) | 2456,1930 (in the Perseus, energy 253) |
| destinator delivered (&09AE bit 0 clear) | **yes**, at sample 114,348 | **no** |
| endgame flag &081E | &80 (set at sample 98,350) | 0 |
| earthquake &081F | ran from sample 98,350 to 110,025 (&80 -> &FF -> 0) | 0 at every loop |
| keys &0806-&080D | FF FF FF FF 00 FF FF 00: all six that exist | all 0 |
| pistol / icer / &0811-&0812 (blaster, plasma gun) / booster | all FF | all 0 |
| protection suit, fire immunity, pills &0815-&0818 | all FF | all 0 |
| pockets used &0847 | 1 | 0 (nothing was ever pocketed) |
| deaths &0803 | 8 | 12 |

The crew count (`object_count_in_top_spaceship`) and the flooding are not in the traced block.  The enhanced
run's marks record the flood at its maximum (sample 112,050).  The oracle's player never reaches the
places where either happens.

The two end positions are almost the same only by coincidence: both runs' last near-death teleport lands in the
Perseus.  The same happens for samples 10,450-12,225, after the enhanced player's first death.  Apart from those
two stretches, the oracle is within 16 px of the enhanced player at only 4.7% of the 4,622 checkpoints (all of them
in the Perseus or its opening).  The median distance between them is 2,566 px.

## The first divergence

**Loop 0, before any key.**  The first traced states of the two builds already differ in four ways:

- **The RNG.** `rnd_state` &D9-&DC differs.
- **Triax.** Object 1 (type &26) is at y 1898 (enhanced) and y 1906 (oracle); it falls 2 px a loop in both.
- **The water clocks.** `water_level_low_by_x_range` &082E-&0831 holds &06 (enhanced) and &0E (oracle); it counts
  2 a loop in both.

  Triax and the water clocks put the oracle's start about 4 loops ahead of the enhanced build's.
- **The objects.** Different objects are in the primary stack (slots 7-10) and in a different order on the
  secondary stack (&0AF2-&0B72): the 7 x 4 view promotes and demotes a different set of objects.

So the two games never start from the same state.  Three things feed this:

- the view width, which decides which objects are on screen;
- the start-up, where the oracle has no speech, sound or particles;
- the RNG, which follows from both.

None of these is a port bug: the oracle is just not the enhanced game.

**Loop 65: the player first differs.**  With identical keys, the standing player's gravity/landing cycle (vertical
velocity 1,2,3 then land, flag &08C6 bit 1) is out of phase between the two builds from loop 50.  At loop 65 the
enhanced player is at y 1899 and the oracle's at 1898; their x velocities differ by loop 74.

**Loops 95-250: the route is lost.**

| loop | event | player distance |
|---|---|---|
| 95 | the oracle's player takes a knock (vertical velocity 14 against 6) | |
| 115 | | 16 px |
| 160 | the same left thrust (Q) carries the oracle's player to x 2481, the enhanced one to x 2506 | |
| ~185-200 | the floor door (object 14, `OBJECT_HORIZONTAL_METAL_DOOR` at y 1976) is opening.  The enhanced player is over the gap and falls through (y 2016 at loop 200, 2283 at loop 280: the opening segment of the stimulus) | |
| 200-800 | the oracle's player sits on the floor at y ~1954 | |
| 248 | | 256 px |

**After that: it never comes back.**

- **The oracle's later route.** It flies about the surface and the sky above the two ships (pictures below).
- **Its deaths.** It first dies at loop 2,325, in the Perseus; the enhanced player first dies at sample 10,375.
- **Its depth.** It reaches y 2,437-2,675 only on short excursions, each ending in a death.
- **The two routes.** They never share a goal again.  Every later key (the grenades, the RCD, the robots, the flask,
  the keys) acts on nothing useful.

## Pictures

`recording-check-routes.png`: the whole enhanced route (yellow, the golden positions every 25 samples) against the
oracle/port route (magenta, every 25 loops) on `map/world.bin`, 1:4.

`recording-check-oracle-zoom.png`: the oracle's whole run, 1:2.  It never leaves the surface around the Perseus
(white ring) and the Pericles.

## Video

`recording-check-end.mp4` (270 KB, 20 s): the port in real time on the emulated Electron. It is the current
`build/min/e` (copied) on `build/min/elkx`, made with `min/h/video.mjs` (`KEYS=build/min/loopkeys.bin`, frames from
loop 115,270, 1,000 fields, so it ends at loop 115,536) and re-encoded to 960 px, 25 fps, H.264 main, faststart.

**It is not the run in the traces.**

- **What the traces are:** the port's proof against the oracle is the *timing-neutral* emulator's trace.
- **Why the real-time run differs:** the real-time build diverges from both, as is known (fields per loop differ,
  plan section 14).
- **Where its player ends:** not in the Perseus but standing still among surface rocks, with nothing happening for
  the whole clip.
- **What it confirms:** nothing is being delivered at the end of the recording on the real port either.
- **What it cannot show:** the end of the timing-neutral run, which is in the Perseus and has no video.

## What this means

- **What the port-oracle gate shows:** the port runs the oracle's logic faithfully.
- **What it does not show:** that the port completes the game.  The recording is a key log that the port and the
  oracle replay identically, nothing more: it plays into an unrelated, uneventful game.
- **What a genuine end-to-end playthrough needs:** a recording made on, or re-derived for, the oracle's own logic
  (7 x 4 view, no particles).  The per-segment intent/provenance in `stimulus/derivation/` was kept for exactly
  this.  The alternative is a port whose logic matches the enhanced build (wide view, particles'
  RNG use, the same start-up).
- **What should be re-checked:** any statement that relies on "the game completes" for the port (plan 63.1,
  engine-api.md ~1007, the earthquake never being exercised).
